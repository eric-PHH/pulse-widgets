"""WaveScope —— 迷你波形示波器。

一个控件画一种信号：正弦、方波、三角、锯齿、脉冲、心电、扫频、噪声。
只保留"看波形"需要的参数：可见周期数、幅度、占空比（方波 / 脉冲）、直流偏移、相位。
触发串、电平、频谱分别交给 PulseTrain / LevelMeter / SpectrumBars。
"""
import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QPainter, QPainterPath
from PySide6.QtWidgets import QSizePolicy

from ..industrial.base import (
    IndustrialWidget,
    accentColor,
    borderColor,
    drawPen,
    gridColor,
    subTextColor,
    withAlpha,
)

KINDS = ('sin', 'square', 'tri', 'saw', 'pulse', 'ecg', 'chirp', 'noise')

KIND_LABELS = {
    'sin': '正弦 SIN',
    'square': '方波 SQR',
    'tri': '三角 TRI',
    'saw': '锯齿 SAW',
    'pulse': '脉冲 PUL',
    'ecg': '心电 ECG',
    'chirp': '扫频 CHR',
    'noise': '噪声 NSE',
}


def _ecg(phase):
    """ 一个心动周期：P 波 - QRS 复合波 - T 波 """
    if phase < 0.08:
        return 0.14 * math.sin(math.pi * phase / 0.08)
    if phase < 0.12:
        return -0.18 * math.sin(math.pi * (phase - 0.08) / 0.04)
    if phase < 0.20:
        k = (phase - 0.12) / 0.08
        if k < 0.5:
            return 1.0 * math.sin(math.pi * k)
        return -0.25 * math.sin(math.pi * (k - 0.5))
    if phase < 0.46:
        return 0.35 * math.sin(math.pi * (phase - 0.20) / 0.26)
    return 0.0


def sampleWave(kind, t, duty=0.5, frequency=3.0):
    """ 在归一化相位 t（单位：周期）上取一个样本，返回 -1..1 """
    phase = t % 1.0
    if kind == 'sin':
        return math.sin(2.0 * math.pi * t)
    if kind == 'square':
        return 1.0 if phase < duty else -1.0
    if kind == 'tri':
        return 1.0 - 4.0 * abs(phase - 0.5)
    if kind == 'saw':
        return 2.0 * phase - 1.0
    if kind == 'pulse':
        return 1.0 if phase < duty else -1.0
    if kind == 'ecg':
        return _ecg(phase)
    if kind == 'chirp':
        # 一屏内频率从 0.35 倍爬到 1.9 倍，相位是频率的积分
        end = max(float(frequency), 1.0)
        u = (t / end) % 1.0
        return math.sin(2.0 * math.pi * end * (0.35 * u + 0.775 * u * u))
    if kind == 'noise':
        # 确定性伪随机（同一采样索引永远同一个值，重绘不抖）+ 慢速包络
        i = int(abs(t) * 4096.0)
        v = (i * 1103515245 + 12345) & 0x7FFFFFFF
        raw = v / 0x3FFFFFFF - 1.0
        env = 0.58 + 0.42 * math.sin(2.0 * math.pi * t * 1.5)
        return raw * env
    return math.sin(2.0 * math.pi * t)


class WaveScope(IndustrialWidget):
    """ 迷你波形示波器（单通道） """

    def __init__(
        self,
        parent=None,
        kind='sin',
        frequency=3.0,
        amplitude=1.0,
        duty=0.5,
        offset=0.0,
        unit='V',
    ):
        super().__init__(parent)
        self._kind = self._checkKind(kind)
        self._frequency = max(0.5, float(frequency))
        self._amplitude = max(0.05, min(1.0, float(amplitude)))
        self._duty = max(0.02, min(0.98, float(duty)))
        self._offset = max(-0.8, min(0.8, float(offset)))
        self._unit = unit
        self._phase = 0.0
        self._animated = False
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._advance)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMinimumSize(96, 64)

    # ---------- 属性 ----------

    def _checkKind(self, kind):
        value = str(kind).lower()
        if value not in KINDS:
            raise ValueError(f'unknown wave kind: {kind!r}, expected one of {KINDS}')
        return value

    def kind(self):
        return self._kind

    def setKind(self, kind):
        self._kind = self._checkKind(kind)
        self.update()

    def label(self):
        """ 当前波形的中文 / 缩写标签 """
        return KIND_LABELS[self._kind]

    def caption(self):
        """ 画在控件左上角的说明：周期波形给周期数，其余给各自的参数 """
        if self._kind in ('sin', 'square', 'tri', 'saw', 'pulse'):
            return f'{self._frequency:g} 周期 / 屏'
        if self._kind == 'ecg':
            return f'{self._frequency:g} 心搏 / 屏'
        if self._kind == 'chirp':
            return 'f 0.35× → 1.9×'
        return '每屏 4096 点'

    def frequency(self):
        return self._frequency

    def setFrequency(self, cycles):
        self._frequency = max(0.5, float(cycles))
        self.update()

    def amplitude(self):
        return self._amplitude

    def setAmplitude(self, amplitude):
        self._amplitude = max(0.05, min(1.0, float(amplitude)))
        self.update()

    def duty(self):
        return self._duty

    def setDuty(self, duty):
        self._duty = max(0.02, min(0.98, float(duty)))
        self.update()

    def offset(self):
        return self._offset

    def setOffset(self, offset):
        self._offset = max(-0.8, min(0.8, float(offset)))
        self.update()

    def unit(self):
        return self._unit

    def setUnit(self, unit):
        self._unit = unit
        self.update()

    def phase(self):
        return self._phase

    def setPhase(self, phase):
        self._phase = float(phase) % 1.0
        self.update()

    def isAnimated(self):
        return self._animated

    def setAnimated(self, animated):
        """ 打开后波形缓慢左移，像示波器在扫 """
        self._animated = bool(animated)
        if self._animated and self.isVisible():
            self._timer.start()
        else:
            self._timer.stop()
        self.update()

    # ---------- 生命周期 ----------

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        if self._animated:
            self._timer.start()

    def hideEvent(self, event):  # noqa: N802
        super().hideEvent(event)
        self._timer.stop()

    def _advance(self):
        self._phase = (self._phase + 0.03) % 1.0
        self.update()

    def sizeHint(self):
        return QSize(200, 120)

    # ---------- 绘制 ----------

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        width = float(self.width())
        height = float(self.height())
        header = max(16.0, height * 0.20)
        area = QRectF(
            10.0,
            header + 2.0,
            max(10.0, width - 20.0),
            max(16.0, height - header - 12.0),
        )

        # 标题行：波形名 + 幅度
        font = self.font()
        font.setPointSizeF(max(7.0, header * 0.52))
        p.setFont(font)
        p.setPen(subTextColor())
        p.drawText(
            QRectF(10.0, 0, area.width() * 0.6, header),
            Qt.AlignVCenter | Qt.AlignLeft,
            self.caption(),
        )
        p.drawText(
            QRectF(area.right() - area.width() * 0.4, 0, area.width() * 0.4, header),
            Qt.AlignVCenter | Qt.AlignRight,
            f'±{self._amplitude:.2f} {self._unit}',
        )

        # 网格 8×4
        p.setPen(drawPen(gridColor(), 1.0))
        for i in range(1, 8):
            x = area.left() + area.width() * i / 8.0
            p.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
        for j in range(1, 4):
            y = area.top() + area.height() * j / 4.0
            p.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))

        # 基线（跟着直流偏移走）
        mid = area.center().y() - self._offset * area.height() * 0.42
        p.setPen(drawPen(withAlpha(subTextColor(), 80), 1.0, dash=True))
        p.drawLine(QPointF(area.left(), mid), QPointF(area.right(), mid))

        # 波形：逐像素采样，扫频/噪声这类非线性也画得平顺
        amp = self._amplitude * area.height() * 0.44
        path = QPainterPath()
        step = max(0.35, area.width() / 1400.0)
        x = area.left()
        first = True
        while x <= area.right() + 0.5:
            t = (x - area.left()) / area.width() * self._frequency + self._phase
            y = mid - sampleWave(self._kind, t, self._duty, self._frequency) * amp
            if first:
                path.moveTo(x, y)
                first = False
            else:
                path.lineTo(x, y)
            x += step

        p.setClipRect(area)
        p.setPen(drawPen(withAlpha(accentColor(), 42), 4.0, roundCap=True))
        p.drawPath(path)
        p.setPen(drawPen(accentColor(), 1.8, roundCap=True))
        p.drawPath(path)
        p.setClipping(False)

        # 外框
        p.setPen(drawPen(borderColor(), 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(area, 4.0, 4.0)
