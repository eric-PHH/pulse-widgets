"""Card containers — a framed surface with an optional click and header row."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget

from ..core.paint import draw_text, elided, with_alpha
from ..theme.tokens import FontSpec
from .base import ControlWidget, blend

TITLE_FONT = FontSpec(12, 600)
HEADER_HEIGHT = 46
PADDING = 14


class CardWidget(ControlWidget):
    """Rounded surface that hosts other widgets.

    Put children into ``body`` (a ``QVBoxLayout``) or hand one widget to
    :meth:`add_widget`. ``clicked`` fires when the whole card is clickable.
    """

    clicked = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        radius: float | None = None,
        shadow: bool = True,
        padding: int = PADDING,
    ) -> None:
        super().__init__(parent)
        self._radius = self.tokens.shape.radius_card if radius is None else float(radius)
        self._shadow = bool(shadow)
        self._click_enabled = False

        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(padding, padding, padding, padding)
        self.body.setSpacing(self.tokens.shape.spacing_m)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    # -- API ------------------------------------------------------------
    def content_layout(self) -> QVBoxLayout:
        return self.body

    def add_widget(self, widget: QWidget) -> None:
        self.body.addWidget(widget)

    def set_content(self, widget: QWidget) -> None:
        """Replace everything inside the card with one widget."""
        while self.body.count():
            item = self.body.takeAt(0)
            child = item.widget()
            if child is not None:
                child.setParent(None)
        self.body.addWidget(widget)

    def getBorderRadius(self) -> float:  # noqa: N802 - pulseui naming
        return self._radius

    def setBorderRadius(self, radius: float) -> None:  # noqa: N802
        self._radius = float(radius)
        self.update()

    def isClickEnabled(self) -> bool:  # noqa: N802
        return self._click_enabled

    def setClickEnabled(self, enabled: bool) -> None:  # noqa: N802
        self._click_enabled = bool(enabled)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(
            Qt.CursorShape.PointingHandCursor if enabled else Qt.CursorShape.ArrowCursor
        )
        self.update()

    def isShadowEnabled(self) -> bool:  # noqa: N802
        return self._shadow

    def setShadowEnabled(self, enabled: bool) -> None:  # noqa: N802
        self._shadow = bool(enabled)
        self.update()

    # -- painting --------------------------------------------------------
    def sizeHint(self) -> QSize:  # noqa: N802
        hint = self.body.sizeHint()
        return QSize(max(200, hint.width()), max(96, hint.height()))

    def _card_rect(self) -> QRectF:
        return QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)

    def _surface(self) -> QColor:
        palette = self.tokens.palette
        card = QColor(palette.card)
        if not self._click_enabled or not self.isEnabled():
            return card
        if self.is_pressed():
            return blend(card, QColor(palette.surface), 0.6)
        if self.is_hovered():
            return blend(card, QColor(palette.surface), 0.3)
        return card

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        radius = self._radius
        if self._shadow:
            shadow = QColor(self.tokens.palette.shadow)
            for dy, alpha in ((2, shadow.alpha()), (6, max(6, shadow.alpha() // 3))):
                layer = with_alpha(shadow, alpha)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(layer)
                painter.drawRoundedRect(rect.translated(0, dy), radius, radius)

        border = QColor(self.tokens.palette.border)
        painter.setPen(QPen(border, self.tokens.shape.border_width))
        painter.setBrush(self._surface())
        painter.drawRoundedRect(rect, radius, radius)

    # -- interaction ------------------------------------------------------
    def _on_clicked(self) -> None:
        if self._click_enabled:
            self.clicked.emit()


class SimpleCardWidget(CardWidget):
    """pulseui's plain card — same thing without the shadow."""

    def __init__(self, parent: QWidget | None = None, **kwargs) -> None:
        kwargs.setdefault("shadow", False)
        super().__init__(parent, **kwargs)


class HeaderCardWidget(CardWidget):
    """Card with a title row and a divider above the body."""

    def __init__(
        self,
        title: str = "",
        parent: QWidget | None = None,
        *,
        radius: float | None = None,
        shadow: bool = True,
        padding: int = PADDING,
    ) -> None:
        super().__init__(parent, radius=radius, shadow=shadow, padding=padding)
        self._title = title
        self.body.setContentsMargins(padding, HEADER_HEIGHT + padding // 2, padding, padding)

    def title(self) -> str:
        return self._title

    def setTitle(self, title: str) -> None:  # noqa: N802
        self._title = title or ""
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        hint = self.body.sizeHint()
        return QSize(max(240, hint.width()), max(120, hint.height() + HEADER_HEIGHT))

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        super().paint_control(painter, rect)
        palette = self.tokens.palette
        font = self.font(TITLE_FONT)
        title_rect = QRectF(
            rect.left() + PADDING,
            rect.top(),
            max(0.0, rect.width() - PADDING * 2),
            HEADER_HEIGHT,
        )
        draw_text(
            painter,
            title_rect,
            elided(self._title, font, title_rect.width()),
            font,
            QColor(palette.text),
        )
        painter.setPen(QPen(QColor(palette.border), self.tokens.shape.border_width))
        y = rect.top() + HEADER_HEIGHT + 0.5
        painter.drawLine(
            QRectF(rect.left() + PADDING, y, max(0.0, rect.width() - PADDING * 2), 0).topLeft(),
            QRectF(rect.right() - PADDING, y, 0, 0).topLeft(),
        )


__all__ = ["CardWidget", "HeaderCardWidget", "SimpleCardWidget"]
