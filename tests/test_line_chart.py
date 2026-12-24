import math

from pulsewidgets.theme.manager import ThemeManager
from pulsewidgets.widgets.line_chart import LiveLineChart, Threshold


def distinct_colors(image, step: int = 9) -> int:
    seen = set()
    for y in range(0, image.height(), step):
        for x in range(0, image.width(), step):
            seen.add(image.pixelColor(x, y).rgba())
    return len(seen)


def populate(chart: LiveLineChart) -> None:
    chart.add_series("cpu")
    chart.add_series("mem", color="#B04A8C")
    for index in range(400):
        chart.append("cpu", index * 0.05, 20 + math.sin(index / 20) * 10)
        chart.append("mem", index * 0.05, 50 + math.cos(index / 30) * 5)
    chart.set_window(10)


def test_renders_series_and_axes(qtbot):
    chart = LiveLineChart()
    qtbot.addWidget(chart)
    chart.resize(480, 300)
    populate(chart)
    image = chart.render_to_image(480, 300)
    assert image.width() == 480 and image.height() == 300
    assert distinct_colors(image) > 6


def test_unknown_series_is_ignored(qtbot):
    chart = LiveLineChart()
    qtbot.addWidget(chart)
    chart.append("nope", 0.0, 1.0)
    assert chart.render_to_image(200, 150).width() == 200


def test_thresholds_and_manual_range_render(qtbot):
    chart = LiveLineChart()
    qtbot.addWidget(chart)
    chart.resize(360, 240)
    populate(chart)
    chart.set_thresholds([Threshold(0, 10, "warning"), Threshold(30, 40, "error")])
    chart.set_y_range(0, 60)
    image = chart.render_to_image(360, 240)
    assert distinct_colors(image) > 5


def test_pause_badge_renders(qtbot):
    chart = LiveLineChart()
    qtbot.addWidget(chart)
    chart.resize(360, 240)
    populate(chart)
    chart.pause()
    image = chart.render_to_image(360, 240)
    assert distinct_colors(image) > 5
    chart.resume()


def test_theme_switch_changes_background(qtbot):
    chart = LiveLineChart()
    qtbot.addWidget(chart)
    manager = ThemeManager.instance()
    manager.set_theme("light")
    light = chart.render_to_image(240, 160).pixelColor(15, 15).rgba()
    manager.set_theme("dark")
    dark = chart.render_to_image(240, 160).pixelColor(15, 15).rgba()
    assert light != dark
    manager.set_theme("light")
