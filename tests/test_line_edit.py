from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QLineEdit

from pulsewidgets.controls.line_edit import LineEdit, PasswordLineEdit, SearchLineEdit
from pulsewidgets.theme.manager import ThemeManager


def focus(widget, monkeypatch):
    """Pretend the field has keyboard focus (offscreen focus is unreliable)."""
    monkeypatch.setattr(widget, "hasFocus", lambda: True)
    widget._update_margins()


def click(widget, name):
    rect = widget._button_rects()[name]
    center = QPointF(rect.center())
    widget.mousePressEvent(_mouse_event(center))
    widget.mouseReleaseEvent(_mouse_event(center, release=True))


def _mouse_event(point, release=False):
    from PySide6.QtGui import QMouseEvent

    kind = QMouseEvent.Type.MouseButtonRelease if release else QMouseEvent.Type.MouseButtonPress
    return QMouseEvent(
        kind,
        point,
        point,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )


class TestEditing:
    def test_text_round_trip(self, qtbot):
        widget = LineEdit("G1612")
        qtbot.addWidget(widget)
        seen = []
        widget.textChanged.connect(seen.append)
        widget.setText("G1614")
        assert widget.text() == "G1614"
        assert seen == ["G1614"]

    def test_native_editing_is_untouched(self, qtbot):
        # The whole point of subclassing QLineEdit: caret, selection and undo.
        widget = LineEdit("abc")
        qtbot.addWidget(widget)
        widget.setCursorPosition(0)
        widget.insert("X")
        assert widget.text() == "Xabc"
        widget.undo()
        assert widget.text() == "abc"

    def test_placeholder(self, qtbot):
        widget = LineEdit(placeholder="请输入机种编号")
        qtbot.addWidget(widget)
        assert widget.placeholderText() == "请输入机种编号"


class TestFrame:
    def test_style_is_pinned_away_from_the_native_panel(self, qtbot):
        # The Windows 11 style paints a native EDIT background and ignores
        # QPalette.Base, punching a dark rectangle through the rounded frame.
        # One widget-local rule is what switches that panel off.
        widget = LineEdit()
        qtbot.addWidget(widget)
        assert "transparent" in widget.styleSheet()
        assert widget.textMargins().left() == LineEdit.PAD_X

    def test_border_colour_follows_state(self, qtbot, monkeypatch):
        widget = LineEdit()
        qtbot.addWidget(widget)
        palette = ThemeManager.instance().tokens.palette

        assert widget._border_color() == QColor(palette.border)

        focus(widget, monkeypatch)
        assert widget._border_color() == QColor(palette.accent)

        widget.set_error(True)
        assert widget._border_color() == QColor(palette.error)

        widget.set_error(False)
        widget.setEnabled(False)
        assert widget._error is False

    def test_error_state_round_trip(self, qtbot):
        widget = LineEdit()
        qtbot.addWidget(widget)
        assert widget.is_error() is False
        widget.set_error(True)
        assert widget.is_error() is True
        widget.set_error(False)
        assert widget.is_error() is False

    def test_renders_in_both_themes(self, qtbot):
        widget = LineEdit("G1612")
        qtbot.addWidget(widget)
        widget.resize(220, 32)
        manager = ThemeManager.instance()
        for name in ("light", "dark"):
            manager.set_theme(name)
            assert not widget.grab().toImage().isNull()
        manager.set_theme("light")


class TestClearButton:
    def test_hidden_without_focus(self, qtbot):
        widget = LineEdit("abc", clear_button=True)
        qtbot.addWidget(widget)
        assert widget._visible_buttons() == []

    def test_shown_when_focused_and_non_empty(self, qtbot, monkeypatch):
        widget = LineEdit("abc", clear_button=True)
        qtbot.addWidget(widget)
        focus(widget, monkeypatch)
        assert widget._visible_buttons() == ["clear"]
        widget.setText("")
        assert widget._visible_buttons() == []

    def test_clicking_it_clears(self, qtbot, monkeypatch):
        widget = LineEdit("abc", clear_button=True)
        qtbot.addWidget(widget)
        widget.resize(220, 32)
        focus(widget, monkeypatch)
        click(widget, "clear")
        assert widget.text() == ""

    def test_text_makes_room_for_the_button(self, qtbot, monkeypatch):
        widget = LineEdit("abc")
        qtbot.addWidget(widget)
        widget.resize(220, 32)
        before = widget.textMargins().right()
        widget.set_clear_button_enabled(True)
        focus(widget, monkeypatch)
        assert widget.textMargins().right() > before

    def test_qt_spelling_works(self, qtbot):
        widget = LineEdit()
        qtbot.addWidget(widget)
        widget.setClearButtonEnabled(True)
        assert widget.is_clear_button_enabled() is True


class TestPassword:
    def test_starts_masked(self, qtbot):
        widget = PasswordLineEdit("hunter2")
        qtbot.addWidget(widget)
        assert widget.echoMode() == QLineEdit.EchoMode.Password
        assert widget.is_password_visible() is False

    def test_reveal_keeps_the_caret(self, qtbot):
        widget = PasswordLineEdit("hunter2")
        qtbot.addWidget(widget)
        widget.setCursorPosition(3)
        widget.set_password_visible(True)
        assert widget.is_password_visible() is True
        assert widget.cursorPosition() == 3
        widget.set_password_visible(False)
        assert widget.echoMode() == QLineEdit.EchoMode.Password

    def test_eye_button_exists(self, qtbot, monkeypatch):
        widget = PasswordLineEdit("hunter2")
        qtbot.addWidget(widget)
        widget.resize(220, 32)
        focus(widget, monkeypatch)
        assert widget._visible_buttons() == ["eye"]

    def test_holding_the_eye_reveals_then_hides(self, qtbot, monkeypatch):
        widget = PasswordLineEdit("hunter2")
        qtbot.addWidget(widget)
        widget.resize(220, 32)
        focus(widget, monkeypatch)
        rect = widget._button_rects()["eye"]

        widget.mousePressEvent(_mouse_event(QPointF(rect.center())))
        assert widget.is_password_visible() is True

        widget.mouseReleaseEvent(_mouse_event(QPointF(rect.center())))
        assert widget.is_password_visible() is False


class TestSearch:
    def test_search_button_emits(self, qtbot, monkeypatch):
        widget = SearchLineEdit()
        qtbot.addWidget(widget)
        widget.resize(220, 32)
        focus(widget, monkeypatch)
        widget.setText("  G1612  ")
        seen = []
        widget.searched.connect(seen.append)
        click(widget, "search")
        assert seen == ["G1612"]

    def test_empty_search_emits_cleared(self, qtbot, monkeypatch):
        widget = SearchLineEdit()
        qtbot.addWidget(widget)
        widget.resize(220, 32)
        focus(widget, monkeypatch)
        seen = []
        widget.cleared.connect(lambda: seen.append("cleared"))
        click(widget, "search")
        assert seen == ["cleared"]

    def test_return_pressed_searches(self, qtbot, monkeypatch):
        widget = SearchLineEdit()
        qtbot.addWidget(widget)
        focus(widget, monkeypatch)
        widget.setText("G1614")
        seen = []
        widget.searched.connect(seen.append)
        widget.returnPressed.emit()
        assert seen == ["G1614"]

    def test_themed_rendering(self, qtbot):
        widget = SearchLineEdit()
        qtbot.addWidget(widget)
        widget.resize(220, 32)
        assert not widget.grab().toImage().isNull()
