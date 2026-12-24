"""industrial —— 工业控制类控件（自绘，无额外依赖）"""
from .bar_meter import BarMeter
from .base import STATE_COLORS, STATE_LABELS, IndustrialWidget, LampState, stateColor
from .dial_gauge import DialGauge
from .signal_tower import SignalTower
from .status_lamp import StatusLamp
from .tank_gauge import TankGauge
from .trend_chart import CHANNEL_COLORS, TrendChart

__all__ = [
    'LampState',
    'IndustrialWidget',
    'stateColor',
    'STATE_COLORS',
    'STATE_LABELS',
    'StatusLamp',
    'SignalTower',
    'DialGauge',
    'TankGauge',
    'BarMeter',
    'TrendChart',
    'CHANNEL_COLORS',
]
