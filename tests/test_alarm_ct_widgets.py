"""AlarmBar 与 CTHistogram 的行为与绘制。"""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPainter, QPixmap

from pulsewidgets.widgets.industrial import AlarmBar, CTHistogram


def render(widget, width: int, height: int):
    widget.resize(width, height)
    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    widget.render(painter, QPoint(0, 0))
    painter.end()
    return pixmap.toImage()


def test_alarm_bar_defaults_and_setters():
    bar = AlarmBar('warning', 'CH2 通道松动', time='12:04:11', count=3)
    assert bar.level() == 'warning'
    assert bar.text() == 'CH2 通道松动'
    assert bar.time() == '12:04:11'
    assert bar.count() == 3
    assert not bar.blinking()

    bar.setAlarm('error', '主轴温度超上限', count=1)
    assert bar.level() == 'error'
    assert bar.count() == 1
    assert bar.sizeHint().height() == 41

    bar.setCompact(True)
    assert bar.sizeHint().height() == 33
    bar.clear()
    assert bar.level() == 'ok'
    assert bar.text() == ''
    assert bar.count() == 0


def test_alarm_bar_unknown_level_falls_back_to_warning():
    bar = AlarmBar('nonsense', 'x')
    assert bar.level() == 'warning'


def test_alarm_bar_renders_both_densities(qapp):
    for compact in (False, True):
        height = 33 if compact else 41
        image = render(AlarmBar('error', '触发捕获超时 · 检查传感器', time='12:00:00',
                                count=2, compact=compact), 520, height)
        assert image.width() == 520
        painted = sum(1 for x in range(0, 520, 4)
                      for y in range(0, height, 2)
                      if image.pixelColor(x, y).alpha() > 0)
        assert painted > 100


def test_ct_histogram_stats():
    hist = CTHistogram(unit='s', target=2.0, bins=12)
    assert hist.samples() == []
    hist.setSamples([1.92, 1.88, 2.05, 1.97, 2.31, 1.92, 1.99, 2.12, 1.86, 1.94])
    assert hist.count() == 10
    assert 1.9 < hist.mean() < 2.0
    assert hist.p95() >= hist.mean()
    hist.addSample(1.95)
    assert hist.count() == 11
    hist.addSamples([1.9, 2.4])
    assert hist.count() == 13
    hist.clear()
    assert hist.count() == 0


def test_ct_histogram_renders_empty_and_filled(qapp):
    empty = CTHistogram(target=2.0)
    image = render(empty, 320, 150)
    assert image.width() == 320

    hist = CTHistogram(unit='s', target=2.0, bins=10)
    hist.setSamples([1.9, 1.95, 2.0, 2.05, 2.3, 1.88])
    full = render(hist, 320, 150)
    painted = sum(1 for x in range(0, 320, 4)
                  for y in range(0, 150, 2)
                  if full.pixelColor(x, y).alpha() > 0)
    assert painted > 100


def test_ct_histogram_bin_config():
    hist = CTHistogram(bins=4)
    hist.setBins(1)
    assert hist.bins() == 3          # 至少 3 箱
    hist.setUnit('%')
    assert hist.unit() == '%'
    hist.setTarget(None)
    assert hist.target() is None
