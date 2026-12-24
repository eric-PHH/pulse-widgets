from __future__ import annotations

import math
from dataclasses import dataclass


def _nice_num(value: float) -> float:
    if value <= 0:
        return 1.0
    exponent = math.floor(math.log10(value))
    fraction = value / (10.0**exponent)
    if fraction < 1.5:
        nice = 1.0
    elif fraction < 3.0:
        nice = 2.0
    elif fraction < 7.0:
        nice = 5.0
    else:
        nice = 10.0
    return nice * (10.0**exponent)


def nice_ticks(lo: float, hi: float, target: int = 5) -> list[float]:
    if not (math.isfinite(lo) and math.isfinite(hi)):
        return []
    if hi < lo:
        lo, hi = hi, lo
    if hi - lo < 1e-12:
        hi = lo + 1.0
    target = max(2, target)
    step = _nice_num((hi - lo) / (target - 1))
    start = math.floor(lo / step) * step
    end = math.ceil(hi / step) * step
    ticks: list[float] = []
    value = start
    for _ in range(1000):
        if value > end + step * 1e-9:
            break
        ticks.append(round(value, 10))
        value += step
    return ticks


def format_number(value: float, precision: int | None = None) -> str:
    if not math.isfinite(value):
        return "--"
    magnitude = abs(value)
    for divisor, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if magnitude >= divisor:
            return f"{value / divisor:.1f}{suffix}".replace(f".0{suffix}", suffix)
    if precision is not None:
        return f"{value:.{precision}f}"
    if magnitude >= 100:
        text = f"{value:.0f}"
    elif magnitude >= 10:
        text = f"{value:.1f}"
    elif magnitude >= 1:
        text = f"{value:.2f}"
    else:
        text = f"{value:.3f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text if text not in ("", "-") else "0"


def format_time(seconds: float) -> str:
    total = int(max(0.0, float(seconds)))
    minutes, sec = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{sec:02d}"
    return f"{minutes:02d}:{sec:02d}"


def time_step(span: float, max_labels: int = 6) -> float:
    span = max(1e-9, float(span))
    for step in (1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800, 3600):
        if span / step <= max_labels:
            return float(step)
    return span / max_labels


@dataclass(frozen=True)
class LinearScale:
    domain_min: float
    domain_max: float
    range_min: float
    range_max: float

    def __post_init__(self) -> None:
        # Inverted domains and ranges are valid (widget y axes run bottom-to-top);
        # only a zero-width domain/range would divide by zero.
        if self.domain_max == self.domain_min:
            object.__setattr__(self, "domain_max", self.domain_min + 1e-9)
        if self.range_max == self.range_min:
            object.__setattr__(self, "range_max", self.range_min + 1e-9)

    def map(self, value: float) -> float:
        frac = (value - self.domain_min) / (self.domain_max - self.domain_min)
        return self.range_min + frac * (self.range_max - self.range_min)

    def invert(self, pixel: float) -> float:
        frac = (pixel - self.range_min) / (self.range_max - self.range_min)
        return self.domain_min + frac * (self.domain_max - self.domain_min)
