from __future__ import annotations

import math


def polar_point(cx: float, cy: float, radius: float, angle_deg: float) -> tuple[float, float]:
    angle = math.radians(angle_deg)
    return (cx + radius * math.cos(angle), cy - radius * math.sin(angle))


def arc_points(
    cx: float,
    cy: float,
    radius: float,
    start_deg: float,
    sweep_deg: float,
    steps: int | None = None,
) -> list[tuple[float, float]]:
    if steps is None:
        steps = max(6, int(abs(sweep_deg) / 3))
    steps = max(1, int(steps))
    return [
        polar_point(cx, cy, radius, start_deg + sweep_deg * index / steps)
        for index in range(steps + 1)
    ]


def minmax_downsample(
    values: list[float] | tuple[float, ...], columns: int
) -> list[tuple[float, float]]:
    count = len(values)
    columns = max(1, int(columns))
    if count == 0:
        return []
    if count <= columns:
        return [(float(value), float(value)) for value in values]
    result: list[tuple[float, float]] = []
    for column in range(columns):
        start = int(column * count / columns)
        end = max(start + 1, int((column + 1) * count / columns))
        chunk = values[start:end]
        if chunk:
            result.append((min(chunk), max(chunk)))
    return result
