"""Menu: a popup menu drawn like the rest of the library.

No ``QMenu``, no ``QAction``, no stylesheet. A menu is a ``Qt.Popup`` widget that
paints its own card, rows, checkmarks, shortcut column, submenu arrow and scroll
thumb, so it follows the theme instantly and keeps real rounded corners on a
translucent background — the same approach as the ``ComboBox`` popup.

Items are plain data (``MenuItem``), which makes a menu easy to build from a
config file or rebuild in ``aboutToShow``::

    menu = Menu()
    menu.add_action("新建窗口", shortcut="Ctrl+N", callback=open_window)
    menu.add_check_item("显示网格", checked=True, callback=set_grid)
    menu.add_separator()
    export = menu.add_menu("导出")
    export.add_action("CSV…", callback=save_csv)
    menu.exec(event.globalPos())

``exec()`` blocks and returns the activated ``MenuItem``; ``popup()`` does not
and reports through ``triggered`` instead.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from PySide6.QtCore import QEventLoop, QPoint, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QIcon, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from ..core.paint import draw_text, elided, font_for, with_alpha
from ..theme.manager import ThemeManager
from ..theme.tokens import FontSpec

ITEM_FONT = FontSpec(10, 400)
SHORTCUT_FONT = FontSpec(9, 400)

ROW_HEIGHT = 30
SEPARATOR_HEIGHT = 9
PAD_Y = 6
PAD_X = 6
CHECK_W = 22
ICON_W = 20
ARROW_W = 22
SHADOW_MARGIN = 6
MIN_WIDTH = 148


@dataclass
class MenuItem:
    """One row: a command, a checkable toggle, a submenu entry or a separator.

    ``data`` is yours to use — ``triggered`` hands the whole item back, so a
    menu built in a loop can tell its rows apart without closures.
    """

    text: str = ""
    shortcut: str = ""
    icon: QIcon | None = None
    checkable: bool = False
    checked: bool = False
    enabled: bool = True
    separator: bool = False
    submenu: Menu | None = None
    data: object = None
    callback: Callable[[], None] | None = None

    @property
    def has_submenu(self) -> bool:
        return self.submenu is not None

    def set_checked(self, checked: bool) -> None:
        self.checked = bool(checked)


class Menu(QWidget):
    """A themed popup menu.

    ``triggered(item)`` fires for every activated command, ``toggled(item, bool)``
    for checkable rows, and ``aboutToShow`` is emitted just before the menu
    appears so callers can rebuild the items in place.
    """

    triggered = Signal(object)
    toggled = Signal(object, bool)
    aboutToShow = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self._manager = ThemeManager.instance()
        self._manager.themeChanged.connect(self._on_theme_changed)
        self._subscribed = True
        self._items: list[MenuItem] = []
        self._hover = -1
        self._offset = 0
        self._child: Menu | None = None
        self._result: MenuItem | None = None
        self._loop: QEventLoop | None = None
        self._title = ""

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    # -- items ----------------------------------------------------------
    def add_item(
        self,
        text: str = "",
        *,
        shortcut: str = "",
        icon: QIcon | None = None,
        checkable: bool = False,
        checked: bool = False,
        enabled: bool = True,
        data: object = None,
        callback: Callable[[], None] | None = None,
    ) -> MenuItem:
        item = MenuItem(
            text=text,
            shortcut=shortcut,
            icon=icon,
            checkable=checkable,
            checked=checked,
            enabled=enabled,
            data=data,
            callback=callback,
        )
        self.insert_item(len(self._items), item)
        return item

    # Qt's spelling, for muscle memory.
    def addAction(self, text: str = "", **kwargs) -> MenuItem:  # noqa: N802
        return self.add_item(text, **kwargs)

    def add_check_item(
        self,
        text: str = "",
        *,
        checked: bool = False,
        shortcut: str = "",
        enabled: bool = True,
        data: object = None,
        callback: Callable[[], None] | None = None,
    ) -> MenuItem:
        return self.add_item(
            text,
            shortcut=shortcut,
            checkable=True,
            checked=checked,
            enabled=enabled,
            data=data,
            callback=callback,
        )

    def add_separator(self) -> MenuItem:
        item = MenuItem(separator=True)
        self.insert_item(len(self._items), item)
        return item

    def add_menu(self, title: str, *, enabled: bool = True) -> Menu:
        """Append a row that opens a child menu; the child is returned."""
        child = Menu(self)
        item = MenuItem(text=title, enabled=enabled, submenu=child)
        self.insert_item(len(self._items), item)
        return child

    # -- pulseui-compatible spellings ------------------------------------
    def addSeparator(self) -> MenuItem:  # noqa: N802
        return self.add_separator()

    def addMenu(self, title: str, *, enabled: bool = True) -> Menu:  # noqa: N802
        return self.add_menu(title, enabled=enabled)

    def insert_item(self, index: int, item: MenuItem) -> None:
        index = max(0, min(index, len(self._items)))
        self._items.insert(index, item)
        self._refresh_geometry()

    def add_items(self, items: Iterable[MenuItem]) -> None:
        for item in items:
            self.insert_item(len(self._items), item)

    def remove_item(self, item: MenuItem) -> None:
        with contextlib.suppress(ValueError):
            self._items.remove(item)
        if item.submenu is not None and item.submenu.parent() is self:
            item.submenu.deleteLater()
        self._refresh_geometry()

    def clear(self) -> None:
        self._close_child()
        for item in self._items:
            if item.submenu is not None and item.submenu.parent() is self:
                item.submenu.deleteLater()
        self._items.clear()
        self._hover = -1
        self._offset = 0
        self._refresh_geometry()

    def count(self) -> int:
        """Number of rows, separators included."""
        return len(self._items)

    def items(self) -> list[MenuItem]:
        return list(self._items)

    def item_at(self, index: int) -> MenuItem | None:
        return self._items[index] if 0 <= index < len(self._items) else None

    def find_text(self, text: str) -> int:
        for index, item in enumerate(self._items):
            if not item.separator and item.text == text:
                return index
        return -1

    def is_empty(self) -> bool:
        return not any(not item.separator for item in self._items)

    # -- geometry -------------------------------------------------------
    def _metrics(self) -> QFontMetricsF:
        return QFontMetricsF(self._font_for(ITEM_FONT))

    def _shortcut_metrics(self) -> QFontMetricsF:
        return QFontMetricsF(self._font_for(SHORTCUT_FONT))

    def _font_for(self, spec: FontSpec):
        return font_for(self._manager.tokens, spec)

    def content_width(self) -> int:
        metrics = self._metrics()
        shortcut_metrics = self._shortcut_metrics()
        widest = 0.0
        for item in self._items:
            if item.separator:
                widest = max(widest, 90.0)
                continue
            width = metrics.horizontalAdvance(item.text)
            if item.shortcut:
                width += 24 + shortcut_metrics.horizontalAdvance(item.shortcut)
            widest = max(widest, width)
        width = int(widest) + PAD_X * 2 + CHECK_W + ICON_W + ARROW_W
        return max(MIN_WIDTH, width)

    def content_height(self) -> int:
        return self._rows_height() + PAD_Y * 2

    def _rows_height(self) -> int:
        return sum(SEPARATOR_HEIGHT if item.separator else ROW_HEIGHT for item in self._items)

    def _max_viewport(self) -> int:
        screen = self.screen()
        if screen is None:
            return 10000
        return int(screen.availableGeometry().height()) - SHADOW_MARGIN * 2 - 8

    def _viewport_height(self) -> int:
        return min(self.content_height(), self._max_viewport())

    def max_scroll(self) -> int:
        return max(0, self.content_height() - self._viewport_height())

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(
            self.content_width() + SHADOW_MARGIN * 2,
            self._viewport_height() + SHADOW_MARGIN * 2,
        )

    def _rows(self) -> list[tuple[int, QRectF]]:
        """``(item index, rect)`` in content coordinates, top to bottom."""
        rows: list[tuple[int, QRectF]] = []
        y = float(PAD_Y)
        width = float(self.content_width())
        for index, item in enumerate(self._items):
            height = float(SEPARATOR_HEIGHT if item.separator else ROW_HEIGHT)
            rows.append((index, QRectF(0.0, y, width, height)))
            y += height
        return rows

    def row_rect(self, index: int) -> QRectF:
        """Rect of item ``index`` in widget coordinates (scroll applied)."""
        for row_index, rect in self._rows():
            if row_index == index:
                return rect.translated(SHADOW_MARGIN, SHADOW_MARGIN - self._offset)
        return QRectF()

    def _index_at(self, point) -> int:
        local_y = int(point.y()) - SHADOW_MARGIN + self._offset
        if local_y < PAD_Y:
            return -1
        for index, rect in self._rows():
            if rect.top() <= local_y < rect.bottom():
                return index
        return -1

    def _refresh_geometry(self) -> None:
        self.resize(self.sizeHint())
        self._offset = max(0, min(self._offset, self.max_scroll()))
        if self.isVisible():
            self.update()

    def _on_theme_changed(self, _tokens) -> None:
        self._refresh_geometry()

    # -- showing --------------------------------------------------------
    def popup(self, position: QPoint | None = None) -> None:
        """Show the menu at a global point (defaults to the cursor)."""
        self.aboutToShow.emit()
        if self.is_empty():
            return
        self.resize(self.sizeHint())
        self._offset = 0
        self._hover = -1
        anchor = QPoint(position) if position is not None else self._cursor_pos()
        self.move(self._clamp(anchor))
        self.show()
        self.raise_()
        self.setFocus(Qt.FocusReason.PopupFocusReason)

    def popup_at_widget(self, widget: QWidget, *, below: bool = True) -> None:
        """Hang the menu off a widget: under its bottom edge, or above its top."""
        if widget is None:
            self.popup()
            return
        height = self.sizeHint().height()
        offset = QPoint(0, widget.height() if below else -height)
        self.popup(widget.mapToGlobal(offset))

    def exec(self, position: QPoint | None = None) -> MenuItem | None:
        """Show the menu and block until it closes; returns the activated item."""
        self._result = None
        self.popup(position)
        if not self.isVisible():
            return None
        loop = QEventLoop()
        self._loop = loop
        loop.exec()
        self._loop = None
        return self._result

    def _cursor_pos(self) -> QPoint:
        from PySide6.QtGui import QCursor

        return QCursor.pos()

    def _clamp(self, anchor: QPoint) -> QPoint:
        width, height = self.width(), self.height()
        screen = self.screen()
        area = screen.availableGeometry() if screen is not None else None
        x, y = anchor.x(), anchor.y()
        if area is not None:
            if x + width > area.right():
                x = max(area.left(), x - width)
            if y + height > area.bottom():
                y = max(area.top(), y - height)
            x = max(area.left(), min(x, area.right() - width))
            y = max(area.top(), min(y, area.bottom() - height))
        return QPoint(x, y)

    def _open_submenu(self, index: int) -> None:
        item = self.item_at(index)
        if item is None or item.submenu is None or not item.enabled:
            self._close_child()
            return
        child = item.submenu
        if self._child is child and child.isVisible():
            return
        self._close_child()
        child.aboutToShow.emit()
        child.resize(child.sizeHint())
        child._offset = 0
        child._hover = -1
        row = self.row_rect(index)
        point = self.mapToGlobal(row.topRight().toPoint())
        point -= QPoint(SHADOW_MARGIN, SHADOW_MARGIN)
        child.move(child._clamp(point))
        child.show()
        child.raise_()
        child.setFocus(Qt.FocusReason.PopupFocusReason)
        self._child = child

    def _close_child(self) -> None:
        child, self._child = self._child, None
        if child is not None:
            with contextlib.suppress(RuntimeError):
                child._dismiss()

    def _dismiss(self) -> None:
        self._close_child()
        with contextlib.suppress(RuntimeError):
            self.close()

    # -- activation -----------------------------------------------------
    def activate(self, index: int) -> None:
        """Run item ``index`` as if the user picked it."""
        item = self.item_at(index)
        if item is None or item.separator or not item.enabled:
            return
        if item.submenu is not None:
            self._hover = index
            self._open_submenu(index)
            return
        if item.checkable:
            item.checked = not item.checked
            self.toggled.emit(item, item.checked)
        self._result = item
        self._dismiss()
        self.triggered.emit(item)
        if item.callback is not None:
            item.callback()

    def result(self) -> MenuItem | None:
        return self._result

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

        painter.save()
        painter.setClipRect(card)
        painter.translate(SHADOW_MARGIN, SHADOW_MARGIN - self._offset)
        self._paint_rows(painter, tokens)
        painter.restore()
        self._paint_scrollbar(painter, palette, card)
        painter.end()

    def _paint_rows(self, painter: QPainter, tokens) -> None:
        palette = tokens.palette
        radius = tokens.shape.radius_control
        font = self._font_for(ITEM_FONT)
        shortcut_font = self._font_for(SHORTCUT_FONT)

        for index, rect in self._rows():
            item = self._items[index]
            if item.separator:
                y = int(rect.center().y())
                painter.setPen(QPen(QColor(palette.border), 1.0))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawLine(int(rect.left() + 10), y, int(rect.right() - 10), y)
                continue

            row = rect.adjusted(4, 1, -4, -1)
            active = index == self._hover and item.enabled
            if active:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(palette.accent, 30))
                painter.drawRoundedRect(row, radius, radius)

            if not item.enabled:
                color = QColor(palette.text_disabled)
            elif active:
                color = QColor(palette.accent)
            else:
                color = QColor(palette.text)

            left = row.left() + 6
            # The check column is always reserved so every label lines up.
            check_slot = QRectF(left, row.top(), CHECK_W, row.height())
            if item.icon is not None:
                item.icon.paint(painter, check_slot.adjusted(2, 6, -3, -6))
            elif item.checkable and item.checked:
                self._paint_tick(painter, check_slot, color)
            left += CHECK_W
            if item.icon is not None:
                left += ICON_W

            right = row.right() - 8 - ARROW_W
            if item.shortcut:
                shortcut_rect = QRectF(
                    right - self._shortcut_metrics().horizontalAdvance(item.shortcut) - 12,
                    row.top(),
                    self._shortcut_metrics().horizontalAdvance(item.shortcut) + 12,
                    row.height(),
                )
                draw_text(
                    painter,
                    shortcut_rect,
                    item.shortcut,
                    shortcut_font,
                    with_alpha(palette.text, 110)
                    if item.enabled
                    else QColor(palette.text_disabled),
                    align=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                )
                right = shortcut_rect.left() - 10

            text_rect = QRectF(left, row.top(), max(0.0, right - left), row.height())
            draw_text(
                painter,
                text_rect,
                elided(item.text, font, text_rect.width()),
                font,
                color,
            )

            if item.submenu is not None:
                self._paint_arrow(painter, row, color)

    def _paint_tick(self, painter: QPainter, slot: QRectF, color: QColor) -> None:
        cx = slot.center().x() - 1
        cy = slot.center().y()
        path = QPainterPath()
        path.moveTo(cx - 4.6, cy + 0.2)
        path.lineTo(cx - 1.4, cy + 3.2)
        path.lineTo(cx + 4.0, cy - 3.4)
        pen = QPen(color, 1.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

    def _paint_arrow(self, painter: QPainter, row: QRectF, color: QColor) -> None:
        cx = row.right() - 12
        cy = row.center().y()
        path = QPainterPath()
        path.moveTo(cx - 2.0, cy - 4.0)
        path.lineTo(cx + 2.4, cy)
        path.lineTo(cx - 2.0, cy + 4.0)
        pen = QPen(color, 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

    def _paint_scrollbar(self, painter: QPainter, palette, card: QRectF) -> None:
        span = self.max_scroll()
        if span <= 0:
            return
        track = QRectF(card.right() - 6, card.top() + PAD_Y, 3, card.height() - PAD_Y * 2)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(palette.text, 18))
        painter.drawRoundedRect(track, 1.5, 1.5)
        visible = self._viewport_height()
        total = self.content_height()
        thumb_h = max(18.0, track.height() * visible / total)
        travel = track.height() - thumb_h
        top = track.top() + (travel * self._offset / span if span else 0.0)
        painter.setBrush(with_alpha(palette.text, 90))
        painter.drawRoundedRect(QRectF(track.left(), top, 3, thumb_h), 1.5, 1.5)

    # -- interaction ----------------------------------------------------
    def _enabled_indexes(self) -> list[int]:
        return [
            index for index, item in enumerate(self._items) if not item.separator and item.enabled
        ]

    def _move_hover(self, delta: int) -> None:
        indexes = self._enabled_indexes()
        if not indexes:
            return
        if self._hover not in indexes:
            self._hover = indexes[0] if delta > 0 else indexes[-1]
        else:
            position = indexes.index(self._hover)
            self._hover = indexes[(position + delta) % len(indexes)]
        self._hover_changed()

    def _hover_changed(self) -> None:
        item = self.item_at(self._hover)
        if item is not None and item.submenu is not None:
            self._open_submenu(self._hover)
        else:
            self._close_child()
        self._ensure_visible(self._hover)
        self.update()

    def _ensure_visible(self, index: int) -> None:
        if index < 0:
            return
        rect = None
        for row_index, row in self._rows():
            if row_index == index:
                rect = row
                break
        if rect is None:
            return
        viewport = self._viewport_height() - PAD_Y * 2
        if rect.top() - PAD_Y < self._offset:
            self._offset = int(rect.top() - PAD_Y)
        elif rect.bottom() + PAD_Y > self._offset + viewport:
            self._offset = int(rect.bottom() + PAD_Y - viewport)
        self._offset = max(0, min(self._offset, self.max_scroll()))

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        index = self._index_at(event.position().toPoint())
        if index != self._hover:
            self._hover = index
            self._hover_changed()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        # Keep the highlight: walking towards a submenu must not drop it.
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            index = self._index_at(event.position().toPoint())
            if index >= 0:
                self.activate(index)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        key = event.key()
        if key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
            self._move_hover(1 if key == Qt.Key.Key_Down else -1)
            event.accept()
            return
        if key in (Qt.Key.Key_Right, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            item = self.item_at(self._hover)
            if item is not None and item.submenu is not None:
                self._open_submenu(self._hover)
            elif item is not None and key != Qt.Key.Key_Right:
                self.activate(self._hover)
            event.accept()
            return
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Escape):
            self._dismiss()
            event.accept()
            return
        if key == Qt.Key.Key_Home:
            self._hover = -1
            self._move_hover(1)
            event.accept()
            return
        if key == Qt.Key.Key_End:
            self._hover = -1
            self._move_hover(-1)
            event.accept()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        if self.max_scroll() <= 0:
            event.accept()
            return
        step = -24 if event.angleDelta().y() > 0 else 24
        self._offset = max(0, min(self._offset + step, self.max_scroll()))
        self.update()
        event.accept()

    def hideEvent(self, event) -> None:  # noqa: N802
        self._close_child()
        loop, self._loop = self._loop, None
        if loop is not None:
            loop.quit()
        super().hideEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        self._close_child()
        if self._subscribed:
            self._subscribed = False
            with contextlib.suppress(RuntimeError, TypeError):
                self._manager.themeChanged.disconnect(self._on_theme_changed)
        super().closeEvent(event)


__all__ = ["Menu", "MenuItem"]
