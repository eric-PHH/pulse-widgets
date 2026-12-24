from __future__ import annotations

from dataclasses import dataclass, field

from .ring import SeriesRingBuffer


@dataclass
class Series:
    name: str
    buffer: SeriesRingBuffer = field(default_factory=SeriesRingBuffer)
    color: str | None = None
    visible: bool = True
    width: float = 2.0
    area: bool = True


class TimeWindow:
    def __init__(self, seconds: float | None = 60.0) -> None:
        self.seconds = seconds
        self.frozen_at: float | None = None

    def range(self, latest: float, first: float | None = None) -> tuple[float, float]:
        end = latest if self.frozen_at is None else self.frozen_at
        if self.seconds is None:
            start = end if first is None else first
        else:
            start = end - self.seconds
            if first is not None:
                # Until the buffer holds a full window, show all of it rather
                # than leaving the left side of a fresh live chart blank.
                start = max(start, first)
        if end <= start:
            end = start + 1e-6
        return start, end

    def freeze(self, at: float | None = None) -> None:
        self.frozen_at = at

    def unfreeze(self) -> None:
        self.frozen_at = None
