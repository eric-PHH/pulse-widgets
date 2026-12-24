from PySide6.QtCore import Qt

from pulsewidgets.data.series import Series
from pulsewidgets.theme.manager import ThemeManager
from pulsewidgets.widgets.stat_card import StatCard


def distinct_colors(image, step: int = 9) -> int:
    seen = set()
    for y in range(0, image.height(), step):
        for x in range(0, image.width(), step):
            seen.add(image.pixelColor(x, y).rgba())
    return len(seen)


def test_stat_card_renders_all_parts(qtbot):
    card = StatCard()
    qtbot.addWidget(card)
    card.resize(280, 170)
    card.set_title("CPU 使用率")
    card.set_subtitle("8 核平均")
    card.set_value(72.4, animate=False)
    card.set_unit("%")
    card.set_delta(0.125)
    card.set_sparkline([40, 45, 52, 48, 65, 72, 68, 74])
    image = card.render_to_image(280, 170)
    assert image.width() == 280 and image.height() == 170
    assert distinct_colors(image) > 6


def test_stat_card_exposes_display_value(qtbot):
    card = StatCard()
    qtbot.addWidget(card)
    card.set_value(12.5, animate=False)
    card.set_value("N/A", animate=False)
    card.set_value(30, animate=False)
    assert card.display_value == 30.0


def test_stat_card_small_size_degrades(qtbot):
    card = StatCard()
    qtbot.addWidget(card)
    card.resize(150, 90)
    card.set_title("Latency")
    card.set_value(120, animate=False)
    card.set_sparkline([1, 3, 2, 5])
    assert card.render_to_image(150, 90).width() == 150


def test_stat_card_clicked_signal(qtbot):
    card = StatCard()
    qtbot.addWidget(card)
    card.resize(220, 140)
    card.show()
    card.set_clickable(True)
    with qtbot.waitSignal(card.clicked, timeout=500):
        qtbot.mouseClick(card, Qt.MouseButton.LeftButton)


def test_stat_card_accepts_series_sparkline(qtbot):
    series = Series(name="latency")
    for index in range(50):
        series.buffer.append(float(index), (index % 12) + 3)
    card = StatCard()
    qtbot.addWidget(card)
    card.resize(260, 160)
    card.set_value(9, animate=False)
    card.set_sparkline(series)
    assert card.render_to_image(260, 160).width() == 260


def test_stat_card_theme_switch(qtbot):
    card = StatCard()
    qtbot.addWidget(card)
    manager = ThemeManager.instance()
    manager.set_theme("light")
    light = card.render_to_image(200, 120).pixelColor(10, 10).rgba()
    manager.set_theme("dark")
    dark = card.render_to_image(200, 120).pixelColor(10, 10).rgba()
    assert light != dark
    manager.set_theme("light")


def test_sparkline_painter_handles_constant_values(qtbot):
    card = StatCard()
    qtbot.addWidget(card)
    card.resize(220, 140)
    card.set_value(5, animate=False)
    card.set_sparkline([3.0] * 40)
    assert card.render_to_image(220, 140).width() == 220
