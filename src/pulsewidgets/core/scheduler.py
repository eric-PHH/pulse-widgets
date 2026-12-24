from __future__ import annotations

import threading
import weakref

from PySide6.QtCore import QObject, QTimer


class RepaintScheduler(QObject):
    _instance: RepaintScheduler | None = None

    def __init__(self) -> None:
        super().__init__()
        self._lock = threading.Lock()
        self._pending: dict[int, weakref.ReferenceType] = {}
        self._widgets: weakref.WeakSet = weakref.WeakSet()
        self._paused = False
        self._fps = 30
        self._timer = QTimer(self)
        self._timer.setInterval(int(1000 / self._fps))
        self._timer.timeout.connect(self._flush)
        self.paint_count = 0

    @classmethod
    def instance(cls) -> RepaintScheduler:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register(self, widget) -> None:
        self._widgets.add(widget)
        if not self._paused and not self._timer.isActive():
            self._timer.start()

    def unregister(self, widget) -> None:
        self._widgets.discard(widget)

    def mark_dirty(self, widget) -> None:
        with self._lock:
            self._pending[id(widget)] = weakref.ref(widget)

    def _flush(self) -> None:
        if self._paused:
            with self._lock:
                self._pending.clear()
            return
        with self._lock:
            refs = list(self._pending.values())
            self._pending.clear()
        for ref in refs:
            widget = ref()
            if widget is None or not widget.isVisible():
                continue
            widget.update()
            self.paint_count += 1

    def pause(self) -> None:
        self._paused = True
        self._timer.stop()

    def resume(self) -> None:
        self._paused = False
        if self._widgets and not self._timer.isActive():
            self._timer.start()

    def set_target_fps(self, fps: int) -> None:
        self._fps = max(5, min(60, int(fps)))
        self._timer.setInterval(max(16, int(1000 / self._fps)))
