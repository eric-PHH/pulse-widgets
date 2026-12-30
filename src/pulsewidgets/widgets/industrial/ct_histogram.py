"""CT histogram — 节拍分布，产线看的是"稳态"而不是"这一件"。

单件节拍只看当前值会误判：真正决定瓶颈的是分布形状、拖尾与超 CT 的慢件比例。这个
控件把样本按箱计数画成柱状，叠一条均值虚线和一条 CT 上限红线（超限的柱子染红），
顶部一行给样本数、均值与 P95。

Examples
--------
>>> hist = CTHistogram(unit='s', target=2.0)
>>> hist.setSamples([1.92, 1.88, 2.05, 1.97, 2.31])
>>> hist.addSample(1.95)
>>> round(hist.mean(), 2)
1.95
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    accentColor,
    borderColor,
    drawPen,
    formatValue,
    isDarkTheme,
    niceStep,
    stateColor,
    subTextColor,
    surfaceColor,
    withAlpha,
)


class CTHistogram(IndustrialWidget):
    """节拍分布直方图

    ``bins`` 控制分箱数，``target`` 是 CT 上限（超出部分染红并画红线），``unit`` 只影响
    文本显示。没有样本时居中显示"等待节拍数据"。

    Examples
    --------
    >>> hist = CTHistogram(bins=12)
    >>> hist.addSamples([1.9, 2.0, 2.1])
    >>> len(hist.samples())
    3
    """

    def __init__(self, unit: str = 's', target: float | None = None, bins: int = 14,
                 lower: float | None = None, parent=None):
        super().__init__(parent)
        self._unit = unit or ''
        self._target = float(target) if target is not None else None
        self._bins = max(3, int(bins or 14))
        self._lower = float(lower) if lower is not None else None
        self._samples: list[float] = []

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(200, 116)

    # ------------------------------------------------------------ 数据
    def samples(self) -> list[float]:
        return list(self._samples)

    def setSamples(self, values):
        """ 一次性给一批节拍样本 """
        self._samples = [float(v) for v in (values or [])]
        self.update()

    def addSample(self, value: float):
        self._samples.append(float(value))
        self.update()

    def addSamples(self, values):
        self._samples.extend(float(v) for v in (values or []))
        self.update()

    def clear(self):
        self._samples = []
        self.update()

    def count(self) -> int:
        return len(self._samples)

    # ------------------------------------------------------------ 配置
    def unit(self) -> str:
        return self._unit

    def setUnit(self, unit: str):
        self._unit = unit or ''
        self.update()

    def target(self):
        return self._target

    def setTarget(self, target):
        self._target = float(target) if target is not None else None
        self.update()

    def bins(self) -> int:
        return self._bins

    def setBins(self, bins: int):
        self._bins = max(3, int(bins or 14))
        self.update()

    def lower(self):
        return self._lower

    def setLower(self, lower):
        self._lower = float(lower) if lower is not None else None
        self.update()

    # ------------------------------------------------------------ 统计
    def mean(self) -> float:
        if not self._samples:
            return 0.0
        return sum(self._samples) / len(self._samples)

    def p95(self) -> float:
        if not self._samples:
            return 0.0
        ordered = sorted(self._samples)
        index = max(0, min(len(ordered) - 1, int(round(0.95 * (len(ordered) - 1)))))
        return ordered[index]

    def _counts(self):
        """ 返回 (下界, 上界, 每箱计数, 箱宽) """
        if not self._samples:
            return 0.0, 1.0, [], 0.0
        values = self._samples
        lo, hi = min(values), max(values)
        if self._lower is not None:
            lo = min(lo, self._lower)
        if self._target is not None and self._target > hi:
            hi = self._target
        span = hi - lo
        if span <= 1e-9:
            lo -= 0.5
            hi += 0.5
            span = hi - lo
        pad = span * 0.04
        lo, hi = lo - pad, hi + pad
        width = (hi - lo) / self._bins
        counts = [0] * self._bins
        for value in values:
            index = int((value - lo) / width)
            index = max(0, min(self._bins - 1, index))
            counts[index] += 1
        return lo, hi, counts, width

    # ------------------------------------------------------------ 尺寸
    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(380, 168)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(200, 116)

    # ------------------------------------------------------------ 绘制
    def _plotRect(self) -> QRectF:
        fm = QFontMetrics(self.font())
        left = fm.horizontalAdvance('0000') + 14
        top = fm.height() + 22
        return QRectF(left, top, max(10.0, self.width() - left - 12),
                      max(10.0, self.height() - top - fm.height() - 10))

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing
                               | QPainter.RenderHint.TextAntialiasing)
        base = self.font()
        size = base.pointSizeF() if base.pointSizeF() > 0 else 9.0

        lo, hi, counts, width = self._counts()
        plot = self._plotRect()
        total = len(self._samples)

        head = QFont(base)
        head.setPointSizeF(max(6.5, size * 0.92))
        painter.setFont(head)
        painter.setPen(subTextColor())
        headFm = QFontMetrics(head)
        painter.drawText(QRectF(2, 0, self.width() * 0.5, headFm.height() + 4),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         f'样本 {total} 件' if total else '暂无数据')
        if total:
            stats = (f'均值 {formatValue(self.mean(), 2)}{self._unit} · '
                     f'P95 {formatValue(self.p95(), 2)}{self._unit}')
            avail = max(0.0, self.width() * 0.72 - 4)
            painter.drawText(QRectF(self.width() - avail - 2, 0, avail, headFm.height() + 4),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             headFm.elidedText(stats, Qt.TextElideMode.ElideRight, int(avail)))

        if not counts or max(counts) <= 0:
            painter.setPen(subTextColor())
            painter.drawText(plot, Qt.AlignmentFlag.AlignCenter, '等待节拍数据')
            return

        peak = max(counts)
        step = niceStep(peak, 3)
        axisMax = max(1.0, math.ceil(peak / step) * step)

        # 横向网格 + 左侧计数刻度
        labelFont = QFont(base)
        labelFont.setPointSizeF(max(6.5, size * 0.80))
        painter.setFont(labelFont)
        labelFm = QFontMetrics(labelFont)
        for index in range(int(axisMax / step) + 1):
            value = index * step
            y = plot.bottom() - plot.height() * (value / axisMax)
            painter.setPen(drawPen(borderColor(), 1.0, dash=True))
            painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            painter.setPen(subTextColor())
            painter.drawText(QRectF(0, y - labelFm.height() / 2, plot.left() - 6,
                                    labelFm.height()),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             formatValue(value, 0))

        # 柱子
        overColor = stateColor('error')
        normalColor = accentColor()
        barW = plot.width() / self._bins
        gap = min(3.0, max(1.2, barW * 0.18))
        for index, value in enumerate(counts):
            if value <= 0:
                continue
            height = plot.height() * (value / axisMax)
            cell = QRectF(plot.left() + index * barW + gap / 2,
                          plot.bottom() - height, max(1.0, barW - gap), height)
            center = lo + (index + 0.5) * width
            color = overColor if (self._target is not None and center > self._target) \
                else normalColor
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(withAlpha(color, 92))
            painter.drawRoundedRect(cell, 2.0, 2.0)
            painter.setBrush(withAlpha(color, 210))
            painter.drawRoundedRect(QRectF(cell.left(), cell.top(), cell.width(),
                                           min(3.0, cell.height())), 1.5, 1.5)

        # 均值虚线
        mean = self.mean()
        mx = plot.left() + plot.width() * (mean - lo) / max(1e-9, (hi - lo))
        painter.setPen(drawPen(withAlpha(accentColor(), 190), 1.2, dash=True))
        painter.drawLine(QPointF(mx, plot.top()), QPointF(mx, plot.bottom()))

        # CT 上限红线 + 药丸标签
        if self._target is not None and lo <= self._target <= hi:
            tx = plot.left() + plot.width() * (self._target - lo) / max(1e-9, (hi - lo))
            painter.setPen(drawPen(withAlpha(overColor, 210), 1.4, dash=True))
            painter.drawLine(QPointF(tx, plot.top()), QPointF(tx, plot.bottom()))
            painter.setFont(head)
            metrics = QFontMetrics(head)
            text = f'CT {formatValue(self._target, 2)}{self._unit}'
            boxW = metrics.horizontalAdvance(text) + 10
            boxH = metrics.height() + 2
            top = plot.top() - boxH - 1
            if top < 0:
                top = plot.top() + 3
            left = min(max(0.0, tx - 2), max(0.0, self.width() - boxW - 1))
            box = QRectF(left, top, boxW, boxH)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(surfaceColor() if isDarkTheme() else QColor(255, 255, 255, 236))
            painter.drawRoundedRect(box, 3, 3)
            painter.setPen(drawPen(withAlpha(overColor, 120), 1.0))
            painter.drawRoundedRect(box, 3, 3)
            painter.setPen(overColor)
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

        # 底部横轴：均匀 5 个刻度
        painter.setFont(labelFont)
        painter.setPen(subTextColor())
        for index in range(5):
            ratio = index / 4.0
            value = lo + (hi - lo) * ratio
            x = plot.left() + plot.width() * ratio
            text = formatValue(value, 2)
            textW = labelFm.horizontalAdvance(text)
            left = min(max(plot.left(), x - textW / 2), plot.right() - textW)
            painter.drawText(QRectF(left, plot.bottom() + 3, textW + 2, labelFm.height()),
                             Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
