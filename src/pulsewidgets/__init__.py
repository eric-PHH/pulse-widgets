"""Pulse-Widgets: real-time data-visualization widgets for PySide6."""

from .controls import (
    Button,
    CheckBox,
    ComboBox,
    ComboItem,
    ControlWidget,
    IconButton,
    ProgressBar,
    ProgressRing,
    RadioButton,
    RadioGroup,
    Switch,
    Tag,
)
from .theme import ThemeManager, system_accent, system_accent_hex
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
    "ComboBox",
    "ComboItem",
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
    "system_accent",
    "system_accent_hex",
]
