import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QRadialGradient
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    LampState,
    asLampState,
    drawPen,
    stateColor,
    subTextColor,
    textColor,
    withAlpha,
)


class StatusLamp(IndustrialWidget):
    """ 状态指示灯

    一个圆灯 + 一行文字，用于机台/工位/通道的即时状态。
    支持呼吸闪烁，闪烁只影响灯体外圈光晕，文字保持稳定可读。

    Examples
    --------
    >>> lamp = StatusLamp('主轴', LampState.RUN)
    >>> lamp.setState(LampState.ERROR)
    >>> lamp.setState('warning')
    """

    def __init__(self, text: str = '', state=LampState.OFF, parent=None,
                 lampSize: int = 14, blinking: bool = False):
        super().__init__(parent)
        self._text = text
        self._state = asLampState(state)
        self._lampSize = max(6, int(lampSize))
        self._blinking = bool(blinking)
        self._phase = 0.0
        self._padding = 2
        self._gap = 8

        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._onTick)

        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self._syncTimer()

    # ------------------------------------------------------------ 属性
    def text(self) -> str:
        return self._text

    def setText(self, text: str):
        if text == self._text:
            return
        self._text = text
        self.updateGeometry()
        self.update()

    def state(self) -> LampState:
        return self._state

    def setState(self, state):
        """ 设置状态，接受 LampState 或 'ok'/'error' 这类字符串 """
        self._state = asLampState(state)
        self._syncTimer()
        self.update()

    def lampSize(self) -> int:
        return self._lampSize

    def setLampSize(self, size: int):
        self._lampSize = max(6, int(size))
        self.updateGeometry()
        self.update()

    def isBlinking(self) -> bool:
        return self._blinking

    def setBlinking(self, blinking: bool):
        self._blinking = bool(blinking)
        self._syncTimer()
        self.update()

    # ------------------------------------------------------------ 内部
    def _syncTimer(self):
        shouldRun = self._blinking and self._state not in (LampState.OFF, LampState.IDLE)
        if shouldRun and not self._timer.isActive():
            self._timer.start()
        elif not shouldRun and self._timer.isActive():
            self._timer.stop()
            self._phase = 0.0

    def _onTick(self):
        self._phase = (self._phase + 40.0 / 1200.0) % 1.0
        self.update()

    def _glowFactor(self) -> float:
        if not self._blinking:
            return 1.0
        return 0.45 + 0.55 * (0.5 + 0.5 * math.sin(self._phase * 2 * math.pi))

    def _contentWidth(self) -> int:
        fm = QFontMetrics(self.font())
        return fm.horizontalAdvance(self._text) if self._text else 0

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        textW = self._contentWidth()
        w = self._padding * 2 + self._lampSize + (self._gap + textW if textW else 0)
        h = max(self._lampSize + self._padding * 2, fm.height() + 4)
        return QSize(w, h)

    def minimumSizeHint(self):
        return self.sizeHint()

    # ------------------------------------------------------------ 绘制
    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)

        color = stateColor(self._state)
        dim = self._state in (LampState.OFF, LampState.IDLE)
        r = self._lampSize / 2.0
        cy = self.height() / 2.0
        cx = self._padding + r

        # 外圈光晕：灭灯与待机不发光，其余按状态色晕开
        if not dim:
            glowR = r * (2.3 + 0.5 * (1.0 - self._glowFactor()))
            grad = QRadialGradient(QPointF(cx, cy), glowR)
            base = 96 if self._state != LampState.WARNING else 88
            grad.setColorAt(0.0, withAlpha(color, int(base * self._glowFactor())))
            grad.setColorAt(0.6, withAlpha(color, int(base * 0.28 * self._glowFactor())))
            grad.setColorAt(1.0, withAlpha(color, 0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(grad)
            painter.drawEllipse(QPointF(cx, cy), glowR, glowR)

        # 灯体：左上方高光，右下方压暗，模拟玻璃罩
        body = QRadialGradient(QPointF(cx - r * 0.34, cy - r * 0.38), r * 1.9)
        if dim:
            body.setColorAt(0.0, withAlpha(color, 170))
            body.setColorAt(1.0, withAlpha(color, 120))
        else:
            body.setColorAt(0.0, color.lighter(158))
            body.setColorAt(0.55, color)
            body.setColorAt(1.0, color.darker(122))
        painter.setPen(drawPen(withAlpha(color, 110 if dim else 150), 1.0))
        painter.setBrush(body)
        painter.drawEllipse(QPointF(cx, cy), r - 0.5, r - 0.5)

        # 小高光点
        if not dim:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(255, 255, 255, 150))
            painter.drawEllipse(QPointF(cx - r * 0.32, cy - r * 0.36), r * 0.24, r * 0.18)

        # 文字
        if self._text:
            painter.setPen(textColor() if not dim else subTextColor())
            painter.setFont(self.font())
            textLeft = cx + r + self._gap
            textRect = QRectF(textLeft, 0, self.width() - textLeft, self.height())
            painter.drawText(textRect, Qt.AlignLeft | Qt.AlignVCenter, self._text)
