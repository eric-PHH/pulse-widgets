"""上位机主窗体骨架（PySide6 版）。

和 ``pulseui.scaffold`` 保持同一套签名，下游换包名就能平替::

    from pulseui import HostShell, PanelShell, ShellHeader, ShellFooter
    from pulsewidgets import HostShell, PanelShell, ShellHeader, ShellFooter

``HostShell`` 是"导航 + 页头 + 页面栈 + 状态条"的多页主窗体，适合总览 / 工位 / 参数分页的
产线软件；``PanelShell`` 是单页面板（页头 + 内容区 + 状态条），一个工位一个窗口时用。
两者共用 :class:`ShellHeader` / :class:`ShellFooter`。

两处有意差异（见 ``docs/compat.md``）：

* 图标：pulseui 那边可以传 ``'HOME'`` 这类 ``PulseIcon`` 名字，本包不打包图标资源，
  字符串图标会被忽略（也可以直接传 ``QIcon``）。
* 文本：本包没有 Label 控件族，壳内部用 ``QLabel`` 配主题字体，跟随主题切换。
"""

from __future__ import annotations

from PySide6.QtCore import QTime, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import isValid

from ..compat import PrimaryPushButton, PushButton, isDarkTheme
from ..controls.card import SimpleCardWidget
from ..controls.navigation import NavigationSidebar
from ..core.paint import font_for
from ..icons import icon as namedIcon
from ..theme.manager import ThemeManager
from ..widgets.industrial.base import LampState
from ..widgets.industrial.status_lamp import StatusLamp
from ..window.frameless import FramelessWindow

LIGHT_BACKGROUND = "#eef0f3"
DARK_BACKGROUND = "#1c1c1c"


def _state(value):
    """把 ``'run'`` / ``'ok'`` 这类字符串换成 :class:`LampState`；不认识的值直接报错。

    底层 ``asLampState`` 对未知值会静默回退到 ``OFF``，骨架不要这种行为——
    蓝图 / 配置里写错状态时应该立刻看到错误，而不是灯悄悄不亮。
    """
    if isinstance(value, LampState):
        return value
    if isinstance(value, str):
        try:
            return LampState(value.strip().lower())
        except ValueError:
            pass
    raise ValueError(f"unknown lamp state: {value!r}")


def _icon(value, color=None):
    """图标：``QIcon`` 原样返回；``'HOME'`` 这类字符串走内置矢量图标工厂。"""
    if isinstance(value, QIcon):
        return value
    if isinstance(value, str) and value.strip():
        return namedIcon(value, color=color)
    return None


def _label(text: str, role: str = "body", secondary: bool = False, parent=None) -> QLabel:
    """壳内部文本标签：字号取主题 typography，随主题切换自动重设。"""
    label = QLabel(text, parent)
    label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def apply(tokens=None):
        if not isValid(label):
            return
        tokens = tokens or ThemeManager.instance().tokens
        spec = getattr(tokens.typography, role, tokens.typography.body)
        label.setFont(font_for(tokens, spec))
        palette = label.palette()
        text_color = tokens.palette.text_secondary if secondary else tokens.palette.text
        palette.setColor(QPalette.ColorRole.WindowText, QColor(text_color))
        label.setPalette(palette)

    apply()
    ThemeManager.instance().themeChanged.connect(apply)
    label._apply_theme = apply  # 留给测试/调试
    return label


class ShellHeader(SimpleCardWidget):
    """页头卡片：左边标题 + 副标题，右边状态灯和命令按钮。"""

    def __init__(self, title: str = "", subtitle: str = "", state=LampState.OFF, parent=None):
        super().__init__(parent)
        self.setBorderRadius(10)
        self.body.setContentsMargins(16, 10, 12, 10)
        self.body.setSpacing(10)

        self.hBoxLayout = QHBoxLayout()
        self.hBoxLayout.setContentsMargins(0, 0, 0, 0)
        self.hBoxLayout.setSpacing(10)
        self.body.addLayout(self.hBoxLayout)

        self.titleLabel = _label(title, "title", parent=self)
        self.subtitleLabel = _label(subtitle, "caption", secondary=True, parent=self)

        textLayout = QVBoxLayout()
        textLayout.setSpacing(2)
        textLayout.addWidget(self.titleLabel)
        textLayout.addWidget(self.subtitleLabel)
        self.subtitleLabel.setVisible(bool(subtitle))

        self.hBoxLayout.addLayout(textLayout)
        self.hBoxLayout.addStretch(1)

        self.stateLamp = StatusLamp("", _state(state), self, lampSize=10)
        self.hBoxLayout.addWidget(self.stateLamp)

        self.commandLayout = QHBoxLayout()
        self.commandLayout.setSpacing(8)
        self.hBoxLayout.addLayout(self.commandLayout)

        self._commands = []

    # -- 标题 -------------------------------------------------------------
    def setTitle(self, text: str) -> None:  # noqa: N802 - pulseui naming
        self.titleLabel.setText(text)

    def title(self) -> str:
        return self.titleLabel.text()

    def setSubtitle(self, text: str) -> None:  # noqa: N802
        self.subtitleLabel.setText(text)
        self.subtitleLabel.setVisible(bool(text))

    def subtitle(self) -> str:
        return self.subtitleLabel.text()

    # -- 状态 -------------------------------------------------------------
    def setState(self, state, text: str | None = None) -> None:  # noqa: N802
        self.stateLamp.setState(_state(state))
        if text is not None:
            self.stateLamp.setText(text)

    def state(self):
        return self.stateLamp.state()

    def setStateText(self, text: str) -> None:  # noqa: N802
        self.stateLamp.setText(text)

    # -- 命令 -------------------------------------------------------------
    def addCommand(self, text: str, slot=None, primary: bool = False,  # noqa: N802
                   icon=None, name: str = ""):
        button = PrimaryPushButton(text) if primary else PushButton(text)
        icon = _icon(icon)
        if icon is not None:
            button.setIcon(icon)
        if slot is not None:
            button.clicked.connect(slot)
        if name:
            button.setObjectName(name)
        self.commandLayout.addWidget(button)
        self._commands.append(button)
        return button

    def commands(self):
        return list(self._commands)

    def clearCommands(self) -> None:  # noqa: N802
        for button in self._commands:
            self.commandLayout.removeWidget(button)
            button.deleteLater()
        self._commands = []


class ShellFooter(QWidget):
    """底部状态条：左边一句话状态，右边版本 / 时间。"""

    def __init__(self, text: str = "", right: str = "", clock: bool = False, parent=None):
        super().__init__(parent)
        self.hBoxLayout = QHBoxLayout(self)
        self.hBoxLayout.setContentsMargins(6, 0, 8, 0)
        self.hBoxLayout.setSpacing(8)

        self.statusLabel = _label(text, "caption", secondary=True, parent=self)
        self.rightLabel = _label(right, "caption", secondary=True, parent=self)

        self.hBoxLayout.addWidget(self.statusLabel)
        self.hBoxLayout.addStretch(1)
        self.hBoxLayout.addWidget(self.rightLabel)

        self._timer = None
        self.setClockEnabled(clock)

    def setStatus(self, text: str) -> None:  # noqa: N802
        self.statusLabel.setText(text)

    def status(self) -> str:
        return self.statusLabel.text()

    def setRightText(self, text: str) -> None:  # noqa: N802
        self.rightLabel.setText(text)

    def setClockEnabled(self, on: bool) -> None:  # noqa: N802
        if on and self._timer is None:
            self._timer = QTimer(self)
            self._timer.setInterval(1000)
            self._timer.timeout.connect(self._tick)
            self._timer.start()
            self._tick()
        elif not on and self._timer is not None:
            self._timer.stop()
            self._timer = None

    def _tick(self) -> None:
        self.rightLabel.setText(QTime.currentTime().toString("HH:mm:ss"))


class _ShellMixin:
    """两个壳共用的小东西：控件登记表 + 状态 / 时钟转发。"""

    def _initShellParts(self, title: str, subtitle: str, state, footer: dict) -> None:
        self.registry = {}
        self.header = ShellHeader(title, subtitle, state)
        footer = dict(footer or {})
        self.footer = ShellFooter(
            footer.get("left", ""),
            footer.get("right", ""),
            clock=bool(footer.get("clock", False)),
        )

    def register(self, name: str, widget: QWidget):
        """按名字登记控件，蓝图构建与 ``widget()`` 都用它。"""
        if name:
            widget.setObjectName(name)
            self.registry[name] = widget
        return widget

    def widget(self, name: str):
        """按名字取控件；先查登记表，再退回 ``findChild``。"""
        if name in self.registry:
            return self.registry[name]
        found = self.findChild(QWidget, name)
        if found is not None:
            self.registry[name] = found
        return found

    def widgets(self) -> dict:
        return dict(self.registry)

    def addCommand(self, text: str, slot=None, primary: bool = False,  # noqa: N802
                   icon=None, name: str = ""):
        return self.header.addCommand(text, slot, primary, icon, name)

    def commands(self):
        return self.header.commands()

    def setSubtitle(self, text: str) -> None:  # noqa: N802
        self.header.setSubtitle(text)

    def setState(self, state, text: str | None = None) -> None:  # noqa: N802
        self.header.setState(state, text)

    def setStatus(self, text: str) -> None:  # noqa: N802
        self.footer.setStatus(text)

    def status(self) -> str:
        return self.footer.status()

    def setFooterRight(self, text: str) -> None:  # noqa: N802
        self.footer.setRightText(text)


class HostShell(_ShellMixin, FramelessWindow):
    """多页面上位机主窗体：导航 + 页头 + 页面栈 + 状态条。

    Parameters
    ----------
    title, subtitle:
        窗口标题与页头副标题。
    mica:
        是否启用系统云母背景。上位机一般要固定底色，默认关闭。

    Examples
    --------
    >>> host = HostShell('声学检测', '线体 A')
    >>> host.addCommand('开始采集', primary=True)
    >>> host.addPage('overview', QWidget(), '总览')
    >>> host.setStatus('就绪')
    """

    def __init__(self, title: str = "", subtitle: str = "", parent=None, mica: bool = False,
                 footer: dict | None = None, state=LampState.OFF):
        super().__init__(
            parent,
            backdrop="mica" if mica else "solid",
            title=title,
            subtitle=subtitle,
            min_size=(960, 640),
        )
        self._initShellParts(title, subtitle, state, footer)

        root = QWidget()
        self.set_content(root)

        self.rootLayout = QHBoxLayout(root)
        self.rootLayout.setContentsMargins(0, 0, 0, 0)
        self.rootLayout.setSpacing(0)

        self.nav = NavigationSidebar(root)
        self.nav.currentChanged.connect(self._onNavChanged)
        self.rootLayout.addWidget(self.nav)

        self.pageColumn = QWidget(root)
        column = QVBoxLayout(self.pageColumn)
        column.setContentsMargins(12, 8, 12, 8)
        column.setSpacing(10)
        column.addWidget(self.header)

        self.stack = QStackedWidget(self.pageColumn)
        self.stackedWidget = self.stack  # pulseui 的属性名，兼容用
        column.addWidget(self.stack, 1)
        column.addWidget(self.footer)

        self.rootLayout.addWidget(self.pageColumn, 1)

        self._routes = {}
        self._rows = {}

    # -- 页面 -------------------------------------------------------------
    def addPage(self, route: str, widget: QWidget, title: str = "",  # noqa: N802
                icon="HOME", position=None, transparent: bool = False):
        """挂一页到导航栏，返回导航项。

        ``position`` 与 ``transparent`` 是 pulseui 专有参数，这里接受并忽略。
        """
        widget.setObjectName(route)
        row = self.nav.add_item(title or route, _icon(icon), route)
        self.stack.addWidget(widget)
        self._routes[route] = widget
        self._rows[route] = row
        self.register(route, widget)
        if len(self._routes) == 1:
            self.nav.set_current_row(row)
        return self.nav.row(row)

    def goto(self, route: str) -> None:
        """切到某一页。"""
        if route not in self._routes:
            raise KeyError(f"unknown page: {route!r}")
        self.stack.setCurrentWidget(self._routes[route])
        self.nav.set_current_row(self._rows[route])

    def pages(self) -> list:
        return list(self._routes)

    def currentPage(self):  # noqa: N802
        return self.stack.currentWidget()

    def currentRoute(self) -> str | None:  # noqa: N802
        page = self.stack.currentWidget()
        for route, widget in self._routes.items():
            if widget is page:
                return route
        return None

    def _onNavChanged(self, row: int) -> None:
        route = self.nav.current_data()
        widget = self._routes.get(route)
        if widget is not None:
            self.stack.setCurrentWidget(widget)


class PanelShell(_ShellMixin, QWidget):
    """单页面板：页头 + 内容区 + 状态条，没有导航和系统标题栏。

    用作独立窗口时自己 ``setWindowTitle`` 并 ``resize``；也可以当普通控件嵌进别的界面。
    """

    def __init__(self, title: str = "", subtitle: str = "", parent=None,
                 footer: dict | None = None, state=LampState.OFF, margins: int = 0):
        super().__init__(parent)
        self._initShellParts(title, subtitle, state, footer)

        self.vBoxLayout = QVBoxLayout(self)
        self.vBoxLayout.setContentsMargins(margins, margins, margins, margins)
        self.vBoxLayout.setSpacing(10)
        self.vBoxLayout.addWidget(self.header)

        self.bodyLayout = QVBoxLayout()
        self.bodyLayout.setContentsMargins(0, 0, 0, 0)
        self.bodyLayout.setSpacing(8)
        self.vBoxLayout.addLayout(self.bodyLayout, 1)

        self.vBoxLayout.addWidget(self.footer)

        self._body = None

    def setBody(self, widget: QWidget):  # noqa: N802
        """设置内容区唯一的控件（通常是卡片网格的容器）。"""
        if self._body is not None:
            self.bodyLayout.removeWidget(self._body)
            self._body.deleteLater()
        self._body = widget
        self.bodyLayout.addWidget(widget, 1)
        return widget

    def body(self):
        return self._body

    def addRow(self, layout):  # noqa: N802
        """往内容区追加一行布局，想自己拼页面时用。"""
        self.bodyLayout.addLayout(layout)
        return layout

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(
            self.rect(),
            QColor(DARK_BACKGROUND) if isDarkTheme() else QColor(LIGHT_BACKGROUND),
        )
