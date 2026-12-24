import math
import threading

import pytest

from pulsewidgets.data.ring import SeriesRingBuffer


def test_capacity_rollover_keeps_latest():
    buffer = SeriesRingBuffer(3)
    for index in range(5):
        buffer.append(float(index), index * 2.0)
    assert len(buffer) == 3
    assert [t for t, _ in buffer.items()] == [2.0, 3.0, 4.0]


def test_slice_since_returns_sorted_view():
    buffer = SeriesRingBuffer(10)
    for index in range(5):
        buffer.append(float(index), float(index))
    assert [t for t, _ in buffer.slice_since(2.0)] == [2.0, 3.0, 4.0]
    assert buffer.first() == (0.0, 0.0)
    assert buffer.last() == (4.0, 4.0)


def test_slice_since_sorts_out_of_order_appends():
    buffer = SeriesRingBuffer(10)
    for timestamp in (3.0, 1.0, 4.0, 2.0, 5.0):
        buffer.append(timestamp, timestamp * 10.0)
    assert [t for t, _ in buffer.slice_since(2.0)] == [2.0, 3.0, 4.0, 5.0]
    assert buffer.items()[0] == (3.0, 30.0)


def test_non_finite_values_are_ignored():
    buffer = SeriesRingBuffer(4)
    buffer.append(1.0, math.nan)
    buffer.append(2.0, math.inf)
    assert len(buffer) == 0


def test_invalid_capacity_raises():
    with pytest.raises(ValueError):
        SeriesRingBuffer(1)


def test_concurrent_appends_are_lostless():
    buffer = SeriesRingBuffer(500)

    def worker(base: int) -> None:
        for index in range(200):
            buffer.append(float(base * 1000 + index), float(index))

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(buffer) == 500
    items = buffer.items()
    assert all(math.isfinite(t) and math.isfinite(v) for t, v in items)
