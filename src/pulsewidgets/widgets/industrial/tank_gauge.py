from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    accentColor,
    borderColor,
    drawPen,
    formatValue,
    isDarkTheme,
    stateColor,
    subTextColor,
    textColor,
    withAlpha,
)


class TankGauge(IndustrialWidget):
    """ 罐体液位 / 料位

    竖直柱体，从底部往上填充，超出上下限时填充色自动换成告警色。
    适合料仓余量、油箱、水箱、压力罐这类"看还剩多少"的读数。

    Examples
    --------
    >>> tank = TankGauge('料仓', minimum=0, maximum=500, unit='kg')
    >>> tank.setLimits(low=60, high=460)
    >>> tank.setValue(320)
    """

    def __init__(self, title: str = '', minimum: float = 0.0, maximum: float = 100.0,
                 unit: str = '%', parent=None):
        super().__init__(parent)
        self._title = title
        self._minimum = float(minimum)
        self._maximum = float(maximum) if maximum > minimum else float(minimum) + 1.0
        self._unit = unit
        self._value = float(minimum)
        self._decimals = 0
        self._lowLimit = None
        self._highLimit = None
        self._customColor = None

        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)
        self.setMinimumSize(64, 140)

    # ------------------------------------------------------------ 属性
    def title(self) -> str:
        return self._title

    def setTitle(self, title: str):
        self._title = title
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

    def setValue(self, value: float):
        self._value = max(self._minimum, min(self._maximum, float(value)))
        self.update()

    def decimals(self) -> int:
        return self._decimals

    def setDecimals(self, decimals: int):
        self._decimals = max(0, int(decimals))
        self.update()

    def limits(self):
        return self._lowLimit, self._highLimit

    def setLimits(self, low: float = None, high: float = None):
        """ 上下限，越界时填充变告警色；传 None 表示不设该侧 """
        self._lowLimit = None if low is None else float(low)
        self._highLimit = None if high is None else float(high)
        self.update()

    def setFillColor(self, color):
        """ 自定义填充色，None 表示跟随主题主色 """
        self._customColor = None if color is None else QColor(color)
        self.update()

    # ------------------------------------------------------------ 内部
    def _fraction(self) -> float:
        span = self._maximum - self._minimum
        if span <= 0:
            return 0.0
        return max(0.0, min(1.0, (self._value - self._minimum) / span))

    def _fillColor(self) -> QColor:
        if self._highLimit is not None and self._value >= self._highLimit:
            return stateColor('error')
        if self._lowLimit is not None and self._value <= self._lowLimit:
            return stateColor('warning')
        if self._customColor is not None:
            return QColor(self._customColor)
        return accentColor()

    def sizeHint(self):
        return QSize(92, 200)

    def minimumSizeHint(self):
        return QSize(64, 140)

    # ------------------------------------------------------------ 绘制
    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)

        titleFont = QFont(self.font())
        titleFont.setPointSizeF(max(7.0, self.height() * 0.036))
        titleH = 0.0
        if self._title:
            painter.setFont(titleFont)
            painter.setPen(subTextColor())
            titleH = titleFont.pointSizeF() * 1.9
            painter.drawText(QRectF(0, 0, self.width(), titleH), Qt.AlignLeft | Qt.AlignVCenter,
                             self._title)

        body = QRectF(2, titleH + 2, self.width() - 4, self.height() - titleH - 4)
        radius = max(4.0, body.width() * 0.14)

        # 罐体外壳
        shell = QPainterPath()
        shell.addRoundedRect(body, radius, radius)
        painter.setPen(drawPen(borderColor(), 1.4))
        painter.setBrush(QColor(255, 255, 255, 22) if isDarkTheme() else QColor(0, 0, 0, 10))
        painter.drawPath(shell)

        # 液面
        fraction = self._fraction()
        levelY = None
        if fraction > 0.0:
            inner = body.adjusted(1.6, 1.6, -1.6, -1.6)
            levelY = inner.bottom() - inner.height() * fraction
            liquid = QPainterPath()
            liquid.addRoundedRect(inner, radius * 0.85, radius * 0.85)

            painter.save()
            painter.setClipPath(liquid)
            fillColor = self._fillColor()
            grad = QLinearGradient(inner.topLeft(), inner.bottomLeft())
            grad.setColorAt(0.0, fillColor.lighter(118))
            grad.setColorAt(1.0, fillColor.darker(112))
            fill = QRectF(inner.left(), levelY, inner.width(), inner.bottom() - levelY)
            painter.fillRect(fill, grad)

            # 液面高光线
            painter.setPen(drawPen(withAlpha(QColor('#ffffff'), 120), 1.0))
            painter.drawLine(QPointF(inner.left(), levelY), QPointF(inner.right(), levelY))
            painter.restore()

        # 刻度：右侧每 10% 一格
        painter.setPen(drawPen(withAlpha(textColor(), 90), 1.0))
        inner = body.adjusted(1.6, 1.6, -1.6, -1.6)
        for i in range(1, 10):
            y = inner.bottom() - inner.height() * i / 10.0
            longTick = (i % 5 == 0)
            x2 = inner.right() - (inner.width() * 0.14 if longTick else inner.width() * 0.07)
            painter.drawLine(QPointF(inner.right() - 2, y), QPointF(x2, y))

        # 上下限标线
        for limit, color in ((self._lowLimit, stateColor('warning')),
                             (self._highLimit, stateColor('error'))):
            if limit is None:
                continue
            frac = (limit - self._minimum) / (self._maximum - self._minimum)
            frac = max(0.0, min(1.0, frac))
            y = inner.bottom() - inner.height() * frac
            painter.setPen(drawPen(withAlpha(color, 220), 1.2, dash=True))
            painter.drawLine(QPointF(inner.left(), y), QPointF(inner.right(), y))

        # 读数：垫一块半透明底板，盖在液体上或空罐上都清楚
        valueFont = QFont(self.font())
        valueFont.setPointSizeF(max(9.0, body.width() * 0.20))
        valueFont.setBold(True)
        unitFont = QFont(self.font())
        unitFont.setPointSizeF(max(6.0, body.width() * 0.11))

        valueRect = QRectF(inner.left(), body.center().y() - body.height() * 0.10,
                           inner.width(), body.height() * 0.22)
        unitRect = QRectF(valueRect.left(), valueRect.bottom() - body.height() * 0.02,
                          valueRect.width(), body.height() * 0.14)
        text = formatValue(self._value, self._decimals)

        plate = valueRect.adjusted(inner.width() * 0.12, -body.height() * 0.02,
                                   -inner.width() * 0.12, body.height() * 0.10)
        platePath = QPainterPath()
        platePath.addRoundedRect(plate, plate.height() * 0.24, plate.height() * 0.24)
        painter.setPen(drawPen(withAlpha(borderColor(), 90), 1.0))
        painter.setBrush(QColor(28, 28, 28, 165) if isDarkTheme() else QColor(255, 255, 255, 220))
        painter.drawPath(platePath)

        painter.setFont(valueFont)
        painter.setPen(textColor())
        painter.drawText(valueRect, Qt.AlignCenter, text)
        if self._unit:
            painter.setFont(unitFont)
            painter.setPen(subTextColor())
            painter.drawText(unitRect, Qt.AlignCenter, self._unit)
