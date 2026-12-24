import math

from pulsewidgets.data.series import Series, TimeWindow
from pulsewidgets.data.stats import RunningStats


def test_running_stats_match_full_recompute():
    values = [3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.6, math.nan, math.inf]
    stats = RunningStats()
    for value in values:
        stats.add(value)
    finite = [v for v in values if math.isfinite(v)]
    assert stats.count == len(finite)
    assert abs(stats.average - sum(finite) / len(finite)) < 1e-9
    assert stats.minimum == min(finite)
    assert stats.maximum == max(finite)
    assert stats.last == finite[-1]


def test_window_follows_latest_by_default():
    window = TimeWindow(60)
    assert window.range(100.0, 0.0) == (40.0, 100.0)


def test_window_starts_at_first_sample_until_full():
    window = TimeWindow(60)
    # With less than a window of data, show it from the first sample instead
    # of leaving the left side of a fresh live chart blank.
    assert window.range(25.0, 0.0) == (0.0, 25.0)
    assert window.range(75.0, 0.0) == (15.0, 75.0)


def test_window_none_uses_first():
    window = TimeWindow(None)
    assert window.range(100.0, 5.0) == (5.0, 100.0)


def test_freeze_and_unfreeze():
    window = TimeWindow(60)
    window.freeze(80.0)
    assert window.range(100.0, 0.0) == (20.0, 80.0)
    window.unfreeze()
    assert window.range(100.0, 0.0) == (40.0, 100.0)


def test_series_defaults():
    series = Series(name="cpu")
    assert series.visible and series.area
    assert len(series.buffer) == 0
    assert series.color is None
