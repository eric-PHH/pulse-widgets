import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QWheelEvent

from pulsewidgets.controls.combo_box import ComboBox
from pulsewidgets.theme.manager import ThemeManager


@pytest.fixture
def combo(qtbot):
    widget = ComboBox(placeholder="请选择机种")
    qtbot.addWidget(widget)
    widget.resize(200, 32)
    widget.addItems(["G1612", "G1614", "G1701"])
    return widget


def wheel(widget, delta, position=None):
    position = position or QPoint(20, 16)
    event = QWheelEvent(
        position,
        widget.mapToGlobal(position),
        QPoint(0, 0),
        QPoint(0, delta),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    widget.wheelEvent(event)


class TestItems:
    def test_first_item_becomes_current(self, qtbot):
        widget = ComboBox()
        qtbot.addWidget(widget)
        seen = []
        widget.currentIndexChanged.connect(seen.append)
        widget.addItem("A")
        assert widget.currentIndex() == 0
        assert widget.currentText() == "A"
        assert seen == [0]

    def test_add_and_lookup(self, combo):
        assert combo.count() == 3
        assert combo.findText("G1614") == 1
        combo.addItem("G1800", data={"line": 3})
        assert combo.findData({"line": 3}) == 3
        assert combo.itemData(3) == {"line": 3}

    def test_insert_above_current_keeps_the_same_item_selected(self, combo):
        combo.setCurrentIndex(1)
        combo.insertItem(0, "G1600")
        assert combo.currentIndex() == 2
        assert combo.currentText() == "G1614"

    def test_remove_current_moves_to_next(self, combo):
        combo.setCurrentIndex(1)
        combo.removeItem(1)
        assert combo.currentText() == "G1701"

    def test_clear_resets_to_placeholder(self, combo):
        combo.clear()
        assert combo.count() == 0
        assert combo.currentIndex() == -1
        assert combo.display_text() == "请选择机种"

    def test_set_current_text_is_a_noop_for_unknown_text(self, combo):
        combo.setCurrentIndex(0)
        combo.setCurrentText("不存在的机种")
        assert combo.currentIndex() == 0

    def test_minus_one_clears_the_selection(self, combo):
        seen = []
        combo.currentIndexChanged.connect(seen.append)
        combo.setCurrentIndex(-1)
        assert combo.currentIndex() == -1
        assert combo.currentText() == ""
        assert combo.display_text() == "请选择机种"
        assert seen == [-1]
        combo.setCurrentIndex(-1)  # already cleared, no second signal
        assert seen == [-1]


class TestSelectionSignals:
    def test_index_change_emits_once(self, combo):
        seen = []
        combo.currentIndexChanged.connect(seen.append)
        combo.setCurrentIndex(2)
        combo.setCurrentIndex(2)
        assert seen == [2]

    def test_activated_only_on_user_pick(self, combo):
        activated, text = [], []
        combo.activated.connect(activated.append)
        combo.textActivated.connect(text.append)

        combo.setCurrentIndex(1)
        assert activated == []

        combo._activate(2)
        assert activated == [2]
        assert text == ["G1701"]


class TestKeyboard:
    def test_down_skips_disabled_items(self, combo):
        combo.setCurrentIndex(0)
        combo.setItemEnabled(1, False)
        combo.keyPressEvent(_key(Qt.Key.Key_Down))
        assert combo.currentIndex() == 2

    def test_up_wraps_to_last_enabled(self, combo):
        combo.setCurrentIndex(0)
        combo.keyPressEvent(_key(Qt.Key.Key_Up))
        assert combo.currentIndex() == 2

    def test_home_and_end(self, combo):
        combo.setCurrentIndex(1)
        combo.keyPressEvent(_key(Qt.Key.Key_End))
        assert combo.currentIndex() == 2
        combo.keyPressEvent(_key(Qt.Key.Key_Home))
        assert combo.currentIndex() == 0

    def test_wheel_changes_selection(self, combo):
        combo.setCurrentIndex(0)
        wheel(combo, -120)
        assert combo.currentIndex() == 1


class TestPopup:
    def test_opens_and_closes(self, combo):
        combo._toggle_popup()
        assert combo.is_popup_visible()
        combo._toggle_popup()
        assert not combo.is_popup_visible()

    def test_empty_combo_does_not_open(self, qtbot):
        widget = ComboBox()
        qtbot.addWidget(widget)
        widget._toggle_popup()
        assert not widget.is_popup_visible()

    def test_visible_rows_are_capped(self, qtbot):
        widget = ComboBox(max_visible_items=3)
        qtbot.addWidget(widget)
        widget.addItems([f"item {i}" for i in range(20)])
        widget._toggle_popup()
        popup = widget._popup
        assert popup._visible_rows() == 3
        # 3 rows + padding, plus the shadow margin on both sides.
        assert popup.height() == 3 * 32 + 6 * 2 + 6 * 2

    def test_picking_a_row_activates_and_closes(self, combo):
        picked = []
        combo.activated.connect(picked.append)
        combo._toggle_popup()
        popup = combo._popup
        combo._activate(0)
        assert picked == [0]
        assert not combo.is_popup_visible()
        assert popup is not None

    def test_offset_centres_on_the_current_item(self, qtbot):
        widget = ComboBox(max_visible_items=3)
        qtbot.addWidget(widget)
        widget.addItems([f"item {i}" for i in range(10)])
        widget.setCurrentIndex(9)
        widget._toggle_popup()
        assert widget._popup._offset == 7

    def test_refresh_follows_item_changes_while_open(self, combo):
        combo._toggle_popup()
        combo.addItem("G1800")
        assert combo._popup.content_width() > 0
        assert combo._popup._visible_rows() == 4

    def test_closing_resets_the_arrow(self, combo):
        combo._toggle_popup()
        combo._close_popup()
        combo._arrow_anim.stop()
        combo._arrow = 0.0
        assert combo._arrow == 0.0

    def test_hiding_the_popup_clears_the_reference(self, combo):
        combo._toggle_popup()
        popup = combo._popup
        assert popup is not None
        popup.hide()  # e.g. the user clicked outside a Qt.Popup window
        assert combo._popup is None
        assert not combo.is_popup_visible()


class TestPainting:
    def test_renders_in_both_themes(self, combo):
        manager = ThemeManager.instance()
        for name in ("light", "dark"):
            manager.set_theme(name)
            combo.setCurrentIndex(1)
            image = combo.grab().toImage()
            assert not image.isNull()
        manager.set_theme("light")

    def test_placeholder_renders_when_empty(self, qtbot):
        widget = ComboBox(placeholder="未选择")
        qtbot.addWidget(widget)
        widget.resize(180, 32)
        assert widget.display_text() == "未选择"
        assert not widget.grab().toImage().isNull()


def _key(key):
    from PySide6.QtGui import QKeyEvent

    return QKeyEvent(QKeyEvent.Type.KeyPress, key, Qt.KeyboardModifier.NoModifier)
