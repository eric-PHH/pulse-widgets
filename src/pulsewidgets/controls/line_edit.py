"""Themed single-line editors.

The editing core stays native ``QLineEdit`` on purpose: reimplementing a text
field would lose IME composition (CJK input), the caret, selection, undo and
accessibility. What is replaced is the *chrome* — the frame, the focus ring,
the clear / reveal / search buttons and the placeholder colour, all painted
with the active theme tokens and none of it through a stylesheet.

Buttons are hit-tested inside the editor instead of being child widgets: a
child button steals focus, at which point the caret disappears and IME
composition breaks mid-word.
"""

from __future__ import annotations

import contextlib

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPalette, QPen
from PySide6.QtWidgets import QLineEdit

from ..core.paint import font_for, with_alpha
from ..theme.manager import ThemeManager
from ..theme.tokens import FontSpec

FIELD_FONT = FontSpec(10, 400)


class LineEdit(QLineEdit):
    """A text field with a painted frame, focus ring and optional clear button.

    Everything ``QLineEdit`` does keeps working: ``text`` / ``setText`` /
    ``textChanged`` / ``textEdited`` / ``returnPressed`` / validators / masks /
    ``setEchoMode``. On top of that:

    ``set_error()`` paints the frame in the error colour, and
    ``set_clear_button_enabled()`` shows an X while focused and non-empty.
    """

    HEIGHT = 32
    PAD_X = 10
    BUTTON = 22

    def __init__(
        self,
        text: str = "",
        parent=None,
        *,
        placeholder: str = "",
        clear_button: bool = False,
        error: bool = False,
    ) -> None:
        super().__init__(text, parent)
        self._manager = ThemeManager.instance()
        self._manager.themeChanged.connect(self._on_theme_changed)
        self._hover = False
        self._error = bool(error)
        self._clear_enabled = bool(clear_button)
        self._pressed_button: str | None = None
        self._extras: list[str] = []

        self.setFrame(False)
        self.setFixedHeight(self.HEIGHT)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setAttribute(Qt.WidgetAttribute.WA_MacShowFocusRect, False)
        self._pin_style()
        self.setFont(font_for(self.tokens, FIELD_FONT))
        if placeholder:
            self.setPlaceholderText(placeholder)
        self._apply_palette()
        self._update_margins()
        self.textChanged.connect(self.update)

    # -- theming --------------------------------------------------------
    @property
    def tokens(self):
        return self._manager.tokens

    def _on_theme_changed(self, _tokens) -> None:
        self._apply_palette()
        self.update()

    def _pin_style(self) -> None:
        """Switch off the style's own text-field panel.

        ``QLineEdit::paintEvent`` always asks the style to draw a panel, and that
        panel is opaque: the Windows 11 style paints a native EDIT part and
        ignores ``QPalette.Base``, and a stylesheet anywhere above us hands the
        widget to ``QStyleSheetStyle``, which does the same. Either way a square
        block lands on top of the rounded frame drawn in ``paintEvent``.

        A single widget-local rule is the only reliable way to make the panel
        transparent, and it stays local — no rule of ours ever reaches another
        widget, and the text, caret, selection and IME are untouched.
        """
        self.setStyleSheet("background: transparent; border: none;")
        self._update_margins()

    def _apply_palette(self) -> None:
        palette = self.tokens.palette
        qpalette = self.palette()
        # A transparent Base stops QLineEdit from painting a square background
        # over our rounded frame; the frame itself is drawn in paintEvent.
        transparent = QColor(Qt.GlobalColor.transparent)
        qpalette.setColor(QPalette.ColorRole.Base, transparent)
        qpalette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Base, transparent)
        qpalette.setColor(QPalette.ColorRole.Text, QColor(palette.text))
        qpalette.setColor(
            QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(palette.text_disabled)
        )
        qpalette.setColor(QPalette.ColorRole.PlaceholderText, QColor(palette.text_secondary))
        qpalette.setColor(QPalette.ColorRole.Highlight, QColor(palette.accent))
        qpalette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
        self.setPalette(qpalette)
        self.setAutoFillBackground(False)

    # -- error state ----------------------------------------------------
    def is_error(self) -> bool:
        return self._error

    # -- pulseui-compatible names ---------------------------------------
    def setError(self, error: bool) -> None:  # noqa: N802
        self.set_error(error)

    def isError(self) -> bool:  # noqa: N802
        return self._error

    def set_error(self, error: bool) -> None:
        error = bool(error)
        if error == self._error:
            return
        self._error = error
        self.update()

    # -- clear button ---------------------------------------------------
    def is_clear_button_enabled(self) -> bool:
        return self._clear_enabled

    def set_clear_button_enabled(self, enabled: bool) -> None:
        self._clear_enabled = bool(enabled)
        self._update_margins()
        self.update()

    def setClearButtonEnabled(self, enabled: bool) -> None:  # noqa: N802
        """Qt spelling, so either name works."""
        self.set_clear_button_enabled(enabled)

    # -- button plumbing ------------------------------------------------
    def _visible_buttons(self) -> list[str]:
        """Button names from the right edge inwards."""
        names = list(self._extras)
        if self._clear_enabled and self.hasFocus() and self.text():
            names.append("clear")
        return list(reversed(names))

    def _button_rects(self) -> dict[str, QRectF]:
        rects: dict[str, QRectF] = {}
        x = self.width() - self.PAD_X - self.BUTTON
        top = (self.height() - self.BUTTON) / 2
        for name in self._visible_buttons():
            rects[name] = QRectF(x, top, self.BUTTON, self.BUTTON)
            x -= self.BUTTON + 2
        return rects

    def _button_count(self) -> int:
        return len(self._visible_buttons())

    def _update_margins(self) -> None:
        left = self.PAD_X
        right = self.PAD_X + self._button_count() * (self.BUTTON + 2)
        self.setTextMargins(left, 0, right, 0)

    def _hit_button(self, point: QPointF) -> str | None:
        for name, rect in self._button_rects().items():
            if rect.contains(point):
                return name
        return None

    def _activate(self, name: str) -> None:
        if name == "clear":
            self.clear()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            name = self._hit_button(event.position())
            if name is not None:
                self._pressed_button = name
                self.update()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        pressed, self._pressed_button = self._pressed_button, None
        if pressed is not None:
            if self._hit_button(event.position()) == pressed:
                self._activate(pressed)
            self.update()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    # -- events ---------------------------------------------------------
    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self._pressed_button = None
        self.update()
        super().leaveEvent(event)

    def focusInEvent(self, event) -> None:  # noqa: N802
        self._update_margins()
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event) -> None:  # noqa: N802
        self._update_margins()
        super().focusOutEvent(event)
        self.update()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._update_margins()

    def closeEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            self._manager.themeChanged.disconnect(self._on_theme_changed)
        super().closeEvent(event)

    # -- painting -------------------------------------------------------
    def _border_color(self) -> QColor:
        palette = self.tokens.palette
        if not self.isEnabled():
            return with_alpha(palette.text, 24)
        if self._error:
            return QColor(palette.error)
        if self.hasFocus():
            return QColor(palette.accent)
        if self._hover:
            return with_alpha(palette.text, 70)
        return QColor(palette.border)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._paint_frame(painter)
        painter.end()

        super().paintEvent(event)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._paint_buttons(painter)
        painter.end()

    def _paint_frame(self, painter: QPainter) -> None:
        palette = self.tokens.palette
        radius = self.tokens.shape.radius_control
        field = QRectF(self.rect()).adjusted(0.6, 0.6, -0.6, -0.6)
        painter.setBrush(QColor(palette.surface))
        painter.setPen(QPen(self._border_color(), 1.2 if self.hasFocus() or self._error else 1.0))
        painter.drawRoundedRect(field, radius, radius)

        if self.hasFocus() and self.isEnabled() and not self._error:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(with_alpha(palette.accent, 90), 1.0))
            painter.drawRoundedRect(field.adjusted(-2, -2, 2, 2), radius + 2, radius + 2)

    def _paint_buttons(self, painter: QPainter) -> None:
        palette = self.tokens.palette
        radius = self.tokens.shape.radius_control
        for name, rect in self._button_rects().items():
            pressed = self._pressed_button == name
            if pressed:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(palette.text, 26))
                painter.drawRoundedRect(rect, radius, radius)
            color = with_alpha(palette.text, 150 if pressed else 120)
            self._paint_glyph(painter, name, rect, color)

    def _paint_glyph(self, painter: QPainter, name: str, rect: QRectF, color: QColor) -> None:
        if name == "clear":
            self._paint_cross(painter, rect, color)
        elif name == "eye":
            self._paint_eye(painter, rect, color)
        elif name == "search":
            self._paint_search(painter, rect, color)

    @staticmethod
    def _glyph_pen(color: QColor, width: float = 1.5) -> QPen:
        pen = QPen(color, width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        return pen

    def _paint_cross(self, painter: QPainter, rect: QRectF, color: QColor) -> None:
        painter.setPen(self._glyph_pen(color))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        c = rect.center()
        d = 4.0
        painter.drawLine(QPointF(c.x() - d, c.y() - d), QPointF(c.x() + d, c.y() + d))
        painter.drawLine(QPointF(c.x() - d, c.y() + d), QPointF(c.x() + d, c.y() - d))

    def _paint_eye(self, painter: QPainter, rect: QRectF, color: QColor) -> None:
        painter.setPen(self._glyph_pen(color))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        c = rect.center()
        path = QPainterPath()
        path.moveTo(c.x() - 6.4, c.y())
        path.quadTo(c.x(), c.y() - 5.4, c.x() + 6.4, c.y())
        path.quadTo(c.x(), c.y() + 5.4, c.x() - 6.4, c.y())
        painter.drawPath(path)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawEllipse(QPointF(c.x(), c.y()), 1.9, 1.9)
        if self.echoMode() == QLineEdit.EchoMode.Password:
            painter.setPen(self._glyph_pen(color))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawLine(QPointF(c.x() - 6.0, c.y() + 4.6), QPointF(c.x() + 6.0, c.y() - 4.6))

    def _paint_search(self, painter: QPainter, rect: QRectF, color: QColor) -> None:
        painter.setPen(self._glyph_pen(color))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        c = rect.center()
        painter.drawEllipse(QPointF(c.x() - 1.0, c.y() - 1.0), 4.0, 4.0)
        painter.drawLine(QPointF(c.x() + 2.1, c.y() + 2.1), QPointF(c.x() + 5.4, c.y() + 5.4))


class PasswordLineEdit(LineEdit):
    """A masked field with a hold-to-reveal eye button."""

    def __init__(self, text: str = "", parent=None, *, placeholder: str = "") -> None:
        super().__init__(text, parent, placeholder=placeholder)
        self.setEchoMode(QLineEdit.EchoMode.Password)
        self._extras = ["eye"]

    def is_password_visible(self) -> bool:
        return self.echoMode() == QLineEdit.EchoMode.Normal

    def set_password_visible(self, visible: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        if self.echoMode() == mode:
            return
        caret = self.cursorPosition()
        self.setEchoMode(mode)
        self.setCursorPosition(caret)
        self.update()

    def _activate(self, name: str) -> None:
        if name == "eye":
            # Hold-to-reveal is driven by press/release, not by a click.
            return
        super()._activate(name)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self._hit_button(event.position()) == "eye"
        ):
            self.set_password_visible(True)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        holding_eye = self._pressed_button == "eye"
        super().mouseReleaseEvent(event)
        if holding_eye:
            self.set_password_visible(False)


class SearchLineEdit(LineEdit):
    """A field with a search button; Enter does the same thing as the button."""

    searched = Signal(str)
    cleared = Signal()

    def __init__(
        self,
        text: str = "",
        parent=None,
        *,
        placeholder: str = "搜索",
        clear_button: bool = True,
    ) -> None:
        super().__init__(text, parent, placeholder=placeholder, clear_button=clear_button)
        self._extras = ["search"]
        self.returnPressed.connect(self.search)

    def search(self) -> None:
        text = self.text().strip()
        if text:
            self.searched.emit(text)
        else:
            self.cleared.emit()

    def _activate(self, name: str) -> None:
        if name == "search":
            self.search()
            return
        if name == "clear":
            super()._activate(name)
            self.cleared.emit()
            return
        super()._activate(name)


__all__ = ["LineEdit", "PasswordLineEdit", "SearchLineEdit"]
