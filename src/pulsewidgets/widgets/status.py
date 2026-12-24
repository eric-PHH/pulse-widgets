from __future__ import annotations

import contextlib
import math
import time

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..core.paint import draw_text, font_for, level_color, with_alpha
from ..theme.manager import ThemeManager

_STATES = ("ok", "info", "warning", "error", "offline")
_LEVELS = ("info", "success", "warning", "error", "offline", "normal")


class StatusLamp(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._state = "ok"
        self._text = ""
        self._compact = False
        self._pulse = True
        self._manager = ThemeManager.instance()
        self._manager.themeChanged.connect(self._on_theme)
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self.update)

    def set_state(self, state: str) -> None:
        self._state = state if state in _STATES else "offline"
        if self._state in ("warning", "error") and self._pulse:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def set_text(self, text: str) -> None:
        self._text = str(text)
        self.updateGeometry()
        self.update()

    def set_compact(self, compact: bool) -> None:
        self._compact = bool(compact)
        self.updateGeometry()
        self.update()

    def set_pulse(self, pulse: bool) -> None:
        self._pulse = bool(pulse)
        if self._state in ("warning", "error") and self._pulse:
            self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        if self._compact:
            return QSize(26, 24)
        tokens = self._manager.tokens
        metrics = QFontMetricsF(font_for(tokens, tokens.typography.body))
        return QSize(int(28 + metrics.horizontalAdvance(self._text) + 12), 24)

    def _on_theme(self, tokens) -> None:
        self.updateGeometry()
        self.update()

    def _state_color(self) -> QColor:
        return level_color(
            self._manager.tokens,
            {"ok": "success"}.get(self._state, self._state),
        )

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        tokens = self._manager.tokens
        color = self._state_color()
        strength = 1.0
        if self._timer.isActive():
            phase = (time.monotonic() % 1.2) / 1.2
            strength = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(2 * math.pi * phase))
        center = QPointF(12.0, self.height() / 2.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(with_alpha(color, int(30 * strength)))
        painter.drawEllipse(center, 9.0, 9.0)
        painter.setBrush(with_alpha(color, int(70 * strength)))
        painter.drawEllipse(center, 7.0, 7.0)
        painter.setBrush(with_alpha(color, int(255 * strength)))
        painter.drawEllipse(center, 5.0, 5.0)
        if not self._compact and self._text:
            draw_text(
                painter,
                QRectF(26.0, 0.0, max(0.0, self.width() - 26.0), float(self.height())),
                self._text,
                font_for(tokens, tokens.typography.body),
                QColor(tokens.palette.text),
            )

    def closeEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            self._manager.themeChanged.disconnect(self._on_theme)
        self._timer.stop()
        super().closeEvent(event)


class AlarmBadge(QWidget):
    acknowledged = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._count = 0
        self._level = "error"
        self._blink = True
        self._show_normal = True
        self._blink_on = True
        self._manager = ThemeManager.instance()
        self._manager.themeChanged.connect(self._on_theme)
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._toggle_blink)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    @property
    def count(self) -> int:
        return self._count

    def set_count(self, count: int) -> None:
        self._count = max(0, int(count))
        self._sync_visibility()
        self._sync_blink()
        self.updateGeometry()
        self.update()

    def set_level(self, level: str) -> None:
        self._level = level if level in _LEVELS else "error"
        self._sync_blink()
        self.update()

    def set_blink(self, blink: bool) -> None:
        self._blink = bool(blink)
        self._sync_blink()
        self.update()

    def set_show_normal(self, show: bool) -> None:
        self._show_normal = bool(show)
        self._sync_visibility()
        self.updateGeometry()
        self.update()

    def _sync_visibility(self) -> None:
        visible = not (self._count <= 0 and not self._show_normal)
        if not visible:
            self.setVisible(False)
            self._timer.stop()
            self._blink_on = True
        elif self.parent() is not None or self.isVisible():
            # Never pop an unparented badge onto the desktop just to show "正常";
            # when embedded, let the parent's show() map it with the layout.
            self.setVisible(True)

    def showEvent(self, event) -> None:  # noqa: N802
        self._sync_blink()
        super().showEvent(event)

    def _sync_blink(self) -> None:
        active = self._blink and self._level == "error" and self._count > 0 and self.isVisible()
        if active and not self._timer.isActive():
            self._timer.start()
        elif not active:
            self._timer.stop()
            self._blink_on = True

    def _toggle_blink(self) -> None:
        self._blink_on = not self._blink_on
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        tokens = self._manager.tokens
        metrics = QFontMetricsF(font_for(tokens, tokens.typography.caption))
        text = str(self._count) if self._count > 0 else "正常"
        return QSize(max(40, int(metrics.horizontalAdvance(text) + 24)), 24)

    def _on_theme(self, tokens) -> None:
        self.updateGeometry()
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        tokens = self._manager.tokens
        color = level_color(tokens, "success" if self._count <= 0 else self._level)
        alpha = 255 if self._blink_on else 90
        body = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(with_alpha(color, int(110 * alpha / 255)), 1.0))
        painter.setBrush(with_alpha(color, int(32 * alpha / 255)))
        painter.drawRoundedRect(body, body.height() / 2.0, body.height() / 2.0)
        font = QFont(font_for(tokens, tokens.typography.caption))
        font.setWeight(QFont.Weight.DemiBold)
        text = str(self._count) if self._count > 0 else "正常"
        text_color = QColor(color)
        text_color.setAlpha(alpha)
        draw_text(painter, body, text, font, text_color, Qt.AlignmentFlag.AlignCenter)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        ):
            self.acknowledged.emit()
        super().mouseReleaseEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            self._manager.themeChanged.disconnect(self._on_theme)
        self._timer.stop()
        super().closeEvent(event)


__all__ = ["AlarmBadge", "StatusLamp"]
