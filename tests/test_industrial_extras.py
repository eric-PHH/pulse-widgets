"""The four industrial additions: level meter, spectrum bars, verdict panel, cycle timer."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPainter, QPixmap

from pulsewidgets.theme.manager import ThemeManager
from pulsewidgets.widgets.industrial import (
    CycleTimer,
    IndustrialWidget,
    LevelMeter,
    SpectrumBars,
    VerdictPanel,
)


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


def test_window_and_level_meter_are_industrial_widgets(qtbot):
    for cls in (LevelMeter, SpectrumBars, VerdictPanel, CycleTimer):
        widget = cls()
        qtbot.addWidget(widget)
        assert isinstance(widget, IndustrialWidget)


def test_level_meter_values_peaks_and_overload(qtbot):
    meter = LevelMeter("MIC 1", -60, 0, "dB")
    qtbot.addWidget(meter)
    assert meter.minimum() == -60 and meter.maximum() == 0
    assert meter.channels() == 1
    assert meter.value() == -60

    meter.setValue(-18.4)
    assert meter.value() == -18.4
    assert meter.peak() == -18.4
    assert meter.isOverload() is False

    meter.setValue(-30.0)            # 回落不动峰值
    assert meter.peak() == -18.4
    meter.clearPeak()
    assert meter.peak() is None

    meter.setOverload(-10.0)
    assert meter.isOverload() is False
    meter.setValue(-4.0)
    assert meter.isOverload() is True

    meter.setChannels(3)
    assert meter.channels() == 3
    meter.setValues(-40.0, -24.0, -8.0)
    assert meter.values() == [-40.0, -24.0, -8.0]
    assert meter.value(2) == -8.0

    meter.setZones([(-60, -20, "ok"), (-20, 0, "error")])
    assert len(meter.zones()) == 2


def test_level_meter_renders_in_both_themes(qtbot):
    meter = LevelMeter("MIC 1", -60, 0, "dB", channels=2)
    qtbot.addWidget(meter)
    meter.setValues(-26.0, -11.5)
    manager = ThemeManager.instance()
    for name in ("light", "dark"):
        manager.set_theme(name)
        image = render(meter, 150, 260)
        assert alpha_ratio(image) > 0.05


def test_spectrum_bars_values_and_colour_mode(qtbot):
    bars = SpectrumBars(("125", "250", "500", "1k"), -60, 0, "dB")
    qtbot.addWidget(bars)
    assert bars.bands() == ["125", "250", "500", "1k"]
    assert bars.values() == [-60, -60, -60, -60]

    bars.setValues(-42, -31, -27, -35)
    assert bars.values() == [-42, -31, -27, -35]
    assert bars.peak(0) == -42

    bars.setValue(1, -20.0)
    assert bars.values()[1] == -20.0
    assert bars.peak(1) == -20.0

    bars.clearPeaks()
    assert bars.peak(0) is None

    assert bars.colorMode() == "accent"
    bars.setColorMode("level")
    assert bars.colorMode() == "level"
    bars.setColorMode("nonsense")
    assert bars.colorMode() == "accent"

    bars.setRange(-80, 0)
    bars.setValues(-60, -40, -20, -10)
    image = render(bars, 420, 220)
    assert alpha_ratio(image) > 0.05


def test_verdict_panel_verdicts_counters_and_yield(qtbot):
    panel = VerdictPanel("外观检测")
    qtbot.addWidget(panel)
    assert panel.verdict() is None
    assert panel.total() == 0
    assert panel.yieldRate() == 0.0

    panel.setVerdict(True)
    assert panel.verdict() == "ok"
    panel.setVerdict("ng")
    assert panel.verdict() == "ng"
    panel.setVerdict("pass")
    assert panel.verdict() == "ok"
    panel.setVerdict(None)
    assert panel.verdict() is None

    for ok in (True, True, True, False):
        panel.increment(ok)
    assert panel.okCount() == 3
    assert panel.ngCount() == 1
    assert panel.total() == 4
    assert panel.yieldRate() == 0.75

    panel.setBlinking(True)
    assert panel.isBlinking() is True
    panel.setBlinking(False)

    panel.setTexts("合格", "不良")
    assert panel.texts() == ("合格", "不良")
    panel.reset()
    assert panel.verdict() is None and panel.total() == 0


def test_verdict_panel_renders_ok_and_ng(qtbot):
    panel = VerdictPanel("外观检测")
    qtbot.addWidget(panel)
    panel.setOkCount(38)
    panel.setNgCount(2)
    panel.setVerdict(True)
    assert alpha_ratio(render(panel, 260, 200)) > 0.05
    panel.setVerdict(False)
    assert alpha_ratio(render(panel, 260, 200)) > 0.05


def test_cycle_timer_counts_and_flags_overtime(qtbot):
    timer = CycleTimer("单件节拍", target=12.0)
    qtbot.addWidget(timer)
    assert timer.elapsed() == 0.0
    assert timer.isRunning() is False
    assert timer.isOvertime() is False

    timer.setElapsed(9.4)
    assert timer.elapsed() == 9.4
    assert timer.isOvertime() is False

    timer.start()
    assert timer.isRunning() is True
    timer.stop()
    assert timer.isRunning() is False
    assert timer.elapsed() >= 9.4

    timer.setElapsed(13.0)
    assert timer.isOvertime() is True
    timer.setTarget(20.0)
    assert timer.isOvertime() is False

    timer.reset()
    assert timer.elapsed() == 0.0
    assert timer.isRunning() is False


def test_cycle_timer_renders_in_both_themes(qtbot):
    timer = CycleTimer("单件节拍", target=12.0)
    qtbot.addWidget(timer)
    timer.setElapsed(9.4)
    manager = ThemeManager.instance()
    for name in ("light", "dark"):
        manager.set_theme(name)
        image = render(timer, 220, 110)
        assert alpha_ratio(image) > 0.05
