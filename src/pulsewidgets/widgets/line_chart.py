from __future__ import annotations

import bisect
import math
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFontMetricsF,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)

from ..core.geometry import minmax_downsample
from ..core.paint import draw_text, level_color, with_alpha
from ..core.scale import LinearScale, format_number, format_time, nice_ticks, time_step
from ..data.ring import SeriesRingBuffer
from ..data.series import Series, TimeWindow
from .base import ChartWidget


@dataclass(frozen=True)
class Threshold:
    lo: float
    hi: float
    level: str = "warning"
    label: str = ""


class LiveLineChart(ChartWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._series: dict[str, Series] = {}
        self._order: list[str] = []
        self._window = TimeWindow(60.0)
        self._y_range: tuple[float, float] | None = None
        self._thresholds: list[Threshold] = []
        self._show_area = True
        self._show_grid = True
        self._show_legend = True
        self._crosshair = True
        self._paused = False

    def add_series(
        self, name: str, color: str | QColor | None = None, capacity: int = 5000
    ) -> Series:
        if name in self._series:
            return self._series[name]
        if isinstance(color, QColor):
            color = color.name()
        series = Series(name=name, buffer=SeriesRingBuffer(capacity), color=color)
        self._series[name] = series
        self._order.append(name)
        self.request_repaint()
        return series

    def remove_series(self, name: str) -> None:
        self._series.pop(name, None)
        if name in self._order:
            self._order.remove(name)
        self.request_repaint()

    def append(self, name: str, t: float, value: float) -> None:
        series = self._series.get(name)
        if series is None:
            return
        series.buffer.append(t, value)
        self.request_repaint()

    def append_many(self, name: str, points) -> None:
        series = self._series.get(name)
        if series is None:
            return
        series.buffer.extend(points)
        self.request_repaint()

    def set_window(self, seconds: float | None) -> None:
        self._window.seconds = seconds
        self.request_repaint()

    def set_follow(self, follow: bool) -> None:
        if follow:
            self._window.unfreeze()
        else:
            self._window.freeze(self._latest_time())
        self.request_repaint()

    def freeze(self, t: float | None = None) -> None:
        self._window.freeze(self._latest_time() if t is None else t)
        self.request_repaint()

    def unfreeze(self) -> None:
        self._window.unfreeze()
        self.request_repaint()

    def set_y_range(self, lo: float | None, hi: float | None) -> None:
        self._y_range = None if lo is None or hi is None else (float(lo), float(hi))
        self.request_repaint()

    def set_thresholds(self, zones) -> None:
        self._thresholds = list(zones)
        self.request_repaint()

    def set_show_area(self, show: bool = True) -> None:
        self._show_area = show
        self.request_repaint()

    def set_show_grid(self, show: bool = True) -> None:
        self._show_grid = show
        self.request_repaint()

    def set_show_legend(self, show: bool = True) -> None:
        self._show_legend = show
        self.request_repaint()

    def set_crosshair(self, show: bool = True) -> None:
        self._crosshair = show
        self.request_repaint()

    def pause(self) -> None:
        self._paused = True
        self._window.freeze(self._latest_time())
        self.request_repaint()

    def resume(self) -> None:
        self._paused = False
        self._window.unfreeze()
        self.request_repaint()

    def _latest_time(self) -> float:
        latest: float | None = None
        for series in self._series.values():
            item = series.buffer.last()
            if item is not None:
                latest = item[0] if latest is None else max(latest, item[0])
        return 0.0 if latest is None else latest

    def _first_time(self) -> float | None:
        first: float | None = None
        for series in self._series.values():
            item = series.buffer.first()
            if item is not None:
                first = item[0] if first is None else min(first, item[0])
        return first

    def _plot_rect(self, rect: QRectF) -> QRectF:
        top = rect.top() + (22.0 if self._show_legend else 6.0)
        left = rect.left() + 46.0
        right = rect.right() - 10.0
        bottom = rect.bottom() - 24.0
        return QRectF(left, top, max(0.0, right - left), max(0.0, bottom - top))

    def _value_range(self, t0: float, t1: float) -> tuple[float, float]:
        if self._y_range is not None:
            return self._y_range
        values: list[float] = []
        for series in self._series.values():
            for t, value in series.buffer.slice_since(t0):
                if t > t1:
                    break
                values.append(value)
        for threshold in self._thresholds:
            values.append(threshold.lo)
            values.append(threshold.hi)
        if not values:
            return 0.0, 1.0
        lo, hi = min(values), max(values)
        if hi - lo < 1e-9:
            pad = max(abs(hi) * 0.1, 1.0)
            return lo - pad, hi + pad
        pad = (hi - lo) * 0.05
        return lo - pad, hi + pad

    def _scales(self, rect: QRectF):
        plot = self._plot_rect(rect)
        t0, t1 = self._window.range(self._latest_time(), self._first_time())
        lo, hi = self._value_range(t0, t1)
        x_scale = LinearScale(t0, t1, plot.left(), plot.right())
        y_scale = LinearScale(lo, hi, plot.bottom(), plot.top())
        return plot, x_scale, y_scale, t0, t1, lo, hi

    def _series_color(self, series: Series) -> QColor:
        if series.color:
            return QColor(series.color)
        index = self._order.index(series.name) if series.name in self._order else 0
        palette = self.tokens.series
        return QColor(palette[index % len(palette)])

    def _visible_points(self, series: Series, t0: float, t1: float):
        return [(t, v) for t, v in series.buffer.slice_since(t0) if t <= t1]

    def paint_content(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        plot, x_scale, y_scale, t0, t1, lo, hi = self._scales(rect)
        if plot.width() < 4 or plot.height() < 4:
            return
        self._draw_grid(painter, rect, plot, x_scale, y_scale, t0, t1, lo, hi)
        self._draw_thresholds(painter, plot, y_scale)
        for name in self._order:
            series = self._series[name]
            if series.visible:
                self._draw_series(painter, plot, series, x_scale, y_scale, t0, t1)
        if self._show_legend:
            self._draw_legend(painter, rect, plot)
        if not any(series.buffer for series in self._series.values()):
            draw_text(
                painter,
                plot,
                "无数据",
                self.font(self.tokens.typography.body),
                QColor(self.tokens.palette.text_secondary),
                Qt.AlignmentFlag.AlignCenter,
            )
        if self._paused:
            self._draw_badge(painter, plot, "已暂停")

    def _draw_grid(self, painter, rect, plot, x_scale, y_scale, t0, t1, lo, hi) -> None:
        tokens = self.tokens
        grid = QColor(tokens.palette.grid)
        secondary = QColor(tokens.palette.text_secondary)
        caption = self.font(tokens.typography.caption)
        if self._show_grid:
            painter.setPen(QPen(grid, 1.0))
            for tick in nice_ticks(lo, hi, 4):
                y = y_scale.map(tick)
                if plot.top() <= y <= plot.bottom():
                    painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
                    draw_text(
                        painter,
                        QRectF(plot.left() - 44, y - 8, 40, 16),
                        format_number(tick),
                        caption,
                        secondary,
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    )
        step = time_step(t1 - t0, 6)
        tick_time = math.ceil(t0 / step) * step
        guard = 0
        painter.setPen(QPen(grid, 1.0))
        while tick_time <= t1 and guard < 24:
            x = x_scale.map(tick_time)
            if self._show_grid and plot.left() <= x <= plot.right():
                painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
            draw_text(
                painter,
                QRectF(x - 30, plot.bottom() + 4, 60, 16),
                format_time(tick_time - t0),
                caption,
                secondary,
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            )
            tick_time += step
            guard += 1

    def _draw_thresholds(self, painter, plot: QRectF, y_scale) -> None:
        for threshold in self._thresholds:
            y1 = y_scale.map(threshold.hi)
            y2 = y_scale.map(threshold.lo)
            region = QRectF(plot.left(), min(y1, y2), plot.width(), abs(y2 - y1)).intersected(plot)
            if region.height() <= 0:
                continue
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(with_alpha(level_color(self.tokens, threshold.level), 30))
            painter.drawRect(region)

    def _draw_series(self, painter, plot, series, x_scale, y_scale, t0, t1) -> None:
        points = self._visible_points(series, t0, t1)
        if len(points) < 2:
            return
        color = self._series_color(series)
        # Above roughly two samples per pixel a live series is dense enough
        # that an envelope is indistinguishable from raw detail. Cap the
        # envelope columns so a pathological 5000-point series stays smooth;
        # ordinary 10 Hz windows keep their full-resolution line and area.
        dense = len(points) > int(plot.width()) * 2
        if dense:
            columns = min(int(plot.width()), 150)
            # Downsample values before mapping to pixels: mapping every raw
            # sample would dominate the frame at 5000 points per series.
            envelope = minmax_downsample([value for _, value in points], columns)
            pixel_envelope = [
                (y_scale.map(minimum), y_scale.map(maximum))
                for minimum, maximum in envelope
            ]
            # At this density the min/max band is visually solid, and blending
            # four large translucent fills is the dominant cost of a frame.
            # The envelope line already preserves the extrema.
            self._draw_envelope(painter, plot, pixel_envelope, color, series.width)
            last_x = x_scale.map(points[-1][0])
            last_y = y_scale.map(points[-1][1])
        else:
            px = [x_scale.map(t) for t, _ in points]
            py = [y_scale.map(value) for _, value in points]
            path = QPainterPath(QPointF(px[0], py[0]))
            for index in range(1, len(px)):
                path.lineTo(px[index], py[index])
            if self._show_area and series.area:
                area = QPainterPath(path)
                area.lineTo(px[-1], plot.bottom())
                area.lineTo(px[0], plot.bottom())
                area.closeSubpath()
                gradient = QLinearGradient(plot.topLeft(), plot.bottomLeft())
                top_color = QColor(color)
                top_color.setAlpha(90)
                bottom_color = QColor(color)
                bottom_color.setAlpha(0)
                gradient.setColorAt(0.0, top_color)
                gradient.setColorAt(1.0, bottom_color)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(gradient)
                painter.drawPath(area)
            painter.setPen(QPen(color, series.width))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
            last_x, last_y = px[-1], py[-1]
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawEllipse(QPointF(last_x, last_y), 3.0, 3.0)

    def _draw_envelope(self, painter, plot, envelope, color, width) -> None:
        count = len(envelope)
        column_width = plot.width() / count
        xs = [plot.left() + (index + 0.5) * column_width for index in range(count)]
        tops = [min(minimum, maximum) for minimum, maximum in envelope]
        line = QPainterPath(QPointF(xs[0], tops[0]))
        for index in range(1, count):
            line.lineTo(xs[index], tops[index])
        painter.setPen(QPen(color, width))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(line)

    def _draw_legend(self, painter, rect: QRectF, plot: QRectF) -> None:
        tokens = self.tokens
        caption = self.font(tokens.typography.caption)
        metrics = QFontMetricsF(caption)
        x = rect.right() - 10.0
        y = rect.top() + 4.0
        row_height = 18.0
        for name in self._order:
            series = self._series[name]
            if not series.visible:
                continue
            color = self._series_color(series)
            width = metrics.horizontalAdvance(name) + 18.0
            if x - width < plot.left():
                x = rect.right() - 10.0
                y += row_height
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawEllipse(QPointF(x - width + 5.0, y + 8.0), 3.5, 3.5)
            draw_text(
                painter,
                QRectF(x - width + 12.0, y, width - 12.0, row_height),
                name,
                caption,
                QColor(tokens.palette.text_secondary),
            )
            x -= width

    def _draw_badge(self, painter, plot: QRectF, text: str) -> None:
        tokens = self.tokens
        caption = self.font(tokens.typography.caption)
        metrics = QFontMetricsF(caption)
        width = metrics.horizontalAdvance(text) + 16.0
        badge = QRectF(plot.right() - width - 8.0, plot.top() + 6.0, width, 20.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(QColor(tokens.palette.overlay), 235))
        painter.drawRoundedRect(badge, 6.0, 6.0)
        draw_text(
            painter,
            badge,
            text,
            caption,
            QColor(tokens.palette.text_secondary),
            Qt.AlignmentFlag.AlignCenter,
        )

    def paint_overlay(self, painter: QPainter) -> None:  # noqa: N802
        if not self._crosshair or self._hover_pos is None:
            return
        plot, x_scale, y_scale, t0, t1, _, _ = self._scales(self.content_rect())
        if not plot.contains(self._hover_pos):
            return
        tokens = self.tokens
        accent = QColor(tokens.palette.accent)
        painter.setPen(QPen(with_alpha(accent, 150), 1.0, Qt.PenStyle.DashLine))
        painter.drawLine(
            QPointF(self._hover_pos.x(), plot.top()),
            QPointF(self._hover_pos.x(), plot.bottom()),
        )
        hover_time = x_scale.invert(self._hover_pos.x())
        rows: list[tuple[str, str, QColor]] = []
        caption = self.font(tokens.typography.caption)
        for name in self._order:
            series = self._series[name]
            if not series.visible:
                continue
            points = self._visible_points(series, t0, t1)
            if not points:
                continue
            times = [t for t, _ in points]
            index = bisect.bisect_left(times, hover_time)
            candidates = [i for i in (index - 1, index) if 0 <= i < len(points)]
            if not candidates:
                continue
            nearest = min(candidates, key=lambda i: abs(points[i][0] - hover_time))
            point = points[nearest]
            px = x_scale.map(point[0])
            py = y_scale.map(point[1])
            color = self._series_color(series)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawEllipse(QPointF(px, py), 3.0, 3.0)
            rows.append((name, format_number(point[1]), color))
        if not rows:
            return
        metrics = QFontMetricsF(caption)
        width = max(metrics.horizontalAdvance(f"{name}  {value}") for name, value, _ in rows) + 26.0
        height = len(rows) * 18.0 + 12.0
        box = QRectF(plot.left() + 8.0, plot.top() + 8.0, width, height)
        painter.setPen(QPen(QColor(tokens.palette.border), 1.0))
        painter.setBrush(with_alpha(QColor(tokens.palette.overlay), 240))
        painter.drawRoundedRect(box, 6.0, 6.0)
        row_y = box.top() + 6.0
        for name, value, color in rows:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawEllipse(QPointF(box.left() + 10.0, row_y + 8.0), 4.0, 4.0)
            draw_text(
                painter,
                QRectF(box.left() + 18.0, row_y, box.width() - 24.0, 18.0),
                f"{name}  {value}",
                caption,
                QColor(tokens.palette.text),
            )
            row_y += 18.0
