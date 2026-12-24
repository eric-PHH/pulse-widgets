"""The accent colour the operating system is currently using.

Windows keeps its accent in the registry and updates it live when the user
picks a new one in Settings; DWM exposes the colorisation colour through an
API. Both are read here, in that order of preference, and anything that fails
returns ``None`` rather than raising — a caller can always fall back to the
palette default.

Only ``ctypes`` and ``winreg`` are used, and ``winreg`` is imported lazily so
this module stays importable on macOS and Linux.
"""

from __future__ import annotations

import sys

from PySide6.QtGui import QColor

IS_WINDOWS = sys.platform == "win32"

# Where the Settings app writes the accent the user picked.
_EXPLORER_ACCENT_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Accent"
_EXPLORER_ACCENT_VALUE = "AccentColorMenu"

# Where DWM mirrors it, including the "pick accent from wallpaper" case.
_DWM_ACCENT_KEY = r"Software\Microsoft\Windows\DWM"
_DWM_ACCENT_VALUE = "AccentColor"


def _abgr_to_color(value: int) -> QColor:
    """Decode a registry accent DWORD.

    Explorer and DWM store it as ``0xAABBGGRR``. The alpha byte is usually a
    leftover from the original blend (``0xC4``), so it is dropped: an accent
    is only ever used as an opaque tint.
    """
    return QColor(value & 0xFF, (value >> 8) & 0xFF, (value >> 16) & 0xFF)


def _argb_to_color(value: int) -> QColor:
    """Decode the ``0xAARRGGBB`` word returned by ``DwmGetColorizationColor``."""
    return QColor((value >> 16) & 0xFF, (value >> 8) & 0xFF, value & 0xFF)


def _read_registry_accent(key_path: str, value_name: str) -> QColor | None:
    try:
        import winreg
    except ImportError:  # pragma: no cover - not Windows
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
            raw, kind = winreg.QueryValueEx(key, value_name)
    except OSError:
        return None
    if kind != winreg.REG_DWORD or not isinstance(raw, int):
        return None
    return _abgr_to_color(raw)


def _read_colorization_color() -> QColor | None:
    """``DwmGetColorizationColor`` — last resort, and an ARGB word."""
    if not IS_WINDOWS:
        return None
    try:
        import ctypes
        from ctypes import wintypes

        color = ctypes.c_ulong(0)
        opaque_blend = wintypes.BOOL(0)
        result = ctypes.windll.dwmapi.DwmGetColorizationColor(  # type: ignore[attr-defined]
            ctypes.byref(color), ctypes.byref(opaque_blend)
        )
    except Exception:
        return None
    if result != 0 or not color.value:
        return None
    return _argb_to_color(color.value)


def system_accent() -> QColor | None:
    """The system accent colour, or ``None`` when it cannot be determined.

    Prefers the registry because that is exactly what Settings writes and what
    Explorer paints; falls back to DWM's colorisation colour, then gives up.
    """
    if not IS_WINDOWS:
        return None
    for key_path, value_name in (
        (_EXPLORER_ACCENT_KEY, _EXPLORER_ACCENT_VALUE),
        (_DWM_ACCENT_KEY, _DWM_ACCENT_VALUE),
    ):
        color = _read_registry_accent(key_path, value_name)
        if color is not None and color.isValid():
            return color
    color = _read_colorization_color()
    if color is not None and color.isValid():
        return color
    return None


def system_accent_hex() -> str | None:
    """`system_accent()` as a ``#rrggbb`` string."""
    color = system_accent()
    return color.name() if color is not None else None
