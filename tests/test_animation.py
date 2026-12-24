from itertools import pairwise

from pulsewidgets.core.animation import Tween, ease_in_out_cubic, ease_out_cubic, linear


class ManualClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def test_easings_are_bounded():
    for easing in (linear, ease_out_cubic, ease_in_out_cubic):
        assert easing(0.0) == 0.0
        assert easing(1.0) == 1.0
        values = [easing(i / 20) for i in range(21)]
        assert all(b >= a - 1e-9 for a, b in pairwise(values))


def test_tween_endpoints_with_manual_clock():
    clock = ManualClock()
    tween = Tween(0.0, 100.0, 200, clock=clock)
    assert tween.value() == 0.0
    clock.advance(0.1)
    assert 80.0 < tween.value() < 95.0
    clock.advance(0.1)
    assert tween.value() == 100.0
    assert tween.done


def test_tween_no_animation_for_zero_duration():
    clock = ManualClock()
    tween = Tween(5.0, 10.0, 0, clock=clock)
    assert tween.value() == 10.0
