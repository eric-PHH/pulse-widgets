"""Slider — a horizontal or vertical level slider drawn by hand."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..core.paint import with_alpha
from .base import ControlWidget

TRACK = 4
HANDLE = 16
HANDLE_HOVER = 18
MARGIN = HANDLE / 2 + 1
HEIGHT = 32


class Slider(ControlWidget):
    """Continuous level control.

    ``sliderMoved`` fires while dragging, ``valueChanged`` after any change and
    ``clicked`` on a plain click (pulseui's signal set).
    """

    valueChanged = Signal(int)
    sliderMoved = Signal(int)
    sliderReleased = Signal()
    clicked = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        orientation: Qt.Orientation = Qt.Orientation.Horizontal,
        minimum: int = 0,
        maximum: int = 100,
        value: int = 0,
        single_step: int = 1,
    ) -> None:
        super().__init__(parent)
        self._orientation = orientation
        self._minimum = int(minimum)
        self._maximum = max(int(minimum) + 1, int(maximum))
        self._value = max(self._minimum, min(int(value), self._maximum))
        self._single_step = max(1, int(single_step))
        self._accent: QColor | None = None
        self._dragging = False

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        if orientation == Qt.Orientation.Horizontal:
            self.setFixedHeight(HEIGHT)
        else:
            self.setFixedWidth(HEIGHT)

    # -- API ------------------------------------------------------------
    def orientation(self) -> Qt.Orientation:
        return self._orientation

    def setOrientation(self, orientation) -> None:  # noqa: N802
        self._orientation = orientation
        if orientation == Qt.Orientation.Horizontal:
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.setFixedHeight(HEIGHT)
            self.setMinimumWidth(HEIGHT)
            self.setMaximumWidth(16777215)
        else:
            self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
            self.setFixedWidth(HEIGHT)
            self.setMinimumHeight(HEIGHT)
            self.setMaximumHeight(16777215)
        self.updateGeometry()
        self.update()

    def minimum(self) -> int:
        return self._minimum

    def maximum(self) -> int:
        return self._maximum

    def setMinimum(self, value: int) -> None:  # noqa: N802
        self.setRange(value, self._maximum)

    def setMaximum(self, value: int) -> None:  # noqa: N802
        self.setRange(self._minimum, value)

    def setRange(self, minimum: int, maximum: int) -> None:  # noqa: N802
        self._minimum = int(minimum)
        self._maximum = max(self._minimum + 1, int(maximum))
        self.setValue(self._value)

    def value(self) -> int:
        return self._value

    def setValue(self, value: int) -> None:  # noqa: N802
        value = max(self._minimum, min(int(value), self._maximum))
        if value == self._value:
            return
        self._value = value
        self.update()
        self.valueChanged.emit(value)

    def singleStep(self) -> int:  # noqa: N802
        return self._single_step

    def setSingleStep(self, step: int) -> None:  # noqa: N802
        self._single_step = max(1, int(step))

    def pageStep(self) -> int:  # noqa: N802
        return self._single_step * 10

    def setThemeColor(self, light, dark=None) -> None:  # noqa: N802
        self._accent = QColor(light) if light is not None else None
        self.update()

    def grooveLength(self) -> float:  # noqa: N802
        rect = self._track_rect()
        return rect.width() if self._horizontal() else rect.height()

    # -- geometry -------------------------------------------------------
    def _horizontal(self) -> bool:
        return self._orientation == Qt.Orientation.Horizontal

    def _track_rect(self) -> QRectF:
        rect = QRectF(self.rect())
        if self._horizontal():
            return QRectF(
                rect.left() + MARGIN,
                rect.center().y() - TRACK / 2,
                max(0.0, rect.width() - MARGIN * 2),
                TRACK,
            )
        return QRectF(
            rect.center().x() - TRACK / 2,
            rect.top() + MARGIN,
            TRACK,
            max(0.0, rect.height() - MARGIN * 2),
        )

    def _ratio(self) -> float:
        span = self._maximum - self._minimum
        return (self._value - self._minimum) / span if span else 0.0

    def _handle_center(self) -> float:
        track = self._track_rect()
        ratio = self._ratio()
        if self._horizontal():
            return track.left() + track.width() * ratio
        return track.bottom() - track.height() * ratio

    def _value_for(self, point) -> int:
        track = self._track_rect()
        if self._horizontal():
            span = max(1.0, track.width())
            ratio = (point.x() - track.left()) / span
        else:
            span = max(1.0, track.height())
            ratio = (track.bottom() - point.y()) / span
        ratio = max(0.0, min(1.0, ratio))
        return round(self._minimum + ratio * (self._maximum - self._minimum))

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(220, HEIGHT) if self._horizontal() else QSize(HEIGHT, 220)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(HEIGHT * 2, HEIGHT) if self._horizontal() else QSize(HEIGHT, HEIGHT * 2)

    # -- painting -------------------------------------------------------
    def _accent_color(self) -> QColor:
        return self._accent if self._accent is not None else QColor(self.tokens.palette.accent)

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        palette = self.tokens.palette
        track = self._track_rect()
        radius = track.height() / 2 if self._horizontal() else track.width() / 2
        accent = self._accent_color()
        enabled = self.isEnabled()

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(palette.text, 30))
        painter.drawRoundedRect(track, radius, radius)

        ratio = self._ratio()
        if ratio > 0 and enabled:
            painter.setBrush(accent)
            if self._horizontal():
                filled = QRectF(track.left(), track.top(), track.width() * ratio, track.height())
            else:
                height = track.height() * ratio
                filled = QRectF(track.left(), track.bottom() - height, track.width(), height)
            painter.drawRoundedRect(filled, radius, radius)

        center = self._handle_center()
        size = HANDLE_HOVER if (self.is_hovered() or self.is_pressed()) else HANDLE
        if self._horizontal():
            knob = QRectF(center - size / 2, track.center().y() - size / 2, size, size)
        else:
            knob = QRectF(track.center().x() - size / 2, center - size / 2, size, size)

        painter.setPen(QPen(with_alpha(palette.text, 40), 1.0))
        painter.setBrush(QColor(palette.card) if enabled else QColor(palette.surface))
        painter.drawEllipse(knob)

        if enabled:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(accent)
            inner = knob.adjusted(size * 0.3, size * 0.3, -size * 0.3, -size * 0.3)
            painter.drawEllipse(inner)

        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(with_alpha(accent, 150), 1.2))
            painter.drawEllipse(knob.adjusted(-2, -2, 2, 2))

    # -- interaction ----------------------------------------------------
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if not self.isEnabled() or event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        point = event.position()
        self._dragging = True
        self.setValue(self._value_for(point))
        self.clicked.emit()
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._dragging:
            value = self._value_for(event.position())
            if value != self._value:
                self.setValue(value)
                self.sliderMoved.emit(value)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._dragging and event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self.sliderReleased.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event) -> None:  # noqa: N802
        if not self.isEnabled():
            return
        delta = event.angleDelta().y() or event.angleDelta().x()
        step = self._single_step * max(1, abs(delta) // 120)
        self.setValue(self._value + (step if delta > 0 else -step))
        event.accept()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        key = event.key()
        step = self._single_step
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Down):
            self.setValue(self._value - step)
            event.accept()
            return
        if key in (Qt.Key.Key_Right, Qt.Key.Key_Up):
            self.setValue(self._value + step)
            event.accept()
            return
        if key == Qt.Key.Key_PageDown:
            self.setValue(self._value - self.pageStep())
            event.accept()
            return
        if key == Qt.Key.Key_PageUp:
            self.setValue(self._value + self.pageStep())
            event.accept()
            return
        if key == Qt.Key.Key_Home:
            self.setValue(self._minimum)
            event.accept()
            return
        if key == Qt.Key.Key_End:
            self.setValue(self._maximum)
            event.accept()
            return
        super().keyPressEvent(event)


__all__ = ["Slider"]
