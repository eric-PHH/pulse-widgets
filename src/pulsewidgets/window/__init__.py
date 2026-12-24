"""Window shell: frameless main window, title bar, platform backdrop helpers."""

from .effects import available as effects_available
from .frameless import FramelessWindow, hit_test_point
from .macos import available as macos_available
from .titlebar import TitleBar, TitleBarButton

__all__ = [
    "FramelessWindow",
    "TitleBar",
    "TitleBarButton",
    "effects_available",
    "hit_test_point",
    "macos_available",
]