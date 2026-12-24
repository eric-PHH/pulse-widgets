from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QLinearGradient, QPainter
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    accentColor,
    borderColor,
    drawPen,
    formatValue,
    stateColor,
    subTextColor,
    textColor,
    trackColor,
    withAlpha,
)


class BarMeter(IndustrialWidget):
    """ 水平棒条表

    一行里同时给出"名称 + 条 + 数值"，带峰值记忆线和可选阈值线，
    用于节拍、负载率、良率这类需要横向对比的读数。

    Examples
    --------
    >>> bar = BarMeter('负载', minimum=0, maximum=100, unit='%')
    >>> bar.setThreshold(85, '#b02a1f')
    >>> bar.setValue(63.4)
    """

    def __init__(self, text: str = '', minimum: float = 0.0, maximum: float = 100.0,
                 unit: str = '', parent=None):
        super().__init__(parent)
        self._text = text
        self._minimum = float(minimum)
        self._maximum = float(maximum) if maximum > minimum else float(minimum) + 1.0
        self._unit = unit
        self._value = float(minimum)
        self._peak = None
        self._showPeak = True
        self._decimals = 1
        self._threshold = None
        self._thresholdColor = None
        self._barHeight = 8

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setMinimumHeight(22)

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
        self.update()

    def value(self) -> float:
        return self._value

    def setValue(self, value: float, trackPeak: bool = True):
        value = max(self._minimum, min(self._maximum, float(value)))
        self._value = value
        if trackPeak and (self._peak is None or value > self._peak):
            self._peak = value
        self.update()

    def peak(self):
        return self._peak

    def clearPeak(self):
        self._peak = None
        self.update()

    def isPeakVisible(self) -> bool:
        return self._showPeak

    def setPeakVisible(self, on: bool):
        self._showPeak = bool(on)
        self.update()

    def decimals(self) -> int:
        return self._decimals

    def setDecimals(self, decimals: int):
        self._decimals = max(0, int(decimals))
        self.update()

    def threshold(self):
        return self._threshold

    def setThreshold(self, value: float = None, color=None):
        """ 阈值线，越过时填充变告警色 """
        self._threshold = None if value is None else float(value)
        self._thresholdColor = None if color is None else QColor(color)
        self.update()

    def barHeight(self) -> int:
        return self._barHeight

    def setBarHeight(self, height: int):
        self._barHeight = max(4, int(height))
        self.update()

    # ------------------------------------------------------------ 内部
    def _fraction(self, value: float) -> float:
        span = self._maximum - self._minimum
        if span <= 0:
            return 0.0
        return max(0.0, min(1.0, (value - self._minimum) / span))

    def _fillColor(self) -> QColor:
        if self._threshold is not None and self._value >= self._threshold:
            return self._thresholdColor or stateColor('error')
        return accentColor()

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        textW = fm.horizontalAdvance(self._text) + 12 if self._text else 0
        return QSize(textW + 150, max(24, fm.height() + 12))

    def minimumSizeHint(self):
        fm = QFontMetrics(self.font())
        textW = fm.horizontalAdvance(self._text) + 12 if self._text else 0
        return QSize(textW + 90, max(20, fm.height() + 8))

    # ------------------------------------------------------------ 绘制
    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)

        fm = QFontMetrics(self.font())
        centerY = self.height() / 2.0
        x = 0.0

        # 名称
        if self._text:
            labelW = fm.horizontalAdvance(self._text) + 10
            painter.setFont(self.font())
            painter.setPen(subTextColor())
            painter.drawText(QRectF(x, 0, labelW, self.height()),
                             Qt.AlignLeft | Qt.AlignVCenter, self._text)
            x += labelW

        # 右侧数值
        valueText = formatValue(self._value, self._decimals)
        if self._unit:
            valueText += ' ' + self._unit
        valueW = fm.horizontalAdvance(valueText) + 8
        valueRect = QRectF(self.width() - valueW, 0, valueW, self.height())
        painter.setPen(textColor())
        painter.drawText(valueRect, Qt.AlignRight | Qt.AlignVCenter, valueText)

        # 轨道
        trackRect = QRectF(x, centerY - self._barHeight / 2.0,
                           max(24.0, valueRect.left() - x - 8), self._barHeight)
        radius = trackRect.height() / 2.0
        painter.setPen(Qt.NoPen)
        painter.setBrush(trackColor())
        painter.drawRoundedRect(trackRect, radius, radius)

        # 填充
        fraction = self._fraction(self._value)
        if fraction > 0:
            fillW = max(trackRect.height(), trackRect.width() * fraction)
            fillRect = QRectF(trackRect.left(), trackRect.top(), fillW, trackRect.height())
            color = self._fillColor()
            grad = QLinearGradient(fillRect.topLeft(), fillRect.bottomLeft())
            grad.setColorAt(0.0, color.lighter(126))
            grad.setColorAt(1.0, color)
            painter.setBrush(grad)
            painter.drawRoundedRect(fillRect, radius, radius)

        # 虚线外框，深色主题下把轨道边缘提出来
        painter.setPen(drawPen(withAlpha(borderColor(), 120), 1.0))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(trackRect, radius, radius)

        # 峰值线
        if self._showPeak and self._peak is not None:
            px = trackRect.left() + trackRect.width() * self._fraction(self._peak)
            painter.setPen(drawPen(withAlpha(textColor(), 150), 1.2))
            painter.drawLine(QPointF(px, trackRect.top() - 3), QPointF(px, trackRect.bottom() + 3))

        # 阈值线
        if self._threshold is not None:
            tx = trackRect.left() + trackRect.width() * self._fraction(self._threshold)
            color = self._thresholdColor or stateColor('error')
            painter.setPen(drawPen(withAlpha(color, 230), 1.2, dash=True))
            painter.drawLine(QPointF(tx, trackRect.top() - 4), QPointF(tx, trackRect.bottom() + 4))
