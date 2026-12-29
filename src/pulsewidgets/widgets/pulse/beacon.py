"""PulseBeacon —— 脉冲信标。

一个实心状态点 + 连续向外扩散的波纹（雷达感），用来表达"设备在线 / 采集激活 /
链路心跳"。波纹周期可调，状态色沿用工业灯那套语义（off/idle/run/ok/warning/error）。
"""
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QSizePolicy

from ..industrial.base import (
    IndustrialWidget,
    asLampState,
    drawPen,
    stateColor,
    textColor,
    withAlpha,
)


class PulseBeacon(IndustrialWidget):
    """ 脉冲信标 """

    def __init__(self, text='', state='run', parent=None, period=1600):
        super().__init__(parent)
        self._text = text
        self._state = asLampState(state)
        self._period = max(400, int(period))
        self._waves = 3
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self._sync_timer()
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)

    # ---------- 属性 ----------

    def text(self):
        return self._text

    def setText(self, text):
        self._text = text
        self.update()

    def state(self):
        return self._state.value

    def setState(self, state):
        self._state = asLampState(state)
        self._sync_timer()
        self.update()

    def period(self):
        return self._period

    def setPeriod(self, period):
        self._period = max(400, int(period))
        self._sync_timer()
        self.update()

    def isAnimated(self):
        return self._timer.isActive()

    def setAnimated(self, on):
        if on:
            self._timer.start()
        else:
            self._timer.stop()
        self.update()

    # ---------- 动画 ----------

    def _sync_timer(self):
        if self._state.value == 'off':
            self._timer.stop()
        elif self.isVisible() or self._timer.isActive():
            self._timer.start()

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        if self._state.value != 'off':
            self._timer.start()

    def hideEvent(self, event):  # noqa: N802
        super().hideEvent(event)
        self._timer.stop()

    def _tick(self):
        self._phase += 0.033 * 1000.0 / self._period
        if self._phase >= 1.0:
            self._phase -= 1.0
        self.update()

    def sizeHint(self):
        width = 40 + (self.fontMetrics().horizontalAdvance(self._text) if self._text else 0)
        return QSize(max(44, width + 8), 44)

    def minimumSizeHint(self):
        return QSize(30, 30)

    # ---------- 绘制 ----------

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        h = float(self.height())
        side = min(h, float(self.width()))
        c = QPointF(side / 2, h / 2)
        rMax = side * 0.46
        dot = rMax * 0.42
        color = stateColor(self._state)

        # 扩散波纹
        if self._state.value != 'off':
            for i in range(self._waves):
                ratio = (self._phase + i / self._waves) % 1.0
                p.setPen(drawPen(withAlpha(color, int(120 * (1.0 - ratio))), 1.6, roundCap=True))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(c, rMax * ratio, rMax * ratio)

        # 实心点
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        p.drawEllipse(c, dot, dot)
        p.setBrush(withAlpha(color, 70))
        p.drawEllipse(c, dot * 1.5, dot * 1.5)

        if self._text:
            font = self.font()
            font.setPointSizeF(max(7.0, min(h * 0.34, 20.0)))
            p.setFont(font)
            p.setPen(textColor())
            p.drawText(QRectF(side + 2, 0, self.width() - side - 2, h),
                       Qt.AlignVCenter | Qt.AlignLeft, self._text)
