"""Shared plumbing for the hand-drawn controls.

Every control follows the same rules: it reads colours from ``ThemeManager``,
keeps its own hover / press / focus state, and repaints on demand — no
stylesheets, so nothing leaks between widgets.
"""

from __future__ import annotations

import contextlib

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QWidget

from ..core.paint import font_for
from ..theme.manager import ThemeManager
from ..theme.tokens import FontSpec


class ControlWidget(QWidget):
    """Base class: theme subscription, interaction state, common helpers."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._manager = ThemeManager.instance()
        self._manager.themeChanged.connect(self._on_theme_changed)
        self._hover = False
        self._pressed = False
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setMouseTracking(True)

    # -- theme ----------------------------------------------------------
    @property
    def tokens(self):
        return self._manager.tokens

    def font(self, spec: FontSpec) -> QFont:
        return font_for(self.tokens, spec)

    def _on_theme_changed(self, _tokens) -> None:
        self.update()

    # -- interaction ----------------------------------------------------
    def is_hovered(self) -> bool:
        return self._hover and self.isEnabled()

    def is_pressed(self) -> bool:
        return self._pressed and self.isEnabled()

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
                self._on_clicked()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def _on_clicked(self) -> None:
        """Hook for subclasses."""

    # -- painting -------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        if self.width() <= 0 or self.height() <= 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.paint_control(painter, QRectF(self.rect()))
        painter.end()

    def paint_control(self, painter: QPainter, rect: QRectF) -> None:
        raise NotImplementedError

    # -- lifecycle ------------------------------------------------------
    def closeEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            self._manager.themeChanged.disconnect(self._on_theme_changed)
        super().closeEvent(event)


def blend(color: QColor, other: QColor, ratio: float) -> QColor:
    """Mix two colours; ``ratio`` 0 keeps ``color``, 1 returns ``other``."""
    ratio = max(0.0, min(1.0, ratio))
    return QColor(
        round(color.red() * (1 - ratio) + other.red() * ratio),
        round(color.green() * (1 - ratio) + other.green() * ratio),
        round(color.blue() * (1 - ratio) + other.blue() * ratio),
        round(color.alpha() * (1 - ratio) + other.alpha() * ratio),
    )


__all__ = ["ControlWidget", "blend"]