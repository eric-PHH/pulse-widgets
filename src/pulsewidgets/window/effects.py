"""Thin, defensive wrappers around the Windows compositor APIs.

Everything here is best-effort: on Linux, macOS, or under the offscreen Qt
plugin every call is a no-op that returns ``False``. Nothing raises, so a
widget can call these unconditionally and stay portable.

Only ``ctypes`` is used — no pywin32, no extra dependency.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

from PySide6.QtGui import QColor, QGuiApplication

IS_WINDOWS = sys.platform == "win32"

# --- DwmSetWindowAttribute ---------------------------------------------------
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWA_CAPTION_COLOR = 35
DWMWA_TEXT_COLOR = 36
DWMWA_SYSTEMBACKDROP_TYPE = 38

DWMWCP_DEFAULT = 0
DWMWCP_DO_NOT_ROUND = 1
DWMWCP_ROUND = 2
DWMWCP_ROUND_SMALL = 3

DWMSBT_AUTO = 0
DWMSBT_NONE = 1
DWMSBT_MAINWINDOW = 2  # Mica
DWMSBT_TRANSIENTWINDOW = 3  # Acrylic
DWMSBT_TABBEDWINDOW = 4  # Mica Alt

DWMWA_COLOR_DEFAULT = 0xFFFFFFFF
DWMWA_COLOR_NONE = 0xFFFFFFFE

# --- SetWindowCompositionAttribute (Windows 10 acrylic fallback) -------------
ACCENT_DISABLED = 0
ACCENT_ENABLE_BLURBEHIND = 3
ACCENT_ENABLE_ACRYLICBLURBEHIND = 4

# --- window messages / styles ------------------------------------------------
GWL_STYLE = -16
WS_THICKFRAME = 0x00040000
WM_NCRBUTTONUP = 0x00A5
HTCAPTION = 2

WCA_ACCENT_POLICY = 19


class _AccentPolicy(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_uint),
        ("AnimationId", ctypes.c_int),
    ]


class _WindowCompositionAttributeData(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.c_void_p),
        ("SizeOfData", ctypes.c_size_t),
    ]


def _platform_is_native_windows() -> bool:
    if not IS_WINDOWS:
        return False
    try:
        return QGuiApplication.platformName() == "windows"
    except Exception:  # pragma: no cover - only before QApplication exists
        return False


def available() -> bool:
    """True when the compositor helpers can actually do something."""
    return _platform_is_native_windows()


def _user32():
    return ctypes.windll.user32  # type: ignore[attr-defined]


def _dwmapi():
    return ctypes.windll.dwmapi  # type: ignore[attr-defined]


def hwnd_of(window) -> int:
    """Return the native handle of a QWidget/QWindow, or 0."""
    try:
        handle = window.windowHandle() if hasattr(window, "windowHandle") else window
        if handle is None:
            return 0
        return int(handle.winId())
    except Exception:
        return 0


def _dwm_set(hwnd: int, attribute: int, value: int) -> bool:
    if not hwnd:
        return False
    try:
        data = ctypes.c_int(value)
        result = _dwmapi().DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            ctypes.c_uint(attribute),
            ctypes.byref(data),
            ctypes.sizeof(data),
        )
        return result == 0
    except Exception:
        return False


def color_ref(color: QColor) -> int:
    """COLORREF (0x00BBGGRR) for the DWM colour attributes."""
    return color.red() | (color.green() << 8) | (color.blue() << 16)


def add_thick_frame(hwnd: int, enabled: bool = True) -> bool:
    """Give the window a resize frame so the compositor draws a shadow.

    ``Qt.FramelessWindowHint`` strips ``WS_THICKFRAME``; without it Windows will
    neither resize from ``WM_NCHITTEST`` nor draw the drop shadow. The visible
    frame is cancelled again in ``WM_NCCALCSIZE``.
    """
    if not hwnd or not _platform_is_native_windows():
        return False
    try:
        user32 = _user32()
        getter = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
        setter = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
        style = getter(wintypes.HWND(hwnd), GWL_STYLE)
        new_style = style | WS_THICKFRAME if enabled else style & ~WS_THICKFRAME
        if new_style == style:
            return True
        setter(wintypes.HWND(hwnd), GWL_STYLE, new_style)
        # Ask DWM to recompute the frame so the shadow updates right away.
        swp_flags = 0x0020 | 0x0002 | 0x0001 | 0x0004  # FRAMECHANGED|NOMOVE|NOSIZE|NOZORDER
        user32.SetWindowPos(wintypes.HWND(hwnd), None, 0, 0, 0, 0, swp_flags)
        return True
    except Exception:
        return False


def set_dark_mode(hwnd: int, dark: bool) -> bool:
    """Dark title bar / dark system backdrop for the window."""
    return _dwm_set(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, 1 if dark else 0)


def set_corner_preference(hwnd: int, preference: int = DWMWCP_ROUND) -> bool:
    return _dwm_set(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, preference)


def set_border_color(hwnd: int, color: QColor | None = None) -> bool:
    """Windows 11 draws a 1 px accent border; ``None`` removes it."""
    value = DWMWA_COLOR_NONE if color is None else color_ref(color)
    return _dwm_set(hwnd, DWMWA_BORDER_COLOR, value)


def set_caption_colors(hwnd: int, back: QColor | None, text: QColor | None) -> None:
    if back is not None:
        _dwm_set(hwnd, DWMWA_CAPTION_COLOR, color_ref(back))
    if text is not None:
        _dwm_set(hwnd, DWMWA_TEXT_COLOR, color_ref(text))


def _accent_policy(hwnd: int, state: int, tint: QColor | None = None) -> bool:
    try:
        user32 = _user32()
        policy = _AccentPolicy()
        policy.AccentState = state
        policy.AccentFlags = 2  # draw the gradient over the whole window
        if tint is not None:
            policy.GradientColor = (
                (tint.alpha() << 24) | (tint.blue() << 16) | (tint.green() << 8) | tint.red()
            )
        data = _WindowCompositionAttributeData()
        data.Attribute = WCA_ACCENT_POLICY
        data.SizeOfData = ctypes.sizeof(policy)
        data.Data = ctypes.cast(ctypes.pointer(policy), ctypes.c_void_p)
        user32.SetWindowCompositionAttribute(wintypes.HWND(hwnd), ctypes.byref(data))
        return True
    except Exception:
        return False


def set_backdrop(hwnd: int, kind: str, tint: QColor | None = None) -> bool:
    """Apply a system backdrop.

    ``kind`` is one of ``solid``, ``mica``, ``mica_alt``, ``acrylic``. Returns
    ``False`` when the platform cannot do it, so callers can fall back to a
    painted background.
    """
    if not hwnd or not _platform_is_native_windows():
        return False
    if kind == "solid":
        ok = _dwm_set(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, DWMSBT_NONE)
        _accent_policy(hwnd, ACCENT_DISABLED)
        return ok

    table = {
        "mica": DWMSBT_MAINWINDOW,
        "mica_alt": DWMSBT_TABBEDWINDOW,
        "acrylic": DWMSBT_TRANSIENTWINDOW,
    }
    if kind not in table:
        raise ValueError(f"unknown backdrop: {kind!r}")

    if _dwm_set(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, table[kind]):
        return True
    # Windows 10 1803+: acrylic through the composition attribute.
    if kind in ("acrylic", "mica", "mica_alt"):
        return _accent_policy(hwnd, ACCENT_ENABLE_ACRYLICBLURBEHIND, tint)
    return False


def show_system_menu(hwnd: int, x: int, y: int) -> bool:
    """Right-click menu of the title bar, at screen coordinates."""
    if not hwnd or not _platform_is_native_windows():
        return False
    try:
        lparam = (int(y) & 0xFFFF) << 16 | (int(x) & 0xFFFF)
        _user32().SendMessageW(
            wintypes.HWND(hwnd), WM_NCRBUTTONUP, ctypes.c_size_t(HTCAPTION), lparam
        )
        return True
    except Exception:
        return False