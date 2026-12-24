"""Switches, check boxes and radio buttons — one animation pipeline for all."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QPainter, QPainterPath, QPen

from ..core.paint import draw_text, with_alpha
from ..theme.tokens import FontSpec
from .base import ControlWidget

LABEL_FONT = FontSpec(10, 400)


class _CheckableControl(ControlWidget):
    """Shared checked state, click-to-toggle and keyboard support."""

    toggled = Signal(bool)

    def __init__(self, text: str = "", parent=None, *, checked: bool = False) -> None:
        super().__init__(parent)
        self._text = text
        self._checked = bool(checked)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(24)

    def isChecked(self) -> bool:  # noqa: N802
        return self._checked

    def setChecked(self, checked: bool, *, animate: bool = True) -> None:  # noqa: N802
        checked = bool(checked)
        if checked == self._checked:
            return
        self._checked = checked
        self._animate_to(1.0 if checked else 0.0, animate)
        self.toggled.emit(checked)
        self.update()

    def toggle(self) -> None:
        self.setChecked(not self._checked)

    def text(self) -> str:
        return self._text

    def setText(self, text: str) -> None:  # noqa: N802
        self._text = text or ""
        self.updateGeometry()
        self.update()

    def _animate_to(self, value: float, animate: bool) -> None:
        """Subclasses hold a ``_progress`` value between 0 and 1."""

    def _on_clicked(self) -> None:
        if self.isEnabled():
            self.toggle()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Space:
            self.toggle()
            event.accept()
            return
        super().keyPressEvent(event)


class Switch(_CheckableControl):
    """An iOS-style toggle with an animated knob."""

    def __init__(self, text: str = "", parent=None, *, checked: bool = False) -> None:
        super().__init__(text, parent, checked=checked)
        self._progress = 1.0 if checked else 0.0
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(140)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.valueChanged.connect(self._on_animation)
        self.setFixedHeight(24)

    def _on_animation(self, value) -> None:
        self._progress = float(value)
        self.update()

    def _animate_to(self, value: float, animate: bool) -> None:
        self._animation.stop()
        if animate:
            self._animation.setStartValue(self._progress)
            self._animation.setEndValue(value)
            self._animation.start()
        else:
            self._progress = value
            self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        width = 40
        if self._text:
            metrics = QFontMetricsF(self.font(LABEL_FONT))
            width += int(metrics.horizontalAdvance(self._text)) + 10
        return QSize(width, 24)

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        palette = self.tokens.palette
        track = QRectF(0, (rect.height() - 20) / 2, 40, 20)
        radius = track.height() / 2
        off = with_alpha(palette.text, 46)
        on = QColor(palette.accent) if self.isEnabled() else with_alpha(palette.text, 40)
        color = QColor(
            round(off.red() + (on.red() - off.red()) * self._progress),
            round(off.green() + (on.green() - off.green()) * self._progress),
            round(off.blue() + (on.blue() - off.blue()) * self._progress),
            round(off.alpha() + (on.alpha() - off.alpha()) * self._progress),
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(track, radius, radius)

        knob_size = 14 if self._progress > 0.5 else 12
        travel = track.width() - knob_size - 6
        x = track.left() + 3 + travel * self._progress
        knob = QRectF(x, track.center().y() - knob_size / 2, knob_size, knob_size)
        painter.setBrush(QColor("#FFFFFF") if self.isEnabled() else with_alpha("#FFFFFF", 200))
        painter.drawEllipse(knob)

        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(with_alpha(palette.accent, 140), 1.2))
            painter.drawRoundedRect(track.adjusted(-2, -2, 2, 2), radius + 2, radius + 2)

        if self._text:
            draw_text(
                painter,
                rect.adjusted(50, 0, 0, 0),
                self._text,
                self.font(LABEL_FONT),
                QColor(palette.text if self.isEnabled() else palette.text_disabled),
            )


class CheckBox(_CheckableControl):
    """Square check box with a drawn tick."""

    BOX = 18

    def __init__(self, text: str = "", parent=None, *, checked: bool = False) -> None:
        super().__init__(text, parent, checked=checked)
        self._progress = 1.0 if checked else 0.0
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(120)
        self._animation.valueChanged.connect(self._on_animation)

    def _on_animation(self, value) -> None:
        self._progress = float(value)
        self.update()

    def _animate_to(self, value: float, animate: bool) -> None:
        self._animation.stop()
        if animate:
            self._animation.setStartValue(self._progress)
            self._animation.setEndValue(value)
            self._animation.start()
        else:
            self._progress = value
            self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        width = self.BOX
        if self._text:
            metrics = QFontMetricsF(self.font(LABEL_FONT))
            width += int(metrics.horizontalAdvance(self._text)) + 8
        return QSize(width, 24)

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        palette = self.tokens.palette
        box = QRectF(0, (rect.height() - self.BOX) / 2, self.BOX, self.BOX)
        radius = self.tokens.shape.radius_control
        filled = self._progress

        if filled >= 0.5:
            painter.setPen(Qt.PenStyle.NoPen)
        else:
            outline = 90 if not self.is_hovered() else 150
            painter.setPen(QPen(with_alpha(palette.text, outline), 1.2))
        painter.setBrush(
            QColor(palette.accent)
            if filled >= 0.5
            else QColor(Qt.GlobalColor.transparent)
        )
        painter.drawRoundedRect(box.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)

        if filled > 0.05:
            path = QPainterPath()
            path.moveTo(box.left() + 4.2, box.center().y() + 0.4)
            path.lineTo(box.left() + 7.4, box.bottom() - 4.6)
            path.lineTo(box.right() - 3.6, box.top() + 4.8)
            pen = QPen(QColor("#FFFFFF"), 1.8)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)

        if self.hasFocus():
            painter.setPen(QPen(with_alpha(palette.accent, 140), 1.2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(box.adjusted(-2, -2, 2, 2), radius + 2, radius + 2)

        if self._text:
            draw_text(
                painter,
                rect.adjusted(self.BOX + 8, 0, 0, 0),
                self._text,
                self.font(LABEL_FONT),
                QColor(palette.text if self.isEnabled() else palette.text_disabled),
            )


class RadioButton(_CheckableControl):
    """Circular radio button; group them with a shared ``QButtonGroup``-like list."""

    def __init__(self, text: str = "", parent=None, *, checked: bool = False) -> None:
        super().__init__(text, parent, checked=checked)
        self._progress = 1.0 if checked else 0.0
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(120)
        self._animation.valueChanged.connect(self._on_animation)

    def _on_animation(self, value) -> None:
        self._progress = float(value)
        self.update()

    def _animate_to(self, value: float, animate: bool) -> None:
        self._animation.stop()
        if animate:
            self._animation.setStartValue(self._progress)
            self._animation.setEndValue(value)
            self._animation.start()
        else:
            self._progress = value
            self.update()

    def _on_clicked(self) -> None:
        if self.isEnabled() and not self._checked:
            self.setChecked(True)

    def sizeHint(self) -> QSize:  # noqa: N802
        width = 18
        if self._text:
            metrics = QFontMetricsF(self.font(LABEL_FONT))
            width += int(metrics.horizontalAdvance(self._text)) + 8
        return QSize(width, 24)

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        palette = self.tokens.palette
        circle = QRectF(0, (rect.height() - 18) / 2, 18, 18)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(
            QPen(
                QColor(palette.accent) if self._progress > 0.1 else with_alpha(palette.text, 90),
                1.4,
            )
        )
        painter.drawEllipse(circle.adjusted(0.7, 0.7, -0.7, -0.7))

        if self._progress > 0.05:
            inner = 8 * self._progress
            dot = QRectF(
                circle.center().x() - inner / 2,
                circle.center().y() - inner / 2,
                inner,
                inner,
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(palette.accent))
            painter.drawEllipse(dot)

        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(with_alpha(palette.accent, 140), 1.2))
            painter.drawEllipse(circle.adjusted(-2, -2, 2, 2))

        if self._text:
            draw_text(
                painter,
                rect.adjusted(26, 0, 0, 0),
                self._text,
                self.font(LABEL_FONT),
                QColor(palette.text if self.isEnabled() else palette.text_disabled),
            )


class RadioGroup(ControlWidget):
    """Keeps a list of :class:`RadioButton` mutually exclusive."""

    changed = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, False)
        self._buttons: list[RadioButton] = []
        self._current = -1

    def add(self, button: RadioButton) -> None:
        self._buttons.append(button)
        button.toggled.connect(
            lambda checked, target=button: self._on_toggled(target, checked)
        )
        if button.isChecked() and self._current < 0:
            self._current = self._buttons.index(button)

    def set_current(self, index: int) -> None:
        if 0 <= index < len(self._buttons):
            self._buttons[index].setChecked(True)

    def current_index(self) -> int:
        return self._current

    def _on_toggled(self, button: RadioButton, checked: bool) -> None:
        if not checked:
            return
        index = self._buttons.index(button)
        for other in self._buttons:
            if other is not button and other.isChecked():
                other.setChecked(False)
        self._current = index
        self.changed.emit(index)

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        pass


__all__ = ["CheckBox", "RadioButton", "RadioGroup", "Switch"]