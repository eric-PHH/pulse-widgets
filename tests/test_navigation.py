from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QIcon, QImage, QKeyEvent, QMouseEvent, QPainter
from PySide6.QtWidgets import QWidget

from pulsewidgets.controls.navigation import (
    ITEM_HEIGHT,
    SECTION_HEIGHT,
    NavigationSidebar,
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
    widget.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, code, Qt.KeyboardModifier.NoModifier))


def make_panel(qtbot, **kwargs):
    panel = NavigationSidebar(**kwargs)
    qtbot.addWidget(panel)
    panel.add_section("采集")
    panel.add_item("监控看板")
    panel.add_item("实时折线图")
    panel.add_item("告警记录", badge="3")
    panel.add_section("配置")
    panel.add_item("通道设置")
    panel.add_item("标定记录", enabled=False)
    panel.set_current_row(1, animate=False)
    return panel


class TestStructure:
    def test_rows_and_sections(self, qtbot):
        panel = make_panel(qtbot)
        assert panel.count() == 7
        assert panel.is_section(0)
        assert not panel.is_section(1)
        assert panel.row_text(2) == "实时折线图"
        assert panel.row(99) is None

    def test_add_item_returns_the_row(self, qtbot):
        panel = NavigationSidebar()
        qtbot.addWidget(panel)
        assert panel.add_section("组") == 0
        assert panel.add_item("项") == 1

    def test_clear(self, qtbot):
        panel = make_panel(qtbot)
        panel.clear()
        assert panel.count() == 0
        assert panel.current_row() == -1

    def test_text_badge_and_enabled(self, qtbot):
        panel = make_panel(qtbot)
        panel.set_row_text(1, "看板")
        panel.set_badge(2, "12")
        panel.set_row_enabled(2, False)
        assert panel.row_text(1) == "看板"
        assert panel.row(2).badge == "12"
        assert panel.row(2).enabled is False


class TestSelection:
    def test_set_current_row_emits_once(self, qtbot):
        panel = make_panel(qtbot)
        seen = []
        panel.currentChanged.connect(seen.append)
        panel.set_current_row(2)
        panel.set_current_row(2)
        assert seen == [2]
        assert panel.current_row() == 2

    def test_sections_are_not_selectable(self, qtbot):
        panel = make_panel(qtbot)
        panel.set_current_row(0)
        assert panel.current_row() == 1

    def test_disabled_rows_are_not_selectable(self, qtbot):
        panel = make_panel(qtbot)
        panel.set_current_row(6)
        assert panel.current_row() == 1

    def test_steps_skip_sections_and_disabled(self, qtbot):
        panel = make_panel(qtbot)
        panel.set_current_row(1, animate=False)
        panel.select_next()
        assert panel.current_row() == 2
        panel.select_next()
        assert panel.current_row() == 3        # section row skipped
        panel.select_previous()
        assert panel.current_row() == 2

    def test_edge_jumps(self, qtbot):
        panel = make_panel(qtbot)
        panel.keyPressEvent(
            QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_End, Qt.KeyboardModifier.NoModifier)
        )
        assert panel.current_row() == 5
        key(panel, Qt.Key.Key_Home)
        assert panel.current_row() == 1

    def test_current_data(self, qtbot):
        panel = NavigationSidebar()
        qtbot.addWidget(panel)
        panel.add_item("A", data={"key": "a"})
        panel.set_current_row(0)
        assert panel.current_data() == {"key": "a"}


class TestFolding:
    def test_folding_hides_the_items_below(self, qtbot):
        panel = make_panel(qtbot)
        panel.set_section_folded(0, True)
        assert panel._visible_items() == [5, 6]
        assert panel.content_height() == 2 * SECTION_HEIGHT + 2 * ITEM_HEIGHT + 12

    def test_toggle_emits(self, qtbot):
        panel = make_panel(qtbot)
        seen = []
        panel.sectionToggled.connect(lambda row, folded: seen.append((row, folded)))
        panel.toggle_section(4)          # "配置"
        panel.toggle_section(4)
        assert seen == [(4, True), (4, False)]

    def test_non_foldable_section_ignores_the_toggle(self, qtbot):
        panel = NavigationSidebar()
        qtbot.addWidget(panel)
        row = panel.add_section("固定", foldable=False)
        panel.add_item("A")
        panel.toggle_section(row)
        assert panel.is_section_folded(row) is False
        assert panel._visible_items() == [1]

    def test_folded_selection_keeps_its_index(self, qtbot):
        panel = make_panel(qtbot)
        panel.set_current_row(3, animate=False)
        panel.set_section_folded(0, True)
        assert panel.current_row() == 3
        assert panel._current_highlight()[1] == 0.0   # highlight gone, not misplaced

    def test_selecting_a_hidden_row_opens_its_section(self, qtbot):
        panel = make_panel(qtbot)
        panel.set_section_folded(0, True)
        panel.set_current_row(1, animate=False)
        assert panel.is_section_folded(0) is False
        assert panel.current_row() == 1


class TestGeometry:
    def test_size_hint_follows_the_rows(self, qtbot):
        panel = make_panel(qtbot)
        expected = 12 + 2 * SECTION_HEIGHT + 5 * ITEM_HEIGHT
        assert panel.sizeHint().height() == expected

    def test_rows_stack_without_gaps(self, qtbot):
        panel = make_panel(qtbot)
        first = panel._row_rect(0)
        second = panel._row_rect(1)
        assert first.top() == 6
        assert second.top() == first.bottom()

    def test_hidden_rows_take_no_space(self, qtbot):
        panel = make_panel(qtbot)
        before = panel._row_rect(5).top()
        panel.set_section_folded(0, True)
        assert panel._row_rect(5).top() < before

    def test_row_at(self, qtbot):
        panel = make_panel(qtbot)
        assert panel._row_at(panel._row_rect(2).center()) == 2
        assert panel._row_at(QPointF(2, 2)) == -1


class TestInteraction:
    def test_clicking_an_item_selects_and_activates(self, qtbot):
        panel = make_panel(qtbot)
        seen = []
        panel.itemActivated.connect(seen.append)
        click(panel, panel._row_rect(3).center())
        assert panel.current_row() == 3
        assert seen == [3]

    def test_clicking_the_current_item_still_activates(self, qtbot):
        panel = make_panel(qtbot)
        seen = []
        panel.itemActivated.connect(seen.append)
        click(panel, panel._row_rect(1).center())
        assert seen == [1]

    def test_clicking_a_section_folds_it(self, qtbot):
        panel = make_panel(qtbot)
        click(panel, panel._row_rect(0).center())
        assert panel.is_section_folded(0) is True

    def test_clicking_a_disabled_item_does_nothing(self, qtbot):
        panel = make_panel(qtbot)
        seen = []
        panel.itemActivated.connect(seen.append)
        click(panel, panel._row_rect(6).center())
        assert panel.current_row() == 1
        assert seen == []

    def test_arrow_keys_fold_and_unfold(self, qtbot):
        panel = make_panel(qtbot)
        key(panel, Qt.Key.Key_Left)
        assert panel.is_section_folded(0) is True
        key(panel, Qt.Key.Key_Right)
        assert panel.is_section_folded(0) is False

    def test_enter_activates_the_current_row(self, qtbot):
        panel = make_panel(qtbot)
        seen = []
        panel.itemActivated.connect(seen.append)
        key(panel, Qt.Key.Key_Return)
        assert seen == [1]

    def test_highlight_animates(self, qtbot):
        panel = make_panel(qtbot)
        panel.set_current_row(3)
        assert panel._anim.state() == panel._anim.State.Running
        assert panel._progress < 1.0
        panel._anim.setCurrentTime(panel._anim.duration())
        assert panel._progress == 1.0
        assert abs(panel._current_highlight()[0] - panel._row_rect(3).top()) < 1.0


class TestRendering:
    def test_painting_never_raises(self, qtbot):
        panel = make_panel(qtbot)
        panel.set_badge(1, "9")
        for surface in ("bg", "card", "#123456"):
            panel.set_surface(surface)
            for theme in ("light", "dark"):
                ThemeManager.instance().set_theme(theme)
                image = QImage(panel.size(), QImage.Format.Format_ARGB32)
                image.fill(0)
                painter = QPainter(image)
                panel.paint_control(painter, QRectF(panel.rect()))
                painter.end()
                assert image.pixelColor(4, 4).alpha() == 255

    def test_surface_none_leaves_the_parent_showing(self, qtbot):
        panel = NavigationSidebar(surface="none")
        qtbot.addWidget(panel)
        panel.add_item("A")
        panel.set_current_row(0, animate=False)
        image = QImage(panel.size(), QImage.Format.Format_ARGB32)
        image.fill(0)
        painter = QPainter(image)
        panel.paint_control(painter, QRectF(panel.rect()))
        painter.end()
        corner = image.pixelColor(panel.width() - 3, panel.height() - 3)
        assert corner.alpha() == 0

    def test_surface_defaults_and_accessor(self, qtbot):
        panel = NavigationSidebar(surface="card")
        qtbot.addWidget(panel)
        assert panel.surface() == "card"
        panel.set_surface("bg")
        assert panel.surface() == "bg"

    def test_icon_items_paint(self, qtbot):
        panel = NavigationSidebar()
        qtbot.addWidget(panel)
        panel.add_item("带图标", icon=QIcon())
        panel.add_item("无图标")
        panel.set_current_row(0, animate=False)
        image = QImage(panel.size(), QImage.Format.Format_ARGB32)
        image.fill(0)
        painter = QPainter(image)
        panel.paint_control(painter, QRectF(panel.rect()))
        painter.end()
        assert not image.isNull()

    def test_parent_child_setup(self, qtbot):
        host = QWidget()
        qtbot.addWidget(host)
        panel = NavigationSidebar(host)
        panel.add_item("A")
        assert panel.parent() is host
        assert panel.current_row() == -1
