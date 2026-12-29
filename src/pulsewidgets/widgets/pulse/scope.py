"""WaveScope —— 迷你数字示波器。

一个控件画一路或多路信号：正弦、方波、三角、锯齿、脉冲、心电、扫频、噪声。
每路各自有周期数、幅度、占空比、直流偏移，底部直接给 Vpp / RMS 读数，
多路上屏就是"一屏对拍"——工业现场不用再摆一排单通道图表。
触发串、电平、频谱分别交给 PulseTrain / LevelMeter / SpectrumBars。
"""
import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPolygonF
from PySide6.QtWidgets import QSizePolicy

from ..industrial.base import (
    IndustrialWidget,
    accentColor,
    borderColor,
    drawPen,
    gridColor,
    isDarkTheme,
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

# 通道 1 起用固定色（浅色 / 深色各一套），通道 0 始终跟随 themeColor
CHANNEL_COLORS = (
    ('#009FAA', '#29F1FF'),
    ('#C2410C', '#FF9B6B'),
    ('#1F9D55', '#7DDC9A'),
    ('#7C3AED', '#C4A7FF'),
)

# 各波形的有效值系数（相对幅度），方波 / 脉冲按占空比现算
RMS_COEF = {
    'sin': 0.7071,
    'tri': 0.5774,
    'saw': 0.5774,
    'ecg': 0.30,
    'chirp': 0.7071,
    'noise': 0.42,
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
    """ 迷你数字示波器（1..4 通道，各通道独立波形与参数） """

    MAX_CHANNELS = 4
    EDGES = ('rise', 'fall')
    # 触发标记用琥珀色，和通道配色区分开
    TRIGGER_COLORS = ('#B45309', '#FBBF24')

    def __init__(
        self,
        parent=None,
        kind='sin',
        frequency=3.0,
        amplitude=1.0,
        duty=0.5,
        offset=0.0,
        unit='V',
        channels=1,
        timeBase=0.02,
        triggerLevel=None,
        triggerEdge='rise',
    ):
        super().__init__(parent)
        self._unit = unit
        self._phase = 0.0
        self._animated = False
        self._time_base = max(0.0005, min(5.0, float(timeBase)))
        self._trigger_level = None
        self.setTriggerLevel(triggerLevel)
        self._trigger_edge = 'rise'
        self.setTriggerEdge(triggerEdge)
        self._running = True
        self._series = [self._seriesOf(kind, frequency, amplitude, duty, offset)]
        self.setChannels(channels)
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._advance)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMinimumSize(96, 70)

    # ---------- 属性 ----------

    @staticmethod
    def _checkKind(kind):
        value = str(kind).lower()
        if value not in KINDS:
            raise ValueError(f'unknown wave kind: {kind!r}, expected one of {KINDS}')
        return value

    @classmethod
    def _seriesOf(cls, kind, frequency, amplitude, duty, offset):
        return {
            'kind': cls._checkKind(kind),
            'frequency': max(0.5, float(frequency)),
            'amplitude': max(0.05, min(1.0, float(amplitude))),
            'duty': max(0.02, min(0.98, float(duty))),
            'offset': max(-0.8, min(0.8, float(offset))),
        }

    def kind(self):
        return self._series[0]['kind']

    def setKind(self, kind):
        self.setChannel(0, kind=kind)

    def frequency(self):
        return self._series[0]['frequency']

    def setFrequency(self, cycles):
        self.setChannel(0, frequency=cycles)

    def amplitude(self):
        return self._series[0]['amplitude']

    def setAmplitude(self, amplitude):
        self.setChannel(0, amplitude=amplitude)

    def duty(self):
        return self._series[0]['duty']

    def setDuty(self, duty):
        self.setChannel(0, duty=duty)

    def offset(self):
        return self._series[0]['offset']

    def setOffset(self, offset):
        self.setChannel(0, offset=offset)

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

    def label(self):
        """ 通道 1 的中文 / 缩写标签 """
        return KIND_LABELS[self._series[0]['kind']]

    def caption(self):
        """ 画在控件左上角的说明：周期波形给周期数，其余给各自的参数 """
        first = self._series[0]
        if first['kind'] in ('sin', 'square', 'tri', 'saw', 'pulse'):
            return f"{first['frequency']:g} 周期 / 屏"
        if first['kind'] == 'ecg':
            return f"{first['frequency']:g} 心搏 / 屏"
        if first['kind'] == 'chirp':
            return 'f 0.35× → 1.9×'
        return '每屏 4096 点'

    def timeBase(self):
        """ 横向标尺：一格代表多少秒（一屏 8 格） """
        return self._time_base

    def setTimeBase(self, seconds):
        self._time_base = max(0.0005, min(5.0, float(seconds)))
        self.update()

    def timeBaseText(self):
        """ 标尺读数：1 s 以下自动换到 ms / µs """
        value = self._time_base
        if value >= 0.1:
            return f'{value:.2f} s/格'
        if value >= 0.001:
            return f'{value * 1000.0:.0f} ms/格'
        return f'{value * 1e6:.0f} µs/格'

    def triggerLevel(self):
        """ 触发电平：0 = 屏底，1 = 屏顶，None = 不画触发线和触发点 """
        return self._trigger_level

    def setTriggerLevel(self, level):
        if level is None:
            self._trigger_level = None
        else:
            self._trigger_level = max(0.05, min(0.95, float(level)))
        self.update()

    def triggerEdge(self):
        return self._trigger_edge

    def setTriggerEdge(self, edge):
        value = str(edge).lower()
        if value not in self.EDGES:
            raise ValueError(f'unknown trigger edge: {edge!r}, expected one of {self.EDGES}')
        self._trigger_edge = value
        self.update()

    def isRunning(self):
        return self._running

    def setRunning(self, running):
        """ RUN / STOP：停下后画面冻结，但仍然是同一屏数据 """
        self._running = bool(running)
        if not self._running:
            self._timer.stop()
        elif self._animated and self.isVisible():
            self._timer.start()
        self.update()

    def single(self):
        """ 单次捕获：冻结当前画面（下一次 setRunning(True) 才继续扫） """
        self.setRunning(False)

    def triggerColor(self):
        light, dark = self.TRIGGER_COLORS
        return QColor(dark if isDarkTheme() else light)

    def scaleText(self):
        """ 右上角的量程：单通道给 ±幅度，多通道额外标出通道数 """
        text = f'±{self._series[0]["amplitude"]:.2f} {self._unit}'
        if len(self._series) > 1:
            return f'{len(self._series)} CH · {text}'
        return text

    def channels(self):
        return len(self._series)

    def setChannels(self, count):
        """ 扩 / 缩通道数；新增通道先复制上一路，幅度按 0.7 递减排开 """
        count = max(1, min(self.MAX_CHANNELS, int(count)))
        while len(self._series) < count:
            clone = dict(self._series[len(self._series) - 1])
            clone['amplitude'] = max(0.05, clone['amplitude'] * 0.7)
            clone['offset'] = 0.0
            self._series.append(clone)
        del self._series[count:]
        self.update()

    def channel(self, index=0):
        """ 取某通道的参数（副本） """
        return dict(self._series[index])

    def setChannel(
        self,
        index,
        kind=None,
        frequency=None,
        amplitude=None,
        duty=None,
        offset=None,
    ):
        """ 改某通道的参数；传 None 的项保持不动 """
        if not 0 <= int(index) < len(self._series):
            raise IndexError(f'channel index out of range: {index}')
        series = self._series[int(index)]
        if kind is not None:
            series['kind'] = self._checkKind(kind)
        if frequency is not None:
            series['frequency'] = max(0.5, float(frequency))
        if amplitude is not None:
            series['amplitude'] = max(0.05, min(1.0, float(amplitude)))
        if duty is not None:
            series['duty'] = max(0.02, min(0.98, float(duty)))
        if offset is not None:
            series['offset'] = max(-0.8, min(0.8, float(offset)))
        self.update()

    def vpp(self, index=0):
        """ 峰峰值 """
        return 2.0 * self._series[index]['amplitude']

    def rms(self, index=0):
        """ 有效值（按波形系数估算；方波 / 脉冲按占空比算） """
        series = self._series[index]
        if series['kind'] in ('square', 'pulse'):
            coef = math.sqrt(series['duty'])
        else:
            coef = RMS_COEF.get(series['kind'], 0.7071)
        return series['amplitude'] * coef

    def measure(self, index=0):
        """ (Vpp, RMS) """
        return self.vpp(index), self.rms(index)

    def isAnimated(self):
        return self._animated

    def setAnimated(self, animated):
        """ 打开后波形缓慢左移，像示波器在扫 """
        self._animated = bool(animated)
        if self._animated and self._running and self.isVisible():
            self._timer.start()
        else:
            self._timer.stop()
        self.update()

    # ---------- 生命周期 ----------

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        if self._animated and self._running:
            self._timer.start()

    def hideEvent(self, event):  # noqa: N802
        super().hideEvent(event)
        self._timer.stop()

    def _advance(self):
        if not self._running:
            return
        self._phase = (self._phase + 0.03) % 1.0
        self.update()

    def sizeHint(self):
        return QSize(200, 140)

    # ---------- 绘制 ----------

    def _seriesColor(self, index):
        if index == 0:
            return accentColor()
        light, dark = CHANNEL_COLORS[index % len(CHANNEL_COLORS)]
        return QColor(dark if isDarkTheme() else light)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        width = float(self.width())
        height = float(self.height())
        header = max(16.0, min(24.0, height * 0.16))
        measure_h = 16.0 if height >= 110.0 else 0.0
        area = QRectF(
            10.0,
            header + 2.0,
            max(10.0, width - 20.0),
            max(16.0, height - header - measure_h - 10.0),
        )

        font = self.font()
        font.setPointSizeF(max(7.0, header * 0.42))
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
            self.scaleText(),
        )

        # 网格 8 × 4
        p.setPen(drawPen(gridColor(), 1.0))
        for i in range(1, 8):
            x = area.left() + area.width() * i / 8.0
            p.drawLine(QPointF(x, area.top()), QPointF(x, area.bottom()))
        for j in range(1, 4):
            y = area.top() + area.height() * j / 4.0
            p.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))

        # 通道 1 的基线（跟着它的直流偏移走）
        mid = area.center().y() - self._series[0]['offset'] * area.height() * 0.42
        p.setPen(drawPen(withAlpha(subTextColor(), 80), 1.0, dash=True))
        p.drawLine(QPointF(area.left(), mid), QPointF(area.right(), mid))

        # 逐通道画波形：逐像素采样，扫频 / 噪声这类非线性也平顺
        step = max(0.35, area.width() / 1400.0)
        level = self._trigger_level
        trig_y = area.bottom() - (level or 0.0) * area.height()
        crossings = []                       # 通道 1 穿过触发电平的横坐标
        p.setClipRect(area)
        for index, series in enumerate(self._series):
            amp = series['amplitude'] * area.height() * 0.44
            base_y = area.center().y() - series['offset'] * area.height() * 0.42
            path = QPainterPath()
            x = area.left()
            first = True
            prev_y = None
            while x <= area.right() + 0.5:
                t = (x - area.left()) / area.width() * series['frequency'] + self._phase
                y = base_y - sampleWave(
                    series['kind'], t, series['duty'], series['frequency']
                ) * amp
                if first:
                    path.moveTo(x, y)
                    first = False
                else:
                    path.lineTo(x, y)
                if index == 0 and level is not None and prev_y is not None:
                    if self._trigger_edge == 'rise':
                        hit = prev_y > trig_y >= y
                    else:
                        hit = prev_y < trig_y <= y
                    if hit:
                        crossings.append(x)
                prev_y = y
                x += step
            color = self._seriesColor(index)
            if index == 0:
                p.setPen(drawPen(withAlpha(color, 42), 4.0, roundCap=True))
                p.drawPath(path)
            p.setPen(drawPen(color, 1.8, roundCap=True))
            p.drawPath(path)
        p.setClipping(False)

        # 外框
        p.setPen(drawPen(borderColor(), 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(area, 4.0, 4.0)

        # 触发电平：琥珀色虚线 + 右端三角 + 通道 1 的穿越点
        if level is not None:
            trig = self.triggerColor()
            p.setPen(drawPen(withAlpha(trig, 165), 1.0, dash=True))
            p.drawLine(QPointF(area.left(), trig_y), QPointF(area.right(), trig_y))
            p.setPen(Qt.NoPen)
            p.setBrush(withAlpha(trig, 220))
            p.drawPolygon(QPolygonF([
                QPointF(area.right(), trig_y),
                QPointF(area.right() - 7.0, trig_y - 4.5),
                QPointF(area.right() - 7.0, trig_y + 4.5),
            ]))
            for px in crossings:
                p.setBrush(withAlpha(trig, 40))
                p.drawEllipse(QPointF(px, trig_y), 5.0, 5.0)
                p.setBrush(withAlpha(trig, 230))
                p.drawEllipse(QPointF(px, trig_y), 2.8, 2.8)
            p.setBrush(Qt.NoBrush)
            font.setPointSizeF(max(6.0, min(8.0, area.height() * 0.045)))
            p.setFont(font)
            p.setPen(trig)
            p.drawText(
                QRectF(area.left(), trig_y - 15.0, 60.0, 12.0),
                Qt.AlignLeft | Qt.AlignVCenter,
                f'T {level:.2f}',
            )

        # 屏内状态徽标：RUN / STOP + 当前横向标尺（屏太矮时不画，免得压住波形）
        if area.height() >= 110.0:
            font.setPointSizeF(max(6.0, min(8.0, area.height() * 0.05)))
            p.setFont(font)
            badge = f"{'RUN' if self._running else 'STOP'} · {self.timeBaseText()}"
            metrics = p.fontMetrics()
            badge_w = metrics.horizontalAdvance(badge) + 12.0
            badge_rect = QRectF(area.left() + 6.0, area.top() + 5.0, badge_w, 15.0)
            tint = accentColor() if self._running else subTextColor()
            p.setPen(Qt.NoPen)
            p.setBrush(withAlpha(tint, 30))
            p.drawRoundedRect(badge_rect, 7.0, 7.0)
            p.setBrush(Qt.NoBrush)
            p.setPen(tint)
            p.drawText(badge_rect, Qt.AlignCenter, badge)

        # 测量行：每通道 Vpp / RMS，多通道时带 CHn 前缀，放不下就缩字号
        if measure_h:
            tags = 'CH%d  ' if len(self._series) > 1 else ''
            texts = []
            for index in range(len(self._series)):
                vpp, rms = self.measure(index)
                prefix = tags % (index + 1) if tags else ''
                texts.append(f'{prefix}{vpp:.2f}Vpp  {rms:.2f}RMS')
            base = max(6.0, measure_h * 0.62)
            for scale in (1.0, 0.9, 0.8, 0.7, 0.62):
                font.setPointSizeF(max(5.0, base * scale))
                p.setFont(font)
                metrics = p.fontMetrics()
                total = sum(metrics.horizontalAdvance(t) + 14.0 for t in texts)
                if total <= width - 20.0:
                    break
            x = 10.0
            y = area.bottom() + 2.0
            for index, text in enumerate(texts):
                p.setPen(self._seriesColor(index))
                p.drawText(
                    QRectF(x, y, metrics.horizontalAdvance(text) + 6.0, measure_h),
                    Qt.AlignVCenter | Qt.AlignLeft,
                    text,
                )
                x += metrics.horizontalAdvance(text) + 14.0
