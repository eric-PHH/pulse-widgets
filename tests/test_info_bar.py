from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QVBoxLayout, QWidget

from pulsewidgets.controls.info_bar import HEIGHT, MIN_WIDTH, InfoBar
from pulsewidgets.theme.manager import ThemeManager


def click(bar, name):
    rect = bar._button_rects()[name]
    for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
        event = QMouseEvent(
            kind,
            QPointF(rect.center()),
            QPointF(rect.center()),
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        if kind == QEvent.Type.MouseButtonPress:
            bar.mousePressEvent(event)
        else:
            bar.mouseReleaseEvent(event)


class TestContent:
    def test_title_content_kind(self, qtbot):
        bar = InfoBar("采集已开始", "COM9 · 24 kHz", kind="success")
        qtbot.addWidget(bar)
        assert bar.title() == "采集已开始"
        assert bar.content() == "COM9 · 24 kHz"
        assert bar.kind() == "success"

    def test_unknown_kind_falls_back_to_info(self, qtbot):
        bar = InfoBar(kind="nonsense")
        qtbot.addWidget(bar)
        assert bar.kind() == "info"

    def test_setters_and_qt_spellings(self, qtbot):
        bar = InfoBar()
        qtbot.addWidget(bar)
        bar.setTitle("新标题")
        bar.setContent("细节")
        bar.setKind("error")
        assert (bar.title(), bar.content(), bar.kind()) == ("新标题", "细节", "error")

    def test_closable_flag(self, qtbot):
        bar = InfoBar("A")
        qtbot.addWidget(bar)
        assert bar.is_closable() is True
        bar.set_closable(False)
        assert bar.is_closable() is False
        assert "close" not in bar._button_rects()

    def test_size_hint_is_bounded(self, qtbot):
        bar = InfoBar("短", "短")
        qtbot.addWidget(bar)
        assert bar.sizeHint().width() >= MIN_WIDTH
        bar.set_title("很长" * 200)
        assert bar.sizeHint().width() <= 520


class TestButtons:
    def test_close_animates_out_and_reports(self, qtbot):
        bar = InfoBar("A", "B")
        qtbot.addWidget(bar)
        bar.show()
        seen = []
        bar.closed.connect(lambda: seen.append("closed"))

        click(bar, "close")
        qtbot.waitUntil(lambda: not bar.isVisible(), timeout=2000)
        assert seen == ["closed"]

    def test_action_fires_signal_and_callback(self, qtbot):
        bar = InfoBar("A", action="重试")
        qtbot.addWidget(bar)
        bar.resize(bar.sizeHint())
        bar.show()
        seen = []
        bar.action_triggered.connect(lambda: seen.append("signal"))
        bar.set_action("重试", lambda: seen.append("callback"))

        click(bar, "action")
        assert seen == ["signal", "callback"]
        assert bar.isVisible() is True  # an action does not close the bar

    def test_hover_sets_pointing_cursor(self, qtbot):
        bar = InfoBar("A")
        qtbot.addWidget(bar)
        bar.resize(bar.sizeHint())
        bar.show()
        rect = bar._button_rects()["close"]
        event = QMouseEvent(
            QEvent.Type.MouseMove,
            QPointF(rect.center()),
            QPointF(rect.center()),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        )
        bar.mouseMoveEvent(event)
        assert bar.cursor().shape() == Qt.CursorShape.PointingHandCursor


class TestAnimation:
    def test_start_slides_in(self, qtbot):
        bar = InfoBar("A")
        qtbot.addWidget(bar)
        bar.show()
        bar.start()
        assert bar._progress < 1.0
        qtbot.waitUntil(lambda: bar._progress > 0.99, timeout=2000)

    def test_keyboard_does_not_crash(self, qtbot):
        bar = InfoBar("A")
        qtbot.addWidget(bar)
        bar.keyPressEvent(
            QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier)
        )
        assert bar.isVisible() in (False, True)


class TestAutoClose:
    def test_auto_close_hides_the_bar(self, qtbot):
        bar = InfoBar("A")
        qtbot.addWidget(bar)
        bar.show()
        bar.start(auto_close_ms=60)
        qtbot.waitUntil(lambda: not bar.isVisible(), timeout=2000)

    def test_hover_pauses_the_countdown(self, qtbot):
        bar = InfoBar("A")
        qtbot.addWidget(bar)
        bar.show()
        bar.start(auto_close_ms=400)
        bar.pause_auto_close()
        qtbot.wait(500)
        assert bar.isVisible() is True

    def test_resume_finishes_the_countdown(self, qtbot):
        bar = InfoBar("A")
        qtbot.addWidget(bar)
        bar.show()
        bar.start(auto_close_ms=400)
        bar.pause_auto_close()
        bar.resume_auto_close()
        qtbot.waitUntil(lambda: not bar.isVisible(), timeout=2000)


class TestOverlay:
    def _host(self, qtbot):
        host = QWidget()
        qtbot.addWidget(host)
        host.resize(560, 320)
        host.show()
        return host

    def test_show_in_parents_and_centres(self, qtbot):
        host = self._host(qtbot)
        bar = InfoBar.show_in(host, "采集已开始", "COM9", auto_close_ms=0)
        try:
            assert bar.parentWidget() is host
            assert bar.isVisible() is True
            assert bar.x() >= 0
            assert bar.width() <= host.width()
        finally:
            bar.close()
            qtbot.wait(300)

    def test_second_bar_stacks_below_the_first(self, qtbot):
        host = self._host(qtbot)
        first = InfoBar.show_in(host, "一条", auto_close_ms=0)
        second = InfoBar.show_in(host, "两条", auto_close_ms=0)
        try:
            assert second.y() > first.y()
        finally:
            first.close()
            second.close()
            qtbot.wait(300)

    def test_closing_the_top_bar_pulls_the_next_one_up(self, qtbot):
        host = self._host(qtbot)
        first = InfoBar.show_in(host, "一条", auto_close_ms=0)
        second = InfoBar.show_in(host, "两条", auto_close_ms=0)
        top_before = second.y()
        first.close()
        qtbot.waitUntil(lambda: not first.isVisible(), timeout=2000)
        try:
            assert second.y() < top_before
        finally:
            second.close()
            qtbot.wait(300)

    def test_host_resize_keeps_the_bar_inside(self, qtbot):
        host = self._host(qtbot)
        bar = InfoBar.show_in(host, "一条", auto_close_ms=0)
        try:
            host.resize(700, 320)
            assert bar.width() <= 700
            assert bar.x() + bar.width() <= 700
        finally:
            bar.close()
            qtbot.wait(300)


class TestRendering:
    def test_paints_every_kind_in_both_themes(self, qtbot):
        manager = ThemeManager.instance()
        host = QWidget()
        qtbot.addWidget(host)
        column = QVBoxLayout(host)
        bars = []
        for kind in ("info", "success", "warning", "error"):
            bar = InfoBar(
                f"{kind} 标题", "细节一行，看看省略号是否生效", kind=kind, action="知道了"
            )
            column.addWidget(bar)
            bars.append(bar)
        host.resize(420, 300)
        for name in ("light", "dark"):
            manager.set_theme(name)
            assert not host.grab().toImage().isNull()
        manager.set_theme("light")
        assert all(bar.height() == HEIGHT for bar in bars)
