from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QRadialGradient
from PySide6.QtWidgets import QSizePolicy

from .base import IndustrialWidget, borderColor, drawPen, isDarkTheme, trackColor, withAlpha


class SignalTower(IndustrialWidget):
    """ 三色信号灯塔

    自上而下红 / 黄 / 绿，未点亮的灯段按底色压暗，点亮段带光晕；
    底座可显示蜂鸣器是否鸣响。尺寸固定、竖直摆放，适合工位看板。

    Examples
    --------
    >>> tower = SignalTower()
    >>> tower.setLights(red=False, amber=False, green=True)
    >>> tower.setBuzzer(True)
    """

    RED = QColor('#d13438')
    AMBER = QColor('#c98a00')
    GREEN = QColor('#1f9d55')

    def __init__(self, parent=None, width: int = 34, buzzer: bool = False,
                 red: bool = False, amber: bool = False, green: bool = False):
        super().__init__(parent)
        self._width = max(18, int(width))
        self._buzzer = bool(buzzer)
        self._red = bool(red)
        self._amber = bool(amber)
        self._green = bool(green)

        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    # ------------------------------------------------------------ 属性
    def lights(self):
        """ 返回 (红, 黄, 绿) """
        return self._red, self._amber, self._green

    def setLights(self, red: bool = False, amber: bool = False, green: bool = False):
        self._red, self._amber, self._green = bool(red), bool(amber), bool(green)
        self.update()

    def setRed(self, on: bool):
        self._red = bool(on)
        self.update()

    def setAmber(self, on: bool):
        self._amber = bool(on)
        self.update()

    def setGreen(self, on: bool):
        self._green = bool(on)
        self.update()

    def buzzer(self) -> bool:
        return self._buzzer

    def setBuzzer(self, on: bool):
        self._buzzer = bool(on)
        self.update()

    def towerWidth(self) -> int:
        return self._width

    def setTowerWidth(self, width: int):
        self._width = max(18, int(width))
        self.updateGeometry()
        self.update()

    # ------------------------------------------------------------ 尺寸
    def _metrics(self):
        w = self._width
        lensH = w * 0.78
        gap = max(2.0, w * 0.09)
        baseH = max(9.0, w * 0.30)
        pad = 2.0
        return w, lensH, gap, baseH, pad

    def sizeHint(self):
        w, lensH, gap, baseH, pad = self._metrics()
        height = pad * 2 + lensH * 3 + gap * 2 + baseH + 3
        return QSize(int(w + pad * 2 + 6), int(height))

    def minimumSizeHint(self):
        return self.sizeHint()

    # ------------------------------------------------------------ 绘制
    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing)

        w, lensH, gap, baseH, pad = self._metrics()
        housingX = (self.width() - w) / 2.0
        housingY = pad
        housingH = lensH * 3 + gap * 2

        # 灯罩外壳：把三段灯圈在一起，读起来才像一座塔
        housing = QPainterPath()
        housing.addRoundedRect(QRectF(housingX, housingY, w, housingH + 2),
                               w * 0.26, w * 0.26)
        painter.setPen(drawPen(withAlpha(borderColor(), 200), 1.0))
        painter.setBrush(QColor('#2b2b2b') if isDarkTheme() else QColor('#d2d2d2'))
        painter.drawPath(housing)

        inset = max(2.0, w * 0.11)
        y = housingY + inset * 0.7
        lensW = w - inset * 2
        lensBody = lensH - inset * 1.4
        radius = max(2.5, lensW * 0.22)
        lamps = ((self.RED, self._red), (self.AMBER, self._amber), (self.GREEN, self._green))
        for color, on in lamps:
            self._drawLens(painter, QRectF(housingX + inset, y, lensW, lensBody), color, on, radius)
            y += lensH + gap

        # 底座：托盘
        baseRect = QRectF(housingX - 3, housingY + housingH + 3, w + 6, baseH)
        path = QPainterPath()
        path.addRoundedRect(baseRect, baseH * 0.35, baseH * 0.35)
        painter.setPen(drawPen(trackColor(), 1.0))
        painter.setBrush(QColor(64, 64, 64, 235) if isDarkTheme() else QColor(224, 224, 224, 240))
        painter.drawPath(path)

        # 蜂鸣器指示：底座右侧的小喇叭
        if self._buzzer:
            cx = baseRect.right() - baseH * 0.55
            cy = baseRect.center().y()
            dotR = max(1.4, baseH * 0.15)
            painter.setPen(Qt.NoPen)
            painter.setBrush(self.AMBER)
            painter.drawEllipse(QPointF(cx, cy), dotR, dotR)
            pen = drawPen(self.AMBER, max(1.0, baseH * 0.10), roundCap=True)
            painter.setPen(pen)
            for factor, span in ((0.26, 55), (0.46, 62)):
                r = baseH * factor + 1.6
                painter.drawArc(QRectF(cx - r, cy - r, r * 2, r * 2), -50 * 16, span * 16)

    def _isDark(self) -> bool:
        return isDarkTheme()

    def _drawLens(self, painter: QPainter, rect: QRectF, color: QColor,
                  on: bool, radius: float):
        # 光晕
        if on:
            glowRect = rect.adjusted(-3, -3, 3, 3)
            grad = QRadialGradient(glowRect.center(), glowRect.width() * 0.78)
            peak = 78 if self._isDark() else 52
            grad.setColorAt(0.0, withAlpha(color, peak))
            grad.setColorAt(0.7, withAlpha(color, int(peak * 0.38)))
            grad.setColorAt(1.0, withAlpha(color, 0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(grad)
            painter.drawRoundedRect(glowRect, radius * 1.6, radius * 1.6)

        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)

        if on:
            grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            grad.setColorAt(0.0, color.lighter(122))
            grad.setColorAt(0.52, color)
            grad.setColorAt(1.0, color.darker(110))
            painter.setBrush(grad)
            painter.setPen(drawPen(withAlpha(color.darker(120), 210), 1.0))
        else:
            # 熄灭段：去饱和压成灰罩，只留一丝色相；否则三只灯看着像全亮
            hue, sat, light, alpha = color.getHslF()
            if self._isDark():
                off = QColor.fromHslF(hue, sat * 0.22, 0.26, alpha)
            else:
                off = QColor.fromHslF(hue, sat * 0.20, 0.80, alpha)
            grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            grad.setColorAt(0.0, off.lighter(104))
            grad.setColorAt(1.0, off.darker(108))
            painter.setBrush(grad)
            painter.setPen(drawPen(withAlpha(borderColor(), 150), 1.0))

        painter.drawPath(path)

        # 顶部一道横向高光
        if on:
            hi = rect.adjusted(rect.width() * 0.18, rect.height() * 0.16,
                               -rect.width() * 0.18, -rect.height() * 0.62)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(255, 255, 255, 46))
            painter.drawRoundedRect(hi, hi.height() / 2, hi.height() / 2)
