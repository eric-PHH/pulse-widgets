"""PulseTrain —— 触发脉冲串。

把产线的触发信号画成一条方波轨迹：周期、占空比可调，trigger() 打一次外部触发，
轨迹随时间自右向左滚动，右边永远是"现在"。用于串口/TCP 触发对拍、PLC 心跳监视。
"""
from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QPainter, QPainterPath
from PySide6.QtWidgets import QSizePolicy

from ..industrial.base import (
    IndustrialWidget,
    accentColor,
    borderColor,
    drawPen,
    formatValue,
    gridColor,
    subTextColor,
    trackColor,
    withAlpha,
)


class PulseTrain(IndustrialWidget):
    """ 触发脉冲串 """

    def __init__(self, parent=None, period=1.0, duty=0.5, cycles=6, unit='s'):
        super().__init__(parent)
        self._period = max(0.02, float(period))
        self._duty = max(0.05, min(0.95, float(duty)))
        self._cycles = max(2, int(cycles))
        self._unit = unit
        self._pulses = 0
        self._triggers = []
        self._clock = QElapsedTimer()
        self._clock.start()
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self.update)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMinimumHeight(72)

    # ---------- 属性 ----------

    def period(self):
        return self._period

    def setPeriod(self, seconds):
        self._period = max(0.02, float(seconds))
        self.update()

    def duty(self):
        return self._duty

    def setDuty(self, duty):
        self._duty = max(0.05, min(0.95, float(duty)))
        self.update()

    def cycles(self):
        return self._cycles

    def setCycles(self, cycles):
        self._cycles = max(2, int(cycles))
        self.update()

    def unit(self):
        return self._unit

    def setUnit(self, unit):
        self._unit = unit
        self.update()

    def pulses(self):
        return self._pulses

    def setPulses(self, count):
        self._pulses = max(0, int(count))
        self.update()

    def trigger(self):
        """ 记录一次外部触发（打一个竖线标记，脉冲计数 +1） """
        now = self._clock.elapsed() / 1000.0
        self._triggers.append(now)
        window = self._period * self._cycles * 1.2
        self._triggers = [t for t in self._triggers if now - t <= window]
        self._pulses += 1
        self.update()

    def clearTriggers(self):
        self._triggers = []
        self.update()

    # ---------- 生命周期 ----------

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        self._clock.restart()
        self._timer.start()

    def hideEvent(self, event):  # noqa: N802
        super().hideEvent(event)
        self._timer.stop()

    def sizeHint(self):
        return QSize(320, 96)

    # ---------- 绘制 ----------

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        width = float(self.width())
        height = float(self.height())
        header = max(18.0, height * 0.24)
        area = QRectF(22.0, header + 4.0, max(10.0, width - 32.0),
                      max(20.0, height - header - 14.0))

        # 读数行
        font = self.font()
        font.setPointSizeF(max(7.0, header * 0.5))
        p.setFont(font)
        p.setPen(subTextColor())
        readout = (f'周期 {formatValue(self._period, 2)} {self._unit}    '
                   f'占空 {round(self._duty * 100)}% ({formatValue(self._period * self._duty, 3)} '
                   f'{self._unit})    脉冲 {self._pulses}')
        p.drawText(QRectF(22.0, 0, width - 32.0, header), Qt.AlignVCenter | Qt.AlignLeft, readout)

        # 轨道
        p.setPen(Qt.NoPen)
        p.setBrush(withAlpha(trackColor(), 12))
        p.drawRoundedRect(area, 4.0, 4.0)

        # 网格（每周期一条竖线）
        px = area.width() / self._cycles
        elapsed = self._clock.elapsed() / 1000.0
        offset = (elapsed / self._period % 1.0) * px
        p.setPen(drawPen(gridColor(), 1.0))
        x = area.right() - offset
        for _ in range(self._cycles + 1):
            if area.left() <= x <= area.right():
                p.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
            x -= px

        # 触发标记
        for t in self._triggers:
            age = (elapsed - t) / self._period
            if age < 0:
                continue
            tx = area.right() - age * px
            if tx < area.left():
                continue
            p.setPen(drawPen(withAlpha(accentColor(), 120), 1.0, dash=True))
            p.drawLine(QPointF(tx, area.top()), QPointF(tx, area.bottom()))

        # 方波：按像素逐点采样，占空比与读数严格一致
        # （原来用 clamp 拼折线，首尾被裁到边界内，比例会糊成接近 50%）
        high = area.top() + 3.0
        low = area.bottom() - 3.0
        path = QPainterPath()
        runs = []
        run_start = None
        x = area.left()
        first = True
        while x <= area.right() + 0.5:
            phase = ((x - area.right() + offset) / px) % 1.0
            on = phase < self._duty
            y = high if on else low
            if first:
                path.moveTo(x, y)
                first = False
            else:
                path.lineTo(x, y)
            if on and run_start is None:
                run_start = x
            elif not on and run_start is not None:
                runs.append((run_start, x))
                run_start = None
            x += 1.0
        if run_start is not None:
            runs.append((run_start, area.right()))

        p.setClipRect(area)
        # 高电平填一层淡色，占空比一眼能看出来
        p.setPen(Qt.NoPen)
        p.setBrush(withAlpha(accentColor(), 30))
        for left, right in runs:
            p.drawRect(QRectF(left, high, max(0.0, right - left), low - high))
        p.setPen(drawPen(accentColor(), 2.0, roundCap=True))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.setClipping(False)

        # 电平标签
        font.setPointSizeF(max(6.0, header * 0.4))
        p.setFont(font)
        p.setPen(subTextColor())
        p.drawText(QRectF(2.0, area.top() - 2.0, 16.0, 12.0),
                   Qt.AlignRight | Qt.AlignVCenter, '1')
        p.drawText(QRectF(2.0, area.bottom() - 12.0, 16.0, 12.0),
                   Qt.AlignRight | Qt.AlignVCenter, '0')

        # 外框
        p.setPen(drawPen(borderColor(), 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(area, 4.0, 4.0)
