from __future__ import annotations

import math
import time
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen

from ..core.animation import Tween
from ..core.geometry import arc_points, polar_point
from ..core.paint import draw_text, level_color, with_alpha
from ..core.scale import format_number, nice_ticks
from .base import ChartWidget


@dataclass(frozen=True)
class Zone:
    start: float
    end: float
    level: str = "success"


class RadialGauge(ChartWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._lo = 0.0
        self._hi = 100.0
        self._value: float | None = None
        self._display = 0.0
        self._zones: list[Zone] = []
        self._start = 225.0
        self._sweep = -270.0
        self._thickness = 0.18
        self._mode = "arc"
        self._label = ""
        self._unit = ""
        self._target: float | None = None
        self._formatter = format_number
        self._blink_on_alarm = True
        self._tween: Tween | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_frame)

    @property
    def value(self) -> float | None:
        return self._value

    @property
    def display_value(self) -> float:
        return self._display

    def set_range(self, lo: float, hi: float) -> None:
        self._lo = float(lo)
        self._hi = float(hi) if hi > lo else float(lo) + 1.0
        self.request_repaint()

    def set_value(self, value: float | None, animate: bool = True) -> None:
        if value is None:
            self._value = None
            self._tween = None
            self._timer.stop()
            self.request_repaint()
            return
        number = float(value)
        if not math.isfinite(number):
            return
        clamped = max(self._lo, min(self._hi, number))
        self._value = clamped
        if animate and self.isVisible():
            self._tween = Tween(self._display, clamped, self.tokens.motion.normal_ms)
            self._timer.start()
        else:
            self._display = clamped
            self._tween = None
            self._timer.stop()
        self.request_repaint()

    def set_zones(self, zones) -> None:
        self._zones = list(zones)
        self.request_repaint()

    def set_start_angle(self, degrees: float) -> None:
        self._start = float(degrees)
        self.request_repaint()

    def set_sweep(self, degrees: float) -> None:
        self._sweep = float(degrees)
        self.request_repaint()

    def set_thickness(self, ratio: float) -> None:
        self._thickness = max(0.05, min(0.4, float(ratio)))
        self.request_repaint()

    def set_mode(self, mode: str) -> None:
        self._mode = mode if mode in ("arc", "needle") else "arc"
        self.request_repaint()

    def set_label(self, text: str) -> None:
        self._label = text
        self.request_repaint()

    def set_unit(self, text: str) -> None:
        self._unit = text
        self.request_repaint()

    def set_target(self, value: float | None) -> None:
        self._target = value
        self.request_repaint()

    def set_formatter(self, formatter) -> None:
        self._formatter = formatter
        self.request_repaint()

    def set_blink_on_alarm(self, enabled: bool = True) -> None:
        self._blink_on_alarm = enabled

    def _frac(self, value: float) -> float:
        span = self._hi - self._lo
        return 0.0 if span <= 0 else max(0.0, min(1.0, (value - self._lo) / span))

    def angle_for(self, value: float) -> float:
        return self._start + self._sweep * self._frac(value)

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

    def _stroke_arc(self, painter, cx, cy, radius, start, sweep, color, width) -> None:
        if abs(sweep) < 0.5 or radius <= 0:
            return
        points = arc_points(cx, cy, radius, start, sweep)
        path = QPainterPath(QPointF(points[0][0], points[0][1]))
        for x, y in points[1:]:
            path.lineTo(x, y)
        pen = QPen(color, width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

    def _value_level(self) -> str:
        if self._value is None:
            return "offline"
        for zone in self._zones:
            low, high = sorted((zone.start, zone.end))
            if low <= self._display <= high:
                return zone.level
        return "normal"

    def paint_content(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        tokens = self.tokens
        cx = rect.center().x()
        cy = rect.center().y()
        radius = min(rect.width(), rect.height()) / 2.0 - 18.0
        if radius < 24.0:
            return
        track_width = max(6.0, radius * self._thickness)
        color = level_color(tokens, self._value_level())
        blink = 1.0
        if self._value_level() in ("warning", "error") and self._blink_on_alarm:
            blink = 0.6 + 0.4 * abs(math.sin(time.monotonic() * math.pi / 1.2))
        arc_color = with_alpha(color, int(255 * blink))

        self._stroke_arc(
            painter, cx, cy, radius - track_width / 2, self._start, self._sweep,
            with_alpha(QColor(tokens.palette.axis), 90), track_width,
        )
        for zone in self._zones:
            start = self.angle_for(zone.start)
            sweep = self._sweep * (self._frac(zone.end) - self._frac(zone.start))
            self._stroke_arc(
                painter, cx, cy, radius - track_width / 2, start, sweep,
                with_alpha(level_color(tokens, zone.level), 120), track_width * 0.92,
            )

        painter.setPen(QPen(QColor(tokens.palette.axis), 1.0))
        for tick in nice_ticks(self._lo, self._hi, 5):
            angle = self.angle_for(tick)
            inner = polar_point(cx, cy, radius - track_width - 2.0, angle)
            outer = polar_point(cx, cy, radius + 4.0, angle)
            painter.drawLine(QPointF(inner[0], inner[1]), QPointF(outer[0], outer[1]))

        if self._value is not None:
            fraction = self._frac(self._display)
            if self._mode == "arc":
                self._stroke_arc(
                    painter, cx, cy, radius - track_width / 2, self._start,
                    self._sweep * fraction, arc_color, track_width,
                )
            else:
                angle = self.angle_for(self._display)
                tip = polar_point(cx, cy, radius - track_width, angle)
                painter.setPen(QPen(arc_color, 3.0))
                painter.drawLine(QPointF(cx, cy), QPointF(tip[0], tip[1]))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(arc_color)
                painter.drawEllipse(QPointF(cx, cy), 5.0, 5.0)

        if self._target is not None:
            angle = self.angle_for(self._target)
            start = polar_point(cx, cy, radius - track_width - 4.0, angle)
            end = polar_point(cx, cy, radius + 1.0, angle)
            painter.setPen(QPen(QColor(tokens.palette.text_secondary), 2.0))
            painter.drawLine(QPointF(start[0], start[1]), QPointF(end[0], end[1]))

        if self._label:
            draw_text(
                painter,
                QRectF(cx - radius * 0.7, cy - radius * 0.55, radius * 1.4, 18.0),
                self._label,
                self.font(tokens.typography.caption),
                QColor(tokens.palette.text_secondary),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
            )

        value_text = "--" if self._value is None else self._formatter(self._display)
        value_font = QFont(self.font(tokens.typography.value))
        value_font.setPointSize(max(16, int(radius * 0.34)))
        metrics = QFontMetricsF(value_font)
        painter.setFont(value_font)
        value_pen = (
            arc_color
            if self._value is not None
            else QColor(tokens.palette.text_disabled)
        )
        painter.setPen(value_pen)
        baseline = cy + (metrics.ascent() - metrics.descent()) / 2.0
        painter.drawText(
            QPointF(cx - metrics.horizontalAdvance(value_text) / 2.0, baseline), value_text
        )
        if self._unit:
            draw_text(
                painter,
                QRectF(cx - radius * 0.5, cy + 14.0, radius, 18.0),
                self._unit,
                self.font(tokens.typography.caption),
                QColor(tokens.palette.text_secondary),
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            )

        low_point = polar_point(cx, cy, radius + 14.0, self._start)
        high_point = polar_point(cx, cy, radius + 14.0, self._start + self._sweep)
        for point, text in (
            (low_point, self._formatter(self._lo)),
            (high_point, self._formatter(self._hi)),
        ):
            draw_text(
                painter,
                QRectF(point[0] - 24.0, point[1] - 8.0, 48.0, 16.0),
                text,
                self.font(tokens.typography.caption),
                QColor(tokens.palette.text_secondary),
                Qt.AlignmentFlag.AlignCenter,
            )

    def hideEvent(self, event) -> None:  # noqa: N802
        self._timer.stop()
        super().hideEvent(event)
