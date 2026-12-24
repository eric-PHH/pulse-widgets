"""Tab view: a painted tab strip above a stacked page area.

No ``QTabWidget`` / ``QTabBar``. The strip is drawn with the theme tokens — a
hover pill, the active label in the accent colour and an underline that slides
between tabs with ``QVariantAnimation`` — and the pages are plain children of a
``QStackedWidget``, so a tab can hold any widget you already have.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QEasingCurve, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QStackedWidget, QVBoxLayout, QWidget

from ..core.paint import draw_text, elided, with_alpha
from ..theme.tokens import FontSpec
from .base import ControlWidget

TAB_FONT = FontSpec(10, 400)
TAB_FONT_ACTIVE = FontSpec(10, 600)
TAB_HEIGHT = 38
TAB_PAD_X = 14
TAB_GAP = 2
CLOSE_W = 20
MIN_TAB_WIDTH = 56
INDICATOR_HEIGHT = 2.5


@dataclass
class TabEntry:
    """One tab: the label, the page it shows and its flags."""

    text: str
    widget: QWidget
    closable: bool | None = None
    enabled: bool = True
    data: object = None


class TabView(QWidget):
    """A tab strip plus a page area, with Qt-style names for the usual calls.

    ``closable`` sets the default for every tab; a per-tab flag overrides it.
    Picking the close button only emits ``tabCloseRequested(index)`` — removing
    the page stays your decision, the same contract as ``QTabWidget``.
    """

    currentChanged = Signal(int)
    tabCloseRequested = Signal(int)
    tabAdded = Signal(int)
    tabRemoved = Signal(int)

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        closable: bool = False,
        document_mode: bool = False,
    ) -> None:
        super().__init__(parent)
        self._tabs: list[TabEntry] = []
        self._index = -1
        self._closable = bool(closable)
        self._document_mode = bool(document_mode)
        self._strip = _TabStrip(self)
        self._stack = QStackedWidget(self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._strip)
        layout.addWidget(self._stack, 1)

    # -- structure ------------------------------------------------------
    def add_tab(
        self,
        text: str,
        widget: QWidget | None = None,
        *,
        closable: bool | None = None,
        data: object = None,
    ) -> int:
        return self.insert_tab(len(self._tabs), text, widget, closable=closable, data=data)

    def insert_tab(
        self,
        index: int,
        text: str,
        widget: QWidget | None = None,
        *,
        closable: bool | None = None,
        data: object = None,
    ) -> int:
        index = max(0, min(index, len(self._tabs)))
        page = widget if widget is not None else QWidget()
        item = TabEntry(text or "", page, closable, True, data)
        current = self._tabs[self._index] if self._index >= 0 else None

        self._tabs.insert(index, item)
        self._stack.insertWidget(index, page)
        self._index = self._find(current) if current is not None else -1

        self.tabAdded.emit(index)
        if current is None:
            self._set_index(index, animate=False)
        else:
            self._stack.setCurrentIndex(self._index)
            self._strip.set_current(self._index, animate=False)
        self._strip.updateGeometry()
        return index

    def remove_tab(self, index: int) -> None:
        if not 0 <= index < len(self._tabs):
            return
        item = self._tabs.pop(index)
        self._stack.removeWidget(item.widget)
        item.widget.setParent(None)
        item.widget.deleteLater()
        self.tabRemoved.emit(index)

        if not self._tabs:
            self._index = -1
            self._strip.reset_indicator()
            self._strip.updateGeometry()
            self._strip.update()
            self.currentChanged.emit(-1)
            return

        if index < self._index:
            self._index -= 1
            self._stack.setCurrentIndex(self._index)
            self._strip.set_current(self._index, animate=False)
        elif index == self._index:
            self._index = min(index, len(self._tabs) - 1)
            self._stack.setCurrentIndex(self._index)
            self._strip.set_current(self._index, animate=False)
            self.currentChanged.emit(self._index)
        self._strip.updateGeometry()
        self._strip.update()

    def clear(self) -> None:
        while self._tabs:
            self.remove_tab(len(self._tabs) - 1)

    def count(self) -> int:
        return len(self._tabs)

    def tabs(self) -> list[TabEntry]:
        return list(self._tabs)

    # -- per-tab accessors ----------------------------------------------
    def tab_text(self, index: int) -> str:
        return self._tabs[index].text if 0 <= index < len(self._tabs) else ""

    def set_tab_text(self, index: int, text: str) -> None:
        if 0 <= index < len(self._tabs):
            self._tabs[index].text = text or ""
            self._strip.updateGeometry()
            self._strip.update()

    def tab_data(self, index: int):
        return self._tabs[index].data if 0 <= index < len(self._tabs) else None

    def set_tab_data(self, index: int, data) -> None:
        if 0 <= index < len(self._tabs):
            self._tabs[index].data = data

    def is_tab_enabled(self, index: int) -> bool:
        return self._tabs[index].enabled if 0 <= index < len(self._tabs) else False

    def set_tab_enabled(self, index: int, enabled: bool) -> None:
        if 0 <= index < len(self._tabs):
            self._tabs[index].enabled = bool(enabled)
            self._strip.update()

    def widget(self, index: int) -> QWidget | None:
        return self._tabs[index].widget if 0 <= index < len(self._tabs) else None

    def widgets(self) -> list[QWidget]:
        return [item.widget for item in self._tabs]

    def index_of(self, widget: QWidget) -> int:
        for index, item in enumerate(self._tabs):
            if item.widget is widget:
                return index
        return -1

    # -- close buttons ---------------------------------------------------
    def tabs_closable(self) -> bool:
        return self._closable

    def set_tabs_closable(self, closable: bool) -> None:
        self._closable = bool(closable)
        self._strip.update()

    def is_tab_closable(self, index: int) -> bool:
        """Whether ``index`` shows a close button right now."""
        if not 0 <= index < len(self._tabs):
            return False
        flag = self._tabs[index].closable
        return self._closable if flag is None else flag

    def set_tab_closable(self, index: int, closable: bool | None) -> None:
        if 0 <= index < len(self._tabs):
            self._tabs[index].closable = closable
            self._strip.updateGeometry()
            self._strip.update()

    # -- selection -------------------------------------------------------
    def current_index(self) -> int:
        return self._index

    def current_widget(self) -> QWidget | None:
        return self.widget(self._index)

    def set_current_index(self, index: int, *, animate: bool = True) -> None:
        self._set_index(index, animate=animate)

    def set_current_widget(self, widget: QWidget) -> None:
        index = self.index_of(widget)
        if index >= 0:
            self._set_index(index)

    def activate_next(self) -> None:
        self._step(1)

    def activate_previous(self) -> None:
        self._step(-1)

    def document_mode(self) -> bool:
        return self._document_mode

    def set_document_mode(self, enabled: bool) -> None:
        """Share the strip width evenly between tabs, like a document well."""
        self._document_mode = bool(enabled)
        self._strip.updateGeometry()
        self._strip.update()

    # -- pulseui-compatible names ---------------------------------------
    # This package spells tabs ``add_tab(text, widget)``; pulseui's TabWidget
    # spells them ``addTab(widget, label)`` and carries a route key instead of
    # a data payload. ``addTab`` / ``insertTab`` accept either order, and
    # ``addPage`` is the unambiguous pulseui entry point.
    def addTab(self, first, second=None, icon=None, routeKey=None) -> int:  # noqa: N802, N803
        if isinstance(first, QWidget):
            return self.add_tab(str(second or ""), first, data=routeKey)
        return self.add_tab(str(first or ""), second, data=routeKey)

    def addPage(self, widget, label="", icon=None, routeKey=None) -> int:  # noqa: N802, N803
        return self.add_tab(str(label or ""), widget, data=routeKey)

    def insertTab(self, index, first, second=None, icon=None, routeKey=None) -> int:  # noqa: N802, N803
        if isinstance(first, QWidget):
            return self.insert_tab(index, str(second or ""), first, data=routeKey)
        return self.insert_tab(index, str(first or ""), second, data=routeKey)

    def currentWidget(self):  # noqa: N802
        return self.current_widget()

    def set_moveable(self, movable: bool) -> None:
        """Tabs stay where they are put; the flag is kept so pulseui code runs."""
        self._movable = bool(movable)

    def setMovable(self, movable: bool) -> None:  # noqa: N802
        self.set_moveable(movable)

    def isMovable(self) -> bool:  # noqa: N802
        return getattr(self, "_movable", False)

    def _set_index(self, index: int, *, animate: bool = True) -> None:
        if index != -1 and not (0 <= index < len(self._tabs)):
            return
        if index != -1 and not self._tabs[index].enabled:
            return
        if index == self._index:
            return
        self._index = index
        self._stack.setCurrentIndex(index)
        self._strip.set_current(index, animate=animate)
        self._strip.update()
        self.currentChanged.emit(index)

    def _step(self, delta: int) -> None:
        count = len(self._tabs)
        if not count:
            return
        index = self._index
        for _ in range(count):
            index = (0 if delta > 0 else count - 1) if index < 0 else (index + delta) % count
            if self._tabs[index].enabled:
                self._set_index(index)
                return

    def _edge(self, last: bool) -> None:
        order = range(len(self._tabs) - 1, -1, -1) if last else range(len(self._tabs))
        for index in order:
            if self._tabs[index].enabled:
                self._set_index(index)
                return

    def _find(self, item: TabEntry | None) -> int:
        if item is None:
            return -1
        for index, candidate in enumerate(self._tabs):
            if candidate is item:
                return index
        return -1

    # -- Qt spellings ----------------------------------------------------
    removeTab = remove_tab
    tabText = tab_text
    setTabText = set_tab_text
    setTabEnabled = set_tab_enabled
    setTabsClosable = set_tabs_closable
    tabsClosable = tabs_closable
    currentIndex = current_index
    setCurrentIndex = set_current_index
    indexOf = index_of
    setDocumentMode = set_document_mode
    documentMode = document_mode


class _TabStrip(ControlWidget):
    """The painted strip. Owns hover, scroll offset and the sliding underline."""

    def __init__(self, view: TabView) -> None:
        super().__init__(view)
        self._view = view
        self._hover = -1
        self._hover_close = -1
        self._press_index = -1
        self._offset = 0.0
        self._from_rect = QRectF()
        self._to_rect = QRectF()
        self._progress = 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_animation)
        self.setFixedHeight(TAB_HEIGHT)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(int(self.total_width()), TAB_HEIGHT)

    # -- geometry -------------------------------------------------------
    def tab_width(self, index: int) -> float:
        tabs = self._view._tabs
        if not 0 <= index < len(tabs):
            return 0.0
        if self._view.document_mode() and tabs:
            share = (self.width() - TAB_GAP * (len(tabs) + 1)) / len(tabs)
            return max(MIN_TAB_WIDTH, share)
        metrics = QFontMetricsF(self.font(TAB_FONT_ACTIVE))
        width = metrics.horizontalAdvance(tabs[index].text) + TAB_PAD_X * 2
        if self._close_visible(index):
            width += CLOSE_W
        return max(MIN_TAB_WIDTH, width)

    def tab_rects(self) -> list[QRectF]:
        rects: list[QRectF] = []
        x = TAB_GAP - self._offset
        for index in range(len(self._view._tabs)):
            width = self.tab_width(index)
            rects.append(QRectF(x, 0.0, width, TAB_HEIGHT))
            x += width + TAB_GAP
        return rects

    def total_width(self) -> float:
        if not self._view._tabs:
            return 0.0
        widths = sum(self.tab_width(index) for index in range(len(self._view._tabs)))
        return widths + TAB_GAP * (len(self._view._tabs) + 1)

    def max_offset(self) -> float:
        return max(0.0, self.total_width() - self.width())

    def indicator_rect(self) -> QRectF:
        index = self._view._index
        rects = self.tab_rects()
        if not 0 <= index < len(rects):
            return QRectF()
        rect = rects[index]
        return QRectF(
            rect.left() + TAB_PAD_X,
            TAB_HEIGHT - INDICATOR_HEIGHT,
            max(12.0, rect.width() - TAB_PAD_X * 2),
            INDICATOR_HEIGHT,
        )

    def close_rect(self, index: int) -> QRectF:
        rects = self.tab_rects()
        if not 0 <= index < len(rects):
            return QRectF()
        rect = rects[index]
        return QRectF(
            rect.right() - CLOSE_W - 2,
            (TAB_HEIGHT - CLOSE_W + 4) / 2,
            CLOSE_W - 4,
            CLOSE_W - 4,
        )

    def _close_visible(self, index: int) -> bool:
        if not self._view.is_tab_closable(index):
            return False
        # Like the terminal tabs: the button only appears for the active or
        # hovered tab, so a quiet strip stays quiet.
        return index == self._view._index or index == self._hover

    def index_at(self, point) -> int:
        for index, rect in enumerate(self.tab_rects()):
            if rect.contains(point):
                return index
        return -1

    def close_hit(self, point) -> int:
        for index in range(len(self._view._tabs)):
            if self._close_visible(index) and self.close_rect(index).contains(point):
                return index
        return -1

    # -- scrolling ------------------------------------------------------
    def ensure_visible(self, index: int) -> None:
        rects = self.tab_rects()
        if not 0 <= index < len(rects):
            return
        rect = rects[index]
        if rect.left() < TAB_GAP:
            self._offset = max(0.0, self._offset + rect.left() - TAB_GAP)
        elif rect.right() > self.width():
            shift = rect.right() - self.width() + TAB_GAP
            self._offset = min(self.max_offset(), self._offset + shift)

    def scroll_by(self, delta: float) -> None:
        offset = max(0.0, min(self._offset + delta, self.max_offset()))
        if offset != self._offset:
            self._offset = offset
            self._sync_indicator()
            self.update()

    def _sync_indicator(self) -> None:
        """Keep the underline under the tab it belongs to after a scroll."""
        if self._anim.state() == QVariantAnimation.State.Running:
            self._to_rect = self.indicator_rect()
            return
        self._from_rect = self._to_rect = self.indicator_rect()
        self._progress = 1.0

    # -- underline ------------------------------------------------------
    def set_current(self, index: int, *, animate: bool = True) -> None:
        self.ensure_visible(index)
        target = self.indicator_rect()
        start = self.current_indicator()
        if not animate or start.isNull():
            self._from_rect = self._to_rect = target
            self._progress = 1.0
            self.update()
            return
        self._from_rect = start
        self._to_rect = target
        self._progress = 0.0
        self._anim.stop()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def reset_indicator(self) -> None:
        self._anim.stop()
        self._from_rect = self._to_rect = QRectF()
        self._progress = 1.0

    def current_indicator(self) -> QRectF:
        if self._from_rect.isNull() and self._to_rect.isNull():
            return QRectF()
        progress = max(0.0, min(1.0, self._progress))
        from_left, to_left = self._from_rect.left(), self._to_rect.left()
        from_width, to_width = self._from_rect.width(), self._to_rect.width()
        return QRectF(
            from_left + (to_left - from_left) * progress,
            self._to_rect.top(),
            from_width + (to_width - from_width) * progress,
            self._to_rect.height(),
        )
    def _on_animation(self, value) -> None:
        self._progress = float(value)
        self.update()

    # -- painting -------------------------------------------------------
    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        tokens = self.tokens
        palette = tokens.palette
        radius = tokens.shape.radius_control
        tabs = self._view._tabs

        painter.fillRect(rect, QColor(palette.bg))
        painter.setPen(QPen(with_alpha(palette.text, 18), 1.0))
        painter.drawLine(rect.left(), rect.bottom() - 0.5, rect.right(), rect.bottom() - 0.5)

        painter.save()
        painter.setClipRect(rect)
        for index, tab_rect in enumerate(self.tab_rects()):
            if index >= len(tabs):
                break
            if tab_rect.right() < 0 or tab_rect.left() > rect.right():
                continue
            item = tabs[index]
            active = index == self._view._index
            if active:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(palette.accent, 26))
                painter.drawRoundedRect(tab_rect.adjusted(1, 4, -1, -4), radius, radius)
            elif index == self._hover and item.enabled:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(with_alpha(palette.text, 14))
                painter.drawRoundedRect(tab_rect.adjusted(1, 4, -1, -4), radius, radius)

            if not item.enabled:
                color = QColor(palette.text_disabled)
            elif active:
                color = QColor(palette.accent)
            else:
                color = QColor(palette.text_secondary)

            font = self.font(TAB_FONT_ACTIVE if active else TAB_FONT)
            text_right = tab_rect.right() - TAB_PAD_X
            if self._close_visible(index):
                text_right -= CLOSE_W - 6
                self._paint_close(painter, index, color)
            text_left = tab_rect.left() + TAB_PAD_X
            text_rect = QRectF(text_left, 0.0, max(0.0, text_right - text_left), TAB_HEIGHT)
            draw_text(painter, text_rect, elided(item.text, font, text_rect.width()), font, color)

        indicator = self.current_indicator()
        if not indicator.isNull():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(palette.accent))
            painter.drawRoundedRect(indicator, INDICATOR_HEIGHT / 2, INDICATOR_HEIGHT / 2)
        painter.restore()

    def _paint_close(self, painter: QPainter, index: int, color: QColor) -> None:
        rect = self.close_rect(index)
        active = index == self._hover_close
        if active:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(self.tokens.palette.text, 26))
            painter.drawRoundedRect(rect, 4, 4)
        center = rect.center()
        span = 3.4
        path = QPainterPath()
        path.moveTo(center.x() - span, center.y() - span)
        path.lineTo(center.x() + span, center.y() + span)
        path.moveTo(center.x() + span, center.y() - span)
        path.lineTo(center.x() - span, center.y() + span)
        pen = QPen(QColor(self.tokens.palette.text) if active else QColor(color), 1.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

    # -- interaction ----------------------------------------------------
    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        point = event.position()
        index = self.index_at(point)
        close = self.close_hit(point)
        if (index, close) != (self._hover, self._hover_close):
            self._hover = index
            self._hover_close = close
            self.setCursor(
                Qt.CursorShape.PointingHandCursor
                if index >= 0
                else Qt.CursorShape.ArrowCursor
            )
            self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._hover != -1:
            self._hover = -1
            self._hover_close = -1
            self.update()
        super().leaveEvent(event)

    def _emit_close(self, index: int) -> None:
        self._view.tabCloseRequested.emit(index)

    def _select(self, index: int) -> None:
        if 0 <= index < len(self._view._tabs) and self._view._tabs[index].enabled:
            self._view.set_current_index(index)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        point = event.position()
        if event.button() == Qt.MouseButton.MiddleButton:
            close = self.close_hit(point)
            if close < 0:
                close = self.index_at(point)
                if not self._view.is_tab_closable(close):
                    close = -1
            if close >= 0:
                self._emit_close(close)
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            self._press_index = self.index_at(point)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            point = event.position()
            index = self.index_at(point)
            if index >= 0 and index == self._press_index:
                close = self.close_hit(point)
                if close >= 0:
                    self._emit_close(close)
                else:
                    self._select(index)
            self._press_index = -1
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        key = event.key()
        if key in (Qt.Key.Key_Right, Qt.Key.Key_Left):
            self._view._step(1 if key == Qt.Key.Key_Right else -1)
            event.accept()
            return
        if key == Qt.Key.Key_Home:
            self._view._edge(last=False)
            event.accept()
            return
        if key == Qt.Key.Key_End:
            self._view._edge(last=True)
            event.accept()
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self._select(self._view._index)
            event.accept()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        if self.max_offset() <= 0:
            event.ignore()
            return
        step = -event.angleDelta().y() / 2.0
        if not step:
            step = -event.angleDelta().x() / 2.0
        self.scroll_by(step)
        event.accept()

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._offset = max(0.0, min(self._offset, self.max_offset()))
        self.ensure_visible(self._view._index)
        self._sync_indicator()
        super().resizeEvent(event)


__all__ = ["TabEntry", "TabView"]
