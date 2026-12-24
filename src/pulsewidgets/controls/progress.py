"""Progress bar and progress ring."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPen

from ..core.paint import draw_text, with_alpha
from ..theme.tokens import FontSpec
from .base import ControlWidget

RING_FONT = FontSpec(11, 600)
LABEL_FONT = FontSpec(9, 400)


class ProgressBar(ControlWidget):
    """Horizontal progress bar; ``set_indeterminate(True)`` for unknown work."""

    def __init__(self, parent=None, *, value: int = 0, maximum: int = 100, height: int = 6):
        super().__init__(parent)
        self._maximum = max(1, maximum)
        self._value = max(0, min(value, self._maximum))
        self._indeterminate = False
        self._phase = 0.0
        self._paused = False
        self._error = False
        self._use_ani = True
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self.setFixedHeight(height)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, False)
        self.setCursor(Qt.CursorShape.ArrowCursor)

    # -- API ------------------------------------------------------------
    def setMaximum(self, maximum: int) -> None:  # noqa: N802
        self._maximum = max(1, maximum)
        self._value = min(self._value, self._maximum)
        self.update()

    def maximum(self) -> int:
        return self._maximum

    def setValue(self, value: int) -> None:  # noqa: N802
        value = max(0, min(int(value), self._maximum))
        if value != self._value:
            self._value = value
            self.update()

    def value(self) -> int:
        return self._value

    def set_indeterminate(self, enabled: bool) -> None:
        self._indeterminate = enabled
        if enabled:
            self._timer.start()
        else:
            self._timer.stop()
            self._phase = 0.0
        self.update()

    def is_indeterminate(self) -> bool:
        return self._indeterminate

    # -- pulseui-compatible names ---------------------------------------
    def setVal(self, value: int) -> None:  # noqa: N802
        self.setValue(value)

    def getVal(self) -> int:  # noqa: N802
        return self._value

    def setUseAni(self, enabled: bool) -> None:  # noqa: N802
        """Accepted for API parity; the bar has no smoothing to switch off."""
        self._use_ani = bool(enabled)

    def isUseAni(self) -> bool:  # noqa: N802
        return self._use_ani

    def pause(self) -> None:
        self._paused = True
        self._timer.stop()

    def resume(self) -> None:
        self._paused = False
        if self._indeterminate:
            self._timer.start()

    def setPaused(self, paused: bool) -> None:  # noqa: N802
        self.pause() if paused else self.resume()

    def isPaused(self) -> bool:  # noqa: N802
        return self._paused

    def setError(self, error: bool) -> None:  # noqa: N802
        self._error = bool(error)
        self.update()

    def isError(self) -> bool:  # noqa: N802
        return self._error

    def error(self) -> None:
        self.setError(True)

    def _tick(self) -> None:
        if self._paused:
            return
        self._phase = (self._phase + 0.02) % 1.0
        self.update()

    # -- painting -------------------------------------------------------
    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(220, self.height())

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        palette = self.tokens.palette
        radius = rect.height() / 2
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(palette.text, 26))
        painter.drawRoundedRect(rect, radius, radius)

        accent = QColor(palette.error if self._error else palette.accent)
        if self._indeterminate:
            span = rect.width() * 0.32
            travel = rect.width() * 1.32 - span
            x = rect.left() - span + travel * self._phase
            chunk = QRectF(x, rect.top(), span, rect.height()).intersected(rect)
            painter.setBrush(accent)
            painter.drawRoundedRect(chunk, radius, radius)
            return

        ratio = self._value / self._maximum
        if ratio <= 0:
            return
        width = max(rect.height(), rect.width() * ratio)
        painter.setBrush(accent)
        filled = QRectF(rect.left(), rect.top(), width, rect.height())
        painter.drawRoundedRect(filled, radius, radius)


class ProgressRing(ControlWidget):
    """Circular progress with a centred percentage."""

    def __init__(self, parent=None, *, value: int = 0, size: int = 96, thickness: int = 8):
        super().__init__(parent)
        self._value = max(0, min(int(value), 100))
        self._thickness = thickness
        self._duration = 260
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(self._duration)
        self._animation.valueChanged.connect(self._on_animation)
        self._shown = float(self._value)
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, False)
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def setValue(self, value: int, *, animate: bool = True) -> None:  # noqa: N802
        value = max(0, min(int(value), 100))
        if value == self._value:
            return
        self._value = value
        self._animation.stop()
        if animate:
            self._animation.setStartValue(self._shown)
            self._animation.setEndValue(float(value))
            self._animation.start()
        else:
            self._shown = float(value)
        self.update()

    def value(self) -> int:
        return self._value

    def _on_animation(self, value) -> None:
        self._shown = float(value)
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self.width(), self.height())

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        palette = self.tokens.palette
        inset = self._thickness / 2 + 1
        ring = rect.adjusted(inset, inset, -inset, -inset)

        track_pen = QPen(with_alpha(palette.text, 30), self._thickness)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(track_pen)
        painter.drawArc(ring, 0, 360 * 16)

        span = int(360 * 16 * (self._shown / 100.0))
        if span > 0:
            accent_pen = QPen(QColor(palette.accent), self._thickness)
            accent_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(accent_pen)
            painter.drawArc(ring, 90 * 16, -span)

        label = f"{int(round(self._shown))}%"
        draw_text(
            painter,
            rect,
            label,
            self.font(RING_FONT),
            QColor(palette.text),
            Qt.AlignmentFlag.AlignCenter,
        )


__all__ = ["ProgressBar", "ProgressRing"]