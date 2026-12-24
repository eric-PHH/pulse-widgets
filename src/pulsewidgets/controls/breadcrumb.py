"""Breadcrumb trail: the path to the current page, with the middle folded away.

No stylesheet and no layout — the crumbs are measured with font metrics and laid
out by hand, which is what makes the overflow behaviour possible: when the path
is wider than the control, the oldest ancestors fold into a single ``…`` and the
first crumb plus the last few stay.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPainterPath, QPen

from ..core.paint import draw_text, elided, with_alpha
from ..theme.tokens import FontSpec
from .base import ControlWidget

HEIGHT = 26
PAD_X = 2
SEP_W = 14
ELLIPSIS_W = 18
CRUMB_FONT = FontSpec(9, 400)
CRUMB_FONT_CURRENT = FontSpec(9, 600)

ELLIPSIS = -1


@dataclass
class Crumb:
    """One step in the trail. ``data`` is whatever the caller wants back."""

    text: str
    data: object = None
    enabled: bool = True


class Breadcrumb(ControlWidget):
    """``采集 › 通道 1 › 标定记录`` — clickable ancestors, folded overflow."""

    linkActivated = Signal(int)
    currentChanged = Signal(int)

    def __init__(self, parent=None, *, current: int = -1) -> None:
        super().__init__(parent)
        self._items: list[Crumb] = []
        self._current = -1
        self._hover = -1
        self.setFixedHeight(HEIGHT)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        if current >= 0:
            self.set_current_index(current, emit=False)

    # -- building -------------------------------------------------------
    def add_item(self, text: str, data: object = None, *, enabled: bool = True) -> int:
        # A trail grows root -> leaf, so the step just added is the current page.
        self._items.append(Crumb(text or "", data, bool(enabled)))
        self._current = len(self._items) - 1
        self._refresh()
        return len(self._items) - 1

    def add_items(self, texts) -> None:
        for text in texts:
            self.add_item(text)

    def set_path(self, texts) -> None:
        """Replace the whole trail; the last step becomes the current one."""
        self._items = [Crumb(str(text or "")) for text in texts]
        self._current = len(self._items) - 1
        self._hover = -1
        self._refresh()

    def clear(self) -> None:
        self._items.clear()
        self._current = -1
        self._hover = -1
        self._refresh()

    def count(self) -> int:
        return len(self._items)

    def item(self, index) -> Crumb | None:
        """Crumb by position, or by route key when handed a non-integer."""
        if isinstance(index, int):
            return self._items[index] if 0 <= index < len(self._items) else None
        return self.item(self.key_index(index))

    def key_index(self, key) -> int:
        """Position of the crumb whose ``data`` equals ``key`` (-1 when absent)."""
        for index, crumb in enumerate(self._items):
            if crumb.data == key:
                return index
        return -1

    def path(self) -> list[str]:
        return [crumb.text for crumb in self._items]

    def set_item_text(self, index: int, text: str) -> None:
        crumb = self.item(index)
        if crumb is not None:
            crumb.text = text or ""
            self._refresh()

    # -- pulseui-compatible route-key API -------------------------------
    # pulseui: ``addItem(routeKey, text)`` / ``setCurrentItem(routeKey)``.
    def addItem(self, routeKey, text=None) -> int:  # noqa: N802, N803
        """Append a step. ``(routeKey, text)``; a lone argument is the text."""
        if text is None:
            text, key = str(routeKey), routeKey
        else:
            key = routeKey
        return self.add_item(str(text), data=key)

    def itemAt(self, index: int) -> Crumb | None:  # noqa: N802
        return self.item(index)

    def setItemText(self, routeKey, text: str) -> None:  # noqa: N802, N803
        self.set_item_text(self.key_index(routeKey), text)

    def currentItem(self) -> Crumb | None:  # noqa: N802
        return self.item(self._current)

    def setCurrentItem(self, routeKey) -> None:  # noqa: N802, N803
        if isinstance(routeKey, int):
            self.set_current_index(routeKey)
            return
        self.set_current_index(self.key_index(routeKey))

    def popItem(self) -> None:  # noqa: N802
        """Drop the last step (pulseui's ``popItem``)."""
        if not self._items:
            return
        self._items.pop()
        self._current = min(self._current, len(self._items) - 1)
        self._hover = -1
        self._refresh()

    # -- current --------------------------------------------------------
    def current_index(self) -> int:
        return self._current

    def current_text(self) -> str:
        crumb = self.item(self._current)
        return crumb.text if crumb is not None else ""

    def set_current_index(self, index: int, *, emit: bool = True) -> None:
        if index != -1 and not (0 <= index < len(self._items)):
            return
        if index == self._current:
            return
        self._current = index
        self._hover = -1
        self.update()
        if emit:
            self.currentChanged.emit(index)

    def truncate_to(self, index: int, *, emit: bool = True) -> None:
        """Cut the trail after ``index`` — the usual response to a link click."""
        if not (0 <= index < len(self._items)):
            return
        del self._items[index + 1 :]
        changed = self._current != index
        self._current = index
        self._hover = -1
        self._refresh()
        if changed and emit:
            self.currentChanged.emit(index)

    def _refresh(self) -> None:
        self.updateGeometry()
        self.update()

    # -- geometry -------------------------------------------------------
    def _text_widths(self) -> list[float]:
        normal = QFontMetricsF(self.font(CRUMB_FONT))
        bold = QFontMetricsF(self.font(CRUMB_FONT_CURRENT))
        return [
            max(normal.horizontalAdvance(c.text), bold.horizontalAdvance(c.text))
            for c in self._items
        ]

    def _cells(self) -> list[tuple[int, float, float]]:
        """``(crumb index or -1 for the ellipsis, x, width)`` left to right."""
        n = len(self._items)
        if n == 0:
            return []
        widths = self._text_widths()
        available = max(0.0, float(self.width()) - PAD_X * 2)
        if sum(widths) + SEP_W * (n - 1) <= available:
            chosen: list[int] = list(range(n))
            folded = False
        elif widths[0] + widths[n - 1] + SEP_W * 3 > available:
            # Not even the first and the last crumb fit: keep the current step and
            # let it elide. A path this narrow is a layout bug, not a state to show.
            return [(n - 1, float(PAD_X), available)]
        else:
            # Keep the first crumb and grow the tail backwards until the budget runs out.
            tail = [n - 1]
            budget = available - widths[0] - widths[n - 1] - SEP_W * 3
            cursor = n - 2
            while cursor > 0 and widths[cursor] + SEP_W <= budget:
                budget -= widths[cursor] + SEP_W
                tail.insert(0, cursor)
                cursor -= 1
            chosen = [0, *tail]
            folded = cursor > 0

        # The fold always sits just after the first crumb: the root stays visible so
        # the trail still says where it starts.
        slots = [chosen[0], ELLIPSIS, *chosen[1:]] if folded else chosen
        cells: list[tuple[int, float, float]] = []
        x = float(PAD_X)
        for position, index in enumerate(slots):
            if position:
                x += SEP_W
            width = float(ELLIPSIS_W) if index == ELLIPSIS else float(widths[index])
            cells.append((index, x, width))
            x += width
        return cells

    def sizeHint(self) -> QSize:  # noqa: N802
        widths = self._text_widths()
        if not widths:
            return QSize(PAD_X * 2, HEIGHT)
        total = sum(widths) + SEP_W * (len(widths) - 1) + PAD_X * 2
        return QSize(int(round(total)), HEIGHT)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(PAD_X * 2 + ELLIPSIS_W, HEIGHT)

    def _cell_at(self, point) -> int:
        for index, x, width in self._cells():
            if QRectF(x, 0, width, self.height()).contains(point):
                return index
        return -1

    def _is_clickable(self, index: int) -> bool:
        crumb = self.item(index)
        return crumb is not None and crumb.enabled and index != self._current

    # -- painting -------------------------------------------------------
    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        palette = self.tokens.palette
        cells = self._cells()
        for position, (index, x, width) in enumerate(cells):
            cell = QRectF(x, rect.top(), width, rect.height())
            if index == ELLIPSIS:
                draw_text(
                    painter,
                    cell,
                    "…",
                    self.font(CRUMB_FONT),
                    QColor(palette.text_secondary),
                    Qt.AlignmentFlag.AlignCenter,
                )
            else:
                self._paint_crumb(painter, cell, index)
            if position:
                self._paint_separator(painter, rect, cells[position - 1], cells[position])

    def _paint_crumb(self, painter: QPainter, cell: QRectF, index: int) -> None:
        palette = self.tokens.palette
        crumb = self._items[index]
        active = index == self._current
        if not crumb.enabled:
            color = QColor(palette.text_disabled)
        elif active:
            color = QColor(palette.text)
        elif index == self._hover:
            color = QColor(palette.accent)
        else:
            color = QColor(palette.text_secondary)
        font = self.font(CRUMB_FONT_CURRENT if active else CRUMB_FONT)
        draw_text(
            painter,
            cell,
            elided(crumb.text, font, cell.width()),
            font,
            color,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )

    def _paint_separator(
        self,
        painter: QPainter,
        rect: QRectF,
        left: tuple[int, float, float],
        right: tuple[int, float, float],
    ) -> None:
        gap_left = left[1] + left[2]
        gap_width = right[1] - gap_left
        center_x = gap_left + gap_width / 2
        center_y = rect.center().y()
        path = QPainterPath()
        path.moveTo(center_x - 2.0, center_y - 3.4)
        path.lineTo(center_x + 1.8, center_y)
        path.lineTo(center_x - 2.0, center_y + 3.4)
        pen = QPen(with_alpha(self.tokens.palette.text_disabled, 210), 1.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.save()
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(pen)
        painter.drawPath(path)
        painter.restore()

    # -- interaction ----------------------------------------------------
    def _crumb_at(self, point) -> int:
        index = self._cell_at(point)
        return index if index >= 0 else -1

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        index = self._crumb_at(event.position())
        hover = index if self._is_clickable(index) else -1
        if hover != self._hover:
            self._hover = hover
            self.setCursor(
                Qt.CursorShape.PointingHandCursor
                if hover >= 0
                else Qt.CursorShape.ArrowCursor
            )
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._hover != -1:
            self._hover = -1
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            index = self._crumb_at(event.position())
            if self._is_clickable(index):
                self.linkActivated.emit(index)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        # The trail navigates on press; nothing to do on release.
        event.accept()


__all__ = ["Breadcrumb", "Crumb"]
