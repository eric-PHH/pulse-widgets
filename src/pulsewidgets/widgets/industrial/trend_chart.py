import math
import time
from collections import deque

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    borderColor,
    drawPen,
    formatValue,
    gridColor,
    isDarkTheme,
    niceStep,
    subTextColor,
    surfaceColor,
    textColor,
    withAlpha,
)

# 多通道默认配色（与语义色区分开，保证浅深主题都够对比）
CHANNEL_COLORS = ['#1f6fd0', '#1f9d55', '#c2410c', '#7c3aed', '#0e7490', '#b91c1c']


class TrendChart(IndustrialWidget):
    """ 实时滚动曲线

    固定时间窗内多通道折线：`append()` 一进来就按当前时间落点，超出窗口的
    旧点自动丢弃。可加横向阈值线，Y 轴默认按可见数据自适应。

    Examples
    --------
    >>> chart = TrendChart(['主轴', '进给'], window=8.0)
    >>> chart.setYRange(0, 120)
    >>> chart.setThresholds([(100, '#b02a1f', '上限')])
    >>> chart.append(63.2, 0)
    >>> chart.appendMany(63.8, 41.0)
    """

    def __init__(self, channels=None, window: float = 10.0, parent=None, maxSamples: int = 4000):
        super().__init__(parent)
        self._names = []
        self._colors = []
        self._series = []
        self._window = max(0.5, float(window))
        self._maxSamples = max(64, int(maxSamples))
        self._yMin = None
        self._yMax = None
        self._thresholds = []       # [(value, QColor, label)]
        self._gridVisible = True

        self.setChannels(channels or ['CH1'])
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(240, 120)

    # ------------------------------------------------------------ 通道
    def channels(self):
        return list(self._names)

    def setChannels(self, names, colors=None):
        """ 重设通道（会清空历史数据） """
        names = list(names)
        if not names:
            names = ['CH1']
        self._names = [str(n) for n in names]
        if colors:
            self._colors = [QColor(c) for c in colors][:len(names)]
            while len(self._colors) < len(names):
                self._colors.append(QColor(CHANNEL_COLORS[len(self._colors) % len(CHANNEL_COLORS)]))
        else:
            palette = CHANNEL_COLORS
            self._colors = [QColor(palette[i % len(palette)]) for i in range(len(names))]
        self._series = [deque(maxlen=self._maxSamples) for _ in self._names]
        self.update()

    def setChannelColor(self, channel, color):
        index = self._index(channel)
        self._colors[index] = QColor(color)
        self.update()

    def _index(self, channel) -> int:
        if isinstance(channel, str):
            if channel not in self._names:
                raise KeyError(f'未知通道: {channel}')
            return self._names.index(channel)
        index = int(channel)
        if not 0 <= index < len(self._names):
            raise IndexError(f'通道序号越界: {index}')
        return index

    # ------------------------------------------------------------ 数据
    def append(self, value: float, channel=0, timestamp: float = None):
        index = self._index(channel)
        t = time.monotonic() if timestamp is None else float(timestamp)
        self._series[index].append((t, float(value)))
        self._trim(t)
        self.update()

    def appendMany(self, *values, timestamp: float = None):
        """ 一次给所有通道追加一个点，值按通道顺序传入 """
        t = time.monotonic() if timestamp is None else float(timestamp)
        for index, value in enumerate(values[:len(self._names)]):
            self._series[index].append((t, float(value)))
        self._trim(t)
        self.update()

    def latest(self, channel=0):
        samples = self._series[self._index(channel)]
        return samples[-1][1] if samples else None

    def clear(self):
        for samples in self._series:
            samples.clear()
        self.update()

    def _trim(self, now: float):
        limit = now - self._window
        for samples in self._series:
            while samples and samples[0][0] < limit:
                samples.popleft()

    # ------------------------------------------------------------ 外观
    def window(self) -> float:
        return self._window

    def setWindow(self, seconds: float):
        self._window = max(0.5, float(seconds))
        self.update()

    def yRange(self):
        return self._yMin, self._yMax

    def setYRange(self, minimum=None, maximum=None):
        """ 固定 Y 轴范围；两个都传 None 表示自适应 """
        self._yMin = None if minimum is None else float(minimum)
        self._yMax = None if maximum is None else float(maximum)
        self.update()

    def thresholds(self):
        return [(v, QColor(c), label) for v, c, label in self._thresholds]

    def setThresholds(self, thresholds):
        """ 横向阈值线 [(值, 颜色, 文本), ...]，也接受裸数值 """
        lines = []
        for entry in thresholds or []:
            if isinstance(entry, (int, float)):
                value, color, label = float(entry), None, ''
            else:
                parts = list(entry) + [None, '']
                value, color, label = float(parts[0]), parts[1], parts[2] or ''
            lines.append((value, QColor(color or '#b02a1f'), label))
        self._thresholds = lines
        self.update()

    def isGridVisible(self) -> bool:
        return self._gridVisible

    def setGridVisible(self, on: bool):
        self._gridVisible = bool(on)
        self.update()

    def sizeHint(self):
        return QSize(380, 200)

    def minimumSizeHint(self):
        return QSize(240, 120)

    # ------------------------------------------------------------ 绘制
    def _plotRect(self):
        fm = QFontMetrics(self.font())
        left = fm.horizontalAdvance('0000') + 16
        top = fm.height() + 10
        return QRectF(left, top, max(10.0, self.width() - left - 10),
                      max(10.0, self.height() - top - fm.height() - 8))

    def _valueRange(self, plot: QRectF):
        if self._yMin is not None and self._yMax is not None:
            return self._yMin, self._yMax
        values = []
        for samples in self._series:
            values.extend(v for _, v in samples)
        if not values:
            return 0.0, 1.0
        lo, hi = min(values), max(values)
        if self._yMin is not None:
            lo = self._yMin
        if self._yMax is not None:
            hi = self._yMax
        if hi - lo < 1e-9:
            pad = abs(hi) * 0.1 or 1.0
            lo, hi = lo - pad, hi + pad
        else:
            pad = (hi - lo) * 0.12
            if self._yMin is None:
                lo -= pad
            if self._yMax is None:
                hi += pad
        return lo, hi

    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)

        card = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = 8.0
        painter.setPen(drawPen(borderColor(), 1.0))
        painter.setBrush(surfaceColor() if isDarkTheme() else QColor(255, 255, 255, 240))
        painter.drawRoundedRect(card, radius, radius)

        plot = self._plotRect()
        lo, hi = self._valueRange(plot)
        span = hi - lo if hi > lo else 1.0

        # 网格 + Y 轴刻度
        smallFont = QFont(self.font())
        smallFont.setPointSizeF(max(6.5, self.font().pointSizeF() * 0.86))
        painter.setFont(smallFont)
        fm = QFontMetrics(smallFont)

        if self._gridVisible:
            step = niceStep(span, 4)
            value = (math.floor(lo / step) + 1) * step
            while value < hi:
                y = plot.bottom() - (value - lo) / span * plot.height()
                painter.setPen(drawPen(gridColor(), 1.0))
                painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
                label = formatValue(value, 0 if step >= 1 else 1)
                painter.setPen(subTextColor())
                painter.drawText(QRectF(plot.left() - fm.horizontalAdvance(label) - 8,
                                        y - fm.height() / 2.0,
                                        fm.horizontalAdvance(label) + 4, fm.height()),
                                 Qt.AlignRight | Qt.AlignVCenter, label)
                value += step

            # 时间轴：窗口两端 + 中间
            painter.setPen(drawPen(gridColor(), 1.0))
            for frac in (0.0, 0.5, 1.0):
                x = plot.left() + plot.width() * frac
                painter.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
                seconds = self._window * (1 - frac)
                text = '0s' if seconds < 0.5 else f'-{seconds:.0f}s'
                painter.setPen(subTextColor())
                painter.drawText(QRectF(x - 20, plot.bottom() + 2, 40, fm.height() + 2),
                                 Qt.AlignCenter, text)
                painter.setPen(drawPen(gridColor(), 1.0))

        # 阈值线
        for value, color, label in self._thresholds:
            if not lo <= value <= hi:
                continue
            y = plot.bottom() - (value - lo) / span * plot.height()
            painter.setPen(drawPen(withAlpha(color, 220), 1.3, dash=True))
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            if label:
                painter.setFont(smallFont)
                boxW = fm.horizontalAdvance(label) + 10
                boxH = fm.height() + 2
                top = y - boxH - 3
                if top < plot.top() + 1:
                    top = y + 3
                box = QRectF(plot.right() - boxW - 2, top, boxW, boxH)
                painter.setPen(Qt.NoPen)
                painter.setBrush(surfaceColor())
                painter.drawRoundedRect(box, 3, 3)
                painter.setPen(drawPen(withAlpha(color, 120), 1.0))
                painter.drawRoundedRect(box, 3, 3)
                painter.setPen(color)
                painter.drawText(box, Qt.AlignCenter, label)

        # 曲线
        now = max((samples[-1][0] for samples in self._series if samples), default=None)
        if now is not None:
            t0 = now - self._window
            painter.save()
            painter.setClipRect(plot)
            for index, samples in enumerate(self._series):
                if len(samples) < 2:
                    continue
                points = QPolygonF()
                for t, v in samples:
                    x = plot.left() + (t - t0) / self._window * plot.width()
                    y = plot.bottom() - (v - lo) / span * plot.height()
                    points.append(QPointF(x, y))
                pen = QPen(self._colors[index], 1.8)
                pen.setJoinStyle(Qt.RoundJoin)
                pen.setCapStyle(Qt.RoundCap)
                painter.setPen(pen)
                painter.setBrush(Qt.NoBrush)
                painter.drawPolyline(points)

                # 末端圆点
                t, v = samples[-1]
                x = plot.left() + (t - t0) / self._window * plot.width()
                y = plot.bottom() - (v - lo) / span * plot.height()
                painter.setPen(Qt.NoPen)
                painter.setBrush(self._colors[index])
                painter.drawEllipse(QPointF(x, y), 2.4, 2.4)
            painter.restore()
        else:
            painter.setPen(subTextColor())
            painter.setFont(smallFont)
            painter.drawText(plot, Qt.AlignCenter, '—')

        # 图例
        painter.setFont(smallFont)
        fm = QFontMetrics(smallFont)
        lx = plot.left() + 2
        ly = plot.top() - fm.height() - 2
        for index, name in enumerate(self._names):
            painter.setPen(Qt.NoPen)
            painter.setBrush(self._colors[index])
            painter.drawRoundedRect(QRectF(lx, ly + fm.height() / 2.0 - 2.5, 8, 5), 2.5, 2.5)
            lx += 12
            painter.setPen(textColor())
            painter.drawText(QRectF(lx, ly, fm.horizontalAdvance(name) + 4, fm.height()),
                             Qt.AlignLeft | Qt.AlignVCenter, name)
            lx += fm.horizontalAdvance(name) + 12
