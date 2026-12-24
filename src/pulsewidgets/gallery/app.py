"""Application bootstrap for the gallery."""

from __future__ import annotations

import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from ..theme.manager import ThemeManager
from .window import GalleryWindow


def create_app(argv: list[str] | None = None) -> QApplication:
    """Return a QApplication configured with the theme's font stack."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(list(sys.argv if argv is None else argv))
    app.setApplicationName("Pulse Widgets Gallery")
    app.setOrganizationName("Pulse-Widgets")
    tokens = ThemeManager.instance().tokens
    font = QFont()
    font.setFamilies(list(tokens.typography.family))
    font.setPointSize(tokens.typography.body.size)
    app.setFont(font)
    return app


def main(argv: list[str] | None = None) -> int:
    app = create_app(argv)
    window = GalleryWindow()
    window.resize(1320, 860)
    window.show()
    return app.exec()