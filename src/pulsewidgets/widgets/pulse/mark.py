"""PulseMark —— Pulse 品牌标记。

一段 ECG 风格的脉冲波 + 字标，用于 splash、标题栏、关于页和 README 配图。
颜色只吃主题（波形用 accent，字标用正文色），字号由 size 驱动，与主题同时切换。
"""
import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QFontMetricsF, QPainter, QPainterPath
from PySide6.QtWidgets import QSizePolicy

from ..industrial.base import (
    IndustrialWidget,
    accentColor,
    drawPen,
    subTextColor,
    textColor,
    withAlpha,
)


def pulse_envelope(t):
    """ t∈[0,1] 上的脉冲波形（ECG 母题） """
    return (0.10 * math.exp(-((t - 0.22) / 0.045) ** 2)
            + 1.00 * math.exp(-((t - 0.50) / 0.030) ** 2)
            - 0.26 * math.exp(-((t - 0.56) / 0.045) ** 2)
            + 0.16 * math.exp(-((t - 0.80) / 0.055) ** 2))


class PulseMark(IndustrialWidget):
    """ Pulse 品牌标记 """

    def __init__(self, text='pulse', parent=None, size=28, tagline=''):
        super().__init__(parent)
        self._text = text
        self._size = max(10, int(size))
        self._tagline = tagline
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)

    # ---------- 属性 ----------

    def text(self):
        return self._text

    def setText(self, text):
        self._text = text
        self.updateGeometry()
        self.update()

    def markSize(self):
        return self._size

    def setMarkSize(self, size):
        self._size = max(10, int(size))
        self.updateGeometry()
        self.update()

    def tagline(self):
        return self._tagline

    def setTagline(self, tagline):
        self._tagline = tagline
        self.updateGeometry()
        self.update()

    # ---------- 尺寸 ----------

    def _metrics(self):
        """ 返回 (波形宽, 波形高, 间距, 字标字号) """
        size = float(self._size)
        return size * 2.3, size * 1.35, size * 0.45, size

    def sizeHint(self):
        waveW, waveH, gap, size = self._metrics()
        width = waveW + gap
        if self._text:
            font = self.font()
            font.setPointSizeF(size)
            font.setBold(True)
            width += QFontMetricsF(font).horizontalAdvance(self._text)
        height = max(waveH, size * 1.3)
        if self._tagline:
            height += size * 0.7
        return QSize(int(round(width)) + 4, int(round(height)) + 2)

    def minimumSizeHint(self):
        waveW, waveH, _, _ = self._metrics()
        return QSize(int(waveW), int(waveH))

    # ---------- 绘制 ----------

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        waveW, waveH, gap, size = self._metrics()
        width = float(self.width())
        if self._tagline:
            waveH = max(10.0, float(self.height()) - size * 0.75)

        # 波形
        mid = waveH / 2.0
        half = max(2.0, waveH / 2.0 - 1.0)
        path = QPainterPath()
        samples = 90
        for i in range(samples):
            t = i / (samples - 1)
            x = 1.0 + t * (waveW - 2.0)
            y = mid - pulse_envelope(t) * half
            if i == 0:
                path.moveTo(QPointF(x, y))
            else:
                path.lineTo(QPointF(x, y))

        p.setPen(drawPen(withAlpha(accentColor(), 55), 1.0))
        p.drawLine(QPointF(1.0, mid + half * 0.55), QPointF(waveW - 1.0, mid + half * 0.55))
        p.setPen(drawPen(accentColor(), max(1.2, size * 0.07), roundCap=True))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)

        # 字标
        if self._text:
            font = self.font()
            font.setPointSizeF(size)
            font.setBold(True)
            p.setFont(font)
            p.setPen(textColor())
            p.drawText(QRectF(waveW + gap, 0, max(0.0, width - waveW - gap), waveH),
                       Qt.AlignVCenter | Qt.AlignLeft, self._text)

        # 标语
        if self._tagline:
            font = self.font()
            font.setPointSizeF(max(6.0, size * 0.44))
            font.setBold(False)
            p.setFont(font)
            p.setPen(subTextColor())
            p.drawText(QRectF(1.0, waveH + size * 0.15, max(0.0, width - 2.0), size * 0.6),
                       Qt.AlignVCenter | Qt.AlignLeft, self._tagline)
