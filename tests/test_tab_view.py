from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QKeyEvent, QMouseEvent, QPainter, QWheelEvent
from PySide6.QtWidgets import QLabel, QWidget

from pulsewidgets.controls.tab_view import (
    CLOSE_W,
    TAB_GAP,
    TAB_HEIGHT,
    TabView,
)
from pulsewidgets.theme.manager import ThemeManager


def click(widget, point, button=Qt.MouseButton.LeftButton):
    for kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease):
        event = QMouseEvent(
            kind,
            QPointF(point),
            QPointF(point),
            button,
            button,
            Qt.KeyboardModifier.NoModifier,
        )
        if kind == QEvent.Type.MouseButtonPress:
            widget.mousePressEvent(event)
        else:
            widget.mouseReleaseEvent(event)


def key(widget, code):
    event = QKeyEvent(QEvent.Type.KeyPress, code, Qt.KeyboardModifier.NoModifier)
    widget.keyPressEvent(event)


def wheel(widget, delta):
    position = QPoint(20, 16)
    event = QWheelEvent(
        position,
        widget.mapToGlobal(position),
        QPoint(0, -delta),
        QPoint(0, delta),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    widget.wheelEvent(event)


def make_pages(count):
    return [QLabel(f"page {index}") for index in range(count)]


def make_view(qtbot, count=3, width=520, **kwargs):
    view = TabView(**kwargs)
    qtbot.addWidget(view)
    view.resize(width, 220)
    for index, page in enumerate(make_pages(count)):
        view.add_tab(f"页签 {index}", page)
    view.show()
    return view


class TestStructure:
    def test_first_tab_becomes_current(self, qtbot):
        view = TabView()
        qtbot.addWidget(view)
        seen = []
        view.currentChanged.connect(seen.append)
        page = QWidget()
        index = view.add_tab("第一个", page)
        assert index == 0
        assert view.count() == 1
        assert view.current_index() == 0
        assert view.current_widget() is page
        assert seen == [0]

    def test_pages_land_in_the_stack(self, qtbot):
        view = make_view(qtbot)
        assert [view.widget(i).text() for i in range(3)] == ["page 0", "page 1", "page 2"]
        assert view.index_of(view.widget(2)) == 2
        assert view.index_of(QWidget()) == -1

    def test_insert_keeps_the_same_page_current(self, qtbot):
        view = make_view(qtbot)
        view.set_current_index(1)
        current = view.current_widget()
        view.insert_tab(0, "插队", QLabel("new"))
        assert view.count() == 4
        assert view.current_index() == 2
        assert view.current_widget() is current

    def test_missing_widget_gets_an_empty_page(self, qtbot):
        view = TabView()
        qtbot.addWidget(view)
        view.add_tab("自动")
        assert isinstance(view.widget(0), QWidget)

    def test_qt_spellings(self, qtbot):
        view = TabView()
        qtbot.addWidget(view)
        view.addTab("A", QLabel("a"))
        view.setTabText(0, "B")
        assert view.tabText(0) == "B"
        view.insertTab(1, "C", QLabel("c"))
        view.setCurrentIndex(1)
        assert view.currentIndex() == 1
        assert view.count() == 2
        view.setDocumentMode(True)
        assert view.documentMode() is True


class TestSelection:
    def test_set_current_index_emits_once(self, qtbot):
        view = make_view(qtbot)
        seen = []
        view.currentChanged.connect(seen.append)
        view.set_current_index(2)
        view.set_current_index(2)
        assert seen == [2]
        assert view.current_widget().text() == "page 2"

    def test_index_out_of_range_is_ignored(self, qtbot):
        view = make_view(qtbot)
        view.set_current_index(9)
        assert view.current_index() == 0

    def test_disabled_tab_cannot_be_selected(self, qtbot):
        view = make_view(qtbot)
        view.set_tab_enabled(1, False)
        view.set_current_index(1)
        assert view.current_index() == 0
        assert view.is_tab_enabled(1) is False

    def test_next_and_previous_skip_disabled(self, qtbot):
        view = make_view(qtbot, count=4)
        view.set_tab_enabled(1, False)
        view.activate_next()
        assert view.current_index() == 2
        view.activate_previous()
        assert view.current_index() == 0

    def test_set_current_widget(self, qtbot):
        view = make_view(qtbot)
        view.set_current_widget(view.widget(2))
        assert view.current_index() == 2


class TestRemoval:
    def test_remove_before_current_shifts_the_index(self, qtbot):
        view = make_view(qtbot)
        view.set_current_index(2)
        current = view.current_widget()
        view.remove_tab(0)
        assert view.count() == 2
        assert view.current_index() == 1
        assert view.current_widget() is current

    def test_remove_current_falls_to_the_next_one(self, qtbot):
        view = make_view(qtbot)
        view.set_current_index(1)
        seen = []
        view.currentChanged.connect(seen.append)
        view.remove_tab(1)
        assert view.current_index() == 1
        assert view.current_widget().text() == "page 2"
        assert seen == [1]

    def test_remove_last_current_clamps(self, qtbot):
        view = make_view(qtbot)
        view.set_current_index(2)
        view.remove_tab(2)
        assert view.current_index() == 1

    def test_remove_everything_resets(self, qtbot):
        view = make_view(qtbot, count=2)
        seen = []
        view.currentChanged.connect(seen.append)
        view.clear()
        assert view.count() == 0
        assert view.current_index() == -1
        assert seen[-1] == -1
        assert view.widget(0) is None

    def test_bad_index_is_a_noop(self, qtbot):
        view = make_view(qtbot)
        view.remove_tab(7)
        assert view.count() == 3


class TestGeometry:
    def test_tab_rects_advance_left_to_right(self, qtbot):
        view = make_view(qtbot)
        rects = view._strip.tab_rects()
        assert len(rects) == 3
        assert rects[0].left() == TAB_GAP
        assert rects[1].left() == rects[0].right() + TAB_GAP
        assert all(rect.height() == TAB_HEIGHT for rect in rects)

    def test_longer_text_is_a_wider_tab(self, qtbot):
        view = TabView()
        qtbot.addWidget(view)
        view.resize(400, 200)
        view.add_tab("短", QLabel())
        view.add_tab("一个明显更长的页签标题", QLabel())
        widths = [view._strip.tab_width(0), view._strip.tab_width(1)]
        assert widths[1] > widths[0]

    def test_document_mode_shares_the_width(self, qtbot):
        view = make_view(qtbot, count=3, width=600, document_mode=True)
        widths = [view._strip.tab_width(index) for index in range(3)]
        assert len(set(round(width, 3) for width in widths)) == 1
        assert abs(sum(widths) + TAB_GAP * 4 - 600) < 3

    def test_index_at_and_close_hit(self, qtbot):
        view = make_view(qtbot, closable=True)
        rect = view._strip.tab_rects()[1]
        assert view._strip.index_at(rect.center()) == 1
        assert view._strip.index_at(QPointF(5, 5)) == 0
        view._strip._hover = 1
        assert view._strip.close_hit(view._strip.close_rect(1).center()) == 1
        # A quiet strip draws no close button, so there is nothing to hit.
        view._strip._hover = -1
        assert view._strip.close_hit(view._strip.close_rect(1).center()) == -1

    def test_close_button_only_shows_for_active_or_hovered(self, qtbot):
        view = make_view(qtbot, count=3, closable=True)
        strip = view._strip
        assert strip._close_visible(0) is True    # active
        assert strip._close_visible(2) is False
        strip._hover = 2
        assert strip._close_visible(2) is True
        view.set_tabs_closable(False)
        assert strip._close_visible(0) is False

    def test_indicator_sits_under_the_current_tab(self, qtbot):
        view = make_view(qtbot)
        view.set_current_index(2, animate=False)
        rect = view._strip.tab_rects()[2]
        indicator = view._strip.current_indicator()
        assert rect.left() <= indicator.left() <= rect.right()
        assert indicator.left() >= rect.left() + 10

    def test_switching_animates_the_indicator(self, qtbot):
        view = make_view(qtbot)
        view.set_current_index(2)
        strip = view._strip
        assert strip._anim.state() == strip._anim.State.Running
        start = strip._progress
        assert start < 1.0
        strip._anim.setCurrentTime(strip._anim.duration())
        assert strip._progress == 1.0
        indicator = strip.current_indicator()
        target = strip.indicator_rect()
        assert abs(indicator.left() - target.left()) < 1.0

    def test_no_animation_flag_jumps(self, qtbot):
        view = make_view(qtbot)
        view.set_current_index(1, animate=False)
        assert view._strip._progress == 1.0
        assert view._strip._anim.state() != view._strip._anim.State.Running

    def test_close_width_is_reserved_only_when_closable(self, qtbot):
        view = make_view(qtbot, count=2)
        narrow = view._strip.tab_width(0)
        view.set_tabs_closable(True)
        assert view._strip.tab_width(0) == narrow + CLOSE_W


class TestOverflow:
    def test_wheel_scrolls_only_when_it_overflows(self, qtbot):
        view = make_view(qtbot, count=2, width=600)
        wheel(view._strip, -120)
        assert view._strip._offset == 0.0

    def test_wheel_scrolls_and_clamps(self, qtbot):
        view = TabView()
        qtbot.addWidget(view)
        view.resize(160, 200)
        for index in range(6):
            view.add_tab(f"很长的页签标题 {index}", QLabel())
        view.show()
        strip = view._strip
        assert strip.max_offset() > 0
        wheel(strip, -240)
        assert strip._offset > 0.0
        for _ in range(20):
            wheel(strip, -240)
        assert strip._offset == strip.max_offset()

    def test_selecting_a_hidden_tab_scrolls_it_into_view(self, qtbot):
        view = TabView()
        qtbot.addWidget(view)
        view.resize(160, 200)
        for index in range(6):
            view.add_tab(f"很长的页签标题 {index}", QLabel())
        view.show()
        view.set_current_index(5, animate=False)
        rect = view._strip.tab_rects()[5]
        assert rect.right() <= view._strip.width() + 0.5


class TestInteraction:
    def test_clicking_a_tab_selects_it(self, qtbot):
        view = make_view(qtbot)
        click(view._strip, view._strip.tab_rects()[2].center().toPoint())
        assert view.current_index() == 2

    def test_clicking_the_close_button_only_asks(self, qtbot):
        view = make_view(qtbot, count=2, closable=True)
        strip = view._strip
        strip._hover = 1
        asked = []
        view.tabCloseRequested.connect(asked.append)
        click(strip, strip.close_rect(1).center().toPoint())
        assert asked == [1]
        assert view.count() == 2   # the app decides
        assert view.current_index() == 0

    def test_middle_click_asks_to_close(self, qtbot):
        view = make_view(qtbot, count=3, closable=True)
        asked = []
        view.tabCloseRequested.connect(asked.append)
        point = view._strip.tab_rects()[2].center().toPoint()
        click(view._strip, point, Qt.MouseButton.MiddleButton)
        assert asked == [2]

    def test_middle_click_on_a_pinned_tab_does_nothing(self, qtbot):
        view = make_view(qtbot, count=2)
        asked = []
        view.tabCloseRequested.connect(asked.append)
        point = view._strip.tab_rects()[1].center().toPoint()
        click(view._strip, point, Qt.MouseButton.MiddleButton)
        assert asked == []

    def test_arrow_keys_walk_the_tabs(self, qtbot):
        view = make_view(qtbot, count=3)
        key(view._strip, Qt.Key.Key_Right)
        assert view.current_index() == 1
        key(view._strip, Qt.Key.Key_Left)
        assert view.current_index() == 0
        key(view._strip, Qt.Key.Key_End)
        assert view.current_index() == 2
        key(view._strip, Qt.Key.Key_Home)
        assert view.current_index() == 0

    def test_hover_and_cursor_follow_the_pointer(self, qtbot):
        view = make_view(qtbot)
        strip = view._strip
        rect = strip.tab_rects()[1]
        event = QMouseEvent(
            QEvent.Type.MouseMove,
            QPointF(rect.center()),
            QPointF(rect.center()),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        )
        strip.mouseMoveEvent(event)
        assert strip._hover == 1
        assert strip.cursor().shape() == Qt.CursorShape.PointingHandCursor


class TestRendering:
    def test_renders_in_both_themes(self, qtbot):
        view = make_view(qtbot, count=4, closable=True)
        manager = ThemeManager.instance()
        for theme in ("light", "dark"):
            manager.set_theme(theme)
            image = view.grab().toImage()
            assert not image.isNull()
            assert image.width() == view.width()
            assert image.height() == view.height()

    def test_painting_never_raises(self, qtbot):
        # Exceptions inside paintEvent are swallowed by Qt, so drive the painter
        # directly where a mistake would surface as a test failure.
        view = make_view(qtbot, count=3, closable=True)
        strip = view._strip
        strip._hover = 1
        strip._hover_close = 1
        for theme in ("light", "dark"):
            ThemeManager.instance().set_theme(theme)
            image = QImage(strip.size(), QImage.Format.Format_ARGB32)
            image.fill(0)
            painter = QPainter(image)
            strip.paint_control(painter, QRectF(strip.rect()))
            painter.end()
            assert image.pixelColor(strip.width() // 2, 12).alpha() > 0

    def test_tab_added_and_removed_signals(self, qtbot):
        view = TabView()
        qtbot.addWidget(view)
        added, removed = [], []
        view.tabAdded.connect(added.append)
        view.tabRemoved.connect(removed.append)
        view.add_tab("A")
        view.add_tab("B")
        view.remove_tab(0)
        assert added == [0, 1]
        assert removed == [0]
