from __future__ import annotations

import contextlib
from collections import deque

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .. import (
    AlarmBadge,
    ChartWidget,
    LiveBarChart,
    LiveLineChart,
    RadialGauge,
    StatCard,
    StatusLamp,
    Threshold,
    Zone,
)
from ..core.paint import draw_text
from ..core.scheduler import RepaintScheduler
from ..theme.manager import ThemeManager
from .simulator import Simulator


class StatusPanel(ChartWidget):
    """Card of status lamps plus an alarm badge, used by the dashboard page."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.lamps = [
            StatusLamp(),
            StatusLamp(),
            StatusLamp(),
            StatusLamp(),
        ]
        labels = ("API 网关", "主数据库", "缓存集群", "消息队列")
        for lamp, label in zip(self.lamps, labels, strict=True):
            lamp.set_text(label)

        self.badge = AlarmBadge(self)
        self.badge.set_count(0)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 38, 16, 14)
        layout.setSpacing(10)
        for lamp in self.lamps:
            layout.addWidget(lamp)
        layout.addStretch(1)
        badge_row = QHBoxLayout()
        badge_row.addWidget(self.badge)
        badge_row.addStretch(1)
        layout.addLayout(badge_row)

    def paint_content(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        tokens = self.tokens
        draw_text(
            painter,
            QRectF(rect.left(), rect.top(), rect.width(), 24.0),
            "节点状态",
            self.font(tokens.typography.title),
            QColor(tokens.palette.text),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )


class DashboardPage(QWidget):
    """Full monitoring board: KPI cards, live chart, gauge, bars and lamps.

    With ``show_toolbar=False`` the page drops its own heading and
    theme/pause buttons, so it can be embedded in a host that already owns
    those affordances (the gallery does this).
    """

    def __init__(self, parent=None, show_toolbar: bool = True) -> None:
        super().__init__(parent)
        self.setWindowTitle("Pulse 监控看板")
        # Embedded mode leaves the heading and buttons to the host window, so
        # it only needs room for the five cards plus the charts.
        self.setMinimumSize(*(1100, 760) if show_toolbar else (880, 600))
        self._manager = ThemeManager.instance()
        self._scheduler = RepaintScheduler.instance()
        self._show_toolbar = show_toolbar
        self._paused = False
        self._acknowledged = False
        self._previous: dict[str, float] = {}
        self._sparks = {
            "cpu": deque(maxlen=40),
            "memory": deque(maxlen=40),
            "p95": deque(maxlen=40),
            "qps": deque(maxlen=40),
        }

        if show_toolbar:
            self._build_topbar()
        self._build_cards()
        self._build_charts()
        self._build_layout()

        self.simulator = Simulator(self)
        self.simulator.sample.connect(self._on_sample)
        self._manager.themeChanged.connect(self._on_theme)
        self.status_panel.badge.acknowledged.connect(self._acknowledge)

        self._apply_theme()
        self.simulator.start()

    # -- construction ---------------------------------------------------
    def _build_topbar(self) -> None:
        self.headline = QLabel("Pulse 监控看板")
        self.headline.setObjectName("headline")
        self.subtitle = QLabel("实时监控 · 10 Hz · Fluent")
        self.subtitle.setObjectName("subtle")
        self.theme_button = QPushButton("切换暗色")
        self.pause_button = QPushButton("暂停")
        for button in (self.theme_button, self.pause_button):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_button.clicked.connect(self.toggle_theme)
        self.pause_button.clicked.connect(self.toggle_pause)

        self.topbar = QHBoxLayout()
        self.topbar.setSpacing(12)
        self.topbar.addWidget(self.headline)
        self.topbar.addWidget(self.subtitle)
        self.topbar.addStretch(1)
        self.topbar.addWidget(self.theme_button)
        self.topbar.addWidget(self.pause_button)

    def _build_cards(self) -> None:
        specs = (
            ("cpu", "CPU 使用率", "8 核平均", "%", "down"),
            ("memory", "内存占用", "物理内存", "%", "down"),
            ("p95", "P95 延迟", "最近 60s", "ms", "down"),
            ("qps", "总 QPS", "全部节点", "", "up"),
        )
        self.stat_cards: dict[str, StatCard] = {}
        self._card_better: dict[str, str] = {}
        self.cards_row = QHBoxLayout()
        self.cards_row.setSpacing(14)
        for key, title, subtitle, unit, better in specs:
            card = StatCard()
            card.set_title(title)
            card.set_subtitle(subtitle)
            card.set_unit(unit)
            card.set_delta(None, better)
            card.setMinimumHeight(150)
            self.stat_cards[key] = card
            self._card_better[key] = better
            self.cards_row.addWidget(card)

    def _build_charts(self) -> None:
        self.chart = LiveLineChart()
        # Embedded mode has no toolbar and a shorter page, so the charts give
        # back some of the height they claim in the stand-alone window.
        self.chart.setMinimumHeight(300 if self._show_toolbar else 250)
        self.p50_series = self.chart.add_series("P50")
        self.p95_series = self.chart.add_series("P95")
        self.p99_series = self.chart.add_series("P99")
        self.chart.set_window(60)
        self.chart.set_y_range(0, 700)
        self.chart.set_thresholds(
            [Threshold(200, 400, "warning"), Threshold(400, 700, "error")]
        )

        self.gauge = RadialGauge()
        self.gauge.setMinimumWidth(320)
        self.gauge.set_label("CPU 负载")
        self.gauge.set_unit("%")
        self.gauge.set_range(0, 100)
        self.gauge.set_zones(
            [Zone(0, 60, "success"), Zone(60, 85, "warning"), Zone(85, 100, "error")]
        )
        self.gauge.set_target(80)

        self.bar_chart = LiveBarChart()
        self.bar_chart.setMinimumHeight(260 if self._show_toolbar else 200)
        self.bar_chart.set_orientation("vertical")
        self.bar_chart.set_value_formatter(lambda value: f"{value:.0f}")
        categories = [f"node-0{index + 1}" for index in range(6)]
        self.bar_chart.set_categories(categories)
        self.bar_chart.set_values([0.0] * 6, animate=False)

        self.status_panel = StatusPanel()
        self.status_panel.setMinimumWidth(300)

    def _build_layout(self) -> None:
        middle = QHBoxLayout()
        middle.setSpacing(14)
        middle.addWidget(self.chart, 3)
        middle.addWidget(self.gauge, 1)

        bottom = QHBoxLayout()
        bottom.setSpacing(14)
        bottom.addWidget(self.bar_chart, 3)
        bottom.addWidget(self.status_panel, 1)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 20)
        root.setSpacing(14)
        if self._show_toolbar:
            root.addLayout(self.topbar)
        root.addLayout(self.cards_row)
        root.addLayout(middle, 3)
        root.addLayout(bottom, 2)

    # -- behaviour ------------------------------------------------------
    def toggle_theme(self) -> None:
        self._manager.toggle()

    def toggle_pause(self) -> None:
        self.set_paused(not self._paused)

    def set_paused(self, paused: bool) -> None:
        """Pause both the data feed and the repaint scheduler."""
        self._paused = bool(paused)
        if self._paused:
            self._scheduler.pause()
            self.simulator.stop()
            self.chart.pause()
        else:
            self._scheduler.resume()
            self.simulator.start()
            self.chart.resume()
        if self._show_toolbar:
            self.pause_button.setText("继续" if self._paused else "暂停")

    def _acknowledge(self) -> None:
        self._acknowledged = True
        self.status_panel.badge.set_count(0)

    def _on_theme(self, tokens) -> None:
        self._apply_theme()

    def _apply_theme(self) -> None:
        palette = self._manager.tokens.palette
        self.setStyleSheet(
            f"""
            QPushButton {{
                background: {palette.surface};
                color: {palette.text};
                border: 1px solid {palette.border};
                border-radius: 8px;
                padding: 6px 16px;
            }}
            QPushButton:hover {{
                background: {palette.card};
                border-color: {palette.accent};
            }}
            QLabel#headline {{ color: {palette.text}; font-size: 20px; font-weight: 600; }}
            QLabel#subtle {{ color: {palette.text_secondary}; font-size: 12px; }}
            """
        )
        if self._show_toolbar:
            dark = self._manager.tokens.name == "dark"
            self.theme_button.setText("切换亮色" if dark else "切换暗色")
        self.update()

    def _relative_delta(self, key: str, value: float) -> float | None:
        previous = self._previous.get(key)
        if previous is None or abs(previous) < 1e-9:
            return None
        return (value - previous) / previous

    def _on_sample(self, payload: dict) -> None:
        t = float(payload["t"])
        self.chart.append("P50", t, payload["p50"])
        self.chart.append("P95", t, payload["p95"])
        self.chart.append("P99", t, payload["p99"])
        self.gauge.set_value(payload["cpu"], animate=True)

        cpu = float(payload["cpu"])
        memory = float(payload["memory"])
        p95 = float(payload["p95"])
        qps = float(payload["qps"])
        for key, value in (("cpu", cpu), ("memory", memory), ("p95", p95), ("qps", qps)):
            self._sparks[key].append(value)
            card = self.stat_cards[key]
            card.set_value(value, animate=True)
            card.set_delta(self._relative_delta(key, value), self._card_better[key])
            card.set_sparkline(list(self._sparks[key]))
        self.stat_cards["cpu"].set_status(
            "error" if cpu >= 85 else ("warning" if cpu >= 70 else "normal")
        )

        self.bar_chart.set_values(payload["nodes"], animate=True)

        burst = bool(payload["burst"])
        states = (
            "error" if p95 >= 400 else ("warning" if p95 >= 200 else "ok"),
            "warning" if cpu >= 85 else "ok",
            "warning" if memory >= 80 else "ok",
            "error" if burst else "ok",
        )
        for lamp, state in zip(self.status_panel.lamps, states, strict=True):
            lamp.set_state(state)

        alarm_count = sum(1 for state in states if state in ("warning", "error"))
        if alarm_count == 0:
            self._acknowledged = False
            self.status_panel.badge.set_count(0)
        elif not self._acknowledged:
            self.status_panel.badge.set_level("error" if "error" in states else "warning")
            self.status_panel.badge.set_count(alarm_count)

        self._previous.update(cpu=cpu, memory=memory, p95=p95, qps=qps)

    # -- Qt overrides ---------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(self._manager.tokens.palette.bg))
        painter.end()

    def showEvent(self, event) -> None:  # noqa: N802
        if not self._paused:
            self.simulator.start()
        super().showEvent(event)

    def hideEvent(self, event) -> None:  # noqa: N802
        self.simulator.stop()
        super().hideEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        self.simulator.stop()
        with contextlib.suppress(RuntimeError, TypeError):
            self._manager.themeChanged.disconnect(self._on_theme)
        super().closeEvent(event)


__all__ = ["DashboardPage", "StatusPanel"]