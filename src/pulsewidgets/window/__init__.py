"""Window shell: frameless main window, title bar, Windows backdrop helpers."""

from .effects import available as effects_available
from .frameless import FramelessWindow, hit_test_point
from .titlebar import TitleBar, TitleBarButton

__all__ = [
    "FramelessWindow",
    "TitleBar",
    "TitleBarButton",
    "effects_available",
    "hit_test_point",
]