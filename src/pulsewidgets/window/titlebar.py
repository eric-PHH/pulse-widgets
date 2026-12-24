"""Self-drawn title bar for :class:`FramelessWindow`.

The bar is a plain ``QWidget`` painted with the active theme tokens, so it
matches the widgets below it in both light and dark mode. Its buttons are not
``QPushButton``s: three 46 px wide hit areas drawn by hand look the same as the
rest of the library and never inherit a stylesheet.
"""

from __future__ import annotations

import contextlib

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QWidget

from ..core.paint import draw_text, elided, font_for, with_alpha
from ..theme.manager import ThemeManager
from ..theme.tokens import FontSpec

TITLE_FONT = FontSpec(10, 600)
SUBTITLE_FONT = FontSpec(9, 400)

BUTTON_WIDTH = 46
ICON_SIZE = 18


class TitleBarButton(QWidget):
    """One of the three caption buttons, drawn with the accent-aware theme."""

    clicked = Signal()

    def __init__(self, role: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        if role not in ("minimize", "maximize", "close"):
            raise ValueError(f"unknown title bar role: {role!r}")
        self.role = role
        self._hover = False
        self._pressed = False
        self._maximized = False
        self._manager = ThemeManager.instance()
        self._manager.themeChanged.connect(self._on_theme)
        self.setFixedWidth(BUTTON_WIDTH)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setMouseTracking(True)
        self.setToolTip(
            {"minimize": "最小化", "maximize": "最大化", "close": "关闭"}[role]
        )

    # -- state ----------------------------------------------------------
    def set_maximized(self, maximized: bool) -> None:
        if self._maximized != maximized:
            self._maximized = maximized
            if self.role == "maximize":
                self.setToolTip("还原" if maximized else "最大化")
            self.update()

    def _on_theme(self, _tokens) -> None:
        self.update()

    @property
    def tokens(self):
        return self._manager.tokens

    # -- painting -------------------------------------------------------
    def _background_color(self) -> QColor | None:
        palette = self.tokens.palette
        if self._pressed:
            if self.role == "close":
                return QColor(palette.error).darker(115)
            return with_alpha(palette.text, 24)
        if self._hover:
            if self.role == "close":
                return QColor(palette.error)
            return with_alpha(palette.text, 14)
        return None

    def _glyph_color(self) -> QColor:
        if self._hover and self.role == "close":
            return QColor("#FFFFFF")
        return QColor(self.tokens.palette.text)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        background = self._background_color()
        if background is not None:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(background)
            painter.drawRect(self.rect())

        pen = QPen(self._glyph_color(), 1.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        center = self.rect().center()
        cx, cy = center.x() + 0.5, center.y() + 0.5
        half = 5.0

        if self.role == "minimize":
            painter.drawLine(int(cx - half), int(cy), int(cx + half), int(cy))
        elif self.role == "close":
            painter.drawLine(int(cx - half), int(cy - half), int(cx + half), int(cy + half))
            painter.drawLine(int(cx - half), int(cy + half), int(cx + half), int(cy - half))
        elif self._maximized:
            # restore: two offset squares
            offset = 2.0
            painter.drawRect(QRectF(cx - half - offset, cy - half, 8.0, 8.0))
            path = QPainterPath()
            path.moveTo(cx - half + offset, cy - half + offset)
            path.lineTo(cx - half + offset, cy + half - offset)
            path.lineTo(cx + half, cy + half - offset)
            painter.drawPath(path)
            left_x = int(cx - half + offset)
            painter.drawLine(
                left_x, int(cy - half + offset), int(cx + half), int(cy - half + offset)
            )
        else:
            painter.drawRect(QRectF(cx - half, cy - half, half * 2, half * 2))

    # -- mouse ----------------------------------------------------------
    def enterEvent(self, event) -> None:  # noqa: N802
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover = False
        self._pressed = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self.update()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self._pressed:
            self._pressed = False
            self.update()
            if self.rect().contains(event.position().toPoint()):
                self.clicked.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            self._manager.themeChanged.disconnect(self._on_theme)
        super().closeEvent(event)


class TitleBar(QWidget):
    """Icon + title + subtitle on the left, caption buttons on the right."""

    minimizeRequested = Signal()
    maximizeRequested = Signal()
    closeRequested = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        height: int = 40,
        show_subtitle: bool = True,
        show_buttons: bool = True,
    ) -> None:
        super().__init__(parent)
        self._manager = ThemeManager.instance()
        self._manager.themeChanged.connect(self._on_theme)
        self._title = ""
        self._subtitle = ""
        self._icon: QPixmap | None = None
        self._maximized = False
        self._opaque = True
        self.setFixedHeight(height)
        self.setMouseTracking(True)

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 0, 0, 0)
        row.setSpacing(8)
        row.addStretch(1)

        self.minimize_button: TitleBarButton | None = None
        self.maximize_button: TitleBarButton | None = None
        self.close_button: TitleBarButton | None = None
        if show_buttons:
            self.minimize_button = TitleBarButton("minimize", self)
            self.maximize_button = TitleBarButton("maximize", self)
            self.close_button = TitleBarButton("close", self)
            for button in (self.minimize_button, self.maximize_button, self.close_button):
                button.setFixedHeight(height)
                row.addWidget(button)
            self.minimize_button.clicked.connect(self.minimizeRequested)
            self.maximize_button.clicked.connect(self.maximizeRequested)
            self.close_button.clicked.connect(self.closeRequested)

        self._show_subtitle = show_subtitle
        self._button_width = BUTTON_WIDTH if show_buttons else 0

    # -- content --------------------------------------------------------
    def set_title(self, text: str) -> None:
        self._title = text or ""
        self.update()

    def set_subtitle(self, text: str) -> None:
        self._subtitle = text or ""
        self.update()

    def set_icon(self, icon: QIcon | QPixmap | str | None) -> None:
        if icon is None:
            self._icon = None
        elif isinstance(icon, QPixmap):
            self._icon = icon
        elif isinstance(icon, str):
            self._icon = QPixmap(icon)
        else:
            self._icon = icon.pixmap(ICON_SIZE, ICON_SIZE)
        if self._icon is not None and not self._icon.isNull():
            self._icon = self._icon.scaled(
                ICON_SIZE,
                ICON_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        else:
            self._icon = None
        self.update()

    def set_opaque(self, opaque: bool) -> None:
        """Opaque bars paint the window background; translucent ones don't."""
        self._opaque = opaque
        self.update()

    def set_maximized(self, maximized: bool) -> None:
        self._maximized = maximized
        if self.maximize_button is not None:
            self.maximize_button.set_maximized(maximized)
        self.update()

    @property
    def tokens(self):
        return self._manager.tokens

    def _on_theme(self, _tokens) -> None:
        self.update()

    # -- geometry helpers -----------------------------------------------
    def text_width(self) -> int:
        width = self.width() - 12 - ICON_SIZE - 12 - self._button_width
        if self._icon is None:
            width += ICON_SIZE + 8
        return max(0, width)

    def region_at(self, point: QPoint) -> str | None:
        """Classify a title bar point: ``button``, ``caption`` or ``None``."""
        if not self.rect().contains(point):
            return None
        for button in (self.minimize_button, self.maximize_button, self.close_button):
            if button is not None and button.geometry().contains(point):
                return "button"
        return "caption"

    def maximize_button_rect(self) -> QRect:
        if self.maximize_button is None:
            return QRect()
        return QRect(self.maximize_button.mapTo(self, QPoint(0, 0)), self.maximize_button.size())

    # -- painting -------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        tokens = self.tokens
        palette = tokens.palette
        if self._opaque:
            painter.fillRect(self.rect(), QColor(palette.bg))

        painter.setPen(QPen(QColor(palette.border), 1.0))
        painter.drawLine(0, self.height() - 1, self.width(), self.height() - 1)

        left = 12
        center_y = (self.height() - 1) / 2
        if self._icon is not None:
            painter.drawPixmap(
                left, int(center_y - ICON_SIZE / 2), ICON_SIZE, ICON_SIZE, self._icon
            )
            left += ICON_SIZE + 10

        available = self.width() - left - self._button_width - 10
        title_font: QFont = font_for(tokens, TITLE_FONT)
        subtitle_font: QFont = font_for(tokens, SUBTITLE_FONT)
        if self._show_subtitle and self._subtitle:
            text = elided(self._title, title_font, available)
            draw_text(
                painter,
                QRectF(left, center_y - 16, available, 18),
                text,
                title_font,
                QColor(palette.text),
            )
            draw_text(
                painter,
                QRectF(left, center_y + 2, available, 14),
                elided(self._subtitle, subtitle_font, available),
                subtitle_font,
                QColor(palette.text_secondary),
            )
        else:
            draw_text(
                painter,
                QRectF(left, 0, available, self.height() - 1),
                elided(self._title, title_font, available),
                title_font,
                QColor(palette.text),
            )

    def closeEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            self._manager.themeChanged.disconnect(self._on_theme)
        super().closeEvent(event)


__all__ = ["BUTTON_WIDTH", "TitleBar", "TitleBarButton"]