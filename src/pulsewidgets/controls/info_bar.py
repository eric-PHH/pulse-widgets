"""InfoBar: an inline banner for "the last thing that happened".

Four levels (info / success / warning / error) drawn with the theme tokens: a
level-coloured icon, a title, a one-line detail, an optional action button and a
close button. It works two ways:

* as an ordinary widget in a layout — ``layout.addWidget(bar)``;
* as an overlay on a window — ``InfoBar.show_in(window, ...)`` drops it at the
  top centre, slides it in, and stacks further bars underneath, which is what a
  production screen wants for "采集已开始 / 设备掉线".

No ``QMessageBox``, no stylesheet, no layout juggling: the bar paints itself and
hit-tests its own buttons.
"""

from __future__ import annotations

import time

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from ..core.paint import draw_text, elided, font_for, level_color, with_alpha
from ..theme.tokens import FontSpec
from .base import ControlWidget

TITLE_FONT = FontSpec(10, 600)
DETAIL_FONT = FontSpec(9, 400)

KINDS = ("info", "success", "warning", "error")

HEIGHT = 62
MIN_WIDTH = 288
MAX_WIDTH = 520
PAD = 14
ICON = 26
BUTTON = 22
ACTION_PAD = 10
OVERLAY_MARGIN = 16
OVERLAY_GAP = 8


class InfoBar(ControlWidget):
    """A level-coloured banner with a title, a detail line and optional buttons."""

    closed = Signal()
    action_triggered = Signal()

    def __init__(
        self,
        title: str = "",
        content: str = "",
        parent: QWidget | None = None,
        *,
        kind: str = "info",
        closable: bool = True,
        action: str = "",
    ) -> None:
        super().__init__(parent)
        self._title = title or ""
        self._content = content or ""
        self._kind = kind if kind in KINDS else "info"
        self._closable = bool(closable)
        self._action = action or ""
        self._action_callback = None
        self._hover_button: str | None = None
        self._pressed_button: str | None = None
        self._progress = 1.0
        self._timer: QTimer | None = None
        self._deadline = 0.0
        self._remaining_ms = 0
        self._overlay = False
        self._slot = 0
        self._closing = False

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_animation)
        self._anim.finished.connect(self._on_animation_finished)

        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setMouseTracking(True)
        self.setFixedHeight(HEIGHT)

    # -- content --------------------------------------------------------
    def title(self) -> str:
        return self._title

    def set_title(self, text: str) -> None:
        self._title = text or ""
        self.updateGeometry()
        self.update()

    def setTitle(self, text: str) -> None:  # noqa: N802
        self.set_title(text)

    def content(self) -> str:
        return self._content

    def set_content(self, text: str) -> None:
        self._content = text or ""
        self.updateGeometry()
        self.update()

    def setContent(self, text: str) -> None:  # noqa: N802
        self.set_content(text)

    def kind(self) -> str:
        return self._kind

    def set_kind(self, kind: str) -> None:
        self._kind = kind if kind in KINDS else "info"
        self.update()

    def setKind(self, kind: str) -> None:  # noqa: N802
        self.set_kind(kind)

    def set_action(self, text: str, callback=None) -> None:
        self._action = text or ""
        self._action_callback = callback
        self.updateGeometry()
        self.update()

    def set_action_text(self, text: str) -> None:
        self.set_action(text, self._action_callback)

    def action_text(self) -> str:
        return self._action

    def is_closable(self) -> bool:
        return self._closable

    def set_closable(self, closable: bool) -> None:
        self._closable = bool(closable)
        self.updateGeometry()
        self.update()

    # -- lifecycle ------------------------------------------------------
    def start(self, auto_close_ms: int = 0) -> None:
        """Slide the bar in, and hide it again after ``auto_close_ms`` (0 = never)."""
        self._closing = False
        self._progress = 0.0
        self._anim.stop()
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()
        if auto_close_ms > 0:
            self._remaining_ms = int(auto_close_ms)
            self._arm_timer(self._remaining_ms)

    def _arm_timer(self, milliseconds: int) -> None:
        if self._timer is None:
            self._timer = QTimer(self)
            self._timer.setSingleShot(True)
            self._timer.timeout.connect(self.close)
        self._deadline = time.monotonic() + milliseconds / 1000.0
        self._timer.start(max(1, int(milliseconds)))

    def pause_auto_close(self) -> None:
        """Stop the countdown (e.g. while the pointer is over the bar)."""
        if self._timer is not None and self._timer.isActive():
            self._remaining_ms = max(0, int((self._deadline - time.monotonic()) * 1000))
            self._timer.stop()

    def resume_auto_close(self) -> None:
        if self._remaining_ms > 0 and (self._timer is None or not self._timer.isActive()):
            self._arm_timer(self._remaining_ms)

    def close(self) -> None:
        """Animate out, then hide and report ``closed``."""
        if self._closing:
            return
        self._closing = True
        if self._timer is not None:
            self._timer.stop()
        self._anim.stop()
        self._anim.setStartValue(self._progress)
        self._anim.setEndValue(0.0)
        self._anim.start()

    def _on_animation(self, value) -> None:
        self._progress = float(value)
        if self._overlay:
            self._reposition()
        self.update()

    def _on_animation_finished(self) -> None:
        if self._closing:
            self.hide()
            self._release_slot()
            self.closed.emit()

    # -- overlay placement ----------------------------------------------
    @classmethod
    def show_in(
        cls,
        parent: QWidget,
        title: str,
        content: str = "",
        *,
        kind: str = "info",
        action: str = "",
        on_action=None,
        auto_close_ms: int = 4000,
        closable: bool = True,
    ) -> InfoBar:
        """Drop a bar at the top of ``parent`` and stack it under any existing one."""
        bar = cls(title, content, parent, kind=kind, closable=closable, action=action)
        bar._action_callback = on_action
        bar._overlay = True
        bar._slot = len(cls._overlay_bars(parent))
        parent.installEventFilter(bar)
        bar._reposition()
        bar.show()
        bar.raise_()
        bar.start(auto_close_ms)
        return bar

    # -- pulseui-compatible entry points --------------------------------
    # pulseui spells these ``InfoBar.info(title, content, ...)`` and friends,
    # taking the parent last. Same behaviour, mapped onto ``show_in``.
    @classmethod
    def new(
        cls,
        title: str,
        content: str = "",
        orient=None,
        isClosable: bool = True,  # noqa: N803 - pulseui naming
        duration: int = 4000,
        position=None,
        parent: QWidget | None = None,
    ) -> InfoBar | None:
        if parent is None:
            return None
        auto_close = 0 if duration is None or duration < 0 else int(duration)
        return cls.show_in(
            parent,
            title,
            content,
            kind="info",
            auto_close_ms=auto_close,
            closable=isClosable,
        )

    @classmethod
    def _typed(
        cls, kind: str, title: str, content: str, isClosable, duration, parent
    ) -> InfoBar | None:
        if parent is None:
            return None
        auto_close = 0 if duration is None or duration < 0 else int(duration)
        return cls.show_in(
            parent, title, content, kind=kind, auto_close_ms=auto_close, closable=isClosable
        )

    @classmethod
    def info(cls, title, content="", orient=None, isClosable=True, duration=4000,
             position=None, parent=None):  # noqa: N802,N803
        return cls._typed("info", title, content, isClosable, duration, parent)

    @classmethod
    def success(cls, title, content="", orient=None, isClosable=True, duration=4000,
                position=None, parent=None):  # noqa: N802,N803
        return cls._typed("success", title, content, isClosable, duration, parent)

    @classmethod
    def warning(cls, title, content="", orient=None, isClosable=True, duration=4000,
                position=None, parent=None):  # noqa: N802,N803
        return cls._typed("warning", title, content, isClosable, duration, parent)

    @classmethod
    def error(cls, title, content="", orient=None, isClosable=True, duration=4000,
              position=None, parent=None):  # noqa: N802,N803
        return cls._typed("error", title, content, isClosable, duration, parent)

    @staticmethod
    def _overlay_bars(parent: QWidget) -> list[InfoBar]:
        bars = [
            child
            for child in parent.findChildren(InfoBar)
            if getattr(child, "_overlay", False) and child.isVisible()
        ]
        bars.sort(key=lambda bar: getattr(bar, "_slot", 0))
        return bars

    def _reposition(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        width = min(max(self.sizeHint().width(), MIN_WIDTH), max(MIN_WIDTH, parent.width() - 32))
        self.resize(width, HEIGHT)
        offset = 0
        for bar in self._overlay_bars(parent):
            if bar is self:
                break
            offset += HEIGHT + OVERLAY_GAP
        x = (parent.width() - width) // 2
        slide = int((1.0 - self._progress) * -12)
        self.move(max(0, x), OVERLAY_MARGIN + offset + slide)

    def _release_slot(self) -> None:
        parent = self.parentWidget()
        if parent is None or not self._overlay:
            return
        parent.removeEventFilter(self)
        for index, bar in enumerate(self._overlay_bars(parent)):
            bar._slot = index
            bar._reposition()
        self._overlay = False

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Show) and self._overlay:
            self._reposition()
        return super().eventFilter(watched, event)

    # -- painting -------------------------------------------------------
    def sizeHint(self) -> QSize:  # noqa: N802
        title_metrics = QFontMetricsF(font_for(self.tokens, TITLE_FONT))
        detail_metrics = QFontMetricsF(font_for(self.tokens, DETAIL_FONT))
        widest = max(
            title_metrics.horizontalAdvance(self._title),
            detail_metrics.horizontalAdvance(self._content),
        )
        # Ask the same geometry the painter uses until the text column fits, so
        # the bar never truncates what it was measured for.
        width = float(MIN_WIDTH)
        for _ in range(3):
            left, right = self._text_bounds(width)
            if right - left >= widest:
                break
            width += widest - (right - left) + 1
        return QSize(int(min(width, MAX_WIDTH)), HEIGHT)

    def _button_rects_for(self, width: float) -> dict[str, QRectF]:
        rects: dict[str, QRectF] = {}
        right = width - PAD + 4 - BUTTON
        if self._closable:
            rects["close"] = QRectF(right, (HEIGHT - BUTTON) / 2, BUTTON, BUTTON)
            right -= BUTTON + 6
        if self._action:
            metrics = QFontMetricsF(font_for(self.tokens, DETAIL_FONT))
            action_width = metrics.horizontalAdvance(self._action) + ACTION_PAD * 2
            rects["action"] = QRectF(right - action_width, (HEIGHT - 26) / 2, action_width, 26)
        return rects

    def _text_bounds(self, width: float) -> tuple[float, float]:
        left = PAD + ICON + 12
        right = width - PAD - (BUTTON + 10 if self._closable else 0)
        action = self._button_rects_for(width).get("action")
        if action is not None:
            right = min(right, action.left() - 10)
        return left, right

    def _button_rects(self) -> dict[str, QRectF]:
        return self._button_rects_for(self.width())

    def _hit_button(self, point) -> str | None:
        for name, rect in self._button_rects().items():
            if rect.contains(QPointF(point)):
                return name
        return None

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        tokens = self.tokens
        palette = tokens.palette
        level = level_color(tokens, self._kind)
        radius = tokens.shape.radius_card

        painter.setOpacity(max(0.0, min(1.0, self._progress)))
        card = rect.adjusted(0.8, 0.8, -0.8, -0.8)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(level, 14))
        painter.drawRoundedRect(card, radius, radius)

        painter.setBrush(QColor(palette.surface))
        painter.setPen(QPen(with_alpha(level, 120), 1.0))
        painter.drawRoundedRect(card, radius, radius)

        icon_rect = QRectF(card.left() + PAD, card.center().y() - ICON / 2, ICON, ICON)
        self._paint_icon(painter, icon_rect, level)

        text_left, text_right = self._text_bounds(card.width() + 1.6)
        text_left += card.left()

        title_font = font_for(tokens, TITLE_FONT)
        detail_font = font_for(tokens, DETAIL_FONT)
        title_rect = QRectF(text_left, card.top() + 10, max(0.0, text_right - text_left), 20)
        draw_text(
            painter,
            title_rect,
            elided(self._title, title_font, title_rect.width()),
            title_font,
            QColor(palette.text),
        )

        if self._content:
            detail_rect = QRectF(text_left, card.top() + 30, max(0.0, text_right - text_left), 18)
            draw_text(
                painter,
                detail_rect,
                elided(self._content, detail_font, detail_rect.width()),
                detail_font,
                QColor(palette.text_secondary),
            )

        rects = self._button_rects()
        if "action" in rects:
            self._paint_action(painter, rects["action"], level)
        if "close" in rects:
            self._paint_close(painter, rects["close"], palette)

        painter.setOpacity(1.0)

    def _paint_icon(self, painter: QPainter, rect: QRectF, level: QColor) -> None:
        palette = self.tokens.palette
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(level)
        painter.drawEllipse(rect)

        # Dark themes use light level colours, so a white glyph would wash out
        # on warning yellow; flip to the page colour when the disc is bright.
        luminance = 0.299 * level.red() + 0.587 * level.green() + 0.114 * level.blue()
        glyph = QColor(palette.bg) if luminance > 150 else QColor("#FFFFFF")
        center = rect.center()
        pen = QPen(glyph, 1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

        if self._kind == "success":
            path = QPainterPath()
            path.moveTo(center.x() - 5.0, center.y() + 0.2)
            path.lineTo(center.x() - 1.4, center.y() + 3.6)
            path.lineTo(center.x() + 5.2, center.y() - 3.6)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
        elif self._kind == "warning":
            painter.setPen(pen)
            painter.drawLine(
                QPointF(center.x(), center.y() - 5.0), QPointF(center.x(), center.y() + 1.2)
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(glyph)
            painter.drawEllipse(QPointF(center.x(), center.y() + 4.6), 1.2, 1.2)
        elif self._kind == "error":
            painter.setPen(pen)
            painter.drawLine(
                QPointF(center.x() - 4.2, center.y() - 4.2),
                QPointF(center.x() + 4.2, center.y() + 4.2),
            )
            painter.drawLine(
                QPointF(center.x() - 4.2, center.y() + 4.2),
                QPointF(center.x() + 4.2, center.y() - 4.2),
            )
        else:  # info
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(glyph)
            painter.drawEllipse(QPointF(center.x(), center.y() - 4.0), 1.3, 1.3)
            painter.setPen(pen)
            painter.drawLine(
                QPointF(center.x(), center.y() - 0.6), QPointF(center.x(), center.y() + 4.6)
            )

    def _paint_action(self, painter: QPainter, rect: QRectF, level: QColor) -> None:
        tokens = self.tokens
        if self._hover_button == "action" or self._pressed_button == "action":
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(level, 30 if self._pressed_button else 20))
            painter.drawRoundedRect(rect, tokens.shape.radius_control, tokens.shape.radius_control)
        draw_text(
            painter,
            rect,
            self._action,
            font_for(tokens, DETAIL_FONT),
            QColor(level),
            align=Qt.AlignmentFlag.AlignCenter,
        )

    def _paint_close(self, painter: QPainter, rect: QRectF, palette) -> None:
        tokens = self.tokens
        if self._hover_button == "close" or self._pressed_button == "close":
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(palette.text, 20 if self._pressed_button else 12))
            painter.drawRoundedRect(rect, tokens.shape.radius_control, tokens.shape.radius_control)

        color = with_alpha(palette.text, 150 if self._hover_button == "close" else 110)
        pen = QPen(color, 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        center = rect.center()
        d = 4.0
        painter.drawLine(
            QPointF(center.x() - d, center.y() - d), QPointF(center.x() + d, center.y() + d)
        )
        painter.drawLine(
            QPointF(center.x() - d, center.y() + d), QPointF(center.x() + d, center.y() - d)
        )

    # -- interaction ----------------------------------------------------
    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        button = self._hit_button(event.position())
        if button != self._hover_button:
            self._hover_button = button
            self.setCursor(
                Qt.CursorShape.PointingHandCursor
                if button is not None
                else Qt.CursorShape.ArrowCursor
            )
            self.update()
        if button is not None:
            self.pause_auto_close()
        else:
            self.resume_auto_close()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        if self._hover_button is not None:
            self._hover_button = None
            self.unsetCursor()
            self.update()
        self.resume_auto_close()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            button = self._hit_button(event.position())
            if button is not None:
                self._pressed_button = button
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

    def _activate(self, name: str) -> None:
        if name == "close":
            self.close()
        elif name == "action":
            self.action_triggered.emit()
            if self._action_callback is not None:
                self._action_callback()

    def hideEvent(self, event) -> None:  # noqa: N802
        if self._timer is not None:
            self._timer.stop()
        super().hideEvent(event)


__all__ = ["InfoBar"]
