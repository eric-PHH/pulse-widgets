"""Verdict panel — the big OK / NG board of a production station.

One glance from across the line: a large verdict block, the OK/NG counters and the
yield rate. Feed it with ``increment(ok=True/False)`` or set the counters directly.
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import QSizePolicy

from .base import (
    IndustrialWidget,
    drawPen,
    formatValue,
    stateColor,
    subTextColor,
    textColor,
    withAlpha,
)


class VerdictPanel(IndustrialWidget):
    """判定面板（OK / NG）

    大字判定块 + 两侧计数 + 良率。未判定时显示"待判定"灰色块。

    Examples
    --------
    >>> panel = VerdictPanel('外观检测')
    >>> panel.setVerdict(True)          # 等价于 'ok'
    >>> panel.increment(True)           # 判定一次并累加 OK 计数
    """

    def __init__(self, title: str = "", parent=None, okText: str = "OK", ngText: str = "NG"):
        super().__init__(parent)
        self._title = title
        self._verdict = None
        self._okCount = 0
        self._ngCount = 0
        self._okText = okText or "OK"
        self._ngText = ngText or "NG"
        self._blinking = False
        self._blinkOn = True
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._onBlink)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(160, 110)

    # ------------------------------------------------------------ 属性
    def title(self) -> str:
        return self._title

    def setTitle(self, title: str):
        self._title = title
        self.update()

    def verdict(self):
        """'ok' / 'ng' / None"""
        return self._verdict

    def setVerdict(self, verdict):
        if verdict is None:
            self._verdict = None
        elif isinstance(verdict, bool):
            self._verdict = "ok" if verdict else "ng"
        else:
            text = str(verdict).strip().lower()
            if text in ("ok", "pass", "passed", "true", "1", "好", "合格"):
                self._verdict = "ok"
            elif text in ("ng", "fail", "failed", "false", "0", "ng!", "不合格"):
                self._verdict = "ng"
            else:
                self._verdict = None
        self.update()

    def okCount(self) -> int:
        return self._okCount

    def setOkCount(self, count: int):
        self._okCount = max(0, int(count))
        self.update()

    def ngCount(self) -> int:
        return self._ngCount

    def setNgCount(self, count: int):
        self._ngCount = max(0, int(count))
        self.update()

    def total(self) -> int:
        return self._okCount + self._ngCount

    def yieldRate(self) -> float:
        total = self.total()
        return 0.0 if total <= 0 else self._okCount / total

    def increment(self, ok: bool = True):
        """记一次判定，同时更新大判定块"""
        self._verdict = "ok" if ok else "ng"
        if ok:
            self._okCount += 1
        else:
            self._ngCount += 1
        self.update()

    def reset(self):
        self._verdict = None
        self._okCount = 0
        self._ngCount = 0
        self.update()

    def isBlinking(self) -> bool:
        return self._blinking

    def setBlinking(self, on: bool):
        """NG 时整块闪烁（默认只闪 NG）"""
        self._blinking = bool(on)
        if self._blinking:
            self._timer.start()
        else:
            self._timer.stop()
            self._blinkOn = True
        self.update()

    def texts(self):
        return self._okText, self._ngText

    def setTexts(self, ok: str, ng: str):
        self._okText = ok or "OK"
        self._ngText = ng or "NG"
        self.update()

    # ------------------------------------------------------------ 内部
    def _onBlink(self):
        self._blinkOn = not self._blinkOn
        self.update()

    def _verdictColor(self) -> QColor:
        if self._verdict == "ok":
            return stateColor("ok")
        if self._verdict == "ng":
            return stateColor("error")
        return QColor("#8a8a8a")

    def _verdictText(self) -> str:
        if self._verdict == "ok":
            return self._okText
        if self._verdict == "ng":
            return self._ngText
        return "待判定"

    def _blockRect(self) -> QRectF:
        fm = QFontMetrics(self.font())
        headH = fm.height() + 6 if self._title else 2.0
        footH = fm.height() + 6
        return QRectF(4, headH, max(40.0, self.width() - 8),
                      max(30.0, self.height() - headH - footH))

    # ------------------------------------------------------------ 尺寸
    def sizeHint(self):
        fm = QFontMetrics(self.font())
        return QSize(max(200, fm.horizontalAdvance(self._title) + 60), fm.height() * 4 + 70)

    def minimumSizeHint(self):
        fm = QFontMetrics(self.font())
        return QSize(fm.horizontalAdvance(self._title) + 40, fm.height() * 3 + 50)

    # ------------------------------------------------------------ 绘制
    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        fm = QFontMetrics(self.font())

        # 标题
        if self._title:
            painter.setFont(self.font())
            painter.setPen(subTextColor())
            painter.drawText(QRectF(4, 0, self.width() - 8, fm.height() + 4),
                             Qt.AlignLeft | Qt.AlignVCenter, self._title)

        block = self._blockRect()
        color = self._verdictColor()
        alpha = 255
        if self._blinking and self._verdict == "ng" and not self._blinkOn:
            alpha = 70

        # 判定块
        painter.setPen(Qt.NoPen)
        painter.setBrush(withAlpha(color, 46 if self._verdict else 26))
        painter.drawRoundedRect(block, 8, 8)
        painter.setPen(drawPen(withAlpha(color, alpha), 2.0))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(block, 8, 8)

        # 大字
        text = self._verdictText()
        size = max(14.0, min(block.height() * 0.55, block.width() * 0.28))
        font = self.font()
        font.setPointSizeF(size)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(withAlpha(color, alpha))
        painter.drawText(block, Qt.AlignCenter, text)

        # 底部计数：OK / NG / 良率（三列等分，宽度不够时整体缩字号）
        total = self.total()
        rate = self.yieldRate()
        parts = [
            f"{self._okText} {self._okCount}",
            f"{self._ngText} {self._ngCount}",
            f"良率 {formatValue(rate * 100.0, 1)}%",
        ]
        footTop = block.bottom() + 4
        cellW = max(30.0, (self.width() - 8) / 3)
        font = self.font()
        size = font.pointSizeF() if font.pointSizeF() > 0 else 9.0
        metrics = QFontMetrics(font)
        widest = max(metrics.horizontalAdvance(part) for part in parts)
        if widest + 6 > cellW:
            size = max(6.5, size * cellW / (widest + 6))
            font.setPointSizeF(size)
            metrics = QFontMetrics(font)
        painter.setFont(font)
        for index, part in enumerate(parts):
            color = textColor() if index < 2 else subTextColor()
            if index == 0 and total:
                color = stateColor("ok")
            elif index == 1 and total and self._ngCount:
                color = stateColor("error")
            painter.setPen(color)
            painter.drawText(QRectF(4 + index * cellW, footTop, cellW, metrics.height() + 4),
                             Qt.AlignCenter, part)
