from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPalette, QPen

from ..theme.tokens import FontSpec, ThemeTokens

_WEIGHTS = {
    400: QFont.Weight.Normal,
    500: QFont.Weight.Medium,
    600: QFont.Weight.DemiBold,
    700: QFont.Weight.Bold,
}


@lru_cache(maxsize=64)
def _make_font(families: tuple[str, ...], size: int, weight: int) -> QFont:
    font = QFont()
    font.setFamilies(list(families))
    font.setPointSize(size)
    font.setWeight(_WEIGHTS.get(weight, QFont.Weight.Normal))
    return font


def font_for(tokens: ThemeTokens, spec: FontSpec) -> QFont:
    return _make_font(tokens.typography.family, spec.size, spec.weight)


def with_alpha(color: QColor | str, alpha: int) -> QColor:
    result = QColor(color) if not isinstance(color, QColor) else QColor(color)
    result.setAlpha(max(0, min(255, int(alpha))))
    return result


def draw_text(
    painter: QPainter,
    rect: QRectF,
    text: str,
    font: QFont,
    color: QColor,
    align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
) -> None:
    painter.save()
    painter.setFont(font)
    painter.setPen(color)
    painter.drawText(rect, align, text)
    painter.restore()


def elided(text: str, font: QFont, width: float) -> str:
    metrics = QFontMetricsF(font)
    return metrics.elidedText(text, Qt.TextElideMode.ElideRight, max(0.0, width))


def paint_card(
    painter: QPainter,
    rect: QRectF,
    tokens: ThemeTokens,
    radius: float | None = None,
    shadow: bool = True,
) -> None:
    radius = tokens.shape.radius_card if radius is None else radius
    if shadow:
        shadow_color = QColor(tokens.palette.shadow)
        for dy, alpha in ((2, shadow_color.alpha()), (6, max(6, shadow_color.alpha() // 3))):
            color = QColor(shadow_color)
            color.setAlpha(alpha)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(rect.translated(0, dy), radius, radius)
    painter.setBrush(QColor(tokens.palette.card))
    painter.setPen(QPen(QColor(tokens.palette.border), tokens.shape.border_width))
    painter.drawRoundedRect(rect, radius, radius)


def level_color(tokens: ThemeTokens, level: str) -> QColor:
    palette = tokens.palette
    return QColor(
        {
            "success": palette.success,
            "warning": palette.warning,
            "error": palette.error,
            "info": palette.accent,
            "offline": palette.text_disabled,
            "normal": palette.accent,
        }.get(level, palette.accent)
    )


def qpalette_for(tokens: ThemeTokens) -> QPalette:
    """A QPalette matching the tokens, for plain Qt children (labels, edits).

    Without this, a QLabel inside a light-themed window keeps the system
    palette — on a dark desktop that means white text on a light background.
    """
    palette = tokens.palette
    result = QPalette()
    window = QColor(palette.bg)
    text = QColor(palette.text)
    surface = QColor(palette.card)
    accent = QColor(palette.accent)
    result.setColor(QPalette.ColorRole.Window, window)
    result.setColor(QPalette.ColorRole.WindowText, text)
    result.setColor(QPalette.ColorRole.Base, surface)
    result.setColor(QPalette.ColorRole.AlternateBase, QColor(palette.surface))
    result.setColor(QPalette.ColorRole.Text, text)
    result.setColor(QPalette.ColorRole.PlaceholderText, QColor(palette.text_secondary))
    result.setColor(QPalette.ColorRole.Button, window)
    result.setColor(QPalette.ColorRole.ButtonText, text)
    result.setColor(QPalette.ColorRole.ToolTipBase, surface)
    result.setColor(QPalette.ColorRole.ToolTipText, text)
    result.setColor(QPalette.ColorRole.Highlight, accent)
    result.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    result.setColor(QPalette.ColorRole.Link, accent)
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        result.setColor(
            QPalette.ColorGroup.Disabled, role, QColor(palette.text_disabled)
        )
    return result
