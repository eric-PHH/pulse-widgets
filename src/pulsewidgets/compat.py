"""Names compatible with the PyQt5 sibling library ``pulseui``.

Every name here exists so that code written against ``pulseui`` (same author,
GPL-3.0-or-later, PyQt5) can be pointed at this package by changing the import
line — the same names are re-exported from the package root::

    from pulseui import PushButton, PrimaryPushButton, SwitchButton, setTheme
    from pulsewidgets import PushButton, PrimaryPushButton, SwitchButton, setTheme

Only the *names* are shared. The implementations stay independent (pure
QPainter, no QSS, no bundled icon resources) — see ``docs/compat.md`` for the
full mapping table and the list of intentional gaps.
"""

from __future__ import annotations

from enum import Enum

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor

from .controls import (
    Breadcrumb,
    Button,
    CardWidget,
    CheckBox,
    ComboBox,
    HeaderCardWidget,
    IconButton,
    InfoBadge,
    InfoBar,
    LineEdit,
    Menu,
    PasswordLineEdit,
    Pivot,
    PivotItem,
    ProgressBar,
    ProgressRing,
    RadioButton,
    SearchLineEdit,
    SegmentedWidget,
    SimpleCardWidget,
    Slider,
    Switch,
    TabView,
)
from .theme.manager import ThemeManager
from .window import FramelessWindow


class Theme(Enum):
    """pulseui's ``Theme`` — same member names *and* values (``"Light"`` etc.)."""

    LIGHT = "Light"
    DARK = "Dark"
    AUTO = "Auto"


_MEMBER_BY_NAME = {"light": Theme.LIGHT, "dark": Theme.DARK, "auto": Theme.AUTO}


def _resolve(value) -> str:
    name = (value.value if isinstance(value, Theme) else str(value)).lower()
    if name == "auto":
        ThemeManager.instance().follow_system()
        return ThemeManager.instance().tokens.name
    if name not in ("light", "dark"):
        raise ValueError(f"unknown theme: {value!r}")
    return name


def theme() -> Theme:
    """Current theme; ``AUTO`` is reported as the theme it resolved to."""
    return _MEMBER_BY_NAME[ThemeManager.instance().tokens.name]


def setTheme(value, save: bool = False, lazy: bool = False) -> None:
    """``setTheme(Theme.DARK)`` / ``setTheme("dark")`` / ``setTheme(Theme.AUTO)``.

    ``save`` and ``lazy`` keep pulseui's signature working; this package has no
    on-disk config, so both are accepted and ignored.
    """
    del save, lazy
    ThemeManager.instance().set_theme(_resolve(value))


def toggleTheme(save: bool = False, lazy: bool = False) -> None:
    del save, lazy
    ThemeManager.instance().toggle()


def isDarkTheme() -> bool:
    return ThemeManager.instance().tokens.name == "dark"


def themeColor() -> QColor:
    """pulseui ``themeColor()`` — the accent colour in use."""
    return QColor(ThemeManager.instance().tokens.palette.accent)


def setThemeColor(color, save: bool = False, lazy: bool = False) -> None:
    """pulseui ``setThemeColor(QColor | str)``; ``save`` / ``lazy`` are ignored."""
    del save, lazy
    ThemeManager.instance().set_accent(color)


# ---------------------------------------------------------------- buttons
class PushButton(Button):
    """pulseui ``PushButton`` — outlined, clickable."""

    def __init__(self, text: str = "", parent=None, icon=None) -> None:
        super().__init__(text, parent, kind="secondary")
        if icon is not None:
            self.set_icon(icon)


class PrimaryPushButton(PushButton):
    """pulseui ``PrimaryPushButton`` — accent filled."""

    def __init__(self, text: str = "", parent=None, icon=None) -> None:
        Button.__init__(self, text, parent, kind="primary")
        if icon is not None:
            self.set_icon(icon)


class TransparentPushButton(PushButton):
    """pulseui ``TransparentPushButton`` — borderless text button."""

    def __init__(self, text: str = "", parent=None, icon=None) -> None:
        Button.__init__(self, text, parent, kind="subtle")
        if icon is not None:
            self.set_icon(icon)


class ToolButton(IconButton):
    """pulseui ``ToolButton`` — icon only."""

    def __init__(self, icon=None, parent=None) -> None:
        super().__init__(icon, parent, kind="subtle")


class TransparentToolButton(ToolButton):
    """pulseui ``TransparentToolButton`` — same idea, no surface at all."""


class SwitchButton(Switch):
    """pulseui ``SwitchButton`` (Qt-style ``checkedChanged``)."""

    checkedChanged = Signal(bool)

    def __init__(self, parent=None, *, checked: bool = False) -> None:
        super().__init__("", parent, checked=checked)
        self.toggled.connect(self.checkedChanged)

    def toggleChecked(self) -> None:  # noqa: N802 - pulseui naming
        self.toggle()


class RadioButton_(RadioButton):
    """Placeholder kept out of ``__all__``; pulseui's ``RadioButton`` is ours."""


# ---------------------------------------------------------------- containers
class RoundMenu(Menu):
    """pulseui ``RoundMenu`` — same popup menu, different class name."""


class TabWidget(TabView):
    """pulseui ``TabWidget`` — same tab container, different class name."""


class BreadcrumbBar(Breadcrumb):
    """pulseui ``BreadcrumbBar`` — same breadcrumb, route-key API."""


class FramelessMainWindow(FramelessWindow):
    """pulseui ``FramelessMainWindow`` — frameless shell window."""


__all__ = [
    "BreadcrumbBar",
    "CardWidget",
    "ComboBox",
    "CheckBox",
    "FramelessMainWindow",
    "HeaderCardWidget",
    "InfoBadge",
    "InfoBar",
    "LineEdit",
    "PasswordLineEdit",
    "Pivot",
    "PivotItem",
    "PrimaryPushButton",
    "ProgressBar",
    "ProgressRing",
    "PushButton",
    "RadioButton",
    "RoundMenu",
    "SearchLineEdit",
    "SegmentedWidget",
    "SimpleCardWidget",
    "Slider",
    "SwitchButton",
    "TabWidget",
    "Theme",
    "ToolButton",
    "TransparentPushButton",
    "TransparentToolButton",
    "isDarkTheme",
    "setTheme",
    "setThemeColor",
    "theme",
    "themeColor",
    "toggleTheme",
]
