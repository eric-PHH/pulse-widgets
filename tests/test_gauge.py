import math

from pulsewidgets.widgets.gauge import RadialGauge, Zone


def distinct_colors(image, step: int = 9) -> int:
    seen = set()
    for y in range(0, image.height(), step):
        for x in range(0, image.width(), step):
            seen.add(image.pixelColor(x, y).rgba())
    return len(seen)


def test_gauge_renders_value_and_ticks(qtbot):
    gauge = RadialGauge()
    qtbot.addWidget(gauge)
    gauge.resize(320, 320)
    gauge.set_value(72, animate=False)
    image = gauge.render_to_image(320, 320)
    assert distinct_colors(image) > 5


def test_gauge_zones_and_needle(qtbot):
    gauge = RadialGauge()
    qtbot.addWidget(gauge)
    gauge.resize(320, 320)
    gauge.set_zones([Zone(0, 60, "success"), Zone(60, 85, "warning"), Zone(85, 100, "error")])
    gauge.set_mode("needle")
    gauge.set_value(95, animate=False)
    image = gauge.render_to_image(320, 320)
    assert distinct_colors(image) > 6


def test_value_is_clamped(qtbot):
    gauge = RadialGauge()
    qtbot.addWidget(gauge)
    gauge.set_range(0, 100)
    gauge.set_value(150, animate=False)
    assert gauge.display_value == 100.0
    gauge.set_value(-20, animate=False)
    assert gauge.display_value == 0.0


def test_empty_value_renders(qtbot):
    gauge = RadialGauge()
    qtbot.addWidget(gauge)
    gauge.set_value(None)
    image = gauge.render_to_image(280, 280)
    assert image.width() == 280


def test_arc_sweep_math(qapp):
    gauge = RadialGauge()
    gauge.set_range(0, 100)
    gauge.set_start_angle(225)
    gauge.set_sweep(-270)
    assert math.isclose(gauge.angle_for(0), 225)
    assert math.isclose(gauge.angle_for(100), -45)
