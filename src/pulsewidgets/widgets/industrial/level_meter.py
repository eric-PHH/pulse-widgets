"""Level meter — vertical segmented LED meter for audio / vibration channels.

The bar a production line watches: green up to the warning zone, amber, then red
at the top, with peak hold, an overload flag and dB ticks on the right.
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    accentColor,
    drawPen,
    formatValue,
    niceStep,
    stateColor,
    subTextColor,
    textColor,
    trackColor,
    withAlpha,
)

DEFAULT_ZONES = ((-60.0, -12.0, "ok"), (-12.0, -3.0, "warning"), (-3.0, 0.0, "error"))


class LevelMeter(IndustrialWidget):
    """竖向分段电平表

    支持多通道并排、分区着色、峰值保持与过载标记，刻度按 dB 自动取步长。

    Examples
    --------
    >>> meter = LevelMeter('麦克风 1', -60, 0, 'dB')
    >>> meter.setValue(-18.4)
    >>> meter.setZones([(-60, -15, 'ok'), (-15, -6, 'warning'), (-6, 0, 'error')])
    """

    def __init__(self, text: str = "", minimum: float = -60.0, maximum: float = 0.0,
                 unit: str = "dB", parent=None, channels: int = 1):
        super().__init__(parent)
        self._text = text
        self._minimum = float(minimum)
        self._maximum = float(maximum) if maximum > minimum else float(minimum) + 1.0
        self._unit = unit
        self._channels = max(1, int(channels))
        self._values = [self._minimum] * self._channels
        self._peaks = [None] * self._channels
        self._zones = [
            (self._minimum, min(-12.0, self._maximum), "ok"),
            (min(-12.0, self._maximum), min(-3.0, self._maximum), "warning"),
            (min(-3.0, self._maximum), self._maximum, "error"),
        ]
        self._showPeak = True
        self._segments = 20
        self._decimals = 1
        self._overload = self._maximum
        self._overloadColor = None
        self._peakHold = 0

        self._holdTimer = QTimer(self)
        self._holdTimer.setSingleShot(True)
        self._holdTimer.timeout.connect(self._dropPeaks)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    # ------------------------------------------------------------ 属性
    def text(self) -> str:
        return self._text

    def setText(self, text: str):
        self._text = text
        self.update()

    def unit(self) -> str:
        return self._unit

    def setUnit(self, unit: str):
        self._unit = unit
        self.update()

    def minimum(self) -> float:
        return self._minimum

    def maximum(self) -> float:
        return self._maximum

    def setRange(self, minimum: float, maximum: float):
        self._minimum = float(minimum)
        self._maximum = float(maximum) if maximum > minimum else float(minimum) + 1.0
        self._values = [self._minimum] * self._channels
        self.update()

    def channels(self) -> int:
        return self._channels

    def setChannels(self, count: int):
        count = max(1, int(count))
        self._channels = count
        self._values = (self._values + [self._minimum] * count)[:count]
        self._peaks = (self._peaks + [None] * count)[:count]
        self.update()

    def value(self, channel: int = 0) -> float:
        return self._values[self._index(channel)]

    def values(self) -> list[float]:
        return list(self._values)

    def setValue(self, value: float, channel: int = 0, trackPeak: bool = True):
        index = self._index(channel)
        number = max(self._minimum, min(self._maximum, float(value)))
        self._values[index] = number
        if trackPeak and (self._peaks[index] is None or number > self._peaks[index]):
            self._peaks[index] = number
            if self._peakHold > 0:
                self._holdTimer.start(self._peakHold)
        self.update()

    def setValues(self, *values, trackPeak: bool = True):
        for index, value in enumerate(values[: self._channels]):
            self.setValue(value, index, trackPeak)
        self.update()

    def peak(self, channel: int = 0):
        return self._peaks[self._index(channel)]

    def clearPeak(self, channel: int = None):
        if channel is None:
            self._peaks = [None] * self._channels
        else:
            self._peaks[self._index(channel)] = None
        self.update()

    def isPeakVisible(self) -> bool:
        return self._showPeak

    def setPeakVisible(self, on: bool):
        self._showPeak = bool(on)
        self.update()

    def peakHold(self) -> int:
        return self._peakHold

    def setPeakHold(self, milliseconds: int):
        """峰值保持时间，0 表示一直保留直到手动 clearPeak()"""
        self._peakHold = max(0, int(milliseconds))
        if self._peakHold > 0 and any(p is not None for p in self._peaks):
            self._holdTimer.start(self._peakHold)

    def zones(self):
        return list(self._zones)

    def setZones(self, zones):
        """分区列表，元素为 (起, 止, 'ok'|'warning'|'error') 或 (起, 止, QColor)"""
        self._zones = [(float(start), float(end), level) for start, end, level in zones]
        self.update()

    def segmentCount(self) -> int:
        return self._segments

    def setSegmentCount(self, count: int):
        self._segments = max(6, int(count))
        self.update()

    def decimals(self) -> int:
        return self._decimals

    def setDecimals(self, decimals: int):
        self._decimals = max(0, int(decimals))
        self.update()

    def overload(self) -> float:
        return self._overload

    def setOverload(self, value: float = None, color=None):
        """过载阈值（默认等于上限），越过后顶部亮起 OVL"""
        self._overload = self._maximum if value is None else float(value)
        self._overloadColor = None if color is None else QColor(color)
        self.update()

    def isOverload(self, channel: int = 0) -> bool:
        return self._values[self._index(channel)] >= self._overload

    # ------------------------------------------------------------ 内部
    def _index(self, channel) -> int:
        if isinstance(channel, str) and channel.isdigit():
            channel = int(channel)
        return max(0, min(self._channels - 1, int(channel)))

    def _dropPeaks(self):
        self._peaks = [None] * self._channels
        self.update()

    def _fraction(self, value: float) -> float:
        span = self._maximum - self._minimum
        if span <= 0:
            return 0.0
        return max(0.0, min(1.0, (value - self._minimum) / span))

    def _zoneColor(self, value: float) -> QColor:
        for start, end, level in self._zones:
            if start <= value <= end:
                if isinstance(level, QColor):
                    return QColor(level)
                if isinstance(level, str) and level.startswith("#"):
                    return QColor(level)
                return stateColor(level)
        return accentColor()

    # ------------------------------------------------------------ 布局
    def _barArea(self) -> QRectF:
        fm = QFontMetrics(self.font())
        tickW = max(fm.horizontalAdvance(formatValue(self._minimum, self._decimals)),
                    fm.horizontalAdvance(formatValue(self._maximum, self._decimals))) + 12
        top = 6.0
        if self._overloadVisible():
            top += 10.0
        if self._text:
            top += fm.height() + 2
        bottom = fm.height() + 8 if self._unit else 6.0
        width = max(24.0, self.width() - tickW - 3)
        return QRectF(2, top, width, max(30.0, self.height() - top - bottom))

    def _overloadVisible(self) -> bool:
        return any(self.isOverload(i) for i in range(self._channels))

    # ------------------------------------------------------------ 尺寸
    def sizeHint(self):
        fm = QFontMetrics(self.font())
        labelW = fm.horizontalAdvance(self._text) + 12 if self._text else 0
        bars = self._channels * 18 + (self._channels - 1) * 6
        return QSize(labelW + bars + fm.horizontalAdvance("0") * 4 + 16, 170)

    def minimumSizeHint(self):
        fm = QFontMetrics(self.font())
        bars = self._channels * 8 + (self._channels - 1) * 4
        return QSize(bars + fm.horizontalAdvance("0") * 3 + 10, 90)

    # ------------------------------------------------------------ 绘制
    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)

        fm = QFontMetrics(self.font())
        area = self._barArea()

        # 名称（顶部一行，不占条宽）
        if self._text:
            painter.setFont(self.font())
            painter.setPen(subTextColor())
            painter.drawText(QRectF(2, 0, self.width() - 4, fm.height() + 2),
                             Qt.AlignLeft | Qt.AlignVCenter, self._text)

        segmentGap = 2.0
        segmentH = max(2.0, (area.height() - segmentGap * (self._segments - 1)) / self._segments)
        barW = max(6.0, min(26.0, (area.width() - 6 * (self._channels - 1))
                             / self._channels))
        totalW = barW * self._channels + 6 * (self._channels - 1)
        originX = area.center().x() - totalW / 2.0

        for channel in range(self._channels):
            left = originX + channel * (barW + 6)

            # 熄灭的段：整列先铺一层槽底，省掉逐段求色
            painter.setPen(Qt.NoPen)
            painter.setBrush(trackColor())
            painter.drawRoundedRect(
                QRectF(left, area.top(), barW, area.height()), barW / 2.4, barW / 2.4
            )

            # 点亮的段：自下而上
            span_ = self._maximum - self._minimum
            lit = int(round(self._fraction(self._values[channel]) * self._segments))
            for index in range(lit):
                bottomValue = self._minimum + span_ * (index / self._segments)
                midValue = bottomValue + span_ / (2 * self._segments)
                y = area.bottom() - (index + 1) * segmentH - index * segmentGap
                color = self._zoneColor(midValue)
                painter.setBrush(color)
                radius = min(barW / 2.0, segmentH / 2.0)
                painter.drawRoundedRect(QRectF(left, y, barW, segmentH), radius, radius)

            # 峰值线
            if self._showPeak and self._peaks[channel] is not None:
                py = area.bottom() - self._fraction(self._peaks[channel]) * area.height()
                painter.setPen(drawPen(withAlpha(textColor(), 190), 1.6, roundCap=True))
                painter.drawLine(QPointF(left - 1, py), QPointF(left + barW + 1, py))

            # 过载块
            if self.isOverload(channel):
                color = self._overloadColor or stateColor("error")
                painter.setPen(Qt.NoPen)
                painter.setBrush(color)
                painter.drawRoundedRect(QRectF(left, area.top() - 9, barW, 6), 1.5, 1.5)

        # 刻度
        span = self._maximum - self._minimum
        step = niceStep(span, 5)
        painter.setFont(self.font())
        tickW = self.width() - area.right() - 3
        value = self._minimum
        while value <= self._maximum + 1e-9:
            y = area.bottom() - self._fraction(value) * area.height()
            painter.setPen(subTextColor())
            painter.drawText(QRectF(area.right() + 4, y - fm.height() / 2, tickW - 2, fm.height()),
                             Qt.AlignLeft | Qt.AlignVCenter, formatValue(value, self._decimals))
            value += step

        # 实测读数（底部一行，宽度不足时缩字号）
        if self._unit:
            if self._channels > 1:
                foot = "  ".join(
                    f"{i + 1}:{formatValue(v, self._decimals)}" for i, v in enumerate(self._values)
                )
            else:
                foot = f"{formatValue(self._values[0], self._decimals)} {self._unit}"
            font = self.font()
            size = font.pointSizeF() if font.pointSizeF() > 0 else 9.0
            metrics = QFontMetrics(font)
            widest = metrics.horizontalAdvance(foot)
            if widest + 4 > self.width() - 4:
                size = max(6.0, size * (self.width() - 4) / (widest + 4))
                font.setPointSizeF(size)
                metrics = QFontMetrics(font)
            painter.setFont(font)
            painter.setPen(textColor())
            painter.drawText(QRectF(2, area.bottom() + 2, self.width() - 4, metrics.height() + 4),
                             Qt.AlignLeft | Qt.AlignVCenter, foot)
