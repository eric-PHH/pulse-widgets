"""Alarm bar — 产线顶部那条"当前最该被看见的事"。

产线界面里报警不能只落在日志里：一条横条，前面级别色与图标，中间一句话，右边时间
和累计条数，扫一眼就知道现在要不要停机。``error`` 级别自带呼吸闪烁，避免在噪声里
被忽略。

Examples
--------
>>> bar = AlarmBar('warning', 'CH2 通道松动，建议下一件停机检查', time='12:04:11', count=3)
>>> bar.setAlarm('error', '主轴温度超上限', count=1)
>>> bar.clear()
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPolygonF
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    drawPen,
    stateColor,
    subTextColor,
    textColor,
    withAlpha,
)

LEVEL_TEXT = {
    'error': '故障',
    'warning': '告警',
    'ok': '正常',
    'info': '提示',
}

_PULSE_PERIOD = 560


class AlarmBar(IndustrialWidget):
    """报警条（级别色 + 图标 + 文案 + 时间 + 条数）

    高度固定 41（``compact`` 约 33），宽度自适应；文案超宽自动缩字号，再超就省略。

    Examples
    --------
    >>> bar = AlarmBar('ok', '自上次同步 12 分钟 · 0 条待传', compact=True)
    >>> bar.level()
    'ok'
    """

    def __init__(self, level: str = 'warning', text: str = '', time: str = '',
                 count: int = 0, compact: bool = False, parent=None):
        super().__init__(parent)
        self._level = 'warning'
        self._text = ''
        self._time = ''
        self._count = 0
        self._compact = bool(compact)
        self._phase = 0.0

        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._onPulse)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setLevel(level)
        self._text = text or ''
        self._time = time or ''
        self._count = int(count or 0)
        if self._level == 'error':
            self.startBlinking()

    # ------------------------------------------------------------ 属性
    def level(self) -> str:
        return self._level

    def setLevel(self, level: str):
        value = str(level or 'warning').lower()
        if value not in LEVEL_TEXT:
            value = 'warning'
        self._level = value
        if value == 'error' and self.isVisible():
            self.startBlinking()
        elif value != 'error':
            self.stopBlinking()
        self.update()

    def text(self) -> str:
        return self._text

    def setText(self, text: str):
        self._text = text or ''
        self.update()

    def time(self) -> str:
        return self._time

    def setTime(self, time: str):
        self._time = time or ''
        self.update()

    def count(self) -> int:
        return self._count

    def setCount(self, count: int):
        self._count = max(0, int(count or 0))
        self.update()

    def compact(self) -> bool:
        return self._compact

    def setCompact(self, compact: bool):
        self._compact = bool(compact)
        self.updateGeometry()
        self.update()

    # ------------------------------------------------------------ 操作
    def setAlarm(self, level: str, text: str, time: str = '', count=None):
        """ 一次给齐级别、文案（可选时间与条数） """
        self.setLevel(level)
        self._text = text or ''
        if time:
            self._time = time
        if count is not None:
            self._count = max(0, int(count))
        self.update()

    def clear(self):
        """ 回到"无报警"，并停掉闪烁 """
        self.stopBlinking()
        self._level = 'ok'
        self._text = ''
        self._count = 0
        self.update()

    def blinking(self) -> bool:
        return self._timer.isActive()

    def startBlinking(self):
        if not self._timer.isActive():
            self._timer.start()

    def stopBlinking(self):
        self._timer.stop()
        self._phase = 0.0
        self.update()

    def setBlinking(self, blinking: bool):
        if blinking:
            self.startBlinking()
        else:
            self.stopBlinking()

    def _onPulse(self):
        self._phase = (self._phase + 0.04) % 1.0
        self.update()

    # ------------------------------------------------------------ 尺寸
    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(360, 33 if self._compact else 41)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(120, 33 if self._compact else 41)

    # ------------------------------------------------------------ 绘制
    def _levelColor(self) -> QColor:
        return stateColor(self._level)

    def _breath(self) -> float:
        """ error 级别的呼吸系数（0.55 ~ 1.0） """
        if not self._timer.isActive():
            return 1.0
        wave = (math.sin(self._phase * 6.28318 * 2 - 1.5708) + 1.0) / 2.0
        return 0.55 + 0.45 * wave

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing
                               | QPainter.RenderHint.TextAntialiasing)
        color = self._levelColor()
        alpha = self._breath()
        body = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = 6.0 if self._compact else 7.0

        # 底：级别色淡染 + 描边
        painter.setPen(drawPen(withAlpha(color, int(120 * alpha)), 1.0))
        painter.setBrush(withAlpha(color, int(26 * alpha)))
        painter.drawRoundedRect(body, radius, radius)

        # 左级别色条
        strip = QRectF(body.left(), body.top() + 1.5, 3.0, body.height() - 3.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(withAlpha(color, int(235 * alpha)))
        painter.drawRoundedRect(strip, 1.5, 1.5)

        pad = 8.0 if self._compact else 10.0
        iconSize = 13.0 if self._compact else 15.0
        iconX = body.left() + pad
        iconY = body.center().y() - iconSize / 2.0
        self._paintIcon(painter, QRectF(iconX, iconY, iconSize, iconSize), color, alpha)

        # 右侧：时间 + 条数胶囊
        cursor = body.right() - pad
        if self._count > 0:
            pillText = f'{self._count} 条'
            pillFont = QFont(self.font())
            pillFont.setPointSizeF(max(6.5, self.font().pointSizeF() * 0.86))
            pillFm = QFontMetrics(pillFont)
            pillW = pillFm.horizontalAdvance(pillText) + 12
            pillH = pillFm.height() + 2
            pill = QRectF(cursor - pillW, body.center().y() - pillH / 2.0, pillW, pillH)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(withAlpha(color, int(56 * alpha)))
            painter.drawRoundedRect(pill, pillH / 2.0, pillH / 2.0)
            painter.setFont(pillFont)
            painter.setPen(withAlpha(color, 255))
            painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, pillText)
            cursor = pill.left() - 8

        if self._time:
            timeFont = QFont(self.font())
            timeFont.setPointSizeF(max(6.5, self.font().pointSizeF() * 0.86))
            timeFm = QFontMetrics(timeFont)
            timeW = timeFm.horizontalAdvance(self._time) + 2
            painter.setFont(timeFont)
            painter.setPen(subTextColor())
            painter.drawText(QRectF(cursor - timeW, body.top(), timeW, body.height()),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             self._time)
            cursor -= timeW + 10

        # 正文：级别前缀 + 文案，超宽缩字号再省略
        left = iconX + iconSize + (7.0 if self._compact else 9.0)
        avail = max(10.0, cursor - left)
        prefix = LEVEL_TEXT.get(self._level, '')
        whole = f'{prefix}  {self._text}' if prefix and self._text else self._text
        if not whole:
            return

        bodyFont = QFont(self.font())
        if not self._compact:
            bodyFont.setPointSizeF(max(7.0, self.font().pointSizeF() * 1.02))
        painter.setFont(bodyFont)
        bodyFm = QFontMetrics(bodyFont)
        text = whole
        if bodyFm.horizontalAdvance(text) > avail:
            smaller = QFont(bodyFont)
            smaller.setPointSizeF(max(6.5, bodyFont.pointSizeF() * 0.86))
            smallFm = QFontMetrics(smaller)
            if smallFm.horizontalAdvance(text) <= avail:
                painter.setFont(smaller)
                bodyFm = smallFm
            else:
                text = bodyFm.elidedText(text, Qt.TextElideMode.ElideRight, int(avail))

        painter.setPen(textColor() if self._level == 'info' else withAlpha(color, 235))
        painter.drawText(QRectF(left, body.top(), avail, body.height()),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)

    def _paintIcon(self, painter: QPainter, rect: QRectF, color: QColor, alpha: float):
        """ 级别图标：三角叹号 / 圆对勾 / 小圆点 """
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(withAlpha(color, int(235 * alpha)))
        center = rect.center()
        if self._level in ('error', 'warning'):
            side = rect.width()
            triangle = QPolygonF([
                QPointF(center.x(), rect.top() + 1.0),
                QPointF(rect.right(), rect.bottom() - 1.0),
                QPointF(rect.left(), rect.bottom() - 1.0),
            ])
            painter.drawPolygon(triangle)
            pen = drawPen(QColor('#ffffff'), max(1.2, side * 0.11), roundCap=True)
            painter.setPen(pen)
            top = rect.top() + side * 0.34
            bottom = rect.top() + side * 0.66
            painter.drawLine(QPointF(center.x(), top), QPointF(center.x(), bottom))
            painter.setBrush(QColor('#ffffff'))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(center.x(), rect.bottom() - side * 0.18),
                                side * 0.06, side * 0.06)
        elif self._level == 'ok':
            painter.drawEllipse(rect.adjusted(0.4, 0.4, -0.4, -0.4))
            pen = drawPen(QColor('#ffffff'), max(1.3, rect.width() * 0.14), roundCap=True)
            painter.setPen(pen)
            path = QPainterPath()
            path.moveTo(rect.left() + rect.width() * 0.28, rect.center().y())
            path.lineTo(rect.left() + rect.width() * 0.45, rect.bottom() - rect.height() * 0.30)
            path.lineTo(rect.right() - rect.width() * 0.26, rect.top() + rect.height() * 0.32)
            painter.drawPath(path)
        else:
            painter.drawEllipse(QPointF(center), rect.width() * 0.26, rect.width() * 0.26)
