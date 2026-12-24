from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QImage, QPainter, QPixmap

from pulsewidgets.widgets.status import AlarmBadge, StatusLamp


def render_widget(widget, width: int, height: int) -> QImage:
    widget.resize(width, height)
    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    widget.render(painter, QPoint(0, 0))
    painter.end()
    return pixmap.toImage()


def distinct_colors(image, step: int = 4) -> int:
    seen = set()
    for y in range(0, image.height(), step):
        for x in range(0, image.width(), step):
            color = image.pixelColor(x, y)
            if color.alpha() > 0:
                seen.add(color.rgba())
    return len(seen)


def test_lamp_renders_states(qtbot):
    lamp = StatusLamp()
    qtbot.addWidget(lamp)
    for state in ("ok", "info", "warning", "error", "offline"):
        lamp.set_state(state)
        assert distinct_colors(render_widget(lamp, 160, 24)) >= 2


def test_lamp_text_changes_size_hint(qtbot):
    lamp = StatusLamp()
    qtbot.addWidget(lamp)
    narrow = lamp.sizeHint().width()
    lamp.set_text("主数据库连接池")
    assert lamp.sizeHint().width() > narrow
    lamp.set_compact(True)
    assert lamp.sizeHint().width() <= 28


def test_badge_count_and_normal_visibility(qtbot):
    badge = AlarmBadge()
    qtbot.addWidget(badge)
    badge.resize(badge.sizeHint())
    badge.show()
    badge.set_count(0)
    assert badge.isVisible()
    badge.set_count(3)
    assert distinct_colors(render_widget(badge, 64, 24)) >= 2
    badge.set_show_normal(False)
    badge.set_count(0)
    assert not badge.isVisible()


def test_badge_acknowledged_signal(qtbot):
    badge = AlarmBadge()
    qtbot.addWidget(badge)
    badge.set_count(2)
    badge.resize(badge.sizeHint())
    badge.show()
    with qtbot.waitSignal(badge.acknowledged, timeout=500):
        qtbot.mouseClick(badge, Qt.MouseButton.LeftButton)


def test_public_exports_import():
    from pulsewidgets import (
        AlarmBadge,
        LiveBarChart,
        LiveLineChart,
        RadialGauge,
        StatCard,
        StatusLamp,
    )

    assert LiveLineChart and RadialGauge and StatCard and LiveBarChart
    assert StatusLamp and AlarmBadge
