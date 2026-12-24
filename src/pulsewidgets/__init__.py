"""Pulse-Widgets: real-time data-visualization widgets for PySide6."""

from .controls import (
    Button,
    CheckBox,
    ControlWidget,
    IconButton,
    ProgressBar,
    ProgressRing,
    RadioButton,
    RadioGroup,
    Switch,
    Tag,
)
from .theme import ThemeManager
from .widgets import (
    AlarmBadge,
    ChartWidget,
    LiveBarChart,
    LiveLineChart,
    RadialGauge,
    Sparkline,
    StatCard,
    StatusLamp,
    Threshold,
    Zone,
)
from .window import FramelessWindow, TitleBar, TitleBarButton

__version__ = "0.1.0"

__all__ = [
    "AlarmBadge",
    "Button",
    "ChartWidget",
    "CheckBox",
    "ControlWidget",
    "FramelessWindow",
    "IconButton",
    "LiveBarChart",
    "LiveLineChart",
    "ProgressBar",
    "ProgressRing",
    "RadialGauge",
    "RadioButton",
    "RadioGroup",
    "Sparkline",
    "StatCard",
    "StatusLamp",
    "Switch",
    "Tag",
    "ThemeManager",
    "Threshold",
    "TitleBar",
    "TitleBarButton",
    "Zone",
    "__version__",
]
