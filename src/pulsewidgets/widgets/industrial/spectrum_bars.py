"""Spectrum bars — band-by-band level display for acoustic / vibration work.

One bar per band (1/3-octave by default), dB grid on the left, band labels along
the bottom, and a short peak marker on every bar. Bars can be drawn in the accent
colour or coloured by level.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QLinearGradient, QPainter
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    accentColor,
    borderColor,
    drawPen,
    formatValue,
    gridColor,
    mix,
    niceStep,
    stateColor,
    subTextColor,
    textColor,
    trackColor,
    withAlpha,
)

DEFAULT_BANDS = ("31.5", "63", "125", "250", "500", "1k", "2k", "4k", "8k", "16k")


class SpectrumBars(IndustrialWidget):
    """频谱柱状图

    每根柱一个频段，支持峰值保持、dB 网格与两种配色（主色 / 按电平着色）。

    Examples
    --------
    >>> spec = SpectrumBars(('125', '250', '500', '1k', '2k'), -60, 0, 'dB')
    >>> spec.setValues(-42, -31, -27, -35, -48)
    """

    def __init__(self, bands=None, minimum: float = -60.0, maximum: float = 0.0,
                 unit: str = "dB", parent=None):
        super().__init__(parent)
        self._bands = list(bands) if bands else list(DEFAULT_BANDS)
        self._minimum = float(minimum)
        self._maximum = float(maximum) if maximum > minimum else float(minimum) + 1.0
        self._unit = unit
        self._values = [self._minimum] * len(self._bands)
        self._peaks = [None] * len(self._bands)
        self._showPeak = True
        self._colorMode = "accent"
        self._decimals = 0
        self._gap = 6

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    # ------------------------------------------------------------ 属性
    def bands(self) -> list[str]:
        return list(self._bands)

    def setBands(self, bands):
        self._bands = [str(b) for b in bands]
        self._values = [self._minimum] * len(self._bands)
        self._peaks = [None] * len(self._bands)
        self.update()

    def minimum(self) -> float:
        return self._minimum

    def maximum(self) -> float:
        return self._maximum

    def setRange(self, minimum: float, maximum: float):
        self._minimum = float(minimum)
        self._maximum = float(maximum) if maximum > minimum else float(minimum) + 1.0
        self.update()

    def unit(self) -> str:
        return self._unit

    def setUnit(self, unit: str):
        self._unit = unit
        self.update()

    def values(self) -> list[float]:
        return list(self._values)

    def setValues(self, *values):
        first = values[0] if len(values) == 1 else None
        numbers = list(first) if hasattr(first, "__iter__") else list(values)
        for index, value in enumerate(numbers[: len(self._bands)]):
            self._values[index] = max(self._minimum, min(self._maximum, float(value)))
            peak = self._peaks[index]
            if peak is None or self._values[index] > peak:
                self._peaks[index] = self._values[index]
        self.update()

    def setValue(self, index: int, value: float):
        index = max(0, min(len(self._bands) - 1, int(index)))
        number = max(self._minimum, min(self._maximum, float(value)))
        self._values[index] = number
        peak = self._peaks[index]
        if peak is None or number > peak:
            self._peaks[index] = number
        self.update()

    def peak(self, index: int = 0):
        return self._peaks[index]

    def clearPeaks(self):
        self._peaks = [None] * len(self._bands)
        self.update()

    def isPeakVisible(self) -> bool:
        return self._showPeak

    def setPeakVisible(self, on: bool):
        self._showPeak = bool(on)
        self.update()

    def colorMode(self) -> str:
        """'accent' 单色，'level' 按电平绿/黄/红"""
        return self._colorMode

    def setColorMode(self, mode: str):
        self._colorMode = "level" if str(mode).lower() == "level" else "accent"
        self.update()

    def barGap(self) -> int:
        return self._gap

    def setBarGap(self, pixels: int):
        self._gap = max(1, int(pixels))
        self.update()

    def decimals(self) -> int:
        return self._decimals

    def setDecimals(self, decimals: int):
        self._decimals = max(0, int(decimals))
        self.update()

    # ------------------------------------------------------------ 内部
    def _fraction(self, value: float) -> float:
        span = self._maximum - self._minimum
        if span <= 0:
            return 0.0
        return max(0.0, min(1.0, (value - self._minimum) / span))

    def _barColor(self, fraction: float) -> QColor:
        if self._colorMode == "accent":
            return accentColor()
        if fraction >= 0.85:
            return stateColor("error")
        if fraction >= 0.70:
            return mix(stateColor("warning"), stateColor("error"), (fraction - 0.70) / 0.15)
        return mix(stateColor("ok"), stateColor("warning"), max(0.0, (fraction - 0.45) / 0.25))

    def _plotRect(self) -> QRectF:
        fm = QFontMetrics(self.font())
        left = max(fm.horizontalAdvance(formatValue(self._minimum, self._decimals)),
                   fm.horizontalAdvance(formatValue(self._maximum, self._decimals))) + 12
        bottom = fm.height() + 6
        return QRectF(left, fm.height() + 2,
                      max(40.0, self.width() - left - 4),
                      max(30.0, self.height() - fm.height() * 2 - 8 - bottom))

    # ------------------------------------------------------------ 尺寸
    def sizeHint(self):
        return QSize(len(self._bands) * 26 + 46, 170)

    def minimumSizeHint(self):
        fm = QFontMetrics(self.font())
        return QSize(len(self._bands) * 12 + 34, fm.height() * 3 + 30)

    # ------------------------------------------------------------ 绘制
    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        fm = QFontMetrics(self.font())
        plot = self._plotRect()

        # dB 网格与刻度
        # 刻度条数跟着控件高度走，矮控件上不叠字
        maxLabels = max(2, int(plot.height() / max(12.0, fm.height() + 4)))
        step = niceStep(self._maximum - self._minimum, min(5, max(3, maxLabels)))
        value = self._minimum
        painter.setFont(self.font())
        while value <= self._maximum + 1e-9:
            y = plot.bottom() - self._fraction(value) * plot.height()
            painter.setPen(drawPen(withAlpha(gridColor(), 200), 1.0))
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            painter.setPen(subTextColor())
            painter.drawText(QRectF(0, y - fm.height() / 2, plot.left() - 5, fm.height()),
                             Qt.AlignRight | Qt.AlignVCenter,
                             formatValue(value, self._decimals))
            value += step

        # 柱与峰值
        count = len(self._bands)
        barW = max(2.0, (plot.width() - self._gap * (count - 1)) / count)
        labelW = max((fm.horizontalAdvance(b) for b in self._bands), default=0) + 6
        stride = max(1, int(math.ceil(labelW / max(1.0, barW + self._gap))))
        for index, band in enumerate(self._bands):
            left = plot.left() + index * (barW + self._gap)
            fraction = self._fraction(self._values[index])
            height = fraction * plot.height()
            rect = QRectF(left, plot.bottom() - height, barW, height)

            painter.setPen(Qt.NoPen)
            painter.setBrush(trackColor())
            painter.drawRect(QRectF(left, plot.top(), barW, plot.height()))

            if height > 0.5:
                color = self._barColor(fraction)
                gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                gradient.setColorAt(0.0, color.lighter(120))
                gradient.setColorAt(1.0, color)
                painter.setBrush(gradient)
                painter.drawRect(rect)

            if self._showPeak and self._peaks[index] is not None:
                py = plot.bottom() - self._fraction(self._peaks[index]) * plot.height()
                painter.setPen(drawPen(withAlpha(textColor(), 200), 1.4, roundCap=True))
                painter.drawLine(QPointF(left, py), QPointF(left + barW, py))

            # 频标：按字宽算抽稀步长，柱再窄也不会叠字
            if index % stride == 0:
                painter.setPen(subTextColor())
                painter.drawText(
                    QRectF(left - self._gap / 2, plot.bottom() + 3, barW + self._gap, fm.height()),
                    Qt.AlignHCenter | Qt.AlignTop, band)

        # 边框与单位
        painter.setPen(drawPen(withAlpha(borderColor(), 120), 1.0))
        painter.setBrush(Qt.NoBrush)
        painter.drawLine(QPointF(plot.left(), plot.bottom()), QPointF(plot.right(), plot.bottom()))
        if self._unit:
            painter.setPen(subTextColor())
            painter.drawText(QRectF(0, 0, plot.left() - 5, fm.height()),
                             Qt.AlignRight | Qt.AlignVCenter, self._unit)
