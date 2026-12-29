"""One demo page per widget family.

Every page follows the same shape: a control row, the live widgets, and a
short copy-pasteable snippet. Pages start their feed only while visible, so
the gallery costs nothing when you look at another tab.
"""

from __future__ import annotations

import math
import random

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .. import (
    AlarmBadge,
    BarMeter,
    Breadcrumb,
    Button,
    CardWidget,
    CheckBox,
    ComboBox,
    CycleTimer,
    DialGauge,
    FramelessWindow,
    HeaderCardWidget,
    InfoBadge,
    InfoBar,
    LampChip,
    LevelMeter,
    LineEdit,
    LiveBarChart,
    LiveLineChart,
    Menu,
    NavigationSidebar,
    Pagination,
    PasswordLineEdit,
    Pivot,
    ProgressBar,
    ProgressRing,
    PulseBeacon,
    PulseMark,
    PulseRing,
    PulseTrain,
    RadialGauge,
    RadioButton,
    RadioGroup,
    SearchLineEdit,
    SegmentedWidget,
    SignalTower,
    SimpleCardWidget,
    Slider,
    SpectrumBars,
    StatCard,
    StatusLamp,
    Switch,
    TabView,
    Tag,
    TankGauge,
    Threshold,
    TrendChart,
    VerdictPanel,
    WaveScope,
    Zone,
)
from ..theme.manager import ThemeManager
from .dashboard import DashboardPage

LAMP_STATES = ("ok", "info", "warning", "error", "offline")


def _label(text: str, name: str = "hint") -> QLabel:
    widget = QLabel(text)
    widget.setObjectName(name)
    return widget


def _controls(*items) -> QHBoxLayout:
    """Lay out controls left to right; plain strings become hint labels."""
    row = QHBoxLayout()
    row.setSpacing(10)
    for item in items:
        if isinstance(item, str):
            row.addWidget(_label(item))
        else:
            row.addWidget(item)
    row.addStretch(1)
    return row


class DemoPage(QWidget):
    """Shared skeleton: body area, optional code snippet, stream lifecycle."""

    title = ""
    subtitle = ""
    snippet = ""

    def __init__(self, parent=None, show_snippet: bool = True) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)
        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(12)
        root.addLayout(self.body, 1)
        if show_snippet and self.snippet:
            root.addWidget(_label("示例代码"))
            code = QPlainTextEdit(self.snippet)
            code.setObjectName("snippet")
            code.setReadOnly(True)
            code.setFixedHeight(104)
            code.setTabChangesFocus(True)
            code.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            root.addWidget(code)

    # Subclasses override these two when they stream data.
    def start_streaming(self) -> None:
        pass

    def stop_streaming(self) -> None:
        pass

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self.start_streaming()

    def hideEvent(self, event) -> None:  # noqa: N802
        self.stop_streaming()
        super().hideEvent(event)


class DashboardGalleryPage(DemoPage):
    title = "监控看板"
    subtitle = "五类控件组合成一块完整的实时看板 · 10 Hz 数据源"
    snippet = """from pulsewidgets.gallery import GalleryWindow
from pulsewidgets.gallery.dashboard import DashboardPage

board = DashboardPage()          # 自带顶部工具栏
board_embedded = DashboardPage(show_toolbar=False)   # 嵌到自己的界面里"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent, show_snippet=False)
        self.dashboard = DashboardPage(show_toolbar=False)
        self.body.addWidget(self.dashboard)

    def start_streaming(self) -> None:
        self.dashboard.simulator.start()

    def stop_streaming(self) -> None:
        self.dashboard.simulator.stop()


class LineChartPage(DemoPage):
    title = "实时折线图 LiveLineChart"
    subtitle = "线程安全追加 · 时间窗口 · 阈值区间 · 悬停十字线 · 密集数据包络降采样"
    snippet = """chart = LiveLineChart()
chart.add_series("P50", color="#5B8DEF")
chart.add_series("P95", color="#FFB020")
chart.set_window(60)                       # 秒；None 表示显示全部
chart.set_thresholds([Threshold(200, 400, "warning")])

def on_sample(t, value):                   # 可从工作线程调用
    chart.append("P50", t, value)
    chart.request_repaint()"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.chart = LiveLineChart()
        self.chart.add_series("P50", color="#5B8DEF")
        self.chart.add_series("P95", color="#FFB020")
        self.chart.add_series("P99", color="#E5484D")
        self._threshold_list = [
            Threshold(200, 400, "warning", "attention"),
            Threshold(400, 700, "error", "critical"),
        ]
        self.chart.set_thresholds(self._threshold_list)
        self.chart.set_window(60)
        self.chart.set_y_range(0, 700)

        self.window_combo = QComboBox()
        for seconds in (30, 60, 120, 300):
            self.window_combo.addItem(f"{seconds} 秒", seconds)
        self.window_combo.setCurrentIndex(1)
        self.window_combo.currentIndexChanged.connect(self._on_window)

        self.area_check = QCheckBox("面积填充")
        self.area_check.setChecked(True)
        self.area_check.toggled.connect(self._on_area)
        self.grid_check = QCheckBox("网格")
        self.grid_check.setChecked(True)
        self.grid_check.toggled.connect(self.chart.set_show_grid)
        self.threshold_check = QCheckBox("阈值")
        self.threshold_check.setChecked(True)
        self.threshold_check.toggled.connect(self._on_thresholds)
        self.pause_button = QPushButton("冻结")
        self.pause_button.setCheckable(True)
        self.pause_button.toggled.connect(self._on_pause)

        self.body.addLayout(
            _controls(
                "窗口",
                self.window_combo,
                self.area_check,
                self.grid_check,
                self.threshold_check,
                self.pause_button,
            )
        )
        self.body.addWidget(self.chart, 1)

        self._t = 0.0
        self._rng = random.Random(3)
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._tick)

    def _on_window(self, index: int) -> None:
        self.chart.set_window(float(self.window_combo.itemData(index)))

    def _on_area(self, checked: bool) -> None:
        self.chart.set_show_area(checked)

    def _on_thresholds(self, checked: bool) -> None:
        self.chart.set_thresholds(self._threshold_list if checked else [])

    def _on_pause(self, paused: bool) -> None:
        self.pause_button.setText("继续" if paused else "冻结")
        if paused:
            self.chart.pause()
            self._timer.stop()
        else:
            self.chart.resume()
            self._timer.start()

    def _tick(self) -> None:
        self._t = round(self._t + 0.1, 3)
        seconds = self._t
        noise = self._rng.gauss
        p50 = 48 + 14 * math.sin(seconds / 5.0) + noise(0, 1.2)
        burst = (int(seconds * 10) % 220) < 26
        p95 = p50 + 70 + 18 * math.sin(seconds / 3.1) + (170 if burst else 0) + noise(0, 3)
        p99 = p95 + 60 + (150 if burst else 0) + noise(0, 5)
        self.chart.append("P50", seconds, round(max(1.0, p50), 1))
        self.chart.append("P95", seconds, round(max(1.0, p95), 1))
        self.chart.append("P99", seconds, round(max(1.0, p99), 1))

    def start_streaming(self) -> None:
        if not self.pause_button.isChecked():
            self._timer.start()

    def stop_streaming(self) -> None:
        self._timer.stop()


class GaugePage(DemoPage):
    title = "仪表盘 RadialGauge"
    subtitle = "弧线 / 指针两种模式 · 分区配色 · 目标标记 · 数值缓动"
    snippet = """gauge = RadialGauge()
gauge.set_range(0, 100)
gauge.set_zones([
    Zone(0, 60, "success"),
    Zone(60, 85, "warning"),
    Zone(85, 100, "error"),
])
gauge.set_target(80)
gauge.set_value(72, animate=True)     # QTimer 内做缓动，不阻塞"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.arc = RadialGauge()
        self.arc.set_label("CPU 负载")
        self.arc.set_unit("%")
        self.arc.set_zones(
            [Zone(0, 60, "success"), Zone(60, 85, "warning"), Zone(85, 100, "error")]
        )
        self.arc.set_target(80)
        self.arc.set_value(64, animate=False)

        self.needle = RadialGauge()
        self.needle.set_mode("needle")
        self.needle.set_label("进水压力")
        self.needle.set_unit("kPa")
        self.needle.set_range(0, 600)
        self.needle.set_zones(
            [Zone(0, 380, "success"), Zone(380, 500, "warning"), Zone(500, 600, "error")]
        )
        self.needle.set_value(320, animate=False)

        gauges = QHBoxLayout()
        gauges.setSpacing(14)
        gauges.addWidget(self.arc, 1)
        gauges.addWidget(self.needle, 1)
        self.body.addLayout(gauges, 1)

        self.value_slider = QSlider(Qt.Orientation.Horizontal)
        self.value_slider.setRange(0, 100)
        self.value_slider.setValue(64)
        self.value_slider.setFixedWidth(260)
        self.value_slider.valueChanged.connect(
            lambda value: self.arc.set_value(value, animate=True)
        )
        self.needle_slider = QSlider(Qt.Orientation.Horizontal)
        self.needle_slider.setRange(0, 600)
        self.needle_slider.setValue(320)
        self.needle_slider.setFixedWidth(260)
        self.needle_slider.valueChanged.connect(
            lambda value: self.needle.set_value(value, animate=True)
        )
        self.body.addLayout(_controls("CPU", self.value_slider, "压力", self.needle_slider))


class StatCardPage(DemoPage):
    title = "统计卡片 StatCard"
    subtitle = "数值缓动 · 环比胶囊 · 迷你趋势 · 状态圆点 · 可点击"
    snippet = """card = StatCard()
card.set_title("在线节点")
card.set_subtitle("最近 5 分钟")
card.set_value(1280, animate=True)
card.set_unit("req/s")
card.set_delta(0.082, better="up")     # better="up"/"down"/"none"
card.set_sparkline([900, 1050, 1180, 1100, 1280])
card.clicked.connect(open_detail)"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        specs = (
            ("在线节点", "最近 5 分钟", "req/s", "up"),
            ("平均延迟", "P50", "ms", "down"),
            ("错误率", "全部接口", "%", "down"),
            ("缓存命中", "Redis", "%", "up"),
        )
        self.cards: list[StatCard] = []
        self._better = [spec[3] for spec in specs]
        self._rng = random.Random(5)
        grid = QGridLayout()
        grid.setSpacing(14)
        for index, (title, subtitle, unit, better) in enumerate(specs):
            card = StatCard()
            card.set_title(title)
            card.set_subtitle(subtitle)
            card.set_unit(unit)
            card.set_delta(0.0, better)
            card.setMinimumHeight(176)
            card.set_clickable(True)
            card.clicked.connect(lambda name=title: self._on_clicked(name))
            self.cards.append(card)
            grid.addWidget(card, index // 2, index % 2)
        self.body.addLayout(grid, 1)

        self.trend_check = QCheckBox("迷你趋势")
        self.trend_check.setChecked(True)
        self.trend_check.toggled.connect(self._on_trend)
        self.status_combo = QComboBox()
        self.status_combo.addItems(["normal", "success", "warning", "error"])
        self.status_combo.currentTextChanged.connect(lambda level: self.cards[0].set_status(level))
        self.clicked_label = _label("点击卡片试试", "metric")
        self.body.addLayout(
            _controls(self.trend_check, "状态", self.status_combo, self.clicked_label)
        )

        self._history = {index: [] for index in range(len(specs))}
        self._timer = QTimer(self)
        self._timer.setInterval(900)
        self._timer.timeout.connect(self._tick)
        self._tick()

    def _on_trend(self, checked: bool) -> None:
        for card in self.cards:
            card.set_trend(checked)

    def _on_clicked(self, name: str) -> None:
        self.clicked_label.setText(f"已点击：{name}")

    def _tick(self) -> None:
        for index, card in enumerate(self.cards):
            previous = self._history[index][-1] if self._history[index] else None
            base = (1280, 42, 0.7, 94)[index]
            spread = (160, 12, 0.25, 4)[index]
            value = max(0.0, base + spread * (self._rng.random() - 0.5) * 2)
            self._history[index] = (self._history[index] + [value])[-40:]
            card.set_value(value, animate=True)
            if previous:
                card.set_delta((value - previous) / previous, self._better[index])
            card.set_sparkline(self._history[index])
        self.cards[2].set_status("warning" if self._history[2][-1] > 0.85 else "normal")

    def start_streaming(self) -> None:
        self._timer.start()

    def stop_streaming(self) -> None:
        self._timer.stop()


class BarChartPage(DemoPage):
    title = "条形图 LiveBarChart"
    subtitle = "竖向 / 横向 · 高度缓动 · 最大值高亮 · 悬停提示"
    snippet = """bars = LiveBarChart()
bars.set_categories(["node-01", "node-02", "node-03"])
bars.set_values([760, 990, 1120], animate=True)
bars.set_orientation("horizontal")     # "vertical" | "horizontal"
bars.set_highlight_max(True)"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.chart = LiveBarChart()
        self.categories = [f"node-0{index + 1}" for index in range(6)]
        self.chart.set_categories(self.categories)
        self.chart.set_value_formatter(lambda value: f"{value:.0f}")
        self.chart.set_values([760, 990, 620, 1120, 880, 430], animate=False)

        self.orientation_combo = QComboBox()
        self.orientation_combo.addItems(["vertical", "horizontal"])
        self.orientation_combo.currentTextChanged.connect(self.chart.set_orientation)
        self.highlight_check = QCheckBox("高亮最大值")
        self.highlight_check.setChecked(True)
        self.highlight_check.toggled.connect(self.chart.set_highlight_max)
        self.values_check = QCheckBox("显示数值")
        self.values_check.setChecked(True)
        self.values_check.toggled.connect(self.chart.set_show_values)

        self.body.addLayout(
            _controls("方向", self.orientation_combo, self.highlight_check, self.values_check)
        )
        self.body.addWidget(self.chart, 1)

        self._values = {name: 7.0 + index * 0.6 for index, name in enumerate(self.categories)}
        self._timer = QTimer(self)
        self._timer.setInterval(1200)
        self._timer.timeout.connect(self._tick)

    def _tick(self) -> None:
        rng = random.Random()
        for name in self.categories:
            self._values[name] = max(60.0, min(1300.0, self._values[name] + rng.uniform(-190, 190)))
        self.chart.set_values({name: round(value) for name, value in self._values.items()})

    def start_streaming(self) -> None:
        self._timer.start()

    def stop_streaming(self) -> None:
        self._timer.stop()


class StatusPage(DemoPage):
    title = "状态灯与告警 LampChip / AlarmBadge"
    subtitle = "语义状态色 · 告警呼吸 · 角标闪烁 · 点击确认"
    snippet = """lamp = LampChip()
lamp.set_text("API 网关")
lamp.set_state("warning")        # ok / info / warning / error / offline

badge = AlarmBadge()
badge.set_level("error")
badge.set_count(3)
badge.acknowledged.connect(on_ack)"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        lamps_card = QFrame()
        lamps_layout = QVBoxLayout(lamps_card)
        lamps_layout.setContentsMargins(16, 16, 16, 16)
        lamps_layout.setSpacing(10)
        labels = ("API 网关", "主数据库", "缓存集群", "消息队列", "边缘节点")
        default_states = ("ok", "warning", "error", "info", "offline")
        self.lamps: list[LampChip] = []
        self.state_combos: list[QComboBox] = []
        for text, state in zip(labels, default_states, strict=True):
            row = QHBoxLayout()
            row.setSpacing(12)
            lamp = LampChip()
            lamp.set_text(text)
            lamp.set_state(state)
            combo = QComboBox()
            combo.addItems(LAMP_STATES)
            combo.setCurrentText(state)
            combo.currentTextChanged.connect(lambda value, target=lamp: target.set_state(value))
            self.lamps.append(lamp)
            self.state_combos.append(combo)
            row.addWidget(lamp, 1)
            row.addWidget(combo)
            lamps_layout.addLayout(row)
        lamps_layout.addStretch(1)

        badge_card = QFrame()
        badge_layout = QVBoxLayout(badge_card)
        badge_layout.setContentsMargins(16, 16, 16, 16)
        badge_layout.setSpacing(12)
        badge_layout.addWidget(_label("未确认告警", "sectionTitle"))

        self.badge = AlarmBadge()
        self.badge.set_count(3)
        self.badge.set_level("error")
        self.ack_label = _label("点击角标确认告警", "hint")
        self.badge.acknowledged.connect(self._ack)

        self.count_slider = QSlider(Qt.Orientation.Horizontal)
        self.count_slider.setRange(0, 20)
        self.count_slider.setValue(3)
        self.count_slider.valueChanged.connect(self.badge.set_count)

        badge_row = QHBoxLayout()
        badge_row.addWidget(self.badge)
        badge_row.addStretch(1)
        badge_layout.addLayout(badge_row)
        badge_layout.addLayout(_controls("数量", self.count_slider))
        badge_layout.addWidget(self.ack_label)
        badge_layout.addStretch(1)

        body = QHBoxLayout()
        body.setSpacing(14)
        body.addWidget(lamps_card, 3)
        body.addWidget(badge_card, 2)
        self.body.addLayout(body, 1)

    def _ack(self) -> None:
        self.badge.set_count(0)
        self.count_slider.setValue(0)
        self.ack_label.setText("已确认，角标已清零")


class ThemePage(DemoPage):
    title = "主题令牌 Theme Tokens"
    subtitle = "一处切换，全部控件重绘 · 支持自定义强调色与系统主题跟随"
    snippet = """from pulsewidgets import ThemeManager

theme = ThemeManager.instance()
theme.set_theme("dark")          # "light" / "dark"
theme.toggle()
theme.set_accent("#FF6A00")      # 任意强调色
theme.follow_system()            # 跟随操作系统深浅色"""

    COLOR_FIELDS = (
        "bg",
        "surface",
        "card",
        "border",
        "text",
        "text_secondary",
        "accent",
        "success",
        "warning",
        "error",
        "grid",
        "axis",
    )

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._manager = ThemeManager.instance()
        grid = QGridLayout()
        grid.setSpacing(10)
        grid.setHorizontalSpacing(18)
        self._chips: list[tuple[QFrame, QLabel, str]] = []
        for index, field in enumerate(self.COLOR_FIELDS):
            chip = QFrame()
            chip.setFixedSize(56, 26)
            name = _label(field, "metric")
            value = _label("", "hint")
            cell = QVBoxLayout()
            cell.setSpacing(4)
            cell.addWidget(name)
            chip_row = QHBoxLayout()
            chip_row.setSpacing(8)
            chip_row.addWidget(chip)
            chip_row.addWidget(value)
            chip_row.addStretch(1)
            cell.addLayout(chip_row)
            holder = QWidget()
            holder.setLayout(cell)
            grid.addWidget(holder, index // 4, index % 4)
            self._chips.append((chip, value, field))
        self.body.addLayout(grid)

        self.body.addWidget(_label("字号层级", "sectionTitle"))
        self._type_rows: list[tuple[QLabel, str]] = []
        for spec_name, caption in (
            ("display", "Display 28 / 600"),
            ("title", "Title 20 / 600"),
            ("body", "Body 14 / 400"),
            ("caption", "Caption 12 / 400"),
        ):
            row = QHBoxLayout()
            row.setSpacing(14)
            label = QLabel("实时监控看板 1280 req/s")
            tag = _label(caption, "hint")
            tag.setFixedWidth(130)
            row.addWidget(tag)
            row.addWidget(label)
            row.addStretch(1)
            self.body.addLayout(row)
            self._type_rows.append((label, spec_name))
        self.body.addStretch(1)

        self._manager.themeChanged.connect(self._refresh)
        self._refresh(self._manager.tokens)

    def _refresh(self, tokens) -> None:
        for chip, value, field in self._chips:
            color = getattr(tokens.palette, field)
            chip.setStyleSheet(
                f"background: {color};"
                f"border: 1px solid {tokens.palette.border};"
                f"border-radius: {int(tokens.shape.radius_control)}px;"
            )
            value.setText(color.upper())
        for label, spec_name in self._type_rows:
            spec = getattr(tokens.typography, spec_name)
            label.setStyleSheet(
                f"color: {tokens.palette.text};font-size: {spec.size}px;font-weight: {spec.weight};"
            )


class WindowPage(DemoPage):
    title = "窗口外壳 FramelessWindow"
    subtitle = "自带标题栏 · Win11 Mica / 亚克力背景 · 系统阴影 · 8 向缩放 · 贴靠布局"
    snippet = """from pulsewidgets import FramelessWindow

window = FramelessWindow(
    backdrop="mica",          # "solid" / "mica" / "mica_alt" / "acrylic"
    title="我的应用",
    subtitle="v1.0 · 无边框",
)
window.set_content(my_page)
window.resize(1100, 720)
window.show()"""

    CAPABILITIES = (
        ("无边框 + 自绘标题栏", "图标、标题、副标题、三键均为 QPainter 自绘，跟随主题与强调色"),
        ("系统级缩放", "保留 WS_THICKFRAME 但取消可视边框，得到 DWM 阴影和 8 向缩放"),
        ("Win11 背景材质", "mica / mica_alt / acrylic，Windows 10 退化为亚克力模糊"),
        ("标题栏拖动与贴靠", "WM_NCHITTEST 直接返回 HTCAPTION / HTMAXBUTTON，支持贴靠布局"),
        ("主题同步", "深浅色切换时同步 DWM 深色模式与标题栏颜色"),
    )

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._windows: list[FramelessWindow] = []

        intro = QFrame()
        intro_layout = QVBoxLayout(intro)
        intro_layout.setContentsMargins(16, 14, 16, 14)
        intro_layout.setSpacing(8)
        intro_layout.addWidget(_label("能力", "sectionTitle"))
        for name, detail in self.CAPABILITIES:
            row = QHBoxLayout()
            row.setSpacing(10)
            head = QLabel(name)
            head.setMinimumWidth(150)
            row.addWidget(head)
            row.addWidget(_label(detail), 1)
            intro_layout.addLayout(row)
        self.body.addWidget(intro)

        buttons = QFrame()
        button_layout = QHBoxLayout(buttons)
        button_layout.setContentsMargins(16, 10, 16, 10)
        button_layout.setSpacing(10)
        button_layout.addWidget(_label("打开示例窗口"))
        for label, backdrop in (
            ("纯色", "solid"),
            ("Mica", "mica"),
            ("亚克力", "acrylic"),
        ):
            button = QPushButton(label)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, value=backdrop: self.open_window(value))
            button_layout.addWidget(button)
        button_layout.addStretch(1)
        button_layout.addWidget(_label("非 Windows 11 自动退回纯色"))
        self.body.addWidget(buttons)
        self.body.addStretch(1)

    def open_window(self, backdrop: str = "solid") -> FramelessWindow:
        """Open a sample frameless window (kept alive by the page)."""
        window = FramelessWindow(
            backdrop=backdrop,
            title="Pulse Widgets",
            subtitle=f"无边框窗口 · {backdrop}",
            min_size=(560, 380),
        )
        card = StatCard()
        card.set_title("窗口内容区")
        card.set_value(100, animate=False)
        card.set_unit("%")
        card.set_sparkline([40, 55, 48, 62, 70, 66, 100])
        card.setMinimumHeight(150)
        holder = QLabel(
            "把任意 QWidget 放进 window.set_content(...)，标题栏、缩放和主题都由窗口接管。"
        )
        holder.setWordWrap(True)
        holder.setContentsMargins(16, 4, 16, 16)
        window.add_content(card)
        window.add_content(holder)
        window.resize(720, 420)
        window.show()
        self._windows.append(window)
        window.destroyed.connect(lambda: self._forget(window))
        return window

    def _forget(self, window) -> None:
        if window in self._windows:
            self._windows.remove(window)

    def stop_streaming(self) -> None:
        for window in list(self._windows):
            window.close()
        self._windows.clear()


class ControlsPage(DemoPage):
    title = "基础控件 Buttons & Inputs"
    subtitle = (
        "按钮 / 标签 / 开关 / 勾选 / 单选 / 下拉框 / 输入框 / 菜单 / 消息条"
        " / 页签 / 导航 / 面包屑 / 分页 / 进度 · 全部自绘"
    )
    snippet = """from pulsewidgets import Button, Switch, CheckBox, ComboBox, ProgressBar
from pulsewidgets import LineEdit, PasswordLineEdit, SearchLineEdit, Menu, InfoBar, TabView
from pulsewidgets import NavigationSidebar, Breadcrumb, Pagination

save = Button("保存", kind="primary")
save.clicked.connect(do_save)

dark = Switch("夜间模式")
dark.toggled.connect(set_dark)

combo = ComboBox(placeholder="请选择机种")
combo.addItems(["G1612", "G1614", "G1701"])
combo.activated.connect(on_pick)     # 只在用户选择时触发

name = LineEdit("1 号工位", clear_button=True)
name.set_error(not name.text().strip())   # 校验未过：边框转红

pwd = PasswordLineEdit(placeholder="登录口令")   # 按住眼睛才显示

find = SearchLineEdit()
find.searched.connect(run_query)

menu = Menu()
menu.add_item("新建窗口", shortcut="Ctrl+N", callback=open_window)
export = menu.add_menu("导出")          # 返回子菜单
export.add_item("CSV…", callback=save_csv)
menu.popup_at_widget(button)            # 或 menu.exec(pos) 阻塞取结果

InfoBar.show_in(window, "设备掉线", "COM9 无响应，已自动重连",
                kind="error", action="重试", on_action=reconnect)

tabs = TabView(closable=True)
tabs.add_tab("监控看板", dashboard_page)          # 页签内容是任意 QWidget
tabs.add_tab("告警记录", alarm_page)
tabs.set_tab_closable(1, False)                  # 单页固定，不给关闭按钮
tabs.tabCloseRequested.connect(tabs.remove_tab)  # 关不关由你决定
tabs.set_current_index(1)                        # 下划线滑动过去

nav = NavigationSidebar(surface="card")
nav.add_section("采集")
nav.add_item("监控看板", icon=icon_board)        # QIcon 可选
nav.add_item("告警记录", badge="3")              # 右侧计数胶囊
nav.add_section("配置", foldable=True)          # 点标题折叠整组
nav.itemActivated.connect(open_page)

trail = Breadcrumb()
trail.add_items(["采集", "通道 1", "标定记录"])   # 最后一步自动成为当前页
trail.linkActivated.connect(lambda i: trail.truncate_to(i))
trail.set_path(load_path())                     # 或整条替换

pager = Pagination(page_count=42, current=7, max_buttons=7)
pager.pageChanged.connect(reload_page)          # 1 起页；点 … 按窗口步进

bar = ProgressBar(value=42)          # 0-100
bar.set_indeterminate(True)          # 未知进度"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        buttons_card = QFrame()
        buttons = QVBoxLayout(buttons_card)
        buttons.setContentsMargins(16, 14, 16, 14)
        buttons.setSpacing(12)
        buttons.addWidget(_label("按钮", "sectionTitle"))
        row = QHBoxLayout()
        row.setSpacing(10)
        for text, kind in (
            ("主要操作", "primary"),
            ("次要操作", "secondary"),
            ("文字按钮", "subtle"),
            ("危险操作", "danger"),
        ):
            button = Button(text, kind=kind)
            button.clicked.connect(
                lambda _checked=False, name=text: self.click_label.setText(f"点击了「{name}」")
            )
            row.addWidget(button)
        disabled = Button("已禁用", kind="primary")
        disabled.setEnabled(False)
        row.addWidget(disabled)
        row.addStretch(1)
        buttons.addLayout(row)

        tags_row = QHBoxLayout()
        tags_row.setSpacing(8)
        for text, kind in (
            ("运行中", "info"),
            ("已通过", "success"),
            ("待复核", "warning"),
            ("已超限", "error"),
            ("草稿", "neutral"),
        ):
            tags_row.addWidget(Tag(text, kind=kind))
        tags_row.addStretch(1)
        buttons.addLayout(tags_row)
        self.click_label = _label("点击上面的按钮试试", "hint")
        buttons.addWidget(self.click_label)
        self.body.addWidget(buttons_card)

        toggles_card = QFrame()
        toggles = QVBoxLayout(toggles_card)
        toggles.setContentsMargins(16, 14, 16, 14)
        toggles.setSpacing(10)
        toggles.addWidget(_label("开关与勾选", "sectionTitle"))

        self.switch = Switch("启用告警推送")
        self.switch.setChecked(True)
        switch_row = QHBoxLayout()
        switch_row.setSpacing(16)
        switch_row.addWidget(self.switch)
        self.switch_state = _label("已开启", "hint")
        switch_row.addWidget(self.switch_state)
        switch_row.addStretch(1)
        self.switch.toggled.connect(
            lambda checked: self.switch_state.setText("已开启" if checked else "已关闭")
        )
        toggles.addLayout(switch_row)

        check_row = QHBoxLayout()
        check_row.setSpacing(16)
        self.check_top = CheckBox("置顶显示")
        self.check_grid = CheckBox("显示网格线")
        self.check_grid.setChecked(True)
        self.check_hint = CheckBox("允许调试模式")
        self.check_hint.setEnabled(False)
        for box in (self.check_top, self.check_grid, self.check_hint):
            check_row.addWidget(box)
        check_row.addStretch(1)
        toggles.addLayout(check_row)

        self.radio_group = RadioGroup()
        radio_row = QHBoxLayout()
        radio_row.setSpacing(16)
        self.radios = [
            RadioButton("10 Hz"),
            RadioButton("30 Hz"),
            RadioButton("60 Hz"),
        ]
        self.radios[1].setChecked(True)
        for radio in self.radios:
            self.radio_group.add(radio)
            radio_row.addWidget(radio)
        radio_row.addStretch(1)
        self.radio_state = _label("当前采样率 30 Hz", "hint")
        self.radio_group.changed.connect(
            lambda index: self.radio_state.setText(f"当前采样率 {('10', '30', '60')[index]} Hz")
        )
        toggles.addLayout(radio_row)
        toggles.addWidget(self.radio_state)

        combo_row = QHBoxLayout()
        combo_row.setSpacing(16)
        combo_row.addWidget(_label("机种", "sectionTitle"))
        self.combo = ComboBox(placeholder="请选择机种")
        self.combo.addItems(["G1612 高速线", "G1614", "G1701", "G1800（未接机）"])
        self.combo.setItemEnabled(3, False)
        self.combo.setFixedWidth(200)
        combo_row.addWidget(self.combo)
        self.combo_state = _label(f"当前 {self.combo.currentText()}", "hint")
        combo_row.addWidget(self.combo_state)
        combo_row.addStretch(1)
        self.combo.activated.connect(
            lambda index: self.combo_state.setText(
                f"已选择 {self.combo.currentText()}（索引 {index}）"
            )
        )
        toggles.addLayout(combo_row)
        self.body.addWidget(toggles_card)

        inputs_card = QFrame()
        inputs = QVBoxLayout(inputs_card)
        inputs.setContentsMargins(16, 14, 16, 14)
        inputs.setSpacing(10)
        inputs.addWidget(_label("输入框", "sectionTitle"))

        input_row = QHBoxLayout()
        input_row.setSpacing(10)
        self.name_edit = LineEdit(placeholder="必填：工位名称", clear_button=True)
        self.name_edit.setFixedWidth(190)
        self.name_edit.editingFinished.connect(self._validate_name)
        self.pwd_edit = PasswordLineEdit(placeholder="登录口令")
        self.pwd_edit.setFixedWidth(170)
        self.search_edit = SearchLineEdit()
        self.search_edit.setFixedWidth(190)
        self.search_edit.setText("G1612")
        for widget, caption in (
            (self.name_edit, "工位"),
            (self.pwd_edit, "口令"),
            (self.search_edit, "搜索"),
        ):
            input_row.addWidget(_label(caption, "hint"))
            input_row.addWidget(widget)
        input_row.addStretch(1)
        inputs.addLayout(input_row)

        self.input_state = _label("工位名称留空会触发错误态", "hint")
        self.search_edit.searched.connect(
            lambda text: self.input_state.setText(f"搜索「{text}」" if text else "搜索已清空")
        )
        self.search_edit.cleared.connect(lambda: self.input_state.setText("搜索已清空"))
        inputs.addWidget(self.input_state)

        menu_row = QHBoxLayout()
        menu_row.setSpacing(10)
        self.menu = Menu(self)
        self.menu.add_item("新建窗口", shortcut="Ctrl+N", data="新建窗口")
        self.menu.add_item("打开工程…", shortcut="Ctrl+O", data="打开工程")
        self.menu.add_separator()
        self.menu.add_check_item("显示网格线", checked=True, data="显示网格线")
        self.menu.add_check_item("保持窗口置顶", data="保持窗口置顶")
        self.menu.add_separator()
        export = self.menu.add_menu("导出")
        export.add_item("CSV…", shortcut="Ctrl+E", data="导出 CSV")
        export.add_item("PNG 截图", data="导出 PNG")
        export.add_check_item("包含图例", checked=True, data="包含图例")
        self.menu.add_item("连接设备", enabled=False, data="连接设备")
        self.menu.triggered.connect(lambda item: self.input_state.setText(f"菜单：{item.text}"))
        self.menu.toggled.connect(
            lambda item, checked: self.input_state.setText(
                f"{item.text}：{'已勾选' if checked else '已取消'}"
            )
        )
        self.menu_button = Button("更多操作", kind="secondary")
        self.menu_button.clicked.connect(
            lambda: self.menu.popup_at_widget(self.menu_button, below=False)
        )
        menu_row.addWidget(_label("菜单", "hint"))
        menu_row.addWidget(self.menu_button)
        menu_row.addWidget(
            _label("右键式弹层 · 子菜单 · 勾选项 · 快捷键列 · 禁用项自动跳过", "hint")
        )
        menu_row.addStretch(1)
        inputs.addLayout(menu_row)
        self.body.addWidget(inputs_card)

        info_card = QFrame()
        info = QVBoxLayout(info_card)
        info.setContentsMargins(16, 14, 16, 14)
        info.setSpacing(10)
        info.addWidget(_label("消息条", "sectionTitle"))
        bar_row = QHBoxLayout()
        bar_row.setSpacing(10)
        for caption, kind, title, detail in (
            ("信息", "info", "采集已开始", "COM9 · 24 kHz · 3 通道 · 缓冲 4 s"),
            ("成功", "success", "标定通过", "灵敏度 112.4 mV/g，偏差 0.7%"),
            ("警告", "warning", "通道 2 接近饱和", "峰值 9.1 V，上限 10 V"),
            ("错误", "error", "设备掉线", "COM9 在 12:41:07 无响应，已重连 1 次"),
        ):
            button = Button(caption, kind="secondary")
            button.clicked.connect(
                lambda _checked=False, k=kind, t=title, d=detail: self._show_bar(k, t, d)
            )
            bar_row.addWidget(button)
        bar_row.addStretch(1)
        info.addLayout(bar_row)
        info.addWidget(
            _label(
                "点一下从窗口顶部滑入 · 多条依次下移 · 悬停暂停自动关闭 · 也能当普通行内控件",
                "hint",
            )
        )
        self.body.addWidget(info_card)

        tabs_card = QFrame()
        tabs = QVBoxLayout(tabs_card)
        tabs.setContentsMargins(16, 14, 16, 14)
        tabs.setSpacing(10)
        tabs.addWidget(_label("页签", "sectionTitle"))
        self.tabs = TabView(closable=True)
        self.tabs.setFixedHeight(96)
        for name, detail in (
            ("监控看板", "顶部页签自绘 · 下划线跟随主题强调色"),
            ("告警记录", "这一页固定，不显示关闭按钮"),
            ("采集配置", "悬停出现的关闭 X 只发出请求，删不删由调用方定"),
        ):
            self.tabs.add_tab(name, self._tab_page(detail))
        self.tabs.set_tab_closable(1, False)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        tabs.addWidget(self.tabs)

        tab_row = QHBoxLayout()
        tab_row.setSpacing(10)
        add_tab = Button("新增页签", kind="secondary")
        add_tab.clicked.connect(self._add_tab)
        close_tab = Button("关闭当前", kind="subtle")
        close_tab.clicked.connect(lambda: self._close_tab(self.tabs.current_index()))
        tab_row.addWidget(add_tab)
        tab_row.addWidget(close_tab)
        self.tab_state = _label("左右方向键切页，滚轮横向滚动溢出页签", "hint")
        tab_row.addWidget(self.tab_state)
        tab_row.addStretch(1)
        tabs.addLayout(tab_row)
        self._tab_counter = 3
        self.body.addWidget(tabs_card)

        nav_card = QFrame()
        nav = QHBoxLayout(nav_card)
        nav.setContentsMargins(16, 14, 16, 14)
        nav.setSpacing(20)

        left = QVBoxLayout()
        left.setSpacing(10)
        left.addWidget(_label("导航", "sectionTitle"))
        self.nav_panel = NavigationSidebar(surface="card", width=196)
        self.nav_panel.add_section("采集")
        self.nav_panel.add_item("监控看板")
        self.nav_panel.add_item("实时折线图", badge="2")
        self.nav_panel.add_item("告警记录", badge="7")
        self.nav_panel.add_section("配置")
        self.nav_panel.add_item("通道设置")
        self.nav_panel.add_item("标定记录")
        self.nav_panel.add_item("诊断日志", enabled=False)
        self.nav_panel.add_section("归档", foldable=False)
        self.nav_panel.add_item("历史批次")
        self.nav_panel.set_current_row(3, animate=False)
        left.addWidget(self.nav_panel)
        left.addStretch(1)
        nav.addLayout(left)

        right = QVBoxLayout()
        right.setSpacing(8)
        self.nav_state = _label("当前：告警记录", "hint")
        right.addWidget(self.nav_state)
        for line in (
            "分组标题可点击折叠，收起后整组不占高度",
            "选中态是强调色胶囊 + 左侧竖条，切换时纵向滑动",
            "badge 是右侧计数胶囊，enabled=False 的行点不动",
            "方向键上下走，左右折叠展开当前分组",
        ):
            right.addWidget(_label(line, "hint"))
        right.addStretch(1)
        nav.addLayout(right, 1)
        self.nav_panel.itemActivated.connect(
            lambda row: self.nav_state.setText(f"当前：{self.nav_panel.row_text(row)}")
        )
        self.body.addWidget(nav_card)

        trail_card = QFrame()
        trail = QVBoxLayout(trail_card)
        trail.setContentsMargins(16, 14, 16, 14)
        trail.setSpacing(10)
        trail.addWidget(_label("面包屑", "sectionTitle"))
        self.trail = Breadcrumb()
        self.trail.add_items(["采集", "通道 1", "标定记录", "第 3 页"])
        self.trail.setFixedWidth(420)
        trail.addWidget(self.trail)
        narrow = Breadcrumb()
        narrow.add_items(["采集", "通道 1", "标定记录", "第 3 页", "通道明细"])
        narrow.set_current_index(2, emit=False)
        narrow.setFixedWidth(210)
        trail.addLayout(_controls("窄宽度", narrow))
        self.trail_state = _label("当前：第 3 页", "hint")
        trail.addWidget(self.trail_state)
        trail.addWidget(
            _label("点上级只发出 linkActivated，截断用 truncate_to()；放不下时中段折成 …", "hint")
        )
        self.trail.linkActivated.connect(self._on_crumb)
        self.body.addWidget(trail_card)

        pager_card = QFrame()
        pager = QVBoxLayout(pager_card)
        pager.setContentsMargins(16, 14, 16, 14)
        pager.setSpacing(10)
        pager.addWidget(_label("分页", "sectionTitle"))
        self.pager = Pagination(page_count=42, current=7, max_buttons=7)
        pager_title = QHBoxLayout()
        pager_title.setSpacing(10)
        pager_title.addWidget(self.pager)
        pager_title.addStretch(1)
        self.page_size = ComboBox()
        self.page_size.addItems(["每页 10 条", "每页 20 条", "每页 50 条"])
        self.page_size.setCurrentIndex(1)
        self.page_size.setFixedWidth(130)
        pager_title.addWidget(self.page_size)
        pager.addLayout(pager_title)
        self.pager_compact = Pagination(page_count=42, current=7, max_buttons=5)
        pager.addLayout(_controls("5 槽位", self.pager_compact))
        self.pager_state = _label("第 7 / 42 页 · 共 168 条", "hint")
        pager.addWidget(self.pager_state)
        pager.addWidget(
            _label("1 起页 · 首末页常驻 · 点 … 按窗口步进 · 每页条数改总页数", "hint")
        )
        self.pager.pageChanged.connect(lambda _page: self._update_pager_state())
        self.page_size.activated.connect(self._on_page_size)
        self._total_rows = 168
        self.body.addWidget(pager_card)

        progress_card = QFrame()
        progress = QHBoxLayout(progress_card)
        progress.setContentsMargins(16, 14, 16, 14)
        progress.setSpacing(24)

        left = QVBoxLayout()
        left.setSpacing(10)
        left.addWidget(_label("进度", "sectionTitle"))
        self.progress_bar = ProgressBar(value=42)
        left.addWidget(self.progress_bar)
        self.indeterminate = ProgressBar()
        self.indeterminate.set_indeterminate(True)
        left.addWidget(self.indeterminate)
        self.progress_slider = QSlider(Qt.Orientation.Horizontal)
        self.progress_slider.setRange(0, 100)
        self.progress_slider.setValue(42)
        self.progress_slider.valueChanged.connect(self._on_progress)
        left.addLayout(_controls("进度值", self.progress_slider))
        left.addStretch(1)
        progress.addLayout(left, 1)

        right = QVBoxLayout()
        right.setSpacing(8)
        right.addWidget(_label("进度环", "sectionTitle"))
        self.ring = ProgressRing(value=42, size=104)
        ring_row = QHBoxLayout()
        ring_row.addWidget(self.ring)
        ring_row.addStretch(1)
        right.addLayout(ring_row)
        self.ring_slider = QSlider(Qt.Orientation.Horizontal)
        self.ring_slider.setRange(0, 100)
        self.ring_slider.setValue(42)
        self.ring_slider.valueChanged.connect(lambda value: self.ring.setValue(value))
        right.addLayout(_controls("进度环值", self.ring_slider))
        right.addStretch(1)
        progress.addLayout(right, 1)

        self.body.addWidget(progress_card)
        self.body.addStretch(1)

    def _update_pager_state(self) -> None:
        self.pager_state.setText(
            f"第 {self.pager.current_page()} / {self.pager.page_count()} 页"
            f" · 共 {self._total_rows} 条"
        )

    def _on_page_size(self, index: int) -> None:
        size = (10, 20, 50)[index]
        pages = -(-self._total_rows // size)
        self.pager.set_page_count(pages, current=1)
        self.pager_compact.set_page_count(pages, current=1)
        self._update_pager_state()

    def _on_crumb(self, index: int) -> None:
        self.trail.truncate_to(index)
        self.trail_state.setText(f"当前：{self.trail.current_text()}")

    def _on_progress(self, value: int) -> None:
        self.progress_bar.setValue(value)

    def _show_bar(self, kind: str, title: str, detail: str) -> None:
        InfoBar.show_in(
            self.window(),
            title,
            detail,
            kind=kind,
            action="查看日志",
            on_action=lambda: InfoBar.show_in(
                self.window(), "已打开日志", "logs/acoustic.log", kind="info", auto_close_ms=1800
            ),
            auto_close_ms=4000,
        )

    def _tab_page(self, detail: str) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.addWidget(_label(detail, "hint"))
        layout.addStretch(1)
        return page

    def _add_tab(self) -> None:
        self._tab_counter += 1
        page = self._tab_page("新增的页签会自动选中")
        index = self.tabs.add_tab(f"临时页 {self._tab_counter}", page)
        self.tabs.set_current_index(index)
        self.tab_state.setText(f"已新增「{self.tabs.tab_text(index)}」")

    def _close_tab(self, index: int) -> None:
        if index < 0:
            self.tab_state.setText("没有可关闭的页签")
            return
        name = self.tabs.tab_text(index)
        self.tabs.remove_tab(index)
        self.tab_state.setText(f"已关闭「{name}」")

    def _validate_name(self) -> None:
        empty = not self.name_edit.text().strip()
        self.name_edit.set_error(empty)
        if empty:
            self.input_state.setText("工位名称不能为空")
        else:
            self.input_state.setText(f"工位名称已填：{self.name_edit.text().strip()}")


class CardsPage(DemoPage):
    title = "卡片与切换 Cards & Switches"
    subtitle = "卡片容器 / 计数徽标 / 下划线切换条 / 分段控件 / 滑块 · 名字与 pulseui 一致"
    snippet = """from pulsewidgets import CardWidget, HeaderCardWidget, SimpleCardWidget
from pulsewidgets import InfoBadge, Pivot, SegmentedWidget, Slider

card = CardWidget()
card.add_widget(LineEdit(placeholder="工位名称"))
card.setClickEnabled(True)
card.clicked.connect(open_detail)

panel = HeaderCardWidget("趋势")
panel.add_widget(chart)

badge = InfoBadge.error(7, target=button)      # 钉在按钮右上角，跟着 resize
badge.setLevel("warning")

pivot = Pivot()
pivot.addItem("live", "实时", onClick=show_live)   # 下划线滑动 180 ms
pivot.addItem("hist", "历史")
pivot.setCurrentItem("hist")

seg = SegmentedWidget()
seg.addItem("d", "日"); seg.addItem("w", "周")     # 圆角胶囊分段

gain = Slider(minimum=0, maximum=60, value=24)
gain.valueChanged.connect(set_gain)               # 也支持 Vertical + 键盘"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        grid_card = QFrame()
        grid = QVBoxLayout(grid_card)
        grid.setContentsMargins(16, 14, 16, 14)
        grid.setSpacing(12)
        grid.addWidget(_label("卡片", "sectionTitle"))

        row = QHBoxLayout()
        row.setSpacing(12)

        plain = CardWidget()
        plain.setFixedSize(196, 112)
        plain.add_widget(_label("CardWidget"))
        plain.add_widget(_label("阴影 + 边框 + 圆角，内容放 body"))
        row.addWidget(plain)

        clickable = CardWidget()
        clickable.setFixedSize(196, 112)
        clickable.setClickEnabled(True)
        clickable.add_widget(_label("可点击卡片"))
        clickable_state = _label("点一下试试", "hint")
        clickable.add_widget(clickable_state)
        clickable.clicked.connect(lambda: clickable_state.setText("clicked 已发出"))
        row.addWidget(clickable)

        header = HeaderCardWidget("通道 2")
        header.setFixedSize(196, 112)
        header.add_widget(_label("HeaderCardWidget"))
        header.add_widget(_label("标题行 + 分隔线"))
        row.addWidget(header)

        simple = SimpleCardWidget()
        simple.setFixedSize(196, 112)
        simple.add_widget(_label("SimpleCardWidget"))
        simple.add_widget(_label("无阴影，适合嵌在卡片里"))
        row.addWidget(simple)
        row.addStretch(1)
        grid.addLayout(row)

        badge_row = QHBoxLayout()
        badge_row.setSpacing(18)
        badge_row.addWidget(_label("计数徽标", "sectionTitle"))
        for text, level in (("3", "info"), ("12", "success"), ("!", "attension"), ("7", "error")):
            badge = InfoBadge(text, level=level)
            badge.setFixedHeight(20)
            badge_row.addWidget(badge)
        dot = InfoBadge()
        badge_row.addWidget(dot)

        host = Button("告警记录", kind="secondary")
        badge_row.addWidget(host)
        InfoBadge.error(7, target=host)
        badge_row.addWidget(_label("空文本 = 圆点；target= 钉在任意控件角上", "hint"))
        badge_row.addStretch(1)
        grid.addLayout(badge_row)
        self.body.addWidget(grid_card)

        switch_card = QFrame()
        switch = QVBoxLayout(switch_card)
        switch.setContentsMargins(16, 14, 16, 14)
        switch.setSpacing(10)
        switch.addWidget(_label("切换条", "sectionTitle"))

        self.pivot = Pivot()
        for key, text in (("live", "实时监控"), ("hist", "历史批次"), ("cfg", "采集配置")):
            self.pivot.addItem(key, text)
        self.pivot.setFixedWidth(360)
        self.pivot_state = _label("当前：实时监控", "hint")
        self.pivot.currentItemChanged.connect(
            lambda key: self.pivot_state.setText(f"当前：{self.pivot.currentItem().text}")
        )
        switch.addWidget(self.pivot)
        switch.addWidget(self.pivot_state)

        self.segment = SegmentedWidget()
        for key, text in (("d", "日"), ("w", "周"), ("m", "月"), ("y", "年")):
            self.segment.addItem(key, text)
        self.segment.setCurrentItem("w")
        self.segment.setFixedWidth(280)
        switch.addLayout(_controls("分段控件", self.segment))
        switch.addWidget(_label("Pivot 是下划线滑动，SegmentedWidget 是圆角胶囊填充", "hint"))
        self.body.addWidget(switch_card)

        slider_card = QFrame()
        slider = QVBoxLayout(slider_card)
        slider.setContentsMargins(16, 14, 16, 14)
        slider.setSpacing(10)
        slider.addWidget(_label("滑块", "sectionTitle"))

        self.gain = Slider(minimum=0, maximum=60, value=24)
        self.gain_value = _label("24 dB", "hint")
        self.gain.valueChanged.connect(lambda value: self.gain_value.setText(f"{value} dB"))
        slider.addLayout(_controls("增益", self.gain, self.gain_value))

        self.hold = Slider(minimum=0, maximum=100, value=68)
        self.hold_value = _label("68 %", "hint")
        self.hold.valueChanged.connect(lambda value: self.hold_value.setText(f"{value} %"))
        slider.addLayout(_controls("保持时间", self.hold, self.hold_value))

        vertical = Slider(
            orientation=Qt.Orientation.Vertical, minimum=0, maximum=100, value=42
        )
        vertical.setFixedHeight(96)
        slider.addLayout(_controls("竖向", vertical, "拖动 / 滚轮 / 方向键 / Home / End"))
        self.body.addWidget(slider_card)
        self.body.addStretch(1)


class IndustrialPage(DemoPage):
    title = "工业控件 Industrial"
    subtitle = (
        "状态灯 / 信号塔 / 条形表 / 罐容表 / 表盘 / 趋势图 / 电平表 / 频谱柱 / 判定板 / 节拍计时"
        " / 脉动环 / 信标 / 触发脉冲串 / 品牌标记 · 全部 QPainter 绘制"
    )
    snippet = """from pulsewidgets import StatusLamp, SignalTower, BarMeter
from pulsewidgets import TankGauge, DialGauge, TrendChart
from pulsewidgets import LevelMeter, SpectrumBars, VerdictPanel, CycleTimer

lamp = StatusLamp("主轴", "run")        # ok / run / warning / error / offline / off
lamp.setState("warning")
lamp.setBlinking(True)

tower = SignalTower()                   # 三色灯 + 蜂鸣器
tower.setLights(red=False, yellow=True, green=False)

bar = BarMeter("压力", maximum=10.0, unit="bar")
bar.setValue(6.4)                       # 峰值线自动跟随

tank = TankGauge(unit="L")
tank.setRange(0, 100)
tank.setValue(64)
tank.setLimits(low=15, high=85)

dial = DialGauge("转速", unit="rpm", maximum=3000)
dial.setValue(1840)                     # getDisplayValue() 取当前值

chart = TrendChart(channels=["振动 X", "振动 Y"])
chart.append({"振动 X": 32.0, "振动 Y": 41.0})

meter = LevelMeter("MIC 1", -60, 0, "dB")      # 分段 LED + 峰值保持 + OVL
meter.setValue(-18.4)
meter.setZones([(-60, -12, "ok"), (-12, -3, "warning"), (-3, 0, "error")])

spec = SpectrumBars(("125", "250", "500", "1k", "2k", "4k"), -60, 0, "dB")
spec.setValues(-42, -31, -27, -35, -48, -52)
spec.setColorMode("level")                     # 按电平绿/黄/红

panel = VerdictPanel("外观检测")
panel.increment(True)                          # 判定一次并累加计数
panel.increment(False)
print(panel.yieldRate())                       # 良率

timer = CycleTimer("单件节拍", target=12.0)     # 超出目标数字转红
timer.start(); timer.stop(); timer.reset()

from pulsewidgets import PulseRing, PulseBeacon, PulseTrain, PulseMark, WaveScope

ring = PulseRing(62, 0, 100, unit="%", text="采集进度")
ring.pulse()                                   # 打一圈扩散波纹

beacon = PulseBeacon("采集站 01 在线", "run")     # 状态色波纹周期外扩
train = PulseTrain(period=0.4, duty=0.35)       # 触发脉冲串，右侧永远是现在
train.trigger()                                # 记一次外部触发

mark = PulseMark("pulse", size=24, tagline="自绘 · 零依赖")
"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        lamp_card = QFrame()
        lamps = QVBoxLayout(lamp_card)
        lamps.setContentsMargins(16, 14, 16, 14)
        lamps.setSpacing(12)
        lamps.addWidget(_label("状态灯与信号塔", "sectionTitle"))

        row = QHBoxLayout()
        row.setSpacing(16)
        for name, state in (
            ("主轴", "run"),
            ("进料", "ok"),
            ("液压", "warning"),
            ("气源", "error"),
            ("备用", "offline"),
        ):
            row.addWidget(StatusLamp(name, state))
        row.addStretch(1)
        row.addWidget(SignalTower())
        lamps.addLayout(row)
        self.body.addWidget(lamp_card)

        meters_card = QFrame()
        meters = QHBoxLayout(meters_card)
        meters.setContentsMargins(16, 14, 16, 14)
        meters.setSpacing(24)

        left = QVBoxLayout()
        left.setSpacing(10)
        left.addWidget(_label("条形表", "sectionTitle"))
        for name, value, top, unit in (
            ("压力", 6.4, 10.0, "bar"),
            ("流量", 42.0, 100.0, "L/min"),
            ("温升", 78.0, 100.0, "°C"),
        ):
            bar = BarMeter(name, maximum=top, unit=unit)
            bar.setValue(value)
            left.addWidget(bar)
        left.addStretch(1)
        meters.addLayout(left, 1)

        middle = QVBoxLayout()
        middle.setSpacing(10)
        middle.addWidget(_label("罐容与表盘", "sectionTitle"))
        tank_row = QHBoxLayout()
        tank_row.setSpacing(16)
        tank = TankGauge("液位", unit="L")
        tank.setRange(0, 100)
        tank.setValue(64)
        tank.setLimits(low=15, high=85)
        tank_row.addWidget(tank)
        dial = DialGauge("转速", unit="rpm", maximum=3000)
        dial.setValue(1840)
        tank_row.addWidget(dial)
        tank_row.addStretch(1)
        middle.addLayout(tank_row)
        middle.addStretch(1)
        meters.addLayout(middle, 1)
        self.body.addWidget(meters_card)

        chart_card = QFrame()
        chart = QVBoxLayout(chart_card)
        chart.setContentsMargins(16, 14, 16, 14)
        chart.setSpacing(10)
        chart.addWidget(_label("趋势图", "sectionTitle"))
        self.trend = TrendChart(channels=["振动 X", "振动 Y", "振动 Z"])
        self.trend.setYRange(0, 100)
        self.trend.setMinimumHeight(220)
        for step in range(60):
            for channel, offset in ((0, 0.0), (1, 2.1), (2, 4.2)):
                point = 50 + 28 * math.sin(step / 6.0 + offset)
                self.trend.append(round(point, 2), channel=channel)
        chart.addWidget(self.trend)
        chart.addWidget(
            _label("三通道累计 / 每通道独立配色 / 阈值线可单独设定", "hint")
        )
        self.body.addWidget(chart_card)

        extras_card = QFrame()
        extras = QVBoxLayout(extras_card)
        extras.setContentsMargins(16, 14, 16, 14)
        extras.setSpacing(10)
        extras.addWidget(_label("电平 / 频谱 / 判定 / 节拍", "sectionTitle"))

        row = QHBoxLayout()
        row.setSpacing(20)

        mic = LevelMeter("MIC 1", -60, 0, "dB")
        mic.setValue(-18.4)
        mic.setMinimumSize(120, 220)
        row.addWidget(mic)

        vib = LevelMeter("振动", -60, 0, "dB", channels=2)
        vib.setValues(-26.0, -11.5)
        vib.setMinimumSize(150, 220)
        row.addWidget(vib)

        spec = SpectrumBars(("125", "250", "500", "1k", "2k", "4k"), -60, 0, "dB")
        spec.setValues(-42, -31, -27, -35, -48, -52)
        spec.setColorMode("level")
        spec.setMinimumSize(260, 220)
        row.addWidget(spec, 2)

        verdict = VerdictPanel("外观检测")
        verdict.setOkCount(38)
        verdict.setNgCount(2)
        verdict.setVerdict(True)
        verdict.setMinimumSize(190, 220)
        row.addWidget(verdict)

        timer = CycleTimer("单件节拍", target=12.0)
        timer.setElapsed(9.4)
        timer.setMinimumSize(190, 220)
        row.addWidget(timer)

        extras.addLayout(row)
        extras.addWidget(
            _label("分段电平 + 峰值保持 + OVL；频谱按电平着色；判定板带良率；节拍超时转红", "hint")
        )
        self.body.addWidget(extras_card)

        pulse_card = QFrame()
        pulse = QVBoxLayout(pulse_card)
        pulse.setContentsMargins(16, 14, 16, 14)
        pulse.setSpacing(12)
        pulse.addWidget(_label("Pulse 母题：脉动环 / 信标 / 触发脉冲串 / 品牌标记", "sectionTitle"))
        prow = QHBoxLayout()
        prow.setSpacing(20)

        ring = PulseRing(62, 0, 100, unit="%", text="采集进度")
        ring.setMinimumSize(150, 150)
        prow.addWidget(ring)

        pulse_side = QVBoxLayout()
        pulse_side.setSpacing(10)
        pulse_side.addWidget(_label("采集站 01 在线", "hint"))
        beacon = PulseBeacon("采集站 01 在线", "run", period=1400)
        beacon.setMinimumSize(210, 40)
        pulse_side.addWidget(beacon)
        beacon2 = PulseBeacon("CH3 链路丢失", "error", period=900)
        beacon2.setMinimumSize(210, 40)
        pulse_side.addWidget(beacon2)
        mark = PulseMark("pulse", size=20, tagline="Pulse Widgets · 自绘 · 零依赖")
        mark.setMinimumSize(240, 62)
        pulse_side.addWidget(mark)
        pulse_side.addStretch(1)
        prow.addLayout(pulse_side, 1)

        train = PulseTrain(period=0.4, duty=0.35, cycles=4)
        train.setMinimumSize(320, 96)
        train.trigger()
        prow.addWidget(train, 2)

        pulse.addLayout(prow)
        pulse.addWidget(
            _label("呼吸光晕 + 扩散波纹；信标按状态色周期外扩；脉冲串右侧永远是“现在”", "hint")
        )
        self.body.addWidget(pulse_card)

        wave_card = QFrame()
        wave = QVBoxLayout(wave_card)
        wave.setContentsMargins(16, 14, 16, 14)
        wave.setSpacing(10)
        wave.addWidget(
            _label("波形：正弦 / 方波 / 三角 / 锯齿 / 脉冲 / 心电 / 扫频 / 噪声", "sectionTitle")
        )
        wave_grid = QGridLayout()
        wave_grid.setHorizontalSpacing(12)
        wave_grid.setVerticalSpacing(10)
        wave_cells = [
            ("sin", "3 周期", 3.0),
            ("square", "占空 50%", 4.0),
            ("tri", "线性升降", 3.0),
            ("saw", "上升沿复位", 3.0),
            ("pulse", "占空 12%", 2.0),
            ("ecg", "P - QRS - T", 1.2),
            ("chirp", "0.35× → 1.9×", 4.0),
            ("noise", "宽带随机", 4.0),
        ]
        for index, (kind, caption, frequency) in enumerate(wave_cells):
            cell = QVBoxLayout()
            cell.setSpacing(2)
            cell.addWidget(_label(caption, "hint"))
            scope = WaveScope(kind=kind, frequency=frequency)
            scope.setMinimumSize(210, 110)
            cell.addWidget(scope)
            wave_grid.addLayout(cell, index // 4, index % 4)
        wave.addLayout(wave_grid)
        wave.addWidget(
            _label("一个控件一种信号：周期数是“屏上能看到几周”，占空比只对方波 / 脉冲有效", "hint")
        )

        multi_row = QHBoxLayout()
        multi_row.setSpacing(12)
        for caption, channels, setup in (
            ("双通道对拍：CH1 正弦 + CH2 10% 脉冲", 2, "dual"),
            ("四路叠加：CH1 正弦 / CH2 方波 / CH3 三角 / CH4 脉冲", 4, "quad"),
        ):
            cell = QVBoxLayout()
            cell.setSpacing(2)
            cell.addWidget(_label(caption, "hint"))
            scope = WaveScope(kind="sin", frequency=2.5, channels=channels)
            if setup == "dual":
                scope.setChannel(1, kind="pulse", frequency=2.5, duty=0.1, amplitude=0.75)
            else:
                scope.setChannel(1, kind="square", frequency=2.5, duty=0.5, amplitude=0.7)
                scope.setChannel(2, kind="tri", frequency=2.5, amplitude=0.5)
                scope.setChannel(3, kind="pulse", frequency=2.5, duty=0.12, amplitude=0.85)
            scope.setMinimumSize(300, 130)
            if setup == "dual":
                # 双通道那幅顺手打开触发线与标尺，展示示波器模式
                scope.setTimeBase(0.02)
                scope.setTriggerLevel(0.45)
            cell.addWidget(scope)
            multi_row.addLayout(cell)
        multi_row.addStretch(1)
        wave.addLayout(multi_row)
        wave.addWidget(
            _label(
                "多通道最多 4 路：CH1 强调色，CH2 橙 / CH3 绿 / CH4 紫，"
                "底部给 Vpp / RMS 读数",
                "hint",
            )
        )
        self.body.addWidget(wave_card)
        self.body.addStretch(1)


__all__ = [
    "BarChartPage",
    "CardsPage",
    "ControlsPage",
    "DashboardGalleryPage",
    "DemoPage",
    "GaugePage",
    "IndustrialPage",
    "LineChartPage",
    "StatCardPage",
    "StatusPage",
    "ThemePage",
    "WindowPage",
]
