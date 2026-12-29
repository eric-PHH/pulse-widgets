"""The Pulse motif widgets: ring, beacon, train, mark, and the wave scope."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPainter, QPixmap

import pulsewidgets
from pulsewidgets import (
    PulseBeacon,
    PulseMark,
    PulseRing,
    PulseTrain,
    Theme,
    WaveScope,
    pulse_envelope,
    sampleWave,
    setTheme,
)
from pulsewidgets.widgets.industrial import IndustrialWidget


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


def test_pulse_widgets_are_exported_and_industrial(qtbot):
    for name in ("PulseRing", "PulseBeacon", "PulseTrain", "PulseMark", "WaveScope"):
        assert hasattr(pulsewidgets, name)
    for cls in (PulseRing, PulseBeacon, PulseTrain, PulseMark, WaveScope):
        widget = cls()
        qtbot.addWidget(widget)
        assert isinstance(widget, IndustrialWidget)


def test_ring_value_range_and_pulse(qtbot):
    ring = PulseRing()
    qtbot.addWidget(ring)
    assert ring.value() is None
    ring.setRange(0, 50)
    ring.setValue(25)
    ring.setUnit("dB")
    ring.setText("通道 1")
    ring.setDecimals(1)
    assert ring.value() == 25
    assert ring.minimum() == 0 and ring.maximum() == 50
    assert ring.unit() == "dB" and ring.text() == "通道 1" and ring.decimals() == 1
    assert len(ring._waves) == 0
    ring.pulse()
    assert len(ring._waves) == 1
    for _ in range(10):
        ring.pulse()
    assert len(ring._waves) <= 4
    ring.setValue(None)
    assert ring.value() is None


def test_beacon_state_and_period(qtbot):
    beacon = PulseBeacon("采集站 01", "ok", period=1200)
    qtbot.addWidget(beacon)
    assert beacon.state() == "ok"
    assert beacon.period() == 1200
    assert beacon.text() == "采集站 01"
    beacon.show()
    assert beacon.isAnimated() is True
    beacon.setState("off")
    assert beacon.state() == "off"
    assert beacon.isAnimated() is False
    beacon.setPeriod(600)
    beacon.setState("warning")
    assert beacon.state() == "warning"
    assert beacon.period() == 600
    beacon.hide()
    assert beacon.isAnimated() is False


def test_train_triggers_and_range(qtbot):
    train = PulseTrain(period=0.5, duty=0.3, cycles=4)
    qtbot.addWidget(train)
    assert train.period() == pytest.approx(0.5)
    assert train.duty() == pytest.approx(0.3)
    train.setDuty(0.99)
    assert train.duty() == pytest.approx(0.95)
    train.setDuty(0.0)
    assert train.duty() == pytest.approx(0.05)
    train.setPeriod(0.001)
    assert train.period() == pytest.approx(0.02)
    assert train.pulses() == 0
    train.trigger()
    train.trigger()
    assert train.pulses() == 2
    assert len(train._triggers) == 2
    train.clearTriggers()
    assert train._triggers == []
    train.setPulses(17)
    assert train.pulses() == 17


def test_mark_size_and_envelope(qtbot):
    mark = PulseMark(size=20)
    qtbot.addWidget(mark)
    small = mark.sizeHint()
    mark.setMarkSize(44)
    big = mark.sizeHint()
    assert big.width() > small.width()
    assert big.height() > small.height()
    assert mark.text() == "pulse"
    mark.setTagline("自绘 · 零依赖")
    assert mark.tagline() == "自绘 · 零依赖"
    assert pulse_envelope(0.5) > 0.9
    assert abs(pulse_envelope(0.0)) < 0.05


def test_wave_scope_kinds_and_limits(qtbot):
    scope = WaveScope(kind="sin", frequency=3.0)
    qtbot.addWidget(scope)
    assert scope.kind() == "sin"
    assert scope.label().startswith("正弦")
    assert scope.caption() == "3 周期 / 屏"
    scope.setKind("pulse")
    scope.setDuty(0.99)
    assert scope.duty() == pytest.approx(0.98)
    scope.setDuty(0.0)
    assert scope.duty() == pytest.approx(0.02)
    scope.setAmplitude(2.0)
    assert scope.amplitude() == pytest.approx(1.0)
    scope.setOffset(-3.0)
    assert scope.offset() == pytest.approx(-0.8)
    scope.setFrequency(0.1)
    assert scope.frequency() == pytest.approx(0.5)
    scope.setPhase(0.37)
    assert scope.phase() == pytest.approx(0.37)
    scope.show()
    scope.setAnimated(True)
    assert scope.isAnimated() is True
    scope.setAnimated(False)
    assert scope.isAnimated() is False
    with pytest.raises(ValueError):
        scope.setKind("sine")


def test_wave_scope_captions(qtbot):
    scope = WaveScope(kind="ecg", frequency=2.0)
    qtbot.addWidget(scope)
    assert scope.caption() == "2 心搏 / 屏"
    scope.setKind("chirp")
    assert "→" in scope.caption()
    scope.setKind("noise")
    assert scope.caption() == "每屏 4096 点"


def test_wave_scope_channels_and_measure(qtbot):
    scope = WaveScope(kind="sin", frequency=2.5, channels=2)
    qtbot.addWidget(scope)
    assert scope.channels() == 2
    # 新增通道先复制上一路，幅度乘 0.7
    assert scope.channel(1)["kind"] == "sin"
    assert scope.channel(1)["amplitude"] == pytest.approx(0.7)
    scope.setChannel(1, kind="pulse", frequency=2.5, duty=0.1, amplitude=0.75)
    assert scope.channel(1)["kind"] == "pulse"
    assert scope.vpp() == pytest.approx(2.0)
    assert scope.measure(1) == pytest.approx((1.5, 0.75 * 0.1 ** 0.5))
    assert scope.rms(0) == pytest.approx(0.7071, abs=1e-4)
    assert scope.scaleText() == "2 CH · ±1.00 V"
    scope.setChannels(9)
    assert scope.channels() == WaveScope.MAX_CHANNELS
    scope.setChannels(0)
    assert scope.channels() == 1
    assert scope.scaleText() == "±1.00 V"
    # 单通道老写法仍然转发到通道 1
    scope.setKind("tri")
    assert scope.kind() == "tri"
    with pytest.raises(IndexError):
        scope.setChannel(2, kind="sin")


def test_wave_scope_trigger_and_run(qtbot):
    scope = WaveScope(kind="sin", frequency=2.0, timeBase=0.01, triggerLevel=0.45)
    qtbot.addWidget(scope)
    assert scope.triggerLevel() == pytest.approx(0.45)
    assert scope.triggerEdge() == "rise"
    assert scope.timeBaseText() == "10 ms/格"
    scope.setTriggerLevel(1.5)
    assert scope.triggerLevel() == pytest.approx(0.95)
    scope.setTriggerLevel(None)
    assert scope.triggerLevel() is None
    scope.setTriggerEdge("fall")
    assert scope.triggerEdge() == "fall"
    with pytest.raises(ValueError):
        scope.setTriggerEdge("both")
    scope.setTimeBase(0.002)
    assert scope.timeBaseText() == "2 ms/格"
    scope.setTimeBase(1.0)
    assert scope.timeBaseText() == "1.00 s/格"
    assert scope.isRunning() is True
    scope.setRunning(False)
    assert scope.isRunning() is False
    scope.single()
    assert scope.isRunning() is False
    scope.setRunning(True)
    assert scope.isRunning() is True


def test_sample_wave_values():
    assert abs(sampleWave("sin", 0.0)) < 1e-9
    assert sampleWave("sin", 0.25) == pytest.approx(1.0)
    assert sampleWave("square", 0.10, duty=0.25) == 1.0
    assert sampleWave("square", 0.50, duty=0.25) == -1.0
    assert sampleWave("tri", 0.5) == pytest.approx(1.0)
    assert sampleWave("saw", 0.0) == pytest.approx(-1.0)
    for kind in ("sin", "square", "tri", "saw", "pulse", "ecg", "chirp", "noise"):
        for t in (0.0, 0.13, 0.37, 0.81, 1.6):
            value = sampleWave(kind, t, 0.3, 4.0)
            assert -1.0 <= value <= 1.0, (kind, t, value)


@pytest.mark.parametrize("theme", [Theme.LIGHT, Theme.DARK])
def test_pulse_widgets_render_in_both_themes(qtbot, theme):
    setTheme(theme)
    cases = [
        (PulseRing(62, 0, 100, unit="%", text="采集进度"), 140, 140),
        (PulseRing(None, 0, 100), 110, 110),
        (PulseBeacon("采集站 01", "run"), 150, 44),
        (PulseTrain(period=0.4, duty=0.35, cycles=4), 300, 96),
        (PulseMark("pulse", size=22, tagline="Pulse Widgets"), 260, 70),
        (WaveScope(kind="sin"), 200, 120),
        (WaveScope(kind="square", duty=0.25), 200, 120),
        (WaveScope(kind="ecg", frequency=1.2), 200, 120),
        (WaveScope(kind="chirp"), 200, 120),
        (WaveScope(kind="noise"), 200, 120),
        (WaveScope(kind="sin", channels=4), 340, 150),
        (WaveScope(kind="sin", frequency=2.0, timeBase=0.01, triggerLevel=0.45), 320, 200),
    ]
    for widget, width, height in cases:
        qtbot.addWidget(widget)
        image = render(widget, width, height)
        assert alpha_ratio(image) > 0.05, type(widget).__name__
    setTheme(Theme.LIGHT)
