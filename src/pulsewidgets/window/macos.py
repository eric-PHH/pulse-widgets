"""macOS window backdrops, through ``NSVisualEffectView``.

Qt gives a translucent frameless window with nothing behind it, which on macOS
just looks like a black hole. The platform's own answer is an
``NSVisualEffectView`` inserted *below* the Qt content view, so the desktop
shows through blurred instead of not at all.

This module is optional: it needs ``pyobjc-framework-Cocoa``
(``pip install pulse-widgets[mac]``). Without it — and on every non-cocoa
platform — :func:`available` is ``False`` and :func:`set_backdrop` returns
``False`` so the caller falls back to a painted solid background.

The AppKit constants below are plain integers on purpose: the mapping from a
Pulse backdrop name to a material stays importable and testable on any OS.
"""

from __future__ import annotations

import contextlib
import sys

IS_MACOS = sys.platform == "darwin"

# NSVisualEffectMaterial — chosen to match the Windows backdrops as closely as
# the platform allows.
NS_VISUAL_EFFECT_MATERIAL = {
    "mica": 21,  # UnderWindowBackground — the closest thing to Mica
    "mica_alt": 7,  # Sidebar
    "acrylic": 6,  # Popover
}

NS_VISUAL_EFFECT_BLENDING_MODE_BEHIND_WINDOW = 0
NS_VISUAL_EFFECT_STATE_ACTIVE = 1

NS_VIEW_WIDTH_SIZABLE = 2
NS_VIEW_HEIGHT_SIZABLE = 16
NS_WINDOW_BELOW = -1

_EFFECT_ATTR = "_pulse_mac_effect"


def material_for(kind: str) -> int:
    """Map a Pulse backdrop name to an ``NSVisualEffectMaterial``."""
    try:
        return NS_VISUAL_EFFECT_MATERIAL[kind]
    except KeyError:
        raise ValueError(f"no macOS material for backdrop: {kind!r}") from None


def _appkit():
    """``AppKit`` module, or ``None`` when pyobjc is not installed."""
    try:
        import AppKit
    except Exception:
        return None
    return AppKit


def available() -> bool:
    """True when this process can actually add a native effect view."""
    if not IS_MACOS:
        return False
    try:
        from PySide6.QtGui import QGuiApplication

        if QGuiApplication.platformName() != "cocoa":
            return False
    except Exception:
        return False
    return _appkit() is not None


def _ns_view(window):
    """The window's ``NSView``, wrapped for pyobjc."""
    import objc

    return objc.objc_object(c_void_p=int(window.winId()))


def _effect_view(window):
    return getattr(window, _EFFECT_ATTR, None)


def _create_effect_view(window, AppKit):
    """Insert a fresh effect view below the Qt content view and keep it alive."""
    ns_view = _ns_view(window)
    ns_window = ns_view.window()
    if ns_window is None:
        return None
    content = ns_window.contentView()
    if content is None:
        return None

    effect = AppKit.NSVisualEffectView.new()
    effect.setFrame_(content.bounds())
    effect.setAutoresizingMask_(NS_VIEW_WIDTH_SIZABLE | NS_VIEW_HEIGHT_SIZABLE)
    content.addSubview_positioned_relativeTo_(effect, NS_WINDOW_BELOW, ns_view)
    # Parked on the window so it is not garbage collected while on screen.
    setattr(window, _EFFECT_ATTR, effect)
    return effect


def set_appearance(window, dark: bool) -> bool:
    """Match the native window appearance to the Pulse theme."""
    AppKit = _appkit()
    if AppKit is None:
        return False
    try:
        ns_window = _ns_view(window).window()
        if ns_window is None:
            return False
        name = "NSAppearanceNameDarkAqua" if dark else "NSAppearanceNameAqua"
        appearance = AppKit.NSAppearance.appearanceNamed_(name)
        if appearance is None:
            return False
        ns_window.setAppearance_(appearance)
        return True
    except Exception:
        return False


def set_backdrop(window, kind: str, dark: bool = False, tint=None) -> bool:
    """Apply a backdrop material; ``kind`` is ``mica``, ``mica_alt``, ``acrylic``.

    ``tint`` is accepted for signature parity with the Windows helper and is
    ignored — AppKit takes no tint colour.
    """
    if kind not in NS_VISUAL_EFFECT_MATERIAL:
        raise ValueError(f"unknown backdrop: {kind!r}")
    AppKit = _appkit()
    if AppKit is None:
        return False
    try:
        effect = _effect_view(window) or _create_effect_view(window, AppKit)
        if effect is None:
            return False
        effect.setMaterial_(material_for(kind))
        effect.setBlendingMode_(NS_VISUAL_EFFECT_BLENDING_MODE_BEHIND_WINDOW)
        effect.setState_(NS_VISUAL_EFFECT_STATE_ACTIVE)
    except Exception:
        return False
    set_appearance(window, dark)
    return True


def clear(window) -> None:
    """Remove the effect view, restoring a plain translucent window."""
    effect = _effect_view(window)
    if effect is None:
        return
    with contextlib.suppress(Exception):
        effect.removeFromSuperview()
    with contextlib.suppress(Exception):
        delattr(window, _EFFECT_ATTR)
