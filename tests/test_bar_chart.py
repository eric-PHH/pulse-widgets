import math

from pulsewidgets.theme.manager import ThemeManager
from pulsewidgets.widgets.bar_chart import LiveBarChart


def distinct_colors(image, step: int = 9) -> int:
    seen = set()
    for y in range(0, image.height(), step):
        for x in range(0, image.width(), step):
            seen.add(image.pixelColor(x, y).rgba())
    return len(seen)


def test_vertical_bars_render(qtbot):
    chart = LiveBarChart()
    qtbot.addWidget(chart)
    chart.resize(420, 260)
    chart.set_categories(["api-1", "api-2", "api-3", "api-4"])
    chart.set_values([120, 300, 180, 260], animate=False)
    image = chart.render_to_image(420, 260)
    assert distinct_colors(image) > 5


def test_horizontal_bars_render(qtbot):
    chart = LiveBarChart()
    qtbot.addWidget(chart)
    chart.resize(420, 260)
    chart.set_orientation("horizontal")
    chart.set_categories(["node-a", "node-b", "node-c"])
    chart.set_values([80, 140, 110], animate=False)
    image = chart.render_to_image(420, 260)
    assert distinct_colors(image) > 5


def test_mapping_values_updates_categories(qtbot):
    chart = LiveBarChart()
    qtbot.addWidget(chart)
    chart.set_values({"alpha": 10, "beta": 40, "gamma": 25}, animate=False)
    assert chart.categories == ["alpha", "beta", "gamma"]
    assert chart.display_values == {"alpha": 10.0, "beta": 40.0, "gamma": 25.0}


def test_animation_converges(qtbot):
    chart = LiveBarChart()
    qtbot.addWidget(chart)
    chart.show()
    chart.set_values([10, 20, 30])
    qtbot.wait(300)
    assert chart.display_values["3"] == 30.0


def test_empty_chart_renders_placeholder(qtbot):
    chart = LiveBarChart()
    qtbot.addWidget(chart)
    image = chart.render_to_image(300, 180)
    assert distinct_colors(image) > 2


def test_highlight_and_formatter(qtbot):
    chart = LiveBarChart()
    qtbot.addWidget(chart)
    chart.resize(400, 240)
    chart.set_categories(["a", "b", "c"])
    chart.set_values([1, 99, 50], animate=False)
    chart.set_highlight_max(True)
    chart.set_value_formatter(lambda value: f"{value:.0f}ms")
    assert chart.render_to_image(400, 240).width() == 400


def test_non_finite_values_are_ignored(qtbot):
    chart = LiveBarChart()
    qtbot.addWidget(chart)
    chart.set_values([1.0, math.inf, math.nan, 2.0], animate=False)
    assert chart.display_values["3"] == 0.0
    assert chart.display_values["4"] == 2.0


def test_tallest_bar_value_label_sits_above_bar(qtbot):
    chart = LiveBarChart()
    qtbot.addWidget(chart)
    chart.resize(420, 260)
    chart.set_categories(["short", "tall"])
    chart.set_values([10, 90], animate=False)
    plot, entries = chart._geometry(chart.content_rect())
    _name, _track, bar, _value, _is_max = entries[1]
    label = chart._value_label_rect(plot, 1, plot.width() / 2.0, bar)
    assert label.bottom() <= bar.top()
    assert label.bottom() < plot.bottom()
    assert label.top() >= chart.content_rect().top() - 1e-9


def test_theme_switch(qtbot):
    chart = LiveBarChart()
    qtbot.addWidget(chart)
    manager = ThemeManager.instance()
    manager.set_theme("light")
    light = chart.render_to_image(200, 120).pixelColor(10, 10).rgba()
    manager.set_theme("dark")
    dark = chart.render_to_image(200, 120).pixelColor(10, 10).rgba()
    assert light != dark
    manager.set_theme("light")
