"""Combo box: a theme-painted field with a self-drawn drop-down list.

No ``QComboBox``, no stylesheet, no ``QAction`` list. The field is painted like
every other control here, and the list is a ``Qt.Popup`` widget that draws its
own card, rows, selection and scroll thumb — which is what lets it follow the
theme instantly and keep real rounded corners on a translucent background.
"""

from __future__ import annotations

import contextlib
from dataclasses import dataclass

from PySide6.QtCore import QEasingCurve, QPoint, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from ..core.paint import draw_text, elided, with_alpha
from ..theme.manager import ThemeManager
from ..theme.tokens import FontSpec
from .base import ControlWidget

FIELD_FONT = FontSpec(10, 400)
ROW_HEIGHT = 32
PAD_Y = 6
PAD_X = 4
SHADOW_MARGIN = 6


@dataclass
class ComboEntry:
    """One entry: the text shown, an optional payload and an enabled flag."""

    text: str
    data: object = None
    enabled: bool = True


class ComboBox(ControlWidget):
    """A field that shows the current item and opens a themed list on click.

    Mirrors the useful half of ``QComboBox``: ``addItem`` / ``addItems`` /
    ``insertItem`` / ``removeItem`` / ``clear`` / ``count`` / ``currentIndex`` /
    ``currentText`` / ``currentData`` / ``findText`` / ``findData`` /
    ``itemText`` / ``itemData`` / ``setItemText`` / ``setItemData`` /
    ``setItemEnabled`` / ``setCurrentIndex`` / ``setCurrentText``.

    ``currentIndexChanged`` fires whenever the selection changes.
    ``activated`` fires only when the *user* picks something, matching Qt.
    """

    currentIndexChanged = Signal(int)
    currentTextChanged = Signal(str)
    activated = Signal(int)
    textActivated = Signal(str)

    HEIGHT = 32
    PAD_X = 10
    ARROW_W = 24

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        placeholder: str = "",
        max_visible_items: int = 8,
    ) -> None:
        super().__init__(parent)
        self._items: list[ComboEntry] = []
        self._index = -1
        self._placeholder = placeholder
        self._max_visible = max(1, int(max_visible_items))
        self._popup: _ComboPopup | None = None
        self._arrow = 0.0
        self._arrow_anim = QVariantAnimation(self)
        self._arrow_anim.setDuration(120)
        self._arrow_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._arrow_anim.valueChanged.connect(self._on_arrow_animation)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(self.HEIGHT)
        self.setMinimumWidth(120)

    # -- items ----------------------------------------------------------
    def addItem(self, text: str, data: object = None, enabled: bool = True) -> None:  # noqa: N802
        self.insertItem(len(self._items), text, data, enabled)

    def addItems(self, texts) -> None:  # noqa: N802
        for text in texts:
            self.addItem(text)

    def insertItem(  # noqa: N802
        self, index: int, text: str, data: object = None, enabled: bool = True
    ) -> None:
        index = max(0, min(index, len(self._items)))
        was_empty = not self._items
        self._items.insert(index, ComboEntry(text or "", data, bool(enabled)))
        if was_empty:
            self._index = 0
            self.currentTextChanged.emit(self.currentText())
            self.currentIndexChanged.emit(0)
        elif self._index >= 0 and index <= self._index:
            # Keep pointing at the same item after an insert at or above it.
            self._index += 1
        self._refresh_popup()
        self.updateGeometry()
        self.update()

    def removeItem(self, index: int) -> None:  # noqa: N802
        if not 0 <= index < len(self._items):
            return
        old_index = self._index
        old_text = self.currentText()
        self._items.pop(index)
        if index < self._index:
            self._index -= 1
        elif index == self._index:
            self._index = min(self._index, len(self._items) - 1)
        if not self._items:
            self._index = -1
        self._emit_text_if_changed(old_text)
        if self._index != old_index:
            self.currentIndexChanged.emit(self._index)
        self._refresh_popup()
        self.updateGeometry()
        self.update()

    def clear(self) -> None:
        if not self._items:
            return
        old_text = self.currentText()
        self._items.clear()
        self._index = -1
        self._close_popup()
        self._emit_text_if_changed(old_text)
        self.updateGeometry()
        self.update()

    def count(self) -> int:
        return len(self._items)

    def findText(self, text: str) -> int:  # noqa: N802
        for index, item in enumerate(self._items):
            if item.text == text:
                return index
        return -1

    def findData(self, data) -> int:  # noqa: N802
        for index, item in enumerate(self._items):
            if item.data == data:
                return index
        return -1

    def itemText(self, index: int) -> str:  # noqa: N802
        return self._items[index].text if 0 <= index < len(self._items) else ""

    def itemData(self, index: int):  # noqa: N802
        return self._items[index].data if 0 <= index < len(self._items) else None

    def item(self, index: int) -> ComboEntry | None:
        """pulseui's ``ComboBox.item(index)``."""
        return self._items[index] if 0 <= index < len(self._items) else None

    def isItemEnabled(self, index: int) -> bool:  # noqa: N802
        return self._items[index].enabled if 0 <= index < len(self._items) else False

    def setItemText(self, index: int, text: str) -> None:  # noqa: N802
        if 0 <= index < len(self._items):
            self._items[index].text = text or ""
            self._refresh_popup()
            self.update()

    def setItemData(self, index: int, data) -> None:  # noqa: N802
        if 0 <= index < len(self._items):
            self._items[index].data = data

    def setItemEnabled(self, index: int, enabled: bool) -> None:  # noqa: N802
        if 0 <= index < len(self._items):
            self._items[index].enabled = bool(enabled)
            self._refresh_popup()
            self.update()

    # -- selection ------------------------------------------------------
    def currentIndex(self) -> int:  # noqa: N802
        return self._index

    def currentText(self) -> str:  # noqa: N802
        return self.itemText(self._index)

    def currentData(self):  # noqa: N802
        return self.itemData(self._index)

    def setCurrentIndex(self, index: int) -> None:  # noqa: N802
        if index == -1:
            # Matches QComboBox: -1 clears the selection and shows the placeholder.
            if self._index == -1:
                return
            old_text = self.currentText()
            self._index = -1
            self._emit_text_if_changed(old_text)
            self.currentIndexChanged.emit(-1)
            self.update()
            return
        if not 0 <= index < len(self._items) or index == self._index:
            return
        old_text = self.currentText()
        self._index = index
        self._emit_text_if_changed(old_text)
        self.currentIndexChanged.emit(index)
        self.update()

    def setCurrentText(self, text: str) -> None:  # noqa: N802
        index = self.findText(text)
        if index >= 0:
            self.setCurrentIndex(index)

    def placeholderText(self) -> str:  # noqa: N802
        return self._placeholder

    def setPlaceholderText(self, text: str) -> None:  # noqa: N802
        self._placeholder = text or ""
        self.update()

    def maxVisibleItems(self) -> int:  # noqa: N802
        return self._max_visible

    def setMaxVisibleItems(self, count: int) -> None:  # noqa: N802
        self._max_visible = max(1, int(count))
        self._refresh_popup()

    # -- display --------------------------------------------------------
    def display_text(self) -> str:
        """What the field shows: the current item, or the placeholder."""
        if 0 <= self._index < len(self._items):
            return self._items[self._index].text
        return self._placeholder

    def is_popup_visible(self) -> bool:
        return self._popup is not None and self._popup.isVisible()

    def sizeHint(self) -> QSize:  # noqa: N802
        metrics = QFontMetricsF(self.font(FIELD_FONT))
        widest = max((metrics.horizontalAdvance(item.text) for item in self._items), default=0.0)
        widest = max(widest, metrics.horizontalAdvance(self._placeholder))
        width = int(widest) + self.PAD_X * 2 + self.ARROW_W
        return QSize(max(120, width), self.HEIGHT)

    # -- painting -------------------------------------------------------
    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        palette = self.tokens.palette
        radius = self.tokens.shape.radius_control
        field = rect.adjusted(0.6, 0.6, -0.6, -0.6)
        enabled = self.isEnabled()

        if not enabled:
            border = with_alpha(palette.text, 24)
        elif self.is_popup_visible():
            border = QColor(palette.accent)
        elif self.is_hovered():
            border = with_alpha(palette.text, 70)
        else:
            border = QColor(palette.border)

        painter.setBrush(QColor(palette.surface))
        painter.setPen(QPen(border, 1.2 if self.is_popup_visible() else 1.0))
        painter.drawRoundedRect(field, radius, radius)

        if self.hasFocus() and enabled:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(with_alpha(palette.accent, 110), 1.0))
            ring = field.adjusted(-1.5, -1.5, 1.5, 1.5)
            painter.drawRoundedRect(ring, radius + 1.5, radius + 1.5)

        text_rect = field.adjusted(self.PAD_X, 0, -(self.ARROW_W + 2), 0)
        text = elided(
            self.display_text(),
            self.font(FIELD_FONT),
            text_rect.width(),
        )
        has_value = 0 <= self._index < len(self._items)
        if not enabled:
            color = with_alpha(palette.text, 90)
        elif has_value:
            color = QColor(palette.text)
        else:
            color = QColor(palette.text_secondary)
        draw_text(painter, text_rect, text, self.font(FIELD_FONT), color)

        self._paint_chevron(painter, field, enabled)

    def _paint_chevron(self, painter: QPainter, field: QRectF, enabled: bool) -> None:
        palette = self.tokens.palette
        center_x = field.right() - self.ARROW_W / 2
        center_y = field.center().y()
        painter.save()
        painter.translate(center_x, center_y)
        painter.rotate(180.0 * self._arrow)
        path = QPainterPath()
        path.moveTo(-4.2, -2.0)
        path.lineTo(0.0, 2.6)
        path.lineTo(4.2, -2.0)
        pen = QPen(
            QColor(palette.text_secondary) if enabled else with_alpha(palette.text, 70),
            1.6,
        )
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        painter.restore()

    # -- interaction ----------------------------------------------------
    def _on_clicked(self) -> None:
        if not self.isEnabled():
            return
        self._toggle_popup()

    def _toggle_popup(self) -> None:
        if self._popup is not None:
            self._close_popup()
            return
        if not self._items:
            return
        self._open_popup()

    def _open_popup(self) -> None:
        popup = _ComboPopup(self)
        self._popup = popup
        popup.show_for(self)
        self._animate_arrow(1.0)
        self.update()

    def _close_popup(self) -> None:
        popup, self._popup = self._popup, None
        if popup is not None:
            with contextlib.suppress(RuntimeError):
                popup.close()
        self._animate_arrow(0.0)
        self.update()

    def _on_popup_hidden(self) -> None:
        self._popup = None
        self._animate_arrow(0.0)
        if self.isVisible():
            # Give keyboard focus back so arrows keep working after a pick.
            self.setFocus(Qt.FocusReason.PopupFocusReason)
        self.update()

    def _refresh_popup(self) -> None:
        if self._popup is not None:
            self._popup.refresh()

    def _animate_arrow(self, target: float) -> None:
        self._arrow_anim.stop()
        self._arrow_anim.setStartValue(self._arrow)
        self._arrow_anim.setEndValue(target)
        self._arrow_anim.start()

    def _on_arrow_animation(self, value) -> None:
        self._arrow = float(value)
        self.update()

    def _emit_text_if_changed(self, old_text: str | None) -> None:
        if old_text is None or old_text != self.currentText():
            self.currentTextChanged.emit(self.currentText())

    def _activate(self, index: int) -> None:
        """User picked ``index`` — commit, announce, close."""
        if not 0 <= index < len(self._items) or not self._items[index].enabled:
            return
        self.setCurrentIndex(index)
        self.activated.emit(index)
        self.textActivated.emit(self.currentText())
        self._close_popup()

    def _step(self, delta: int) -> None:
        """Move the selection by ``delta`` rows, skipping disabled entries."""
        count = len(self._items)
        if not count:
            return
        index = self._index
        for _ in range(count):
            index = (0 if delta > 0 else count - 1) if index < 0 else (index + delta) % count
            if self._items[index].enabled:
                self.setCurrentIndex(index)
                return

    def _select_edge(self, last: bool) -> None:
        """Jump to the first (or last) enabled item."""
        order = range(len(self._items) - 1, -1, -1) if last else range(len(self._items))
        for index in order:
            if self._items[index].enabled:
                self.setCurrentIndex(index)
                return

    def keyPressEvent(self, event) -> None:  # noqa: N802
        key = event.key()
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space, Qt.Key.Key_F4):
            if self._popup is not None:
                self._activate(self._popup.hovered_index())
            else:
                self._toggle_popup()
            event.accept()
            return
        if key == Qt.Key.Key_Down:
            self._step(1)
            event.accept()
            return
        if key == Qt.Key.Key_Up:
            self._step(-1)
            event.accept()
            return
        if key == Qt.Key.Key_Home:
            self._select_edge(last=False)
            event.accept()
            return
        if key == Qt.Key.Key_End:
            self._select_edge(last=True)
            event.accept()
            return
        if key == Qt.Key.Key_Escape and self._popup is not None:
            self._close_popup()
            event.accept()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        if not self.isEnabled() or self._popup is not None:
            super().wheelEvent(event)
            return
        self._step(1 if event.angleDelta().y() < 0 else -1)
        event.accept()

    def hideEvent(self, event) -> None:  # noqa: N802
        self._close_popup()
        super().hideEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        self._close_popup()
        super().closeEvent(event)


class _ComboPopup(QWidget):
    """The drop-down list. A ``Qt.Popup`` so an outside click closes it."""

    def __init__(self, combo: ComboBox) -> None:
        super().__init__(combo, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self._combo = combo
        self._manager = ThemeManager.instance()
        self._manager.themeChanged.connect(self._on_theme_changed)
        self._hover = -1
        self._offset = 0
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    # -- geometry -------------------------------------------------------
    def _visible_rows(self) -> int:
        return max(1, min(len(self._combo._items), self._combo.maxVisibleItems()))

    def content_height(self) -> int:
        return self._visible_rows() * ROW_HEIGHT + PAD_Y * 2

    def content_width(self) -> int:
        metrics = QFontMetricsF(self._combo.font(FIELD_FONT))
        widest = max(
            (metrics.horizontalAdvance(item.text) for item in self._combo._items), default=0.0
        )
        return max(self._combo.width(), int(widest) + PAD_X * 2 + 28 + SHADOW_MARGIN * 2)

    def show_for(self, combo: ComboBox) -> None:
        width = self.content_width()
        height = self.content_height() + SHADOW_MARGIN * 2
        self.resize(width, height)
        self._center_on_selection()
        top_left = combo.mapToGlobal(QPoint(0, combo.height() - SHADOW_MARGIN + 2))
        below_room = self._room_below(combo, height)
        if below_room < height:
            above_room = self._room_above(combo, height)
            if above_room >= height or above_room > below_room:
                top_left = combo.mapToGlobal(QPoint(0, -height + SHADOW_MARGIN - 2))
        self.move(top_left)
        self.show()
        self.raise_()
        self.setFocus(Qt.FocusReason.PopupFocusReason)

    def _screen_rect(self):
        screen = self._combo.screen()
        return screen.availableGeometry() if screen is not None else None

    def _room_below(self, combo: ComboBox, height: int) -> int:
        rect = self._screen_rect()
        if rect is None:
            return height
        return rect.bottom() - combo.mapToGlobal(QPoint(0, combo.height())).y()

    def _room_above(self, combo: ComboBox, height: int) -> int:
        rect = self._screen_rect()
        if rect is None:
            return height
        return combo.mapToGlobal(QPoint(0, 0)).y() - rect.top()

    def _center_on_selection(self) -> None:
        count = len(self._combo._items)
        index = max(0, self._combo.currentIndex())
        rows = self._visible_rows()
        self._offset = max(0, min(index - rows + 1, count - rows))
        self._offset = max(0, self._offset)

    # -- state ----------------------------------------------------------
    def hovered_index(self) -> int:
        return self._hover

    def refresh(self) -> None:
        """Items or settings changed while the list is open."""
        if not self.isVisible():
            return
        self.resize(self.content_width(), self.content_height() + SHADOW_MARGIN * 2)
        self.update()

    def _row_rect(self, row: int) -> QRectF:
        return QRectF(
            SHADOW_MARGIN + PAD_X - 2,
            SHADOW_MARGIN + PAD_Y + row * ROW_HEIGHT,
            self.width() - SHADOW_MARGIN * 2 - (PAD_X - 2) * 2,
            ROW_HEIGHT,
        )

    def _index_at(self, point: QPoint) -> int:
        if not self._combo._items:
            return -1
        local_y = point.y() - SHADOW_MARGIN - PAD_Y
        if local_y < 0:
            return -1
        row = int(local_y // ROW_HEIGHT) + self._offset
        if 0 <= row < len(self._combo._items):
            return row
        return -1

    def _on_theme_changed(self, _tokens) -> None:
        self.update()

    # -- painting -------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        tokens = self._manager.tokens
        palette = tokens.palette
        radius = tokens.shape.radius_card

        card = QRectF(self.rect()).adjusted(
            SHADOW_MARGIN, SHADOW_MARGIN, -SHADOW_MARGIN, -SHADOW_MARGIN
        )
        shadow = QColor(palette.shadow)
        for dy, alpha in ((2, shadow.alpha()), (6, max(6, shadow.alpha() // 3))):
            color = QColor(shadow)
            color.setAlpha(alpha)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(card.translated(0, dy), radius, radius)

        painter.setBrush(QColor(palette.card))
        painter.setPen(QPen(QColor(palette.border), tokens.shape.border_width))
        painter.drawRoundedRect(card, radius, radius)

        self._paint_rows(painter, tokens)
        self._paint_scrollbar(painter, palette)
        painter.end()

    def _paint_rows(self, painter: QPainter, tokens) -> None:
        items = self._combo._items
        palette = tokens.palette
        font = self._combo.font(FIELD_FONT)
        radius = tokens.shape.radius_control
        for row in range(self._visible_rows()):
            index = self._offset + row
            if index >= len(items):
                break
            item = items[index]
            rect = self._row_rect(row)

            if index == self._combo.currentIndex():
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(palette.accent, 30))
                painter.drawRoundedRect(rect, radius, radius)
            elif index == self._hover and item.enabled:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(palette.text, 16))
                painter.drawRoundedRect(rect, radius, radius)

            if not item.enabled:
                color = QColor(palette.text_disabled)
            elif index == self._combo.currentIndex():
                color = QColor(palette.accent)
            else:
                color = QColor(palette.text)

            text_rect = rect.adjusted(8, 0, -22, 0)
            draw_text(painter, text_rect, elided(item.text, font, text_rect.width()), font, color)

            if index == self._combo.currentIndex():
                self._paint_tick(painter, rect, color)

    def _paint_tick(self, painter: QPainter, row: QRectF, color: QColor) -> None:
        right = row.right() - 9
        center_y = row.center().y()
        path = QPainterPath()
        path.moveTo(right - 5.0, center_y + 0.2)
        path.lineTo(right - 1.8, center_y + 3.4)
        path.lineTo(right + 3.4, center_y - 3.6)
        pen = QPen(color, 1.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

    def _paint_scrollbar(self, painter: QPainter, palette) -> None:
        count = len(self._combo._items)
        rows = self._visible_rows()
        if count <= rows:
            return
        track = QRectF(
            self.width() - SHADOW_MARGIN - 4,
            SHADOW_MARGIN + PAD_Y + 2,
            3,
            rows * ROW_HEIGHT - 4,
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(palette.text, 18))
        painter.drawRoundedRect(track, 1.5, 1.5)

        span = max(0, count - rows)
        thumb_h = max(18.0, track.height() * rows / count)
        travel = track.height() - thumb_h
        top = track.top() + (travel * self._offset / span if span else 0.0)
        painter.setBrush(with_alpha(palette.text, 90))
        painter.drawRoundedRect(QRectF(track.left(), top, 3, thumb_h), 1.5, 1.5)

    # -- interaction ----------------------------------------------------
    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        index = self._index_at(event.position().toPoint())
        if index != self._hover:
            self._hover = index
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._hover != -1:
            self._hover = -1
            self.update()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            index = self._index_at(event.position().toPoint())
            if index >= 0:
                self._combo._activate(index)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self._combo._close_popup()
            event.accept()
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self._combo._activate(self._hover if self._hover >= 0 else self._combo.currentIndex())
            event.accept()
            return
        if key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
            self._step(1 if key == Qt.Key.Key_Down else -1)
            event.accept()
            return
        super().keyPressEvent(event)

    def _step(self, delta: int) -> None:
        items = self._combo._items
        if not items:
            return
        index = self._hover if self._hover >= 0 else self._combo.currentIndex()
        for _ in range(len(items)):
            index = (index + delta) % len(items)
            if items[index].enabled:
                self._hover = index
                self._ensure_visible(index)
                self.update()
                return

    def _ensure_visible(self, index: int) -> None:
        rows = self._visible_rows()
        if index < self._offset:
            self._offset = index
        elif index >= self._offset + rows:
            self._offset = index - rows + 1

    def wheelEvent(self, event) -> None:  # noqa: N802
        count = len(self._combo._items)
        rows = self._visible_rows()
        if count <= rows:
            event.accept()
            return
        step = -1 if event.angleDelta().y() > 0 else 1
        self._offset = max(0, min(self._offset + step, count - rows))
        self.update()
        event.accept()

    def hideEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            self._manager.themeChanged.disconnect(self._on_theme_changed)
        self._combo._on_popup_hidden()
        super().hideEvent(event)


__all__ = ["ComboBox", "ComboEntry"]
