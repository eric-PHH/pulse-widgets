"""Side navigation: grouped rows with a highlight that slides between them.

No ``QListWidget`` and no stylesheet. Sections fold with a click, items can carry
an ``QIcon`` and a badge count, and the selection highlight (accent pill plus a
left-hand bar) animates vertically instead of jumping.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QEasingCurve, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QIcon, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from ..core.paint import draw_text, elided, with_alpha
from ..theme.tokens import FontSpec
from .base import ControlWidget

ITEM_HEIGHT = 36
SECTION_HEIGHT = 28
PAD = 6
PAD_X = 12
ICON_SIZE = 18
GAP = 10
BADGE_HEIGHT = 18
INDICATOR_WIDTH = 3
ITEM_FONT = FontSpec(10, 400)
ITEM_FONT_ACTIVE = FontSpec(10, 600)
SECTION_FONT = FontSpec(9, 600)
BADGE_FONT = FontSpec(8, 600)


@dataclass
class NavItem:
    """One row. ``kind`` is ``"item"`` (selectable) or ``"section"`` (a header)."""

    text: str
    kind: str = "item"
    icon: QIcon | None = None
    data: object = None
    badge: str = ""
    enabled: bool = True
    foldable: bool = True
    folded: bool = False


class NavigationSidebar(ControlWidget):
    """Vertical navigation with sections, badges and a sliding highlight."""

    currentChanged = Signal(int)
    itemActivated = Signal(int)
    sectionToggled = Signal(int, bool)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        surface: str = "bg",
        width: int = 208,
    ) -> None:
        super().__init__(parent)
        self._rows: list[NavItem] = []
        self._index = -1
        self._hover = -1
        self._surface = surface
        self._from_y = 0.0
        self._from_h = 0.0
        self._to_y = 0.0
        self._to_h = 0.0
        self._progress = 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_animation)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setFixedWidth(width)

    # -- building -------------------------------------------------------
    def add_section(self, title: str, *, foldable: bool = True) -> int:
        """Append a header; following items belong to it until the next header."""
        self._rows.append(NavItem(title or "", kind="section", foldable=bool(foldable)))
        self._refresh_geometry()
        return len(self._rows) - 1

    def add_item(
        self,
        text: str,
        icon: QIcon | None = None,
        data: object = None,
        *,
        badge: str = "",
        enabled: bool = True,
    ) -> int:
        self._rows.append(
            NavItem(text or "", "item", icon, data, badge, bool(enabled))
        )
        self._refresh_geometry()
        return len(self._rows) - 1

    def clear(self) -> None:
        self._rows.clear()
        self._index = -1
        self._hover = -1
        self._from_y = self._to_y = 0.0
        self._progress = 1.0
        self._refresh_geometry()

    def count(self) -> int:
        return len(self._rows)

    def row(self, row: int) -> NavItem | None:
        return self._rows[row] if 0 <= row < len(self._rows) else None

    def is_section(self, row: int) -> bool:
        item = self.row(row)
        return item is not None and item.kind == "section"

    def row_text(self, row: int) -> str:
        item = self.row(row)
        return item.text if item is not None else ""

    def set_row_text(self, row: int, text: str) -> None:
        item = self.row(row)
        if item is not None:
            item.text = text or ""
            self.update()

    def set_badge(self, row: int, text: str) -> None:
        item = self.row(row)
        if item is not None:
            item.badge = text or ""
            self.update()

    def set_row_enabled(self, row: int, enabled: bool) -> None:
        item = self.row(row)
        if item is not None:
            item.enabled = bool(enabled)
            self.update()

    def surface(self) -> str:
        return self._surface

    def set_surface(self, surface: str) -> None:
        """What the panel paints behind the rows.

        ``"bg"`` fills with the theme background, ``"card"`` with the card colour, a
        hex colour fills with that, and ``"none"`` leaves the parent's background
        showing — use that when the panel sits on something the theme does not own.
        """
        self._surface = surface or "none"
        self.update()

    # -- folding --------------------------------------------------------
    def is_section_folded(self, row: int) -> bool:
        item = self.row(row)
        return item is not None and item.kind == "section" and item.folded

    def set_section_folded(self, row: int, folded: bool, *, notify: bool = True) -> None:
        item = self.row(row)
        if item is None or item.kind != "section" or not item.foldable:
            return
        folded = bool(folded)
        if item.folded == folded:
            return
        item.folded = folded
        # A folded section may hide the selection; the row keeps its index and the
        # highlight simply goes away until the section is opened again.
        self._refresh_geometry()
        if notify:
            self.sectionToggled.emit(row, folded)

    def toggle_section(self, row: int) -> None:
        self.set_section_folded(row, not self.is_section_folded(row))

    # -- selection ------------------------------------------------------
    def current_row(self) -> int:
        return self._index

    def current_data(self):
        item = self.row(self._index)
        return item.data if item is not None else None

    def set_current_row(self, row: int, *, animate: bool = True) -> None:
        if row != -1:
            item = self.row(row)
            if item is None or item.kind != "item" or not item.enabled:
                return
            if not self._is_visible(row):
                section = self._section_of(row)
                if section >= 0:
                    self.set_section_folded(section, False, notify=False)
        if row == self._index:
            return
        self._index = row
        self._strip_to_current(animate=animate)
        self.currentChanged.emit(row)

    def select_next(self) -> None:
        self._step(1)

    def select_previous(self) -> None:
        self._step(-1)

    def _step(self, delta: int) -> None:
        rows = self._visible_items()
        if not rows:
            return
        if self._index not in rows:
            self.set_current_row(rows[0] if delta > 0 else rows[-1])
            return
        position = rows.index(self._index)
        for offset in range(1, len(rows) + 1):
            candidate = rows[(position + delta * offset) % len(rows)]
            if self._rows[candidate].enabled:
                self.set_current_row(candidate)
                return

    def _edge(self, last: bool) -> None:
        rows = [row for row in self._visible_items() if self._rows[row].enabled]
        if rows:
            self.set_current_row(rows[-1] if last else rows[0])

    # -- geometry -------------------------------------------------------
    def _visible_rows(self) -> list[int]:
        """Row indices that currently take space, top to bottom."""
        visible: list[int] = []
        folded = False
        for row, item in enumerate(self._rows):
            if item.kind == "section":
                folded = item.folded and item.foldable
                visible.append(row)
            elif not folded:
                visible.append(row)
        return visible

    def _is_visible(self, row: int) -> bool:
        return row in self._visible_rows()

    def _visible_items(self) -> list[int]:
        return [row for row in self._visible_rows() if self._rows[row].kind == "item"]

    def _section_of(self, row: int) -> int:
        for candidate in range(row, -1, -1):
            if self._rows[candidate].kind == "section":
                return candidate
        return -1

    def _row_height(self, row: int) -> float:
        return SECTION_HEIGHT if self._rows[row].kind == "section" else ITEM_HEIGHT

    def _row_rect(self, row: int) -> QRectF:
        y = float(PAD)
        for candidate in self._visible_rows():
            height = self._row_height(candidate)
            if candidate == row:
                return QRectF(PAD_X - 6, y, self.width() - (PAD_X - 6) * 2, height)
            y += height
        return QRectF()

    def content_height(self) -> int:
        total = PAD * 2
        for row in self._visible_rows():
            total += int(self._row_height(row))
        return total

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self.width(), self.content_height())

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def _refresh_geometry(self) -> None:
        self.updateGeometry()
        self._strip_to_current(animate=False)
        self.update()

    def _row_at(self, point) -> int:
        for row in self._visible_rows():
            if self._row_rect(row).contains(point):
                return row
        return -1

    def _chevron_rect(self, row: int) -> QRectF:
        rect = self._row_rect(row)
        return QRectF(rect.left() + 6, rect.center().y() - 7, 14, 14)

    # -- highlight ------------------------------------------------------
    def _target_rect(self) -> QRectF:
        if self._index < 0 or not self._is_visible(self._index):
            return QRectF()
        return self._row_rect(self._index)

    def _strip_to_current(self, *, animate: bool) -> None:
        target = self._target_rect()
        if not animate or self._to_h <= 0 or target.isNull():
            self._from_y, self._from_h = target.top(), target.height()
            self._to_y, self._to_h = target.top(), target.height()
            self._progress = 1.0
            self.update()
            return
        start_y, start_h = self._current_highlight()
        self._from_y, self._from_h = start_y, start_h
        self._to_y, self._to_h = target.top(), target.height()
        self._progress = 0.0
        self._anim.stop()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def _current_highlight(self) -> tuple[float, float]:
        progress = max(0.0, min(1.0, self._progress))
        return (
            self._from_y + (self._to_y - self._from_y) * progress,
            self._from_h + (self._to_h - self._from_h) * progress,
        )

    def _on_animation(self, value) -> None:
        self._progress = float(value)
        self.update()

    # -- painting -------------------------------------------------------
    def _surface_color(self) -> QColor | None:
        palette = self.tokens.palette
        if self._surface == "card":
            return QColor(palette.card)
        if self._surface == "bg":
            return QColor(palette.bg)
        if self._surface in ("", "none", "transparent", None):
            return None
        return QColor(self._surface)

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        tokens = self.tokens
        radius = tokens.shape.radius_control
        surface = self._surface_color()
        if surface is not None:
            painter.fillRect(rect, surface)

        highlight_y, highlight_h = self._current_highlight()
        if highlight_h > 0:
            self._paint_highlight(painter, rect, highlight_y, highlight_h, radius)

        for row in self._visible_rows():
            item = self._rows[row]
            row_rect = self._row_rect(row)
            if item.kind == "section":
                self._paint_section(painter, row, item, row_rect)
            else:
                self._paint_item(painter, row, item, row_rect)

    def _paint_highlight(
        self, painter: QPainter, rect: QRectF, top: float, height: float, radius: float
    ) -> None:
        palette = self.tokens.palette
        pill = QRectF(PAD_X - 6, top + 2, rect.width() - (PAD_X - 6) * 2, height - 4)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(palette.accent, 30))
        painter.drawRoundedRect(pill, radius, radius)
        bar = QRectF(pill.left() + 1, pill.top() + 6, INDICATOR_WIDTH, pill.height() - 12)
        painter.setBrush(QColor(palette.accent))
        painter.drawRoundedRect(bar, INDICATOR_WIDTH / 2, INDICATOR_WIDTH / 2)

    def _paint_section(self, painter: QPainter, row: int, item: NavItem, rect: QRectF) -> None:
        palette = self.tokens.palette
        font = self.font(SECTION_FONT)
        color = QColor(palette.text_secondary)
        left = rect.left() + 6
        # Always reserve the chevron column so headers line up whether they fold or not.
        if item.foldable:
            self._paint_chevron(painter, self._chevron_rect(row), item.folded, color)
        left += 20
        text_rect = QRectF(left, rect.top(), max(0.0, rect.right() - left - 4), rect.height())
        draw_text(painter, text_rect, elided(item.text, font, text_rect.width()), font, color)

    def _paint_chevron(
        self, painter: QPainter, rect: QRectF, folded: bool, color: QColor
    ) -> None:
        center = rect.center()
        painter.save()
        painter.translate(center)
        painter.rotate(-90.0 if folded else 0.0)
        path = QPainterPath()
        path.moveTo(-2.6, -1.6)
        path.lineTo(0.0, 2.0)
        path.lineTo(2.6, -1.6)
        pen = QPen(color, 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        painter.restore()

    def _paint_item(self, painter: QPainter, row: int, item: NavItem, rect: QRectF) -> None:
        palette = self.tokens.palette
        active = row == self._index
        if not active and row == self._hover and item.enabled:
            radius = self.tokens.shape.radius_control
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(palette.text, 14))
            painter.drawRoundedRect(rect.adjusted(0, 2, 0, -2), radius, radius)

        if not item.enabled:
            color = QColor(palette.text_disabled)
        elif active:
            color = QColor(palette.accent)
        else:
            color = QColor(palette.text)

        left = rect.left() + PAD_X + 8
        if item.icon is not None and not item.icon.isNull():
            icon_rect = QRectF(left, rect.center().y() - ICON_SIZE / 2, ICON_SIZE, ICON_SIZE)
            item.icon.paint(painter, icon_rect.toRect())
            left += ICON_SIZE + GAP

        right = rect.right() - 6
        if item.badge:
            right = self._paint_badge(painter, item, rect, right, active)

        font = self.font(ITEM_FONT_ACTIVE if active else ITEM_FONT)
        text_rect = QRectF(left, rect.top(), max(0.0, right - left - 4), rect.height())
        draw_text(painter, text_rect, elided(item.text, font, text_rect.width()), font, color)

    def _paint_badge(
        self, painter: QPainter, item: NavItem, rect: QRectF, right: float, active: bool
    ) -> float:
        palette = self.tokens.palette
        font = self.font(BADGE_FONT)
        metrics = QFontMetricsF(font)
        width = max(BADGE_HEIGHT, metrics.horizontalAdvance(item.badge) + 12)
        badge = QRectF(right - width, rect.center().y() - BADGE_HEIGHT / 2, width, BADGE_HEIGHT)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(
            with_alpha(palette.accent, 46)
            if active
            else with_alpha(palette.text, 22)
        )
        painter.drawRoundedRect(badge, BADGE_HEIGHT / 2, BADGE_HEIGHT / 2)
        color = QColor(palette.accent) if active else QColor(palette.text_secondary)
        draw_text(painter, badge, item.badge, font, color, Qt.AlignmentFlag.AlignCenter)
        return badge.left() - 6

    # -- interaction ----------------------------------------------------
    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        row = self._row_at(event.position())
        if row != self._hover:
            self._hover = row
            item = self.row(row)
            clickable = item is not None and (
                (item.kind == "section" and item.foldable)
                or (item.kind == "item" and item.enabled)
            )
            self.setCursor(
                Qt.CursorShape.PointingHandCursor if clickable else Qt.CursorShape.ArrowCursor
            )
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._hover != -1:
            self._hover = -1
            self.update()
        super().leaveEvent(event)

    def _activate(self, row: int) -> None:
        item = self.row(row)
        if item is None:
            return
        if item.kind == "section":
            if item.foldable:
                self.toggle_section(row)
            return
        if not item.enabled:
            return
        self.set_current_row(row)
        self.itemActivated.emit(row)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            row = self._row_at(event.position())
            item = self.row(row)
            if item is not None and item.kind == "item" and item.enabled:
                self.set_current_row(row)
                self.itemActivated.emit(row)
            elif item is not None and item.kind == "section" and item.foldable:
                self.toggle_section(row)
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        key = event.key()
        if key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
            self._step(1 if key == Qt.Key.Key_Down else -1)
            event.accept()
            return
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            section = self._section_of(self._index) if self._index >= 0 else -1
            if section >= 0 and self._rows[section].foldable:
                self.set_section_folded(section, key == Qt.Key.Key_Left)
            event.accept()
            return
        if key == Qt.Key.Key_Home:
            self._edge(last=False)
            event.accept()
            return
        if key == Qt.Key.Key_End:
            self._edge(last=True)
            event.accept()
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            if self._index >= 0:
                self.itemActivated.emit(self._index)
            event.accept()
            return
        super().keyPressEvent(event)


__all__ = ["NavItem", "NavigationSidebar"]
