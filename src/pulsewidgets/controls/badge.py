"""InfoBadge — a small count / status pill, optionally pinned to another widget."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QPainter
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..core.paint import draw_text, level_color
from ..theme.tokens import FontSpec
from .base import ControlWidget

BADGE_FONT = FontSpec(9, 600)
PAD_X = 6
MIN_SIZE = 18

LEVELS = ("info", "success", "warning", "error", "attension", "offline", "custom")
_POSITIONS = {
    "topright": Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight,
    "topleft": Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
    "bottomright": Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight,
    "bottomleft": Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft,
    "right": Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
    "left": Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
}
MARGIN = 4


class InfoBadge(ControlWidget):
    """Rounded pill showing a number or a short word.

    ``text=""`` renders a bare dot, which is what a "new item" marker needs.
    """

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        level: str = "info",
        color: str | QColor | None = None,
    ) -> None:
        super().__init__(parent)
        self._text = str(text)
        self._level = level if level in LEVELS else "info"
        self._color = QColor(color) if color is not None else None
        self._align = Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, False)
        self.setCursor(Qt.CursorShape.ArrowCursor)

    # -- API ------------------------------------------------------------
    def text(self) -> str:
        return self._text

    def setText(self, text) -> None:  # noqa: N802
        self._text = "" if text is None else str(text)
        self.updateGeometry()
        self.update()

    def level(self) -> str:
        return self._level

    def setLevel(self, level: str) -> None:  # noqa: N802
        self._level = level if level in LEVELS else "info"
        self.update()

    def setColor(self, color) -> None:  # noqa: N802
        self._color = None if color is None else QColor(color)
        self.update()

    def setCustomBackgroundColor(self, color, dark=None) -> None:  # noqa: N802
        """pulseui passes light/dark; this library follows the active theme."""
        self.setColor(color)

    def attach_to(self, target: QWidget, position: str = "topright") -> None:
        """Pin the badge into ``target``'s corner and keep it there on resize."""
        self.setParent(target)
        self._align = _POSITIONS.get(str(position).lower(), self._align)
        self._reposition()
        target.installEventFilter(self)
        self.show()

    def _reposition(self) -> None:
        target = self.parentWidget()
        if target is None:
            return
        hint = self.sizeHint()
        rect = target.rect()
        align = self._align
        if align & Qt.AlignmentFlag.AlignRight:
            x = rect.width() - hint.width() - MARGIN
        elif align & Qt.AlignmentFlag.AlignLeft:
            x = MARGIN
        else:
            x = (rect.width() - hint.width()) // 2
        if align & Qt.AlignmentFlag.AlignBottom:
            y = rect.height() - hint.height() - MARGIN
        elif align & Qt.AlignmentFlag.AlignTop:
            y = MARGIN
        else:
            y = (rect.height() - hint.height()) // 2
        self.move(max(0, x), max(0, y))

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if watched is self.parentWidget() and event.type() == QEvent.Type.Resize:
            self._reposition()
        return super().eventFilter(watched, event)

    # -- pulseui constructors --------------------------------------------
    @classmethod
    def make(
        cls,
        text: str = "",
        parent: QWidget | None = None,
        level: str = "info",
        target: QWidget | None = None,
        position: str = "topright",
    ) -> InfoBadge:
        badge = cls(text, parent, level=level)
        host = target if target is not None else parent
        if host is not None:
            badge.attach_to(host, position)
        return badge

    @classmethod
    def info(cls, text="", parent=None, target=None, position="topright"):  # noqa: N802
        return cls.make(text, parent, "info", target, position)

    @classmethod
    def success(cls, text="", parent=None, target=None, position="topright"):  # noqa: N802
        return cls.make(text, parent, "success", target, position)

    @classmethod
    def attension(cls, text="", parent=None, target=None, position="topright"):  # noqa: N802
        return cls.make(text, parent, "attension", target, position)

    @classmethod
    def warning(cls, text="", parent=None, target=None, position="topright"):  # noqa: N802
        return cls.make(text, parent, "warning", target, position)

    @classmethod
    def error(cls, text="", parent=None, target=None, position="topright"):  # noqa: N802
        return cls.make(text, parent, "error", target, position)

    @classmethod
    def custom(cls, text="", light="", dark="", parent=None, target=None,
               position="topright"):  # noqa: N802
        badge = cls(text, parent, level="custom", color=light)
        host = target if target is not None else parent
        if host is not None:
            badge.attach_to(host, position)
        return badge

    # -- painting --------------------------------------------------------
    def _fill(self) -> QColor:
        if self._level == "custom" and self._color is not None:
            return QColor(self._color)
        if self._level == "attension":
            return level_color(self.tokens, "warning")
        return level_color(self.tokens, self._level)

    def sizeHint(self) -> QSize:  # noqa: N802
        if not self._text:
            return QSize(MIN_SIZE, MIN_SIZE)
        metrics = QFontMetricsF(self.font(BADGE_FONT))
        width = metrics.horizontalAdvance(self._text) + PAD_X * 2
        return QSize(max(MIN_SIZE, int(round(width)) + 2), max(MIN_SIZE, metrics.height() + 6))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        color = self._fill()
        radius = rect.height() / 2
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(rect, radius, radius)
        if not self._text:
            return
        draw_text(
            painter,
            rect,
            self._text,
            self.font(BADGE_FONT),
            QColor("#FFFFFF"),
            Qt.AlignmentFlag.AlignCenter,
        )


__all__ = ["InfoBadge"]
