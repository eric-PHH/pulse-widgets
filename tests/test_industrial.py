"""Industrial widgets (ported from the author's own PyQt5 library)."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPainter, QPixmap

from pulsewidgets.theme.manager import ThemeManager
from pulsewidgets.widgets.industrial import (
    BarMeter,
    DialGauge,
    IndustrialWidget,
    LampState,
    SignalTower,
    StatusLamp,
    TankGauge,
    TrendChart,
)
from pulsewidgets.widgets.industrial.base import asLampState, niceStep, stateColor


def render(widget, width: int, height: int):
    widget.resize(width, height)
    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    widget.render(painter, QPoint(0, 0))
    painter.end()
    return pixmap.toImage()


def alpha_ratio(image) -> float:
    total = image.width() * image.height()
    if total <= 0:
        return 0.0
    counted = sum(
        1
        for y in range(0, image.height(), 3)
        for x in range(0, image.width(), 3)
        if image.pixelColor(x, y).alpha() > 0
    )
    sampled = ((image.width() + 2) // 3) * ((image.height() + 2) // 3)
    return counted / max(1, sampled)


def test_lamp_state_helpers():
    assert asLampState("ok") is LampState.OK
    assert asLampState("nonsense") is LampState.OFF
    assert asLampState(LampState.WARNING) is LampState.WARNING
    assert stateColor("error").isValid()
    assert niceStep(100) > 0


def test_status_lamp_behaves_like_pulseui(qtbot):
    lamp = StatusLamp("主轴", LampState.RUN)
    qtbot.addWidget(lamp)
    assert isinstance(lamp, IndustrialWidget)
    assert lamp.text() == "主轴"
    lamp.setText("进料")
    lamp.setState("error")
    assert lamp.state() is LampState.ERROR
    assert lamp.lampSize() == 14
    lamp.setLampSize(20)
    assert lamp.lampSize() == 20
    lamp.setBlinking(True)
    assert lamp.isBlinking() is True
    lamp.setBlinking(False)
    assert lamp.isBlinking() is False
    assert lamp.sizeHint().width() > 0


def test_signal_tower():
    tower = SignalTower()
    tower.setLights(red=True, amber=False, green=True)
    assert bool(tower.lights()[0]) is True
    tower.setBuzzer(True)
    assert tower.buzzer() is True


def test_bar_meter_tracks_peak():
    meter = BarMeter()
    meter.setRange(0, 200)
    meter.setValue(120)
    meter.setValue(40)
    assert meter.value() == 40
    assert meter.peak() >= 120
    meter.clearPeak()


def test_tank_and_dial_share_the_range_api():
    tank = TankGauge()
    tank.setRange(0, 100)
    tank.setValue(73)
    assert tank.value() == 73
    tank.setLimits(80, 95)
    assert tank.limits() == (80, 95)

    dial = DialGauge()
    dial.setRange(0, 100)
    dial.setValue(55, animate=False)
    assert dial.value() == 55
    assert dial.getDisplayValue() == 55


def test_trend_chart_appends_channels():
    chart = TrendChart()
    chart.setChannels(["温度", "压力"])
    chart.append(1.0, channel=0, timestamp=0.0)
    chart.append(2.0, channel=0, timestamp=0.5)
    chart.appendMany(1.0, 3.0, timestamp=1.0)
    assert chart.latest(0) is not None
    chart.setYRange(0, 10)
    assert chart.yRange() == (0, 10)


def test_every_industrial_widget_paints_nonempty(qtbot):
    manager = ThemeManager.instance()
    widgets = {
        "lamp": (StatusLamp("通道 1", LampState.OK), (160, 28)),
        "tower": (SignalTower(), (80, 200)),
        "bar": (BarMeter(), (260, 60)),
        "tank": (TankGauge(), (160, 240)),
        "dial": (DialGauge(), (240, 240)),
        "trend": (TrendChart(), (520, 300)),
    }
    for widget, _size in widgets.values():
        qtbot.addWidget(widget)
    for theme in ("light", "dark"):
        manager.set_theme(theme)
        for name, (widget, size) in widgets.items():
            image = render(widget, *size)
            assert alpha_ratio(image) > 0.01, f"{name} produced an empty image"
    manager.set_theme("light")
