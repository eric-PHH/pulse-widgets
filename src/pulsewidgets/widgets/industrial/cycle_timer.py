"""Cycle timer — takt time / cycle time readout for a station.

Big mono-spaced-style numerals, a thin progress bar against the target time, and a
red readout the moment the cycle runs over. Start, stop and reset are plain calls so
the line controller can drive it from its own trigger.

Examples
--------
>>> timer = CycleTimer('单件节拍', target=12.0)
>>> timer.start()
"""

from __future__ import annotations

import time

from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QFontMetrics, QPainter
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    accentColor,
    formatValue,
    stateColor,
    subTextColor,
    textColor,
    trackColor,
)


class CycleTimer(IndustrialWidget):
    """节拍计时器

    大字显示 ``mm:ss.d``（超过一小时显示 ``hh:mm:ss``），超出目标时间后数字转红，
    顶部细条显示已用时间占目标的比例。

    Examples
    ---------
    >>> timer = CycleTimer('单件节拍', target=12.0, unit='s')
    >>> timer.start(); timer.stop(); timer.setElapsed(3.5)
    """

    def __init__(self, title: str = "节拍", target: float = 0.0, parent=None, unit: str = "s"):
        super().__init__(parent)
        self._title = title
        self._target = max(0.0, float(target))
        self._unit = unit
        self._elapsed = 0.0
        self._base = 0.0
        self._startedAt = None
        self._decimals = 1

        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self.update)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(150, 70)

    # ------------------------------------------------------------ 属性
    def title(self) -> str:
        return self._title

    def setTitle(self, title: str):
        self._title = title
        self.update()

    def target(self) -> float:
        return self._target

    def setTarget(self, seconds: float):
        """目标节拍；0 表示不设目标、也不做超时提醒"""
        self._target = max(0.0, float(seconds))
        self.update()

    def unit(self) -> str:
        return self._unit

    def setUnit(self, unit: str):
        self._unit = unit
        self.update()

    def decimals(self) -> int:
        return self._decimals

    def setDecimals(self, decimals: int):
        self._decimals = max(0, int(decimals))
        self.update()

    # ------------------------------------------------------------ 计时
    def elapsed(self) -> float:
        if self._startedAt is None:
            return self._elapsed
        return self._base + (time.monotonic() - self._startedAt)

    def setElapsed(self, seconds: float):
        self._elapsed = max(0.0, float(seconds))
        if self._startedAt is not None:
            self._base = self._elapsed
            self._startedAt = time.monotonic()
        self.update()

    def isRunning(self) -> bool:
        return self._startedAt is not None

    def start(self):
        if self._startedAt is None:
            self._base = self._elapsed
            self._startedAt = time.monotonic()
        self._timer.start()
        self.update()

    def stop(self):
        if self._startedAt is not None:
            self._elapsed = self._base + (time.monotonic() - self._startedAt)
            self._startedAt = None
        self._timer.stop()
        self.update()

    def reset(self):
        self._timer.stop()
        self._elapsed = 0.0
        self._base = 0.0
        self._startedAt = None
        self.update()

    def isOvertime(self) -> bool:
        return self._target > 0 and self.elapsed() >= self._target

    # ------------------------------------------------------------ 内部
    def _timeText(self) -> str:
        seconds = self.elapsed()
        if seconds >= 3600:
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            rest = int(seconds % 60)
            return f"{hours:02d}:{minutes:02d}:{rest:02d}"
        minutes = int(seconds // 60)
        width = self._decimals + 3
        rest = f"{seconds % 60:0{width}.{self._decimals}f}"
        return f"{minutes:02d}:{rest}"

    # ------------------------------------------------------------ 尺寸
    def sizeHint(self):
        fm = QFontMetrics(self.font())
        return QSize(max(170, fm.horizontalAdvance(self._title) + 40), 96)

    def minimumSizeHint(self):
        return QSize(110, 54)

    # ------------------------------------------------------------ 绘制
    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        fm = QFontMetrics(self.font())

        # 顶部细条：已用 / 目标
        barRect = QRectF(4, 2, max(20.0, self.width() - 8), 4)
        painter.setPen(Qt.NoPen)
        painter.setBrush(trackColor())
        painter.drawRoundedRect(barRect, 2, 2)
        if self._target > 0:
            fraction = max(0.0, min(1.0, self.elapsed() / self._target))
            color = stateColor("error") if self.isOvertime() else accentColor()
            if fraction > 0:
                painter.setBrush(color)
                painter.drawRoundedRect(
                    QRectF(barRect.left(), barRect.top(), barRect.width() * fraction, 4), 2, 2)

        # 标题 / 状态
        headTop = 8.0
        if self._title:
            painter.setFont(self.font())
            painter.setPen(subTextColor())
            painter.drawText(QRectF(6, headTop, self.width() - 12, fm.height()),
                             Qt.AlignLeft | Qt.AlignVCenter, self._title)
            state = "运行" if self.isRunning() else ("超时" if self.isOvertime() else "停止")
            color = stateColor("ok") if self.isRunning() else (
                stateColor("error") if self.isOvertime() else subTextColor())
            painter.setPen(color)
            painter.drawText(QRectF(6, headTop, self.width() - 12, fm.height()),
                             Qt.AlignRight | Qt.AlignVCenter, state)

        # 大字时间
        mainTop = headTop + (fm.height() if self._title else 0)
        footH = fm.height() + 2
        area = QRectF(6, mainTop, self.width() - 12,
                      max(24.0, self.height() - mainTop - footH - 2))
        text = self._timeText()
        font = self.font()
        font.setBold(True)
        font.setPointSizeF(100.0)                 # 量一次 100pt 的宽度，再按可用宽度缩
        probe = QFontMetrics(font).horizontalAdvance(text)
        size = min(area.height() * 0.92, 100.0 * max(1.0, area.width() - 4.0) / max(1, probe))
        size = max(10.0, size)
        font.setPointSizeF(size)
        painter.setFont(font)
        painter.setPen(stateColor("error") if self.isOvertime() else textColor())
        painter.drawText(area, Qt.AlignCenter, text)

        # 目标行
        if self._target > 0:
            painter.setFont(self.font())
            painter.setPen(subTextColor())
            caption = f"目标 {formatValue(self._target, self._decimals)} {self._unit}".strip()
        else:
            caption = self._unit
        if caption:
            painter.setPen(subTextColor())
            painter.drawText(QRectF(6, self.height() - footH - 2, self.width() - 12, footH),
                             Qt.AlignLeft | Qt.AlignVCenter, caption)
