from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from pulsewidgets.theme.manager import ThemeManager
from pulsewidgets.widgets.base import ChartWidget


class DummyWidget(ChartWidget):
    def paint_content(self, painter, rect) -> None:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.tokens.palette.accent))
        painter.drawRect(rect)


def distinct_colors(image) -> int:
    seen = set()
    for y in range(0, image.height(), 9):
        for x in range(0, image.width(), 9):
            seen.add(image.pixelColor(x, y).rgba())
    return len(seen)


def test_renders_card_and_content(qtbot):
    widget = DummyWidget()
    qtbot.addWidget(widget)
    image = widget.render_to_image(320, 220)
    assert image.width() == 320 and image.height() == 220
    assert distinct_colors(image) > 2


def test_theme_switch_changes_pixels(qtbot):
    widget = DummyWidget()
    qtbot.addWidget(widget)
    manager = ThemeManager.instance()
    manager.set_theme("light")
    light = widget.render_to_image(240, 160)
    light_color = light.pixelColor(120, 80).rgba()
    manager.set_theme("dark")
    dark = widget.render_to_image(240, 160)
    dark_color = dark.pixelColor(120, 80).rgba()
    assert light_color != dark_color
    manager.set_theme("light")


def test_high_dpi_export(qtbot):
    widget = DummyWidget()
    qtbot.addWidget(widget)
    image = widget.render_to_image(200, 120, dpr=2.0)
    assert image.width() == 400 and image.height() == 240
    assert image.devicePixelRatio() == 2.0
