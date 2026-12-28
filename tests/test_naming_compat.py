"""The package root must carry pulseui's spellings — that is what makes the two
libraries interchangeable by changing nothing but the package name."""

from __future__ import annotations

import types

import pulsewidgets
from pulsewidgets import Theme

# Names a pulseui call site is allowed to use straight off the package root.
PULSEUI_ROOT_NAMES = [
    "BreadcrumbBar",
    "FramelessMainWindow",
    "PrimaryPushButton",
    "PushButton",
    "RoundMenu",
    "SwitchButton",
    "TabWidget",
    "Theme",
    "ToolButton",
    "TransparentPushButton",
    "TransparentToolButton",
    "isDarkTheme",
    "setTheme",
    "setThemeColor",
    "themeColor",
    "toggleTheme",
]


def test_every_pulseui_spelling_is_on_the_root():
    missing = [name for name in PULSEUI_ROOT_NAMES if not hasattr(pulsewidgets, name)]
    assert missing == []


def test_theme_members_keep_pulseui_values():
    # pulseui/core/config.py: LIGHT = "Light", DARK = "Dark", AUTO = "Auto"
    assert Theme.LIGHT.value == "Light"
    assert Theme.DARK.value == "Dark"
    assert Theme.AUTO.value == "Auto"


def test_theme_name_is_still_the_submodule():
    # `pulseui.theme` is a module, so `pulsewidgets.theme` must stay one too.
    assert isinstance(pulsewidgets.theme, types.ModuleType)


def test_set_theme_accepts_pulseui_keyword_arguments():
    from pulsewidgets.compat import theme as current_theme
    from pulsewidgets.theme.manager import ThemeManager

    original = ThemeManager.instance().tokens.name
    pulsewidgets.setTheme(Theme.DARK, save=True, lazy=False)
    assert pulsewidgets.isDarkTheme() is True
    assert current_theme() is Theme.DARK
    pulsewidgets.toggleTheme(save=False, lazy=True)
    assert pulsewidgets.isDarkTheme() is False
    ThemeManager.instance().set_theme(original)


def test_theme_color_round_trip():
    from PySide6.QtGui import QColor

    from pulsewidgets.theme.manager import ThemeManager

    original_accent = ThemeManager.instance().tokens.palette.accent

    pulsewidgets.setThemeColor("#009FAA", save=False)
    assert pulsewidgets.themeColor().name().lower() == "#009faa"

    ThemeManager.instance().set_accent(original_accent)
    assert QColor(pulsewidgets.themeColor()).name().lower() == original_accent.lower()
