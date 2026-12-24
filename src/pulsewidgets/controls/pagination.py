"""Pagination: page buttons with folded ranges and a sliding window.

No ``QToolButton`` per page and no stylesheet — one widget paints every button,
so the window can shrink to fit and the current page is just a filled rounded
rect. Clicking a ``…`` jumps the window instead of being inert, which is what
people expect from a pager.
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from ..core.paint import draw_text, with_alpha
from ..theme.tokens import FontSpec
from .base import ControlWidget

BUTTON = 28
GAP = 2
CHEVRON = 26
FONT = FontSpec(9, 400)
FONT_CURRENT = FontSpec(9, 600)

PREV = "prev"
NEXT = "next"
PAGE = "page"
ELLIPSIS = "ellipsis"


class Pagination(ControlWidget):
    """``‹ 1 … 5 6 [7] 8 9 … 20 ›`` — 1-based pages, folded to ``max_buttons`` slots."""

    pageChanged = Signal(int)

    def __init__(
        self,
        parent=None,
        *,
        page_count: int = 1,
        current: int = 1,
        max_buttons: int = 7,
    ) -> None:
        super().__init__(parent)
        self._page_count = max(0, int(page_count))
        self._max_buttons = max(5, int(max_buttons))
        self._current = 1
        self._hover: tuple[str, int] | None = None
        self.setFixedHeight(BUTTON)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        if self._page_count:
            self._current = max(1, min(int(current), self._page_count))

    # -- API ------------------------------------------------------------
    def page_count(self) -> int:
        return self._page_count

    def set_page_count(self, count: int, *, current: int | None = None) -> None:
        self._page_count = max(0, int(count))
        target = self._current if current is None else int(current)
        self._current = max(1, min(target, self._page_count)) if self._page_count else 1
        self._hover = None
        self._refresh()

    def max_buttons(self) -> int:
        return self._max_buttons

    def set_max_buttons(self, count: int) -> None:
        """How many page slots the pager may take, ``…`` and both ends included."""
        self._max_buttons = max(5, int(count))
        self._refresh()

    def current_page(self) -> int:
        return self._current

    def set_current_page(self, page: int, *, emit: bool = True) -> None:
        if not self._page_count:
            return
        page = max(1, min(int(page), self._page_count))
        if page == self._current:
            return
        self._current = page
        self._hover = None
        self._refresh()
        if emit:
            self.pageChanged.emit(page)

    def next_page(self, *, emit: bool = True) -> None:
        self.set_current_page(self._current + 1, emit=emit)

    def previous_page(self, *, emit: bool = True) -> None:
        self.set_current_page(self._current - 1, emit=emit)

    def is_at_start(self) -> bool:
        return self._current <= 1

    def is_at_end(self) -> bool:
        return self._current >= self._page_count

    def _refresh(self) -> None:
        self.updateGeometry()
        self.update()

    # -- cells ----------------------------------------------------------
    def pages(self) -> list[int]:
        """The page slots on show, ``-1`` meaning a folded range."""
        n = self._page_count
        if n <= 0:
            return []
        limit = max(5, self._max_buttons)
        if n <= limit:
            return list(range(1, n + 1))
        inner = limit - 2
        current = self._current
        if current <= inner - 1:
            return [*range(1, inner + 1), -1, n]
        if current >= n - inner + 2:
            return [1, -1, *range(n - inner + 1, n + 1)]
        span = max(1, limit - 4)
        start = current - span // 2
        end = start + span - 1
        return [1, -1, *range(start, end + 1), -1, n]

    def _cells(self) -> list[tuple[str, int, float, float]]:
        """``(kind, value, x, width)`` left to right.

        For a folded range the value is ``-1`` when the gap is behind the current
        page and ``-2`` when it is ahead, which is the direction a click walks.
        """
        cells: list[tuple[str, int, float, float]] = []
        if self._page_count <= 0:
            return cells
        pages = self.pages()
        current_slot = pages.index(self._current) if self._current in pages else -1
        x = 0.0
        cells.append((PREV, 0, x, CHEVRON))
        x += CHEVRON + GAP
        for position, page in enumerate(pages):
            if page != -1:
                cells.append((PAGE, page, x, float(BUTTON)))
            else:
                ahead = position > current_slot
                cells.append((ELLIPSIS, -2 if ahead else -1, x, float(BUTTON)))
            x += BUTTON + GAP
        cells.append((NEXT, 0, x, CHEVRON))
        return cells

    def sizeHint(self) -> QSize:  # noqa: N802
        cells = self._cells()
        if not cells:
            return QSize(CHEVRON * 2 + GAP, BUTTON)
        last = cells[-1]
        return QSize(int(round(last[2] + last[3])), BUTTON)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def _cell_at(self, point) -> tuple[str, int] | None:
        for kind, value, x, width in self._cells():
            if QRectF(x, 0, width, self.height()).contains(point):
                return kind, value
        return None

    def _is_enabled(self, kind: str, value: int) -> bool:
        if kind == PREV:
            return not self.is_at_start()
        if kind == NEXT:
            return not self.is_at_end()
        return kind in (PAGE, ELLIPSIS)

    # -- painting -------------------------------------------------------
    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        palette = self.tokens.palette
        current_font = self.font(FONT_CURRENT)
        for kind, value, x, width in self._cells():
            cell = QRectF(x, rect.top(), width, rect.height())
            enabled = self._is_enabled(kind, value)
            hovered = self._hover == (kind, value) and enabled
            if kind in (PREV, NEXT):
                color = QColor(palette.text if enabled else palette.text_disabled)
                if hovered:
                    color = QColor(palette.accent)
                self._paint_chevron(painter, cell, forward=kind == NEXT, color=color)
                continue
            if hovered and value != self._current:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(palette.text, 20))
                radius = self.tokens.shape.radius_control
                painter.drawRoundedRect(cell.adjusted(1, 2, -1, -2), radius, radius)
            if kind == ELLIPSIS:
                draw_text(
                    painter,
                    cell,
                    "…",
                    current_font,
                    QColor(palette.accent if hovered else palette.text_secondary),
                    Qt.AlignmentFlag.AlignCenter,
                )
                continue
            if value == self._current:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(palette.accent_hover if hovered else palette.accent))
                radius = self.tokens.shape.radius_control
                painter.drawRoundedRect(cell.adjusted(1, 2, -1, -2), radius, radius)
                # Same white-on-accent as a primary button, in both themes.
                color = QColor("#FFFFFF")
            else:
                color = QColor(palette.accent if hovered else palette.text)
            draw_text(
                painter,
                cell,
                str(value),
                current_font if value == self._current else self.font(FONT),
                color,
                Qt.AlignmentFlag.AlignCenter,
            )

    def _paint_chevron(self, painter: QPainter, cell: QRectF, *, forward: bool, color) -> None:
        center = cell.center()
        direction = 1.0 if forward else -1.0
        path = QPainterPath()
        path.moveTo(center.x() - 2.4 * direction, center.y() - 4.2)
        path.lineTo(center.x() + 2.2 * direction, center.y())
        path.lineTo(center.x() - 2.4 * direction, center.y() + 4.2)
        pen = QPen(color, 1.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.save()
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(pen)
        painter.drawPath(path)
        painter.restore()

    # -- interaction ----------------------------------------------------
    def _activate(self, cell: tuple[str, int] | None) -> None:
        if cell is None:
            return
        kind, value = cell
        if not self._is_enabled(kind, value):
            return
        if kind == PREV:
            self.previous_page()
        elif kind == NEXT:
            self.next_page()
        elif kind == PAGE:
            self.set_current_page(value)
        elif kind == ELLIPSIS:
            step = max(1, self._max_buttons - 2)
            self.set_current_page(self._current + step if value == -2 else self._current - step)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        cell = self._cell_at(event.position())
        hover = cell if cell is not None and self._is_enabled(*cell) else None
        if hover != self._hover:
            self._hover = hover
            self.setCursor(
                Qt.CursorShape.PointingHandCursor
                if hover is not None and hover[0] in (PREV, NEXT, PAGE, ELLIPSIS)
                else Qt.CursorShape.ArrowCursor
            )
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._hover is not None:
            self._hover = None
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self._activate(self._cell_at(event.position()))
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        event.accept()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        key = event.key()
        if key == Qt.Key.Key_Left:
            self.previous_page()
        elif key == Qt.Key.Key_Right:
            self.next_page()
        elif key == Qt.Key.Key_Home:
            self.set_current_page(1)
        elif key == Qt.Key.Key_End:
            self.set_current_page(self._page_count)
        else:
            super().keyPressEvent(event)
            return
        event.accept()


__all__ = ["Pagination"]
