from __future__ import annotations

import bisect
import math
import threading
from collections import deque
from itertools import pairwise


class SeriesRingBuffer:
    def __init__(self, capacity: int = 5000) -> None:
        if capacity < 2:
            raise ValueError("capacity must be >= 2")
        self._capacity = int(capacity)
        self._items: deque[tuple[float, float]] = deque(maxlen=self._capacity)
        self._lock = threading.Lock()

    @property
    def capacity(self) -> int:
        return self._capacity

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)

    def __bool__(self) -> bool:
        return len(self) > 0

    def append(self, t: float, value: float) -> None:
        if not (math.isfinite(t) and math.isfinite(value)):
            return
        with self._lock:
            self._items.append((float(t), float(value)))

    def extend(self, points) -> None:
        with self._lock:
            for t, value in points:
                if math.isfinite(t) and math.isfinite(value):
                    self._items.append((float(t), float(value)))

    def items(self) -> list[tuple[float, float]]:
        with self._lock:
            return list(self._items)

    def slice_since(self, t0: float) -> list[tuple[float, float]]:
        items = self.items()
        if not items:
            return []
        times = [item[0] for item in items]
        monotonic = all(left <= right for left, right in pairwise(times))
        if monotonic:
            index = bisect.bisect_left(times, t0)
            return items[index:]
        ordered = sorted(items, key=lambda item: item[0])
        index = bisect.bisect_left([item[0] for item in ordered], t0)
        return ordered[index:]

    def latest(self, count: int = 1) -> list[tuple[float, float]]:
        items = self.items()
        return items[-max(1, count) :]

    def first(self) -> tuple[float, float] | None:
        items = self.items()
        return items[0] if items else None

    def last(self) -> tuple[float, float] | None:
        items = self.items()
        return items[-1] if items else None

    def clear(self) -> None:
        with self._lock:
            self._items.clear()
