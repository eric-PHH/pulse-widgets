"""Buttons and tags — text, kind, hover/press states, all painted by hand."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QIcon, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..core.paint import draw_text, with_alpha
from ..theme.tokens import FontSpec
from .base import ControlWidget

BUTTON_FONT = FontSpec(10, 600)
TAG_FONT = FontSpec(9, 500)

KINDS = ("primary", "secondary", "subtle", "danger")
TAG_KINDS = ("info", "success", "warning", "error", "neutral")


class Button(ControlWidget):
    """A push button with four visual kinds.

    ``primary`` fills with the accent colour, ``secondary`` is outlined,
    ``subtle`` is borderless, ``danger`` fills with the error colour.
    """

    clicked = Signal()

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        kind: str = "secondary",
        icon: QIcon | None = None,
        minimum_width: int = 0,
    ) -> None:
        super().__init__(parent)
        self._text = text
        self._kind = "secondary"
        self._icon = icon
        self._minimum_width = minimum_width
        self._height = 32
        self.set_kind(kind)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    # -- properties -----------------------------------------------------
    def setText(self, text: str) -> None:  # noqa: N802 - Qt naming
        self._text = text or ""
        self.updateGeometry()
        self.update()

    def text(self) -> str:
        return self._text

    def set_kind(self, kind: str) -> None:
        if kind not in KINDS:
            raise ValueError(f"unknown button kind: {kind!r}")
        self._kind = kind
        self.update()

    def kind(self) -> str:
        return self._kind

    def set_icon(self, icon: QIcon | None) -> None:
        self._icon = icon
        self.update()

    def setIcon(self, icon: QIcon | None) -> None:  # noqa: N802 - pulseui naming
        self.set_icon(icon)

    def icon(self) -> QIcon | None:
        return self._icon

    def set_minimum_width(self, width: int) -> None:
        self._minimum_width = width
        self.updateGeometry()

    # -- geometry -------------------------------------------------------
    def sizeHint(self) -> QSize:  # noqa: N802
        metrics = QFontMetricsF(self.font(BUTTON_FONT))
        padding = 34 if self._icon is not None else 28
        width = metrics.horizontalAdvance(self._text) + padding
        if self._icon is not None:
            width += 20
        return QSize(int(max(width, self._minimum_width, 72)), self._height)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    # -- painting -------------------------------------------------------
    def _colors(self) -> tuple[QColor, QColor, QColor]:
        palette = self.tokens.palette
        accent = QColor(palette.accent)
        if self._kind == "primary":
            fill = accent
            border = accent
            text = QColor("#FFFFFF")
            if self.is_hovered():
                fill = QColor(palette.accent_hover)
            if self.is_pressed():
                fill = QColor(palette.accent_pressed)
        elif self._kind == "danger":
            danger = QColor(palette.error)
            fill = danger
            border = danger
            text = QColor("#FFFFFF")
            if self.is_hovered():
                fill = danger.lighter(112)
            if self.is_pressed():
                fill = danger.darker(112)
        elif self._kind == "subtle":
            fill = QColor(Qt.GlobalColor.transparent)
            border = QColor(Qt.GlobalColor.transparent)
            text = QColor(palette.accent)
            if self.is_hovered():
                fill = with_alpha(palette.text, 12)
            if self.is_pressed():
                fill = with_alpha(palette.text, 20)
        else:  # secondary
            fill = QColor(palette.card)
            border = QColor(palette.border)
            text = QColor(palette.text)
            if self.is_hovered():
                fill = QColor(palette.surface)
                border = with_alpha(palette.text, 40)
            if self.is_pressed():
                fill = with_alpha(palette.text, 16)
        if not self.isEnabled():
            text = QColor(palette.text_disabled)
            if self._kind in ("primary", "danger"):
                fill = with_alpha(fill.name(), 90)
            border = with_alpha(palette.text, 24)
        return fill, border, text

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        fill, border, text_color = self._colors()
        radius = self.tokens.shape.radius_control + 2
        painter.setPen(QPen(border, 1.0) if border.alpha() else Qt.PenStyle.NoPen)
        painter.setBrush(fill)
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)

        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(with_alpha(self.tokens.palette.accent, 140), 1.4))
            painter.drawRoundedRect(rect.adjusted(1.5, 1.5, -1.5, -1.5), radius, radius)

        left = 14.0
        if self._icon is not None:
            icon_size = 16
            pixmap = self._icon.pixmap(icon_size, icon_size)
            painter.drawPixmap(
                int(left),
                int(rect.center().y() - icon_size / 2),
                icon_size,
                icon_size,
                pixmap,
            )
            left += icon_size + 6

        content = rect.adjusted(left, 0, -10, 0)
        draw_text(
            painter,
            content,
            self._text,
            self.font(BUTTON_FONT),
            text_color,
            Qt.AlignmentFlag.AlignCenter,
        )

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def _on_clicked(self) -> None:
        self.clicked.emit()

    def click(self) -> None:
        """Programmatic click, mirrors ``QPushButton.click()``."""
        self.clicked.emit()


class Tag(ControlWidget):
    """A small pill used for states, counts or labels."""

    def __init__(self, text: str = "", parent: QWidget | None = None, *, kind: str = "neutral"):
        super().__init__(parent)
        self._text = text
        self._kind = "neutral"
        self.set_kind(kind)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedHeight(22)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def setText(self, text: str) -> None:  # noqa: N802
        self._text = text or ""
        self.updateGeometry()
        self.update()

    def text(self) -> str:
        return self._text

    def set_kind(self, kind: str) -> None:
        if kind not in TAG_KINDS:
            raise ValueError(f"unknown tag kind: {kind!r}")
        self._kind = kind
        self.update()

    def kind(self) -> str:
        return self._kind

    def _accent(self) -> QColor:
        palette = self.tokens.palette
        return QColor(
            {
                "info": palette.accent,
                "success": palette.success,
                "warning": palette.warning,
                "error": palette.error,
                "neutral": palette.text_secondary,
            }[self._kind]
        )

    def sizeHint(self) -> QSize:  # noqa: N802
        metrics = QFontMetricsF(self.font(TAG_FONT))
        return QSize(int(metrics.horizontalAdvance(self._text) + 34), 22)

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        accent = self._accent()
        fill = with_alpha(accent, 28)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill)
        radius = rect.height() / 2
        painter.drawRoundedRect(rect, radius, radius)

        painter.setBrush(accent)
        dot = 5.0
        painter.drawEllipse(
            QRectF(rect.left() + 8, rect.center().y() - dot / 2, dot, dot)
        )
        draw_text(
            painter,
            rect.adjusted(18, 0, -8, 0),
            self._text,
            self.font(TAG_FONT),
            accent,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )


class IconButton(Button):
    """Square icon-only button, used by toolbars."""

    def __init__(self, icon: QIcon | None = None, parent: QWidget | None = None, *, kind="subtle"):
        super().__init__("", parent, kind=kind, icon=icon)
        self._height = 32
        self.setFixedSize(32, 32)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(32, 32)

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        fill, border, _text = self._colors()
        radius = self.tokens.shape.radius_control + 2
        painter.setPen(QPen(border, 1.0) if border.alpha() else Qt.PenStyle.NoPen)
        painter.setBrush(fill)
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
        if self._icon is None:
            return
        size = 16
        pixmap = self._icon.pixmap(size, size)
        painter.drawPixmap(
            int(rect.center().x() - size / 2),
            int(rect.center().y() - size / 2),
            size,
            size,
            pixmap,
        )


def arrow_icon(direction: str, color: QColor) -> QIcon:  # pragma: no cover - helper
    """Tiny painted chevron, handy for combos and spin buttons."""
    from PySide6.QtGui import QPixmap

    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(QPen(color, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    path = QPainterPath()
    if direction == "down":
        path.moveTo(10, 13)
        path.lineTo(16, 19)
        path.lineTo(22, 13)
    else:
        path.moveTo(13, 10)
        path.lineTo(19, 16)
        path.lineTo(13, 22)
    painter.drawPath(path)
    painter.end()
    return QIcon(pixmap)


__all__ = ["Button", "IconButton", "Tag", "arrow_icon"]