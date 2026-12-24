from __future__ import annotations

import math
import random

from PySide6.QtCore import QObject, QTimer, Signal


class Simulator(QObject):
    """Deterministic 10 Hz monitor feed: sine waves + noise + periodic burst."""

    sample = Signal(dict)

    def __init__(self, parent=None, interval_ms: int = 100, seed: int = 7) -> None:
        super().__init__(parent)
        self._rng = random.Random(seed)
        self._ticks = 0
        self._timer = QTimer(self)
        self._timer.setInterval(int(interval_ms))
        self._timer.timeout.connect(self.tick)

    def start(self) -> None:
        if not self._timer.isActive():
            self._timer.start()

    def stop(self) -> None:
        self._timer.stop()

    def tick(self) -> None:
        self._ticks += 1
        seconds = self._ticks * 0.1
        # Calm for the first six seconds, then a three-second burst, repeating
        # every twenty seconds — dashboards look strange if they open on a spike.
        burst = 60 <= (self._ticks % 200) < 90
        noise = self._rng.gauss
        cpu = 48 + 18 * math.sin(seconds / 6) + noise(0, 1.4)
        memory = 62 + 7 * math.sin(seconds / 11) + noise(0, 1.0)
        p50 = 35 + 7 * math.sin(seconds / 5) + noise(0, 1.5)
        p95 = p50 + 45 + 10 * math.sin(seconds / 3.3) + (180 if burst else 0) + noise(0, 3)
        p99 = p95 + 55 + (240 if burst else 0) + noise(0, 5)
        qps = 1150 + 220 * math.sin(seconds / 4.2) + noise(0, 15)
        nodes = {
            f"node-0{index + 1}": max(
                0.0,
                760
                + 330 * math.sin(seconds / 5 + index * 0.8)
                + noise(0, 18)
                + (260 if burst and index in (1, 3) else 0),
            )
            for index in range(6)
        }
        self.sample.emit(
            {
                "t": round(seconds, 3),
                "cpu": round(max(0.0, min(100.0, cpu)), 1),
                "memory": round(max(0.0, min(100.0, memory)), 1),
                "p50": round(max(1.0, p50), 1),
                "p95": round(max(1.0, p95), 1),
                "p99": round(max(1.0, p99), 1),
                "qps": round(max(0.0, qps), 0),
                "nodes": {name: round(value, 0) for name, value in nodes.items()},
                "burst": burst,
            }
        )


__all__ = ["Simulator"]