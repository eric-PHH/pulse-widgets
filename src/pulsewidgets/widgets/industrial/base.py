"""工业控件共用的取色与绘制工具。

约束：
  * 全部 QPainter 自绘，不引入额外依赖、不新增资源文件
  * 语义色沿用信息条那套（info/success/warning/critical），light/dark 各一套
  * 对外只暴露 setter，风格与 pulseui 其它控件保持一致
"""
import contextlib
import math
from enum import Enum

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPen
from PySide6.QtWidgets import QWidget

from ...core.paint import font_for
from ...theme.manager import ThemeManager


def isDarkTheme() -> bool:
    """Whether the shared theme manager is currently in dark mode."""
    return ThemeManager.instance().tokens.name == "dark"


def themeColor() -> str:
    """Current accent colour as a hex string."""
    return ThemeManager.instance().tokens.palette.accent


def applyBodyFont(widget: QWidget) -> None:
    """Give a widget the theme body font (family + size from tokens)."""
    tokens = ThemeManager.instance().tokens
    widget.setFont(font_for(tokens, tokens.typography.body))


class LampState(Enum):
    """ 状态灯语义

    OFF      熄灭
    IDLE     待机（灰）
    RUN      运行中（蓝）
    OK       正常（绿）
    WARNING  告警（琥珀）
    ERROR    故障（红）
    """
    OFF = 'off'
    IDLE = 'idle'
    RUN = 'run'
    OK = 'ok'
    WARNING = 'warning'
    ERROR = 'error'

    def color(self) -> QColor:
        """ 当前主题下的状态色 """
        light, dark = STATE_COLORS[self.value]
        return QColor(dark if isDarkTheme() else light)

    def label(self) -> str:
        """ 中文默认文案 """
        return STATE_LABELS[self.value]


STATE_COLORS = {
    'off': ('#b4b4b4', '#4f4f4f'),
    'idle': ('#8a8a8a', '#8a8a8a'),
    'run': ('#1f6fd0', '#8ab8f0'),
    'ok': ('#1f7a3d', '#7ddc9a'),
    'warning': ('#a35d00', '#ffc46b'),
    'error': ('#b02a1f', '#ff8f85'),
}

STATE_LABELS = {
    'off': '灭',
    'idle': '待机',
    'run': '运行',
    'ok': '正常',
    'warning': '告警',
    'error': '故障',
}


def asLampState(state) -> LampState:
    """ 把字符串或枚举统一成 LampState """
    if isinstance(state, LampState):
        return state
    try:
        return LampState(str(state).lower())
    except ValueError:
        return LampState.OFF


def stateColor(state) -> QColor:
    """ 状态对应的主题色 """
    return asLampState(state).color()


def withAlpha(color: QColor, alpha: int) -> QColor:
    """ 复制一份并替换 alpha（0-255） """
    c = QColor(color)
    c.setAlpha(max(0, min(255, int(alpha))))
    return c


def mix(color: QColor, other: QColor, ratio: float) -> QColor:
    """ 线性混色，ratio 为 other 的占比 """
    r = max(0.0, min(1.0, ratio))
    return QColor(
        round(color.red() * (1 - r) + other.red() * r),
        round(color.green() * (1 - r) + other.green() * r),
        round(color.blue() * (1 - r) + other.blue() * r),
        round(color.alpha() * (1 - r) + other.alpha() * r),
    )


def textColor() -> QColor:
    return QColor('#ededed' if isDarkTheme() else '#1c1c1c')


def subTextColor() -> QColor:
    return QColor('#a6a6a6' if isDarkTheme() else '#616161')


def trackColor() -> QColor:
    """ 轨道 / 空槽底色 """
    return QColor(255, 255, 255, 30) if isDarkTheme() else QColor(0, 0, 0, 26)


def borderColor() -> QColor:
    """ 描边、分隔线 """
    return QColor(255, 255, 255, 34) if isDarkTheme() else QColor(0, 0, 0, 30)


def surfaceColor() -> QColor:
    """ 卡片底（半透明，能叠在任意背景上） """
    return QColor(43, 43, 43, 236) if isDarkTheme() else QColor(255, 255, 255, 236)


def gridColor() -> QColor:
    """ 网格线 """
    return QColor(255, 255, 255, 20) if isDarkTheme() else QColor(0, 0, 0, 18)


def accentColor() -> QColor:
    """ 主色（跟随 setThemeColor） """
    return QColor(themeColor())


def paintFont(base: QFont, size: float = None, bold: bool = False) -> QFont:
    """ 基于控件字体派生一个绘制用字体 """
    f = QFont(base)
    if size is not None:
        f.setPointSizeF(max(1.0, float(size)))
    f.setBold(bold)
    return f


def drawPen(color: QColor, width: float = 1.0, roundCap: bool = False,
            dash: bool = False) -> QPen:
    """ 常用画笔 """
    pen = QPen(color, width)
    pen.setCapStyle(Qt.RoundCap if roundCap else Qt.FlatCap)
    pen.setJoinStyle(Qt.RoundJoin)
    if dash:
        pen.setStyle(Qt.DashLine)
    return pen


def polarPoint(center: QPointF, radius: float, degree: float) -> QPointF:
    """ Qt 角度（0 度在 3 点钟方向，逆时针为正）转坐标 """
    rad = math.radians(degree)
    return QPointF(center.x() + radius * math.cos(rad),
                   center.y() - radius * math.sin(rad))


def niceStep(span: float, targetTicks: int = 4) -> float:
    """ 取一个好看的刻度步长（1/2/2.5/5 × 10^n） """
    if span <= 0:
        return 1.0
    raw = span / max(1, targetTicks)
    exp = math.floor(math.log10(raw)) if raw > 0 else 0
    base = raw / (10 ** exp)
    for candidate in (1.0, 2.0, 2.5, 5.0, 10.0):
        if base <= candidate:
            return candidate * (10 ** exp)
    return 10.0 * (10 ** exp)


def formatValue(value: float, decimals: int = 0) -> str:
    """ 数值格式化（去掉多余的 0） """
    if decimals <= 0:
        return f'{round(value):d}'
    return ('%.' + str(decimals) + 'f') % value


class IndustrialWidget(QWidget):
    """ 工业控件基类：统一字体与最小尺寸策略 """

    def __init__(self, parent=None):
        super().__init__(parent)
        applyBodyFont(self)
        ThemeManager.instance().themeChanged.connect(self._on_theme)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

    def _on_theme(self, _tokens) -> None:
        applyBodyFont(self)
        self.update()

    def closeEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            ThemeManager.instance().themeChanged.disconnect(self._on_theme)
        super().closeEvent(event)

    def _fontsize(self, base: float, ratio: float = 1.0) -> float:
        return max(7.0, base * ratio)
