from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetricsF, QLinearGradient, QPainter, QPen

from ..core.animation import Tween
from ..core.paint import draw_text, elided, with_alpha
from ..core.scale import LinearScale, format_number
from .base import ChartWidget


class LiveBarChart(ChartWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._categories: list[str] = []
        self._display: dict[str, float] = {}
        self._start: dict[str, float] = {}
        self._targets: dict[str, float] = {}
        self._orientation = "vertical"
        self._formatter = format_number
        self._highlight_max = True
        self._show_values = True
        self._tween: Tween | None = None
        self._hit_rects: list[tuple[str, QRectF, float, bool]] = []
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_frame)

    @property
    def categories(self) -> list[str]:
        return list(self._categories)

    @property
    def display_values(self) -> dict[str, float]:
        return dict(self._display)

    def set_categories(self, categories: Sequence[str]) -> None:
        names = [str(name) for name in categories]
        self._categories = names
        self._display = {name: self._display.get(name, 0.0) for name in names}
        self._targets = {name: self._display.get(name, 0.0) for name in names}
        self.request_repaint()

    def set_values(
        self,
        values: Sequence[float] | Mapping[str, float],
        animate: bool = True,
    ) -> None:
        if isinstance(values, Mapping):
            names = [str(name) for name in values]
        else:
            names = list(self._categories)
            if len(names) < len(values):
                names.extend(str(index + 1) for index in range(len(names), len(values)))
            elif len(names) > len(values):
                names = names[: len(values)]
        raw = list(values.values()) if isinstance(values, Mapping) else list(values)
        cleaned: dict[str, float] = {}
        for name, value in zip(names, raw, strict=True):
            try:
                number = float(value)
            except (TypeError, ValueError):
                number = 0.0
            cleaned[name] = number if math.isfinite(number) and number > 0 else 0.0
        self._categories = names
        self._start = {name: self._display.get(name, 0.0) for name in names}
        self._targets = cleaned
        if animate and self.isVisible():
            self._tween = Tween(0.0, 1.0, self.tokens.motion.normal_ms)
            self._timer.start()
        else:
            self._tween = None
            self._timer.stop()
            self._display = dict(cleaned)
        self.request_repaint()

    def set_orientation(self, orientation: str) -> None:
        self._orientation = orientation if orientation in ("vertical", "horizontal") else "vertical"
        self.request_repaint()

    def set_value_formatter(self, formatter) -> None:
        self._formatter = formatter
        self.request_repaint()

    def set_highlight_max(self, enabled: bool = True) -> None:
        self._highlight_max = bool(enabled)
        self.request_repaint()

    def set_show_values(self, enabled: bool = True) -> None:
        self._show_values = bool(enabled)
        self.request_repaint()

    def _on_frame(self) -> None:
        if self._tween is None:
            self._timer.stop()
            return
        progress = self._tween.progress()
        for name in self._categories:
            start = self._start.get(name, 0.0)
            target = self._targets.get(name, 0.0)
            self._display[name] = start + (target - start) * progress
        if self._tween.done:
            self._display = dict(self._targets)
            self._tween = None
            self._timer.stop()
        self.request_repaint()

    def _plot_rect(self, rect: QRectF) -> QRectF:
        if self._orientation == "vertical":
            top = rect.top() + (16.0 if self._show_values else 4.0)
            return QRectF(
                rect.left() + 6.0,
                top,
                max(0.0, rect.width() - 12.0),
                max(0.0, rect.bottom() - 22.0 - top),
            )
        left = rect.left() + (82.0 if self._categories else 8.0)
        right = rect.left() + rect.width() - (46.0 if self._show_values else 8.0)
        return QRectF(
            left,
            rect.top() + 4.0,
            max(0.0, right - left),
            max(0.0, rect.height() - 8.0),
        )

    def _range(self) -> tuple[float, float]:
        high = max([0.0, *[max(0.0, value) for value in self._display.values()]])
        if high <= 0.0:
            high = 1.0
        return 0.0, high

    def _geometry(self, rect: QRectF):
        plot = self._plot_rect(rect)
        lo, hi = self._range()
        count = max(1, len(self._categories))
        max_value = max(self._display.values(), default=0.0)
        entries: list[tuple[str, QRectF, QRectF, float, bool]] = []
        if plot.width() <= 4 or plot.height() <= 4:
            return plot, entries
        if self._orientation == "vertical":
            y_scale = LinearScale(lo, hi, plot.bottom(), plot.top())
            slot = plot.width() / count
            bar_width = min(42.0, max(8.0, slot * 0.55))
            zero_y = y_scale.map(0.0)
            for index, name in enumerate(self._categories):
                value = self._display.get(name, 0.0)
                center_x = plot.left() + (index + 0.5) * slot
                track = QRectF(center_x - bar_width / 2, plot.top(), bar_width, plot.height())
                value_y = y_scale.map(value)
                top = min(zero_y, value_y)
                height = abs(zero_y - value_y)
                bar = QRectF(center_x - bar_width / 2, top, bar_width, height)
                is_max = self._highlight_max and value > 0 and value >= max_value
                entries.append((name, track, bar, value, is_max))
        else:
            x_scale = LinearScale(lo, hi, plot.left(), plot.right())
            slot = plot.height() / count
            bar_height = min(30.0, max(8.0, slot * 0.55))
            zero_x = x_scale.map(0.0)
            for index, name in enumerate(self._categories):
                value = self._display.get(name, 0.0)
                center_y = plot.top() + (index + 0.5) * slot
                track = QRectF(plot.left(), center_y - bar_height / 2, plot.width(), bar_height)
                value_x = x_scale.map(value)
                bar = QRectF(
                    min(zero_x, value_x),
                    center_y - bar_height / 2,
                    abs(value_x - zero_x),
                    bar_height,
                )
                is_max = self._highlight_max and value > 0 and value >= max_value
                entries.append((name, track, bar, value, is_max))
        return plot, entries

    def _value_label_rect(
        self, plot: QRectF, index: int, slot: float, bar: QRectF
    ) -> QRectF:
        # _plot_rect reserves 16 px above the plot when values are shown, so the
        # label fits above every bar — including the tallest one, where a
        # below-bar label would collide with the category label.
        return QRectF(plot.left() + index * slot, bar.top() - 16.0, slot, 14.0)

    def paint_content(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        tokens = self.tokens
        palette = tokens.palette
        caption = self.font(tokens.typography.caption)
        plot, entries = self._geometry(rect)
        self._hit_rects = [(name, bar, value, is_max) for name, _, bar, value, is_max in entries]
        if not entries:
            draw_text(
                painter,
                rect,
                "无数据",
                self.font(tokens.typography.body),
                QColor(palette.text_secondary),
                Qt.AlignmentFlag.AlignCenter,
            )
            return
        track_brush = with_alpha(QColor(palette.border), 70)
        accent = QColor(palette.accent)
        highlight = QColor(palette.accent_hover)
        slot = (
            plot.width() / max(1, len(entries))
            if self._orientation == "vertical"
            else plot.height() / max(1, len(entries))
        )
        for index, (name, track, bar, value, is_max) in enumerate(entries):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(track_brush)
            painter.drawRoundedRect(track, 4.0, 4.0)
            if bar.width() > 0.5 and bar.height() > 0.5:
                base = highlight if is_max else accent
                if self._orientation == "vertical":
                    gradient = QLinearGradient(bar.topLeft(), bar.bottomLeft())
                else:
                    gradient = QLinearGradient(bar.topLeft(), bar.topRight())
                start_alpha, end_alpha = (255, 170) if is_max else (230, 120)
                top_color = QColor(base)
                top_color.setAlpha(start_alpha)
                bottom_color = QColor(base)
                bottom_color.setAlpha(end_alpha)
                gradient.setColorAt(0.0, top_color)
                gradient.setColorAt(1.0, bottom_color)
                painter.setBrush(gradient)
                painter.drawRoundedRect(bar, 4.0, 4.0)

            text = self._formatter(value)
            value_color = QColor(palette.text if is_max else palette.text_secondary)
            if self._orientation == "vertical":
                if self._show_values:
                    draw_text(
                        painter,
                        self._value_label_rect(plot, index, slot, bar),
                        text,
                        caption,
                        value_color,
                        Qt.AlignmentFlag.AlignCenter,
                    )
                label_rect = QRectF(plot.left() + index * slot, plot.bottom() + 4.0, slot, 16.0)
                draw_text(
                    painter,
                    label_rect,
                    elided(name, caption, max(0.0, slot - 4.0)),
                    caption,
                    QColor(palette.text_secondary),
                    Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                )
            else:
                label_rect = QRectF(rect.left() + 4.0, plot.top() + index * slot, 70.0, slot)
                draw_text(
                    painter,
                    label_rect,
                    elided(name, caption, 70.0),
                    caption,
                    QColor(palette.text_secondary),
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                )
                if self._show_values:
                    draw_text(
                        painter,
                        QRectF(bar.right() + 6.0, plot.top() + index * slot, 44.0, slot),
                        text,
                        caption,
                        value_color,
                        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    )

    def paint_overlay(self, painter: QPainter) -> None:  # noqa: N802
        if self._hover_pos is None or not self._hit_rects:
            return
        hit = None
        for name, bar, value, _is_max in self._hit_rects:
            expanded = bar.adjusted(-3, -3, 3, 3)
            if expanded.contains(self._hover_pos):
                hit = (name, value)
                break
        if hit is None:
            return
        name, value = hit
        tokens = self.tokens
        caption = self.font(tokens.typography.caption)
        metrics = QFontMetricsF(caption)
        text = f"{name}  {self._formatter(value)}"
        box = QRectF(
            self._hover_pos.x() + 12.0,
            self._hover_pos.y() - 30.0,
            metrics.horizontalAdvance(text) + 18.0,
            24.0,
        )
        bounds = self.content_rect()
        if box.right() > bounds.right():
            box.moveRight(self._hover_pos.x() - 12.0)
        if box.top() < bounds.top():
            box.moveTop(self._hover_pos.y() + 12.0)
        painter.setPen(QPen(QColor(tokens.palette.border), 1.0))
        painter.setBrush(with_alpha(QColor(tokens.palette.overlay), 242))
        painter.drawRoundedRect(box, 6.0, 6.0)
        draw_text(
            painter,
            box,
            text,
            caption,
            QColor(tokens.palette.text),
            Qt.AlignmentFlag.AlignCenter,
        )


__all__ = ["LiveBarChart"]
