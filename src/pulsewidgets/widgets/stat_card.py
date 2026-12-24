from __future__ import annotations

import math
from collections.abc import Sequence

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)

from ..core.animation import Tween
from ..core.geometry import minmax_downsample
from ..core.paint import draw_text, elided, level_color, with_alpha
from ..core.scale import format_number
from ..data.series import Series
from .base import ChartWidget


class Sparkline:
    """Axis-free mini trend line; drawn by its owning StatCard."""

    def __init__(self) -> None:
        self._values: list[float] = []

    def set_values(self, values: Sequence[float] | None) -> None:
        if values is None:
            self._values = []
            return
        finite = [float(v) for v in values if math.isfinite(float(v))]
        self._values = finite[-400:]

    def values(self) -> list[float]:
        return list(self._values)

    def paint(self, painter: QPainter, rect: QRectF, color: QColor) -> None:
        values = self._values
        if len(values) < 2 or rect.width() < 4 or rect.height() < 4:
            return
        lo, hi = min(values), max(values)
        if hi - lo < 1e-9:
            lo -= 0.5
            hi += 0.5
        py = [rect.bottom() - (value - lo) / (hi - lo) * rect.height() for value in values]
        columns = max(2, int(rect.width()))
        if len(values) > columns * 2:
            envelope = minmax_downsample(py, columns)
            path = QPainterPath()
            for index, (minimum, _maximum) in enumerate(envelope):
                x = rect.left() + (index + 0.5) * rect.width() / len(envelope)
                if index == 0:
                    path.moveTo(x, minimum)
                else:
                    path.lineTo(x, minimum)
            for index in range(len(envelope) - 1, -1, -1):
                minimum, maximum = envelope[index]
                x = rect.left() + (index + 0.5) * rect.width() / len(envelope)
                path.lineTo(x, maximum)
            path.closeSubpath()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(color, 70))
            painter.drawPath(path)
            return
        xs = [
            rect.left() + index * rect.width() / (len(values) - 1)
            for index in range(len(values))
        ]
        line = QPainterPath(QPointF(xs[0], py[0]))
        for index in range(1, len(values)):
            line.lineTo(xs[index], py[index])
        area = QPainterPath(line)
        area.lineTo(xs[-1], rect.bottom())
        area.lineTo(xs[0], rect.bottom())
        area.closeSubpath()
        gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        top = QColor(color)
        top.setAlpha(70)
        bottom = QColor(color)
        bottom.setAlpha(0)
        gradient.setColorAt(0.0, top)
        gradient.setColorAt(1.0, bottom)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gradient)
        painter.drawPath(area)
        painter.setPen(QPen(color, 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(line)


class StatCard(ChartWidget):
    clicked = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._title = ""
        self._subtitle = ""
        self._value: float | str | None = None
        self._display = 0.0
        self._unit = ""
        self._formatter = None
        self._delta: float | None = None
        self._better = "up"
        self._show_trend = True
        self._sparkline = Sparkline()
        self._status = "normal"
        self._clickable = False
        self._tween: Tween | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_frame)

    @property
    def display_value(self) -> float:
        return self._display

    def set_title(self, text: str) -> None:
        self._title = str(text)
        self.request_repaint()

    def set_subtitle(self, text: str) -> None:
        self._subtitle = str(text)
        self.request_repaint()

    def set_value(self, value: float | str | None, animate: bool = True) -> None:
        if value is None:
            self._value = None
            self._tween = None
            self._timer.stop()
            self.request_repaint()
            return
        if isinstance(value, str):
            self._value = value
            self._tween = None
            self._timer.stop()
            self.request_repaint()
            return
        number = float(value)
        if not math.isfinite(number):
            return
        current = self._tween.value() if self._tween is not None else self._display
        self._display = current
        self._value = number
        if animate and self.isVisible():
            self._tween = Tween(current, number, self.tokens.motion.normal_ms)
            self._timer.start()
        else:
            self._display = number
            self._tween = None
            self._timer.stop()
        self.request_repaint()

    def set_unit(self, text: str) -> None:
        self._unit = str(text)
        self.request_repaint()

    def set_formatter(self, formatter) -> None:
        self._formatter = formatter
        self.request_repaint()

    def set_delta(self, delta: float | None, better: str = "up") -> None:
        self._delta = None if delta is None else float(delta)
        self._better = better if better in ("up", "down", "none") else "up"
        self.request_repaint()

    def set_trend(self, visible: bool) -> None:
        self._show_trend = bool(visible)
        self.request_repaint()

    def set_sparkline(self, values: Sequence[float] | Series | None) -> None:
        if isinstance(values, Series):
            self._sparkline.set_values([value for _, value in values.buffer.items()])
        else:
            self._sparkline.set_values(values)
        self.request_repaint()

    def set_status(self, level: str) -> None:
        self._status = level if level in ("normal", "success", "warning", "error") else "normal"
        self.request_repaint()

    def set_clickable(self, enabled: bool) -> None:
        self._clickable = bool(enabled)
        self.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor
        )

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if (
            self._clickable
            and event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        ):
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def _on_frame(self) -> None:
        if self._tween is None:
            self._timer.stop()
            return
        if self._tween.done:
            self._display = self._tween.end
            self._tween = None
            self._timer.stop()
        else:
            self._display = self._tween.value()
        self.request_repaint()

    def _value_text(self) -> str:
        if isinstance(self._value, str):
            return self._value
        if self._value is None:
            return "--"
        if self._formatter is not None:
            return str(self._formatter(self._display))
        return format_number(self._display)

    def _delta_color(self) -> QColor:
        palette = self.tokens.palette
        if self._delta is None or abs(self._delta) < 1e-12 or self._better == "none":
            return QColor(palette.text_secondary)
        good = (self._delta > 0 and self._better == "up") or (
            self._delta < 0 and self._better == "down"
        )
        return QColor(palette.success if good else palette.error)

    def paint_content(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        tokens = self.tokens
        palette = tokens.palette
        if rect.width() < 10 or rect.height() < 10:
            return
        compact = rect.width() < 168 or rect.height() < 98
        caption = self.font(tokens.typography.caption)
        title_font = self.font(tokens.typography.body)

        level = level_color(tokens, self._status)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(level)
        dot_center = QPointF(rect.left() + 4.0, rect.top() + 9.0)
        painter.drawEllipse(dot_center, 4.0, 4.0)

        pill_width = 0.0
        pill_rect = QRectF()
        pill_text = ""
        if self._delta is not None:
            symbol = "▲" if self._delta > 0 else ("▼" if self._delta < 0 else "—")
            pill_text = f"{symbol} {self._delta * 100:+.1f}%"
            metrics = QFontMetricsF(caption)
            pill_width = metrics.horizontalAdvance(pill_text) + 14.0
            pill_rect = QRectF(
                rect.right() - pill_width, rect.top() + 1.0, pill_width, 18.0
            )

        title_right = rect.right() - (pill_width + 8.0 if pill_width else 0.0)
        title_rect = QRectF(
            rect.left() + 14.0,
            rect.top(),
            max(0.0, title_right - rect.left() - 14.0),
            18.0,
        )
        draw_text(
            painter,
            title_rect,
            elided(self._title, title_font, title_rect.width()),
            title_font,
            QColor(palette.text),
        )

        if pill_rect.isValid():
            delta_color = self._delta_color()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(delta_color, 28))
            painter.drawRoundedRect(pill_rect, 9.0, 9.0)
            draw_text(
                painter,
                pill_rect,
                pill_text,
                caption,
                delta_color,
                Qt.AlignmentFlag.AlignCenter,
            )

        if not compact and self._subtitle:
            draw_text(
                painter,
                QRectF(rect.left() + 14.0, rect.top() + 18.0, rect.width() - 14.0, 16.0),
                elided(self._subtitle, caption, rect.width() - 14.0),
                caption,
                QColor(palette.text_secondary),
            )

        value_top = rect.top() + (18.0 if compact else 34.0)
        value_height = 40.0 if compact else 46.0
        value_rect = QRectF(
            rect.left(), value_top, rect.width(), min(value_height, rect.bottom() - value_top)
        )
        if value_rect.height() <= 8:
            return
        value_font = QFont(self.font(tokens.typography.display))
        value_text = self._value_text()
        unit_width = 0.0
        if self._unit:
            unit_width = QFontMetricsF(caption).horizontalAdvance(self._unit) + 4.0
        available = max(20.0, value_rect.width() - unit_width)
        while value_font.pointSize() > 16:
            if QFontMetricsF(value_font).horizontalAdvance(value_text) <= available:
                break
            value_font.setPointSize(value_font.pointSize() - 2)
        text_color = (
            QColor(palette.text_disabled)
            if self._value is None
            else QColor(palette.text)
        )
        draw_text(
            painter,
            value_rect,
            value_text,
            value_font,
            text_color,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )
        if self._unit:
            value_width = QFontMetricsF(value_font).horizontalAdvance(value_text)
            unit_rect = QRectF(
                value_rect.left() + value_width + 4.0,
                value_rect.bottom() - 20.0,
                max(0.0, rect.right() - value_rect.left() - value_width - 4.0),
                18.0,
            )
            draw_text(
                painter,
                unit_rect,
                self._unit,
                caption,
                QColor(palette.text_secondary),
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom,
            )

        if compact or not self._show_trend:
            return
        spark_top = value_rect.bottom() + 4.0
        spark_rect = QRectF(rect.left(), spark_top, rect.width(), rect.bottom() - spark_top)
        if spark_rect.height() < 24.0:
            return
        color = QColor(palette.accent)
        self._sparkline.paint(painter, spark_rect, color)


__all__ = ["Sparkline", "StatCard"]
