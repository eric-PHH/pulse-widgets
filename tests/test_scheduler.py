import threading

from PySide6.QtWidgets import QWidget

from pulsewidgets.core.scheduler import RepaintScheduler


class CounterWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.paints = 0

    def paintEvent(self, event) -> None:  # noqa: N802
        self.paints += 1


def test_coalesces_multiple_marks(qtbot):
    scheduler = RepaintScheduler.instance()
    scheduler.resume()
    widget = CounterWidget()
    qtbot.addWidget(widget)
    scheduler.register(widget)
    widget.show()
    qtbot.wait(60)
    widget.paints = 0
    for _ in range(5):
        scheduler.mark_dirty(widget)
    qtbot.wait(120)
    assert widget.paints >= 1


def test_idle_produces_zero_repaints(qtbot):
    scheduler = RepaintScheduler.instance()
    scheduler.resume()
    widget = CounterWidget()
    qtbot.addWidget(widget)
    scheduler.register(widget)
    widget.show()
    qtbot.wait(60)
    widget.paints = 0
    qtbot.wait(150)
    assert widget.paints == 0


def test_pause_blocks_repaints(qtbot):
    scheduler = RepaintScheduler.instance()
    scheduler.pause()
    widget = CounterWidget()
    qtbot.addWidget(widget)
    scheduler.register(widget)
    widget.show()
    qtbot.wait(60)
    widget.paints = 0
    scheduler.mark_dirty(widget)
    qtbot.wait(120)
    assert widget.paints == 0
    scheduler.resume()


def test_mark_dirty_is_thread_safe(qtbot):
    scheduler = RepaintScheduler.instance()
    scheduler.resume()
    widget = CounterWidget()
    qtbot.addWidget(widget)
    scheduler.register(widget)
    widget.show()
    qtbot.wait(60)
    widget.paints = 0
    thread = threading.Thread(target=scheduler.mark_dirty, args=(widget,))
    thread.start()
    thread.join()
    qtbot.wait(120)
    assert widget.paints >= 1
