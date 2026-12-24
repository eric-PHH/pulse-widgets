from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor

from .dark import DARK
from .light import LIGHT
from .tokens import ThemeTokens


class ThemeManager(QObject):
    themeChanged = Signal(object)

    _instance: ThemeManager | None = None

    def __init__(self) -> None:
        super().__init__()
        self._base: ThemeTokens = LIGHT
        self._tokens: ThemeTokens = LIGHT
        self._accent: str | None = None

    @classmethod
    def instance(cls) -> ThemeManager:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @property
    def tokens(self) -> ThemeTokens:
        return self._tokens

    def set_theme(self, name: str) -> None:
        if name not in ("light", "dark"):
            raise ValueError(f"unknown theme: {name!r}")
        base = LIGHT if name == "light" else DARK
        if self._tokens.name == name and self._base is base:
            return
        self._base = base
        self._tokens = base.with_accent(self._accent) if self._accent else base
        self.themeChanged.emit(self._tokens)

    def toggle(self) -> None:
        self.set_theme("dark" if self._tokens.name == "light" else "light")

    def set_accent(self, color: str | QColor | None) -> None:
        if color is None:
            self._accent = None
        else:
            self._accent = color.name() if isinstance(color, QColor) else str(color)
        self._tokens = self._base.with_accent(self._accent) if self._accent else self._base
        self.themeChanged.emit(self._tokens)

    def follow_system_accent(self, enabled: bool = True) -> bool:
        """Take the accent colour from the OS.

        Returns ``True`` when a colour was applied, ``False`` when the platform
        does not expose one (macOS, Linux, offscreen Qt) or the lookup failed —
        in which case the current accent is left untouched.
        """
        if not enabled:
            return False
        from .system import system_accent

        color = system_accent()
        if color is None or not color.isValid():
            return False
        self.set_accent(color)
        return True

    def follow_system(self, enabled: bool = True) -> None:
        if not enabled:
            return
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QGuiApplication

        try:
            scheme = QGuiApplication.styleHints().colorScheme()
        except AttributeError:
            scheme = Qt.ColorScheme.Light
        self.set_theme("dark" if scheme == Qt.ColorScheme.Dark else "light")
