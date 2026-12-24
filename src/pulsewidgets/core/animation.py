from __future__ import annotations

import time
from collections.abc import Callable


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def linear(t: float) -> float:
    return _clamp01(t)


def ease_out_cubic(t: float) -> float:
    t = _clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = _clamp01(t)
    if t < 0.5:
        return 4.0 * t**3
    return 1.0 - (-2.0 * t + 2.0) ** 3 / 2.0


class Tween:
    def __init__(
        self,
        start: float,
        end: float,
        duration_ms: int,
        easing: Callable[[float], float] = ease_out_cubic,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.start = float(start)
        self.end = float(end)
        self.duration = max(0.001, duration_ms / 1000.0)
        self.easing = easing
        self._clock = clock or time.monotonic
        self._instant = duration_ms <= 0
        self._started = self._clock()

    def progress(self) -> float:
        if self._instant:
            return 1.0
        return _clamp01((self._clock() - self._started) / self.duration)

    def value(self) -> float:
        return self.start + (self.end - self.start) * self.easing(self.progress())

    @property
    def done(self) -> bool:
        return self.progress() >= 1.0
