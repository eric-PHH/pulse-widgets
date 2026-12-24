import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QWidget

from pulsewidgets.controls.menu import Menu, MenuItem
from pulsewidgets.theme.manager import ThemeManager


def click(menu, position):
    event = QMouseEvent(
        QMouseEvent.Type.MouseButtonRelease,
        QPointF(position),
        QPointF(position),
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    menu.mouseReleaseEvent(event)


def press(menu, key):
    menu.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier))


class TestItems:
    def test_add_and_count(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("新建")
        menu.add_item("打开")
        assert menu.count() == 2
        assert [item.text for item in menu.items()] == ["新建", "打开"]

    def test_add_action_spelling(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        item = menu.addAction("保存")
        assert isinstance(item, MenuItem)
        assert menu.find_text("保存") == 0

    def test_insert_and_remove(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("A")
        menu.add_item("B")
        menu.insert_item(1, MenuItem(text="X"))
        assert [item.text for item in menu.items()] == ["A", "X", "B"]
        menu.remove_item(menu.item_at(1))
        assert [item.text for item in menu.items()] == ["A", "B"]

    def test_separator_is_a_row(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("A")
        menu.add_separator()
        menu.add_item("B")
        assert menu.count() == 3
        assert menu.item_at(1).separator is True
        assert menu.find_text("") == -1

    def test_only_separators_counts_as_empty(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_separator()
        assert menu.is_empty() is True
        menu.add_item("A")
        assert menu.is_empty() is False

    def test_add_menu_returns_child(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        child = menu.add_menu("导出")
        assert isinstance(child, Menu)
        assert child.parent() is menu
        assert menu.item_at(0).submenu is child
        assert menu.item_at(0).has_submenu is True

    def test_clear_removes_everything(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("A")
        menu.add_menu("B")
        menu.clear()
        assert menu.count() == 0
        assert menu.is_empty() is True

    def test_item_at_out_of_range(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        assert menu.item_at(3) is None
        assert menu.find_text("nope") == -1


class TestActivation:
    def test_triggered_with_callback_and_result(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        seen = []
        item = menu.add_item("A", data=42, callback=lambda: seen.append("cb"))
        menu.triggered.connect(seen.append)

        menu.activate(0)
        assert seen[0] is item
        assert seen[1] == "cb"
        assert menu.result() is item
        assert menu.isVisible() is False

    def test_checkable_toggles_and_reports(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        states = []
        item = menu.add_check_item("显示网格", checked=True)
        menu.toggled.connect(lambda _item, checked: states.append(checked))

        menu.activate(0)
        assert item.checked is False
        menu.activate(0)
        assert item.checked is True
        assert states == [False, True]

    def test_plain_item_ignores_toggle(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        states = []
        menu.toggled.connect(lambda _item, checked: states.append(checked))
        menu.add_item("A")
        menu.activate(0)
        assert states == []

    def test_disabled_item_does_nothing(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        seen = []
        menu.triggered.connect(seen.append)
        menu.add_item("A", enabled=False)
        menu.activate(0)
        assert seen == []
        assert menu.result() is None

    def test_separator_does_nothing(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        seen = []
        menu.triggered.connect(seen.append)
        menu.add_separator()
        menu.activate(0)
        assert seen == []

    def test_submenu_item_opens_instead_of_triggering(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        seen = []
        menu.triggered.connect(seen.append)
        child = menu.add_menu("导出")
        child.add_item("CSV")

        menu.popup(QPoint(0, 0))
        menu.activate(0)
        assert seen == []
        assert menu.isVisible() is True
        assert child.isVisible() is True
        menu.close()

    def test_clicking_a_row_activates_it(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("A")
        item = menu.add_item("B")
        menu.popup(QPoint(0, 0))
        click(menu, menu.row_rect(1).center().toPoint())
        assert menu.result() is item
        menu.close()


class TestKeyboard:
    def _menu(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("A")
        menu.add_separator()
        menu.add_item("B", enabled=False)
        menu.add_item("C")
        return menu

    def test_down_skips_separators_and_disabled_rows(self, qtbot):
        menu = self._menu(qtbot)
        press(menu, Qt.Key.Key_Down)
        assert menu._hover == 0
        press(menu, Qt.Key.Key_Down)
        assert menu._hover == 3  # separator and the disabled row are skipped

    def test_up_wraps(self, qtbot):
        menu = self._menu(qtbot)
        press(menu, Qt.Key.Key_Up)
        assert menu._hover == 3
        press(menu, Qt.Key.Key_Up)
        assert menu._hover == 0

    def test_enter_activates(self, qtbot):
        menu = self._menu(qtbot)
        press(menu, Qt.Key.Key_Down)
        press(menu, Qt.Key.Key_Return)
        assert menu.result() is menu.item_at(0)

    def test_right_opens_the_submenu(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        child = menu.add_menu("导出")
        press(menu, Qt.Key.Key_Down)
        press(menu, Qt.Key.Key_Right)
        assert child.isVisible() is True
        menu.close()

    def test_escape_and_left_close(self, qtbot):
        menu = self._menu(qtbot)
        menu.popup(QPoint(0, 0))
        press(menu, Qt.Key.Key_Escape)
        assert menu.isVisible() is False

        menu.popup(QPoint(0, 0))
        press(menu, Qt.Key.Key_Left)
        assert menu.isVisible() is False

    def test_home_and_end(self, qtbot):
        menu = self._menu(qtbot)
        press(menu, Qt.Key.Key_End)
        assert menu._hover == 3
        press(menu, Qt.Key.Key_Home)
        assert menu._hover == 0


class TestGeometry:
    def test_width_follows_the_longest_label(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("打开")
        narrow = menu.content_width()
        menu.add_item("导出为 Comma Separated Values 文件，并保留全部表头")
        assert menu.content_width() > narrow

    def test_height_sums_rows(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("A")
        one = menu.content_height()
        menu.add_item("B")
        assert menu.content_height() > one
        assert menu.sizeHint().width() > 0

    def test_row_rects_are_stacked(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("A")
        menu.add_item("B")
        first = menu.row_rect(0)
        second = menu.row_rect(1)
        assert second.top() >= first.bottom() - 0.5
        assert first.height() > 0

    def test_index_at_respects_scroll(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        for index in range(6):
            menu.add_item(f"row {index}")
        menu.popup(QPoint(0, 0))
        probe = menu.row_rect(2).center().toPoint()
        assert menu._index_at(probe) == 2
        menu.close()

    def test_clamp_keeps_the_menu_on_screen(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("A")
        menu.resize(menu.sizeHint())
        clamped = menu._clamp(QPoint(10_000, 10_000))
        assert clamped.x() < 10_000
        assert clamped.y() < 10_000


class TestPopupLifecycle:
    def test_empty_menu_does_not_show(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        menu.popup(QPoint(0, 0))
        assert menu.isVisible() is False

    def test_about_to_show_can_rebuild(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)

        def rebuild():
            menu.clear()
            menu.add_item("动态项")

        menu.aboutToShow.connect(rebuild)
        menu.popup(QPoint(0, 0))
        assert [item.text for item in menu.items()] == ["动态项"]
        menu.close()

    def test_closing_the_parent_closes_the_submenu(self, qtbot):
        menu = Menu()
        qtbot.addWidget(menu)
        child = menu.add_menu("导出")
        child.add_item("CSV")
        menu.popup(QPoint(0, 0))
        menu.activate(0)
        assert child.isVisible() is True
        menu.close()
        assert child.isVisible() is False

    def test_popup_at_widget_hangs_below(self, qtbot):
        host = QWidget()
        qtbot.addWidget(host)
        host.resize(80, 30)
        host.show()
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("A")
        menu.popup_at_widget(host)
        assert menu.isVisible() is True
        assert menu.pos().y() >= host.mapToGlobal(QPoint(0, 0)).y()
        menu.close()


class TestRendering:
    @pytest.mark.parametrize("theme", ["light", "dark"])
    def test_paints_in_both_themes(self, qtbot, theme):
        manager = ThemeManager.instance()
        manager.set_theme(theme)
        menu = Menu()
        qtbot.addWidget(menu)
        menu.add_item("新建窗口", shortcut="Ctrl+N")
        menu.add_check_item("显示网格", checked=True)
        menu.add_separator()
        menu.add_item("已禁用", enabled=False)
        menu.add_menu("导出")
        menu.resize(menu.sizeHint())
        assert not menu.grab().toImage().isNull()
        manager.set_theme("light")
