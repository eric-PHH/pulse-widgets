"""Pivot and SegmentedWidget — a horizontal switcher with a sliding indicator."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..core.paint import draw_text, elided, with_alpha
from ..theme.tokens import FontSpec
from .base import ControlWidget, blend

PIVOT_FONT = FontSpec(10, 500)
PIVOT_FONT_ACTIVE = FontSpec(10, 600)
HEIGHT = 40
PAD_X = 14
SEGMENT_PAD = 3
SEGMENT_HEIGHT = 32


@dataclass
class PivotItem:
    """One pivot tab: a route key, a label and an optional click hook."""

    routeKey: str  # noqa: N815 - pulseui naming
    text: str = ""
    onClick: object = None  # noqa: N815
    icon: object = None
    widget: QWidget | None = None


class Pivot(ControlWidget):
    """Underlined tab strip. ``currentItemChanged(routeKey)`` on every switch."""

    currentItemChanged = Signal(str)

    def __init__(self, parent: QWidget | None = None, *, font_size: float | None = None) -> None:
        super().__init__(parent)
        self._items: list[PivotItem] = []
        self._current = -1
        self._hover_index = -1
        self._indicator_length = 0.0
        self._indicator_color: QColor | None = None
        self._font_size = font_size
        self._slide: QRectF | None = None

        self._animation = QVariantAnimation(self)
        self._animation.setDuration(180)
        self._animation.valueChanged.connect(self._on_animation)
        self._start_rect = QRectF()
        self._end_rect = QRectF()

        self.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
        self.setFixedHeight(HEIGHT)

    # -- structure ------------------------------------------------------
    def addItem(self, routeKey, text="", onClick=None, icon=None):  # noqa: N802, N803
        return self.insertItem(len(self._items), routeKey, text, onClick, icon)

    def addWidget(self, routeKey, widget, onClick=None):  # noqa: N802, N803
        return self.insertWidget(len(self._items), routeKey, widget, onClick)

    def insertItem(self, index, routeKey, text="", onClick=None, icon=None):  # noqa: N802, N803
        index = max(0, min(index, len(self._items)))
        current = self.currentItem()
        self._items.insert(index, PivotItem(routeKey, str(text or routeKey), onClick, icon))
        self._current = self._items.index(current) if current is not None else -1
        if self._current < 0 and self._items:
            self._set_current(0, animate=False, emit=False)
        self.updateGeometry()
        self.update()
        return index

    def insertWidget(self, index, routeKey, widget, onClick=None):  # noqa: N802, N803
        index = self.insertItem(index, routeKey, _widget_text(widget), onClick)
        self._items[index].widget = widget
        return index

    def removeWidget(self, routeKey) -> None:  # noqa: N802, N803
        index = self._index_of(routeKey)
        if index < 0:
            return
        current = self.currentItem()
        item = self._items.pop(index)
        if item.widget is not None:
            item.widget.setParent(None)
        self._animation.stop()
        self._slide = None
        if current is not None and current in self._items:
            self._current = self._items.index(current)
        else:
            self._current = -1
            self._set_current(min(index, len(self._items) - 1), animate=False, emit=False)
        self.updateGeometry()
        self.update()

    def clear(self) -> None:
        self._animation.stop()
        self._slide = None
        self._items.clear()
        self._current = -1
        self._hover_index = -1
        self.updateGeometry()
        self.update()

    def count(self) -> int:
        return len(self._items)

    def item(self, routeKey) -> PivotItem | None:  # noqa: N803
        index = self._index_of(routeKey)
        return self._items[index] if index >= 0 else None

    def widget(self, routeKey):  # noqa: N803
        item = self.item(routeKey)
        return item.widget if item is not None else None

    def setItemText(self, routeKey, text: str) -> None:  # noqa: N802, N803
        item = self.item(routeKey)
        if item is None:
            return
        item.text = str(text or "")
        self.updateGeometry()
        self.update()

    def route_keys(self) -> list[str]:
        return [item.routeKey for item in self._items]

    # -- current --------------------------------------------------------
    def currentItem(self) -> PivotItem | None:  # noqa: N802
        return self._items[self._current] if 0 <= self._current < len(self._items) else None

    def currentRouteKey(self) -> str:  # noqa: N802
        item = self.currentItem()
        return item.routeKey if item is not None else ""

    def setCurrentItem(self, routeKey) -> None:  # noqa: N802, N803
        index = routeKey if isinstance(routeKey, int) else self._index_of(routeKey)
        if index >= 0:
            self._set_current(index)

    def currentIndex(self) -> int:  # noqa: N802
        return self._current

    # -- styling --------------------------------------------------------
    def setIndicatorLength(self, length: float) -> None:  # noqa: N802
        self._indicator_length = max(0.0, float(length))
        self.update()

    def indicatorLength(self) -> float:  # noqa: N802
        return self._indicator_length

    def setIndicatorColor(self, light, dark=None) -> None:  # noqa: N802
        self._indicator_color = QColor(light) if light is not None else None
        self.update()

    def setItemFontSize(self, size: float) -> None:  # noqa: N802
        self._font_size = float(size)
        self.updateGeometry()
        self.update()

    # -- geometry -------------------------------------------------------
    def _font(self, active: bool):
        spec = PIVOT_FONT_ACTIVE if active else PIVOT_FONT
        if self._font_size:
            spec = FontSpec(int(round(self._font_size)), spec.weight)
        return self.font(spec)

    def _item_rects(self) -> list[QRectF]:
        rects: list[QRectF] = []
        metrics = QFontMetricsF(self._font(False))
        x = 0.0
        for item in self._items:
            width = metrics.horizontalAdvance(item.text) + PAD_X * 2
            rects.append(QRectF(x, 0, width, HEIGHT))
            x += width
        return rects

    def indicator_rect(self, index: int) -> QRectF:
        rects = self._item_rects()
        if not (0 <= index < len(rects)):
            return QRectF()
        cell = rects[index]
        width = self._indicator_length or min(cell.width() - PAD_X, 48.0)
        return QRectF(cell.center().x() - width / 2, HEIGHT - 4, width, 3)

    def currentIndicatorGeometry(self) -> QRectF:  # noqa: N802
        return self.indicator_rect(self._current)

    def sizeHint(self) -> QSize:  # noqa: N802
        rects = self._item_rects()
        width = int(rects[-1].right()) if rects else 0
        return QSize(width, HEIGHT)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    # -- painting -------------------------------------------------------
    def _on_animation(self, value) -> None:
        start, end = self._start_rect, self._end_rect
        if start.isNull() or end.isNull():
            self._slide = None
        else:
            t = float(value)
            self._slide = QRectF(
                start.left() + (end.left() - start.left()) * t,
                start.top() + (end.top() - start.top()) * t,
                start.width() + (end.width() - start.width()) * t,
                start.height() + (end.height() - start.height()) * t,
            )
        self.update()

    def _paint_items(self, painter: QPainter, rects: list[QRectF]) -> None:
        palette = self.tokens.palette
        for index, item in enumerate(self._items):
            cell = rects[index]
            if index == self._current:
                color = QColor(palette.accent)
                font = self._font(True)
            elif index == self._hover_index and self.isEnabled():
                color = QColor(palette.text)
                font = self._font(False)
            else:
                color = QColor(
                    palette.text_secondary if self.isEnabled() else palette.text_disabled
                )
                font = self._font(False)
            text_rect = cell.adjusted(PAD_X, 0, -PAD_X, -4)
            draw_text(
                painter,
                text_rect,
                elided(item.text, font, text_rect.width()),
                font,
                color,
                Qt.AlignmentFlag.AlignCenter,
            )

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        rects = self._item_rects()
        if not rects:
            return
        self._paint_items(painter, rects)
        indicator = self._slide if self._slide is not None else self.indicator_rect(self._current)
        if indicator.isNull() or indicator.width() <= 0:
            return
        color = self._indicator_color or QColor(self.tokens.palette.accent)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(indicator, 1.5, 1.5)

    # -- interaction ----------------------------------------------------
    def _index_of(self, route_key) -> int:
        for index, item in enumerate(self._items):
            if item.routeKey == route_key:
                return index
        return -1

    def _index_at(self, point) -> int:
        rects = self._item_rects()
        x = point.x() - self.rect().left()
        for index, cell in enumerate(rects):
            if cell.left() <= x <= cell.right():
                return index
        return -1

    def _set_current(self, index: int, *, animate: bool = True, emit: bool = True) -> None:
        if not (0 <= index < len(self._items)):
            return
        old = self._current
        if index == old:
            return
        previous = self.indicator_rect(old) if old >= 0 else QRectF()
        self._current = index
        target = self.indicator_rect(index)
        self._animation.stop()
        self._slide = None
        if animate and not previous.isNull() and not target.isNull():
            self._start_rect = previous
            self._end_rect = target
            self._animation.setStartValue(0.0)
            self._animation.setEndValue(1.0)
            self._animation.start()
        self.update()
        item = self._items[index]
        if emit:
            self.currentItemChanged.emit(item.routeKey)
            if callable(item.onClick):
                item.onClick()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        index = self._index_at(event.position())
        if index != self._hover_index:
            self._hover_index = index
            self.update()
            if self.isEnabled():
                self.setCursor(
                    Qt.CursorShape.PointingHandCursor
                    if index >= 0
                    else Qt.CursorShape.ArrowCursor
                )
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover_index = -1
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if not self.isEnabled():
            return
        index = self._index_at(event.position())
        if index >= 0 and event.button() == Qt.MouseButton.LeftButton:
            self._set_current(index)
            event.accept()
            return
        super().mousePressEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if not self._items:
            return
        if event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Up):
            self._set_current(max(0, self._current - 1))
            event.accept()
            return
        if event.key() in (Qt.Key.Key_Right, Qt.Key.Key_Down):
            self._set_current(min(len(self._items) - 1, self._current + 1))
            event.accept()
            return
        super().keyPressEvent(event)


class SegmentedWidget(Pivot):
    """Same items, drawn as a segmented control with a filled pill."""

    def __init__(self, parent: QWidget | None = None, *, font_size: float | None = None) -> None:
        super().__init__(parent, font_size=font_size)
        self.setFixedHeight(SEGMENT_HEIGHT + SEGMENT_PAD * 2 + 2)

    def _track_rect(self) -> QRectF:
        rects = self._item_rects()
        if not rects:
            return QRectF()
        return QRectF(
            rects[0].left(),
            SEGMENT_PAD,
            rects[-1].right() - rects[0].left(),
            SEGMENT_HEIGHT,
        )

    def indicator_rect(self, index: int) -> QRectF:
        rects = self._item_rects()
        if not (0 <= index < len(rects)):
            return QRectF()
        cell = rects[index]
        return QRectF(
            cell.left() + SEGMENT_PAD,
            SEGMENT_PAD,
            cell.width() - SEGMENT_PAD * 2,
            SEGMENT_HEIGHT,
        )

    def sizeHint(self) -> QSize:  # noqa: N802
        rects = self._item_rects()
        width = int(rects[-1].right()) if rects else 0
        return QSize(width + SEGMENT_PAD, SEGMENT_HEIGHT + SEGMENT_PAD * 2 + 2)

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        rects = self._item_rects()
        if not rects:
            return
        palette = self.tokens.palette
        track = self._track_rect()
        radius = track.height() / 2

        painter.setPen(QPen(QColor(palette.border), self.tokens.shape.border_width))
        painter.setBrush(with_alpha(palette.text, 12))
        painter.drawRoundedRect(track, radius, radius)

        pill = self._slide if self._slide is not None else self.indicator_rect(self._current)
        if not pill.isNull() and pill.width() > 0:
            if self._indicator_color is not None:
                fill = QColor(self._indicator_color)
            else:
                fill = blend(QColor(palette.card), QColor(palette.bg), 0.25)
            painter.setPen(QPen(with_alpha(palette.border, 120), 1.0))
            painter.setBrush(fill)
            painter.drawRoundedRect(pill, min(pill.height(), pill.width()) / 2 - 1,
                                    min(pill.height(), pill.width()) / 2 - 1)

        for index, item in enumerate(self._items):
            cell = rects[index]
            if index == self._current:
                color = QColor(palette.text)
                font = self._font(True)
            elif index == self._hover_index and self.isEnabled():
                color = QColor(palette.text)
                font = self._font(False)
            else:
                color = QColor(
                    palette.text_secondary if self.isEnabled() else palette.text_disabled
                )
                font = self._font(False)
            text_rect = cell.adjusted(PAD_X, SEGMENT_PAD, -PAD_X, SEGMENT_PAD)
            draw_text(
                painter,
                text_rect,
                elided(item.text, font, text_rect.width()),
                font,
                color,
                Qt.AlignmentFlag.AlignCenter,
            )


def _widget_text(widget: QWidget) -> str:
    for getter in ("text", "title"):
        value = getattr(widget, getter, None)
        if callable(value):
            text = value()
            if isinstance(text, str) and text:
                return text
    return ""


__all__ = ["Pivot", "PivotItem", "SegmentedWidget"]
