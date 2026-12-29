"""PulseRing —— 脉动环。

环形进度 + 呼吸光晕 + 一次性扩散波纹，是这套控件库"pulse"母题的旗舰件：
  * 有值时画进度弧（0-100% 顺时针，从 12 点钟起）
  * 无值（value=None）时画一段旋转弧 + 呼吸，表示"正在采集 / 连接中"
  * pulse() 打一圈向外扩散的波纹，用来确认一次触发

全部 QPainter 自绘，跟随浅色/深色主题与 accent。
"""
import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QSizePolicy

from ..industrial.base import (
    IndustrialWidget,
    accentColor,
    drawPen,
    formatValue,
    subTextColor,
    textColor,
    trackColor,
    withAlpha,
)


class PulseRing(IndustrialWidget):
    """ 脉动环 """

    def __init__(self, value=None, minimum=0.0, maximum=100.0, parent=None,
                 unit='%', text=''):
        super().__init__(parent)
        self._value = None if value is None else float(value)
        self._minimum = float(minimum)
        self._maximum = float(maximum)
        self._unit = unit
        self._text = text
        self._decimals = 0
        self._pulsing = True
        self._waves = []
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    # ---------- 属性 ----------

    def value(self):
        return self._value

    def setValue(self, value):
        self._value = None if value is None else float(value)
        self.update()

    def minimum(self):
        return self._minimum

    def maximum(self):
        return self._maximum

    def setRange(self, minimum, maximum):
        self._minimum, self._maximum = float(minimum), float(maximum)
        self.update()

    def unit(self):
        return self._unit

    def setUnit(self, unit):
        self._unit = unit
        self.update()

    def text(self):
        return self._text

    def setText(self, text):
        self._text = text
        self.update()

    def decimals(self):
        return self._decimals

    def setDecimals(self, decimals):
        self._decimals = max(0, int(decimals))
        self.update()

    def isPulsing(self):
        return self._pulsing

    def setPulsing(self, on):
        self._pulsing = bool(on)
        self.update()

    def pulse(self):
        """ 打一圈扩散波纹（确认一次触发 / 采集心跳） """
        self._waves.append(0.0)
        if len(self._waves) > 4:
            del self._waves[0]
        self.update()

    # ---------- 动画 ----------

    def _tick(self):
        if not self.isVisible():
            return
        self._phase = (self._phase + 0.033 * 0.9) % 1.0
        if self._waves:
            self._waves = [w + 0.033 / 0.85 for w in self._waves if w + 0.033 / 0.85 < 1.0]
        self.update()

    def sizeHint(self):
        return QSize(120, 120)

    def minimumSizeHint(self):
        return QSize(64, 64)

    # ---------- 绘制 ----------

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        side = min(self.width(), self.height())
        pad = max(6.0, side * 0.07)
        outer = max(12.0, side / 2 - pad)
        c = QPointF(self.width() / 2, self.height() / 2)
        ringW = max(2.5, side * 0.055)
        radius = outer - 1.0

        # 扩散波纹
        for wave in self._waves:
            alpha = int(150 * (1.0 - wave))
            p.setPen(drawPen(withAlpha(accentColor(), alpha), 2.0, roundCap=True))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(c, outer * (0.45 + 0.55 * wave), outer * (0.45 + 0.55 * wave))

        # 轨道
        p.setPen(drawPen(trackColor(), ringW, roundCap=True))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(c, radius, radius)

        # 进度 / 不定态
        if self._value is None:
            span = 110.0
            start = 90.0 - self._phase * 360.0
            p.setPen(drawPen(accentColor(), ringW, roundCap=True))
            p.drawArc(QRectF(c.x() - radius, c.y() - radius, radius * 2, radius * 2),
                      int(start * 16), int(-span * 16))
        else:
            value = max(self._minimum, min(self._maximum, self._value))
            ratio = 0.0
            if self._maximum > self._minimum:
                ratio = (value - self._minimum) / (self._maximum - self._minimum)
            # 呼吸光晕
            if self._pulsing:
                breath = 0.5 + 0.5 * math.sin(self._phase * 2 * math.pi)
                p.setPen(drawPen(withAlpha(accentColor(), int(40 + 60 * breath)),
                                 ringW * 2.2, roundCap=True))
                p.drawArc(QRectF(c.x() - radius, c.y() - radius, radius * 2, radius * 2),
                          90 * 16, int(-ratio * 360 * 16))
            p.setPen(drawPen(accentColor(), ringW, roundCap=True))
            p.drawArc(QRectF(c.x() - radius, c.y() - radius, radius * 2, radius * 2),
                      90 * 16, int(-ratio * 360 * 16))

        # 中央读数（全部画在环内，避免溢出控件边界）
        font = self.font()
        valueSize = max(8.0, outer * 0.42)
        font.setPointSizeF(valueSize)
        font.setBold(True)
        p.setFont(font)
        p.setPen(textColor())
        label = '--' if self._value is None else formatValue(self._value, self._decimals)
        p.drawText(QRectF(c.x() - outer, c.y() - outer * 0.68, outer * 2, outer * 0.86),
                   Qt.AlignHCenter | Qt.AlignVCenter, label)

        if self._unit:
            font.setPointSizeF(max(6.5, outer * 0.16))
            font.setBold(False)
            p.setFont(font)
            p.setPen(subTextColor())
            p.drawText(QRectF(c.x() - outer, c.y() + outer * 0.11, outer * 2, outer * 0.26),
                       Qt.AlignHCenter | Qt.AlignTop, self._unit)

        if self._text and side >= 110:
            font.setPointSizeF(max(6.5, side * 0.085))
            p.setFont(font)
            p.setPen(subTextColor())
            p.drawText(QRectF(c.x() - outer * 0.9, c.y() + outer * 0.48, outer * 1.8, outer * 0.3),
                       Qt.AlignHCenter | Qt.AlignVCenter, self._text)
