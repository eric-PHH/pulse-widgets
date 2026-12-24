import math

from pulsewidgets.core.geometry import arc_points, minmax_downsample, polar_point


def test_polar_point_uses_screen_orientation():
    for angle, expected in ((0, (10, 0)), (90, (0, -10)), (180, (-10, 0))):
        x, y = polar_point(0, 0, 10, angle)
        assert math.isclose(x, expected[0], abs_tol=1e-12)
        assert math.isclose(y, expected[1], abs_tol=1e-12)


def test_arc_points_endpoints():
    points = arc_points(0, 0, 10, 180, 90, steps=4)
    assert len(points) == 5
    assert points[0] == polar_point(0, 0, 10, 180)
    assert points[-1] == polar_point(0, 0, 10, 270)


def test_minmax_downsample_preserves_extremes():
    values = [math.sin(i / 5) for i in range(800)]
    values[400] = 99.0
    values[401] = -99.0
    env = minmax_downsample(values, 100)
    assert len(env) == 100
    assert any(mx == 99.0 for _, mx in env)
    assert any(mn == -99.0 for mn, _ in env)


def test_minmax_downsample_passthrough_when_small():
    env = minmax_downsample([1.0, 3.0, 2.0], 10)
    assert env == [(1.0, 1.0), (3.0, 3.0), (2.0, 2.0)]


def test_minmax_downsample_empty():
    assert minmax_downsample([], 10) == []
