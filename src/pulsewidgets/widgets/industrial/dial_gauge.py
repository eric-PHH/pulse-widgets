from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    accentColor,
    borderColor,
    drawPen,
    formatValue,
    isDarkTheme,
    niceStep,
    polarPoint,
    subTextColor,
    textColor,
    trackColor,
    withAlpha,
)

START_ANGLE = 210.0      # 左下起，Qt 角度（0 度在 3 点钟、逆时针为正）
SPAN_ANGLE = 240.0       # 顺时针扫过 240 度


class DialGauge(IndustrialWidget):
    """ 圆形指针表

    240 度表盘，带刻度、阈值色带、指针与中心读数。用于压力、转速、扭矩、
    温度这类"看一个瞬时值"的工位仪表。指针变化默认做 260ms 补间。

    Examples
    --------
    >>> gauge = DialGauge('扭矩', unit='N·m', minimum=0, maximum=120)
    >>> gauge.setThresholds([(0, 80, '#1f7a3d'), (80, 105, '#a35d00'), (105, 120, '#b02a1f')])
    >>> gauge.setValue(72.5)
    """

    def __init__(self, title: str = '', minimum: float = 0.0, maximum: float = 100.0,
                 unit: str = '', parent=None, animate: bool = True):
        super().__init__(parent)
        self._title = title
        self._minimum = float(minimum)
        self._maximum = float(maximum)
        self._unit = unit
        self._decimals = 0
        self._thresholds = []          # [(start, end, QColor)]
        self._displayValue = float(minimum)
        self._targetValue = float(minimum)
        self._animate = bool(animate)

        self._animation = QPropertyAnimation(self, b'displayValue', self)
        self._animation.setDuration(260)
        self._animation.setEasingCurve(QEasingCurve.OutCubic)

        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.setMinimumSize(110, 110)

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
        self._displayValue = self._clamp(self._displayValue)
        self._targetValue = self._clamp(self._targetValue)
        self.update()

    def decimals(self) -> int:
        return self._decimals

    def setDecimals(self, decimals: int):
        self._decimals = max(0, int(decimals))
        self.update()

    def isAnimated(self) -> bool:
        return self._animate

    def setAnimated(self, on: bool):
        self._animate = bool(on)

    def value(self) -> float:
        """ 目标值（动画结束后的值） """
        return self._targetValue

    def setValue(self, value: float, animate: bool = None):
        value = self._clamp(float(value))
        self._targetValue = value
        if animate is None:
            animate = self._animate
        if not animate:
            self._animation.stop()
            self._displayValue = value
            self.update()
            return
        self._animation.stop()
        self._animation.setStartValue(self._displayValue)
        self._animation.setEndValue(value)
        self._animation.start()

    def thresholds(self):
        return [(lo, hi, QColor(c)) for lo, hi, c in self._thresholds]

    def setThresholds(self, thresholds):
        """ 阈值色带

        Parameters
        ----------
        thresholds: list[tuple]
            [(起始值, 结束值, 颜色), ...]，颜色接受 '#rrggbb' 或 QColor；
            传空列表则整段用主题主色
        """
        self._thresholds = [(float(lo), float(hi), QColor(c)) for lo, hi, c in thresholds or []]
        self.update()

    # ------------------------------------------------------------ 内部
    def _clamp(self, value: float) -> float:
        return max(self._minimum, min(self._maximum, value))

    def _fraction(self, value: float) -> float:
        span = self._maximum - self._minimum
        if span <= 0:
            return 0.0
        return max(0.0, min(1.0, (value - self._minimum) / span))

    def _angleOf(self, value: float) -> float:
        """ 值转 Qt 角度 """
        return START_ANGLE - SPAN_ANGLE * self._fraction(value)

    def _colorAt(self, value: float) -> QColor:
        for lo, hi, color in self._thresholds:
            if lo <= value <= hi:
                return QColor(color)
        return accentColor()

    def getDisplayValue(self) -> float:
        return self._displayValue

    def setDisplayValue(self, value: float):
        self._displayValue = float(value)
        self.update()

    displayValue = Property(float, getDisplayValue, setDisplayValue)

    def sizeHint(self):
        return QSize(170, 170)

    def minimumSizeHint(self):
        return QSize(110, 110)

    # ------------------------------------------------------------ 绘制
    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)

        side = min(self.width(), self.height())
        stroke = max(5.0, side * 0.048)
        margin = stroke * 0.5 + side * 0.055

        # 标题另占顶部一条带，避免和刻度、圆弧挤在一起
        titleBand = 0.0
        titleFont = QFont(self.font())
        titleFont.setPointSizeF(max(7.0, side * 0.062))
        if self._title:
            titleBand = QFontMetrics(titleFont).height() + 4.0

        body = self.height() - titleBand
        side = min(self.width(), body)
        margin = stroke * 0.5 + side * 0.055
        rect = QRectF((self.width() - side) / 2.0 + margin,
                      titleBand + (body - side) / 2.0 + margin,
                      side - margin * 2, side - margin * 2)
        center = rect.center()
        radius = rect.width() / 2.0

        if self._title:
            painter.setFont(titleFont)
            painter.setPen(subTextColor())
            painter.drawText(QRectF(0, 0, self.width(), titleBand),
                             Qt.AlignHCenter | Qt.AlignVCenter, self._title)

        # 底盘
        painter.setPen(drawPen(borderColor(), 1.0))
        track = QColor(255, 255, 255, 18) if self._isDark() else QColor(255, 255, 255, 230)
        painter.setBrush(track)
        painter.drawEllipse(rect.adjusted(-2, -2, 2, 2))

        # 轨道底
        pen = QPen(trackColor(), stroke)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.drawArc(self._arcRect(rect, stroke), int(START_ANGLE * 16), int(-SPAN_ANGLE * 16))

        # 阈值色带 / 主色带
        segments = self._segments()
        for lo, hi, color in segments:
            pen = QPen(color, stroke)
            pen.setCapStyle(Qt.FlatCap if (hi - lo) > 0.001 else Qt.RoundCap)
            painter.setPen(pen)
            a0 = self._angleOf(lo)
            span = self._angleOf(hi) - a0      # 值为增量，角度递减 -> 顺时针
            if abs(span) < 1.0:
                continue
            painter.drawArc(self._arcRect(rect, stroke), int(a0 * 16), int(span * 16))

        # 刻度
        self._drawTicks(painter, center, radius, stroke)

        # 指针
        angle = self._angleOf(self._displayValue)
        tip = polarPoint(center, radius * 0.62, angle)
        pointerColor = self._colorAt(self._displayValue).darker(108)
        painter.setPen(drawPen(pointerColor, max(2.0, side * 0.021),
                               roundCap=True))
        painter.drawLine(center, tip)
        hubR = max(3.5, side * 0.042)
        painter.setPen(drawPen(borderColor(), 1.0))
        painter.setBrush(textColor())
        painter.drawEllipse(center, hubR, hubR)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 255, 120))
        painter.drawEllipse(QPointF(center.x() - hubR * 0.3, center.y() - hubR * 0.3),
                            hubR * 0.34, hubR * 0.34)

        # 中心读数
        valueFont = QFont(self.font())
        valueFont.setPointSizeF(max(9.0, side * 0.105))
        valueFont.setBold(True)
        painter.setFont(valueFont)
        painter.setPen(textColor())
        valueRect = QRectF(center.x() - radius * 0.62, center.y() + radius * 0.26,
                           radius * 1.24, radius * 0.46)
        painter.drawText(valueRect, Qt.AlignHCenter | Qt.AlignVCenter,
                         formatValue(self._displayValue, self._decimals))

        # 单位
        smallFont = QFont(self.font())
        smallFont.setPointSizeF(max(7.0, side * 0.062))
        painter.setFont(smallFont)
        painter.setPen(subTextColor())
        if self._unit:
            unitRect = QRectF(valueRect.left(), valueRect.bottom() - radius * 0.04,
                              valueRect.width(), radius * 0.30)
            painter.drawText(unitRect, Qt.AlignHCenter | Qt.AlignTop, self._unit)

    def _isDark(self) -> bool:
        return isDarkTheme()

    def _arcRect(self, rect: QRectF, stroke: float) -> QRectF:
        return rect

    def _segments(self):
        """ 返回要画的色带列表 [(lo, hi, QColor)] """
        if not self._thresholds:
            return [(self._minimum, self._maximum, accentColor())]
        segments = []
        for lo, hi, color in self._thresholds:
            lo = max(self._minimum, lo)
            hi = min(self._maximum, hi)
            if hi > lo:
                segments.append((lo, hi, QColor(color)))
        return segments

    def _drawTicks(self, painter: QPainter, center: QPointF, radius: float, stroke: float):
        span = self._maximum - self._minimum
        if span <= 0:
            return
        step = niceStep(span, 5) if span > 0 else 1.0
        # 主刻度步长取整到 step 的整数倍，保证 0 / 中点这类位置有刻度
        tickFont = QFont(self.font())
        tickFont.setPointSizeF(max(6.0, radius * 0.095))
        painter.setFont(tickFont)

        value = self._minimum
        inner = radius - stroke * 0.5 - radius * 0.10
        outer = radius - stroke * 0.5 - radius * 0.02
        labelR = radius - stroke * 0.5 - radius * 0.20

        while value <= self._maximum + 1e-9:
            angle = self._angleOf(value)
            p1 = polarPoint(center, inner, angle)
            p2 = polarPoint(center, outer, angle)
            painter.setPen(drawPen(withAlpha(textColor(), 150), max(1.0, radius * 0.016),
                                   roundCap=True))
            painter.drawLine(p1, p2)

            label = formatValue(value, 0 if step >= 1 else 1)
            pos = polarPoint(center, labelR, angle)
            fm = QFontMetrics(tickFont)
            painter.setPen(subTextColor())
            textRect = QRectF(pos.x() - fm.horizontalAdvance(label) / 2.0 - 2,
                              pos.y() - fm.height() / 2.0, fm.horizontalAdvance(label) + 4,
                              fm.height())
            painter.drawText(textRect, Qt.AlignCenter, label)
            value += step
