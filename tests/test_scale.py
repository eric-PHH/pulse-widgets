from itertools import pairwise

from pulsewidgets.core.scale import (
    LinearScale,
    format_number,
    format_time,
    nice_ticks,
    time_step,
)


def test_nice_ticks_cover_range_with_uniform_step():
    ticks = nice_ticks(0, 100, 5)
    assert ticks[0] <= 0 and ticks[-1] >= 100
    steps = [b - a for a, b in pairwise(ticks)]
    assert len(steps) >= 2
    assert max(steps) - min(steps) < 1e-9


def test_nice_ticks_handles_negative_and_tiny_ranges():
    assert nice_ticks(-3.2, 7.7, 4)[0] <= -3.2
    assert nice_ticks(1.0, 1.0, 4)[-1] > 1.0


def test_format_number():
    assert format_number(1234) == "1.2K"
    assert format_number(1_250_000) == "1.2M"
    assert format_number(12.0) == "12"
    assert format_number(0.5) == "0.5"
    assert format_number(0) == "0"


def test_format_number_keeps_integer_trailing_zeros():
    assert format_number(100) == "100"
    assert format_number(700) == "700"
    assert format_number(-100) == "-100"


def test_format_time():
    assert format_time(75) == "01:15"
    assert format_time(3675) == "1:01:15"


def test_time_step_stays_bounded():
    assert time_step(60, 6) == 10
    assert time_step(3600, 6) == 600


def test_linear_scale_roundtrip():
    scale = LinearScale(0, 100, 10, 110)
    assert scale.map(50) == 60
    assert abs(scale.invert(60) - 50) < 1e-9
    assert scale.map(0) == 10 and scale.map(100) == 110


def test_linear_scale_supports_inverted_screen_range():
    # Widget y axes run bottom-to-top, so range_max is smaller than range_min.
    scale = LinearScale(0, 100, 200, 20)
    assert scale.map(0) == 200
    assert scale.map(100) == 20
    assert scale.map(50) == 110
    assert abs(scale.invert(110) - 50) < 1e-9
