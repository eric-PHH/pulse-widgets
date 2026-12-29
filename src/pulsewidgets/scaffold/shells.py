"""另外五种主窗体结构（PySide6 版）。

和 ``pulseui.scaffold.shells`` 保持同一套签名，下游换包名就能平替::

    from pulseui import MenuShell, ToolBarShell, DockShell, StudioShell, TrayShell
    from pulsewidgets import MenuShell, ToolBarShell, DockShell, StudioShell, TrayShell

五种壳各解决一类窗口形态：

============  ==========================================  =========================
MenuShell     顶部菜单（文件 / 视图 / 帮助）+ 分页内容        传统桌面上位机、需要菜单项
ToolBarShell  顶部图标工具栏，右端还能挂下拉框 / 搜索框        图标动作多、操作要一眼看到
DockShell     中央标签页 + 左右上下可拖动停靠面板             多面板工作台、VS / Qt Creator
StudioShell   左侧工具箱 + 选项条 + 画布 + 右侧面板列         编辑器、波形标注、剪辑
TrayShell     托盘图标 + 托盘菜单 + 可隐藏主窗                常驻后台的小工具
============  ==========================================  =========================

与 ``pulseui`` 的两处有意差异（见 ``docs/compat.md``）：

* 图标：本包不打包 ``PulseIcon`` 资源，``'PLAY'`` 这种字符串会被忽略，请直接传 ``QIcon``；
* 文本控件：本包没有 Label 控件族，壳内部用 ``QLabel`` 配主题字体。
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPalette
from PySide6.QtWidgets import (
    QDockWidget,
    QHBoxLayout,
    QMainWindow,
    QMenu,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QSystemTrayIcon,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..compat import isDarkTheme
from ..controls.card import SimpleCardWidget
from ..theme.manager import ThemeManager
from ..widgets.industrial.base import LampState
from .shell import (  # noqa: F401 - 私有基类按同包约定复用
    DARK_BACKGROUND,
    LIGHT_BACKGROUND,
    ShellFooter,
    ShellHeader,
    _icon,
    _label,
    _ShellMixin,
    _state,
)

_DOCK_AREAS = {
    "left": Qt.DockWidgetArea.LeftDockWidgetArea,
    "right": Qt.DockWidgetArea.RightDockWidgetArea,
    "top": Qt.DockWidgetArea.TopDockWidgetArea,
    "bottom": Qt.DockWidgetArea.BottomDockWidgetArea,
}


def _paint(surface: QWidget) -> QWidget:
    """给中央容器刷上壳底色（不跟系统壁纸 / 云母走）。"""
    color = DARK_BACKGROUND if isDarkTheme() else LIGHT_BACKGROUND
    palette = surface.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor(color))
    surface.setAutoFillBackground(True)
    surface.setPalette(palette)
    return surface


class _ShellWindow(_ShellMixin, QMainWindow):
    """五个壳的公共骨架：页头 + 内容列 + 状态条。"""

    def _initWindow(self, title: str, subtitle: str, footer: dict, state,
                    defaultSize=(1100, 720), isTray: bool = False):
        self.setWindowTitle(title)
        self._initShellParts(title, subtitle, state, footer)
        surface = _paint(QWidget(self))
        self.setCentralWidget(surface)
        self.column = QVBoxLayout(surface)
        self.column.setContentsMargins(12, 8, 12, 8)
        self.column.setSpacing(10)
        self.column.addWidget(self.header)
        if not isTray:
            self.resize(*defaultSize)
        return surface


# --------------------------------------------------------------------------- 菜单栏
class MenuShell(_ShellWindow):
    """带菜单栏的主窗体：菜单 + 页头 + 页面栈 + 状态条。

    Examples
    --------
    >>> shell = MenuShell('声学检测', '线体 A')
    >>> shell.addMenuAction('文件', '退出', on_quit, shortcut='Ctrl+Q')
    """

    def __init__(self, title: str = "", subtitle: str = "", parent=None,
                 footer: dict | None = None, state=LampState.OFF):
        super().__init__(parent)
        self._initWindow(title, subtitle, footer, state, defaultSize=(1100, 720))

        self.stack = QStackedWidget()
        self.stackedWidget = self.stack
        self.column.addWidget(self.stack, 1)
        self.column.addWidget(self.footer)

        self._routes: dict = {}
        self._menus: dict = {}
        self.menuBar()                     # 让菜单栏在窗口里立住

    def addMenu(self, title: str):  # noqa: N802
        menu = self.menuBar().addMenu(title)
        self._menus[title] = menu
        return menu

    def menu(self, title: str):
        if title not in self._menus:
            raise KeyError(f"unknown menu: {title!r}")
        return self._menus[title]

    def menus(self) -> dict:
        return dict(self._menus)

    def addMenuAction(self, menu, text: str, slot=None, shortcut: str = "",  # noqa: N802
                      checkable: bool = False, separator: bool = False, name: str = ""):
        target = self.menu(menu) if isinstance(menu, str) else menu
        if separator:
            target.addSeparator()
            return None
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(shortcut)
        action.setCheckable(bool(checkable))
        if slot is not None:
            action.triggered.connect(slot)
        target.addAction(action)
        if name:
            self.register(name, action)
        return action

    def addPage(self, route: str, widget: QWidget, title: str = "", icon=None, **kwargs):  # noqa: N802
        widget.setObjectName(route)
        self._routes[route] = widget
        self.stack.addWidget(widget)
        self.register(route, widget)
        return widget

    def goto(self, route: str) -> None:
        if route not in self._routes:
            raise KeyError(f"unknown page: {route!r}")
        self.stack.setCurrentWidget(self._routes[route])

    def pages(self) -> list:
        return list(self._routes)


# --------------------------------------------------------------------------- 工具栏
TOOLBAR_ICON_COLOR = "#FFFFFF"   # 工具条固定深色条（与 pulseui 一致），图标固定画白
TOOLBAR_QSS = """
QToolBar { background: #1c1c1c; border: none; padding: 3px 6px; spacing: 2px; }
QToolBar::separator { background: rgba(255, 255, 255, 0.18); width: 1px; margin: 4px 8px; }
QToolButton { padding: 4px; border-radius: 4px; background: transparent; }
QToolButton:hover { background: rgba(255, 255, 255, 0.16); }
QToolButton:checked { background: rgba(41, 241, 255, 0.30); }
QToolButton:pressed { background: rgba(255, 255, 255, 0.26); }
"""


class ToolBarShell(_ShellWindow):
    """顶部图标工具栏 + 页头 + 页面栈：图标动作多、要常年一眼看到时用。

    右端（``pushRight=True``）专放通道下拉 / 搜索框 / 在线灯。
    """

    def __init__(self, title: str = "", subtitle: str = "", parent=None,
                 footer: dict | None = None, state=LampState.OFF, iconSize: int = 18):
        super().__init__(parent)
        self._initWindow(title, subtitle, footer, state, defaultSize=(1100, 720))

        self.toolBar = QToolBar(self)
        self.toolBar.setMovable(False)
        self.toolBar.setFloatable(False)
        self.toolBar.setIconSize(QSize(int(iconSize), int(iconSize)))
        self.toolBar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.toolBar.setStyleSheet(TOOLBAR_QSS)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.toolBar)

        self._actions: list = []
        self._widgets: list = []
        self._spacer = None

        self.stack = QStackedWidget()
        self.stackedWidget = self.stack
        self.column.addWidget(self.stack, 1)
        self.column.addWidget(self.footer)
        self._routes: dict = {}

    def addTool(self, icon, slot=None, tooltip: str = "", checkable: bool = False,  # noqa: N802
                name: str = ""):
        action = QAction(_icon(icon, TOOLBAR_ICON_COLOR) or QIcon(), tooltip or "", self)
        action.setCheckable(bool(checkable))
        if slot is not None:
            action.triggered.connect(slot)
        self.toolBar.addAction(action)
        self._actions.append(action)
        if name:
            self.register(name, action)
        return action

    def addSeparator(self):  # noqa: N802
        self.toolBar.addSeparator()

    def addToolBarWidget(self, widget: QWidget, pushRight: bool = False):  # noqa: N802
        if pushRight and self._spacer is None:
            self._spacer = QWidget(self.toolBar)
            self._spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            self.toolBar.addWidget(self._spacer)
        self.toolBar.addWidget(widget)
        self._widgets.append(widget)
        return widget

    @staticmethod
    def makeToolBarStretch(widget: QWidget) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        row.addStretch(1)
        row.addWidget(widget)
        return holder

    def toolActions(self):  # noqa: N802
        return list(self._actions)

    def toolWidgets(self):  # noqa: N802
        return list(self._widgets)

    def setToolBarVisible(self, on: bool):  # noqa: N802
        self.toolBar.setVisible(bool(on))

    def addPage(self, route: str, widget: QWidget, title: str = "", icon=None, **kwargs):  # noqa: N802
        widget.setObjectName(route)
        self._routes[route] = widget
        self.stack.addWidget(widget)
        self.register(route, widget)
        return widget

    def goto(self, route: str) -> None:
        if route not in self._routes:
            raise KeyError(f"unknown page: {route!r}")
        self.stack.setCurrentWidget(self._routes[route])

    def pages(self) -> list:
        return list(self._routes)


# --------------------------------------------------------------------------- 可停靠
class DockShell(_ShellWindow):
    """可停靠工作台：中央标签页 + 四向 ``QDockWidget``，VS / Qt Creator 那种布局。"""

    def __init__(self, title: str = "", subtitle: str = "", parent=None,
                 footer: dict | None = None, state=LampState.OFF):
        super().__init__(parent)
        surface = self._initWindow(title, subtitle, footer, state, defaultSize=(1240, 780))

        self.tabs = QTabWidget(surface)
        self.stack = self.tabs
        self.column.addWidget(self.tabs, 1)
        self.column.addWidget(self.footer)

        self._routes: dict = {}
        self._docks: dict = {}
        self._dockSizes: list = []
        self._applyWindowColor()

    def _applyWindowColor(self) -> None:  # noqa: N802
        """窗口本体 / 停靠区底色：系统深色主题下 QMainWindow 会用深色 palette。"""
        color = DARK_BACKGROUND if isDarkTheme() else LIGHT_BACKGROUND
        palette = self.palette()
        tokens = ThemeManager.instance().tokens
        palette.setColor(QPalette.ColorRole.Window, QColor(color))
        palette.setColor(QPalette.ColorRole.Base, QColor(color))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(tokens.palette.text))
        palette.setColor(QPalette.ColorRole.Text, QColor(tokens.palette.text))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(tokens.palette.text))
        self.setPalette(palette)
        self.setAutoFillBackground(True)
        self.tabs.setStyleSheet(
            f"QTabWidget::pane {{ border: none; background: {color}; }}"
            f"QTabBar::tab {{ padding: 6px 14px; border: none;"
            f" color: {tokens.palette.text}; }}"
            f"QTabBar::tab:selected {{ color: {tokens.palette.accent};"
            f" border-bottom: 2px solid {tokens.palette.accent}; }}")
        for dock in self._docks.values():
            dock.setStyleSheet(f"QDockWidget {{ background: {color}; border: none; }}")

    def addPage(self, route: str, widget: QWidget, title: str = "", icon=None, **kwargs):  # noqa: N802
        widget.setObjectName(route)
        self._routes[route] = widget
        self.tabs.addTab(widget, title or route)
        self.register(route, widget)
        return widget

    def goto(self, route: str) -> None:
        if route not in self._routes:
            raise KeyError(f"unknown page: {route!r}")
        self.tabs.setCurrentWidget(self._routes[route])

    def pages(self) -> list:
        return list(self._routes)

    def addDock(self, area: str, title: str, widget: QWidget, size: int | None = None,  # noqa: N802
                name: str = "", allowed=None):
        key = (area or "right").lower()
        if key not in _DOCK_AREAS:
            raise ValueError(f"unknown dock area: {area!r}")
        dock = QDockWidget(title, self)
        dock.setObjectName(name or title)
        dock.setWidget(widget)
        if allowed:
            dock.setAllowedAreas(allowed)
        if title:                          # 自绘标题条：默认标题栏字号会被裁半个字
            bar = _label(title, "body")
            bar.setContentsMargins(10, 5, 10, 5)
            dock.setTitleBarWidget(bar)
        self.addDockWidget(_DOCK_AREAS[key], dock)
        if size:
            if key in ("left", "right"):
                widget.setMinimumWidth(int(size))
                dock.setMinimumWidth(int(size))
            else:
                # 底部/顶部停靠：给足标题条与两行读数的余量（模板里的 size 只是参考）
                need = int(size) + 24
                widget.setMinimumHeight(need)
                dock.setMinimumHeight(need + 26)
            extra = 0 if key in ("left", "right") else 36   # 底部/顶部：标题条 + 内容余量
            self._dockSizes.append(
                (dock, int(size) + extra,
                 Qt.Orientation.Horizontal if key in ("left", "right")
                 else Qt.Orientation.Vertical))
        self._docks[name or title] = dock
        self._applyWindowColor()
        if name:
            self.register(name, dock)
        return dock

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        # resizeDocks 在窗口显示前不生效，显示后按记录统一定一次
        horizontal = [(d, s) for d, s, o in self._dockSizes if o == Qt.Orientation.Horizontal]
        vertical = [(d, s) for d, s, o in self._dockSizes if o == Qt.Orientation.Vertical]
        if horizontal:
            self.resizeDocks([d for d, _ in horizontal], [s for _, s in horizontal],
                             Qt.Orientation.Horizontal)
        if vertical:
            self.resizeDocks([d for d, _ in vertical], [s for _, s in vertical],
                             Qt.Orientation.Vertical)

    def dock(self, name: str):
        return self._docks.get(name)

    def docks(self) -> dict:
        return dict(self._docks)

    def toggleDock(self, name: str):  # noqa: N802
        dock = self._docks.get(name)
        if dock is None:
            raise KeyError(f"unknown dock: {name!r}")
        dock.setVisible(not dock.isVisible())
        return dock


# --------------------------------------------------------------------------- 编辑器式
class StudioShell(_ShellWindow):
    """编辑器式主窗体：工具箱 + 选项条 + 画布 + 右侧面板列（PS / 剪辑软件那种）。"""

    def __init__(self, title: str = "", subtitle: str = "", parent=None,
                 footer: dict | None = None, state=LampState.OFF,
                 toolWidth: int = 46, panelWidth: int = 280):
        super().__init__(parent)
        surface = self._initWindow(title, subtitle, footer, state, defaultSize=(1240, 780))

        self.splitter = QSplitter(Qt.Orientation.Horizontal, surface)
        self.column.addWidget(self.splitter, 1)
        self.column.addWidget(self.footer)

        # 左：工具箱
        self.toolBox = SimpleCardWidget(self.splitter, padding=4)   # 窄条工具箱，内边距要小
        self.toolBox.setFixedWidth(int(toolWidth))
        self.toolLayout = self.toolBox.content_layout()   # 卡片自带 body 布局，不能再 new 一个
        self.toolLayout.setContentsMargins(2, 4, 2, 4)
        self.toolLayout.setSpacing(4)
        self.toolLayout.addStretch(1)
        self.splitter.addWidget(self.toolBox)

        # 中：选项条 + 画布
        self.canvas = QWidget(self.splitter)
        canvasColumn = QVBoxLayout(self.canvas)
        canvasColumn.setContentsMargins(0, 0, 0, 0)
        canvasColumn.setSpacing(8)
        self._optionsBar = None
        self._canvasWidget = None
        canvasColumn.addStretch(0)   # 画布独占剩余高度，不再和 stretch 平分
        self._canvasColumn = canvasColumn
        self.splitter.addWidget(self.canvas)

        # 右：面板列
        self.panelColumn = QWidget(self.splitter)
        self.panelLayout = QVBoxLayout(self.panelColumn)
        self.panelLayout.setContentsMargins(0, 0, 0, 0)
        self.panelLayout.setSpacing(8)
        self.panelLayout.addStretch(1)
        self.panelColumn.setMinimumWidth(int(panelWidth))
        self.splitter.addWidget(self.panelColumn)

        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setStretchFactor(2, 0)
        self.splitter.setSizes([int(toolWidth), 640, int(panelWidth)])

        self._tools: list = []
        self._panels: dict = {}

    def addTool(self, icon, slot=None, tooltip: str = "", checkable: bool = False,  # noqa: N802
                name: str = ""):
        button = QToolButton(self.toolBox)
        button.setIcon(_icon(icon) or QIcon())
        button.setIconSize(QSize(18, 18))
        button.setFixedSize(34, 34)
        button.setCheckable(bool(checkable))
        button.setAutoRaise(True)
        if tooltip:
            button.setToolTip(tooltip)
        if slot is not None:
            button.clicked.connect(slot)
        if checkable:
            button.toggled.connect(lambda on, b=button: self._syncTool(b, on))
        self.toolLayout.insertWidget(self.toolLayout.count() - 1, button)
        self._tools.append(button)
        if name:
            self.register(name, button)
        return button

    def _syncTool(self, button: QToolButton, on: bool) -> None:
        if on:
            for other in self._tools:
                if other is not button and other.isCheckable():
                    other.setChecked(False)

    def setActiveTool(self, index: int):  # noqa: N802
        if not self._tools:
            return None
        index = index % len(self._tools)
        button = self._tools[index]
        if button.isCheckable():
            button.setChecked(True)
        return button

    def tools(self) -> list:
        return list(self._tools)

    def setOptionsBar(self, widget: QWidget):  # noqa: N802
        if self._optionsBar is not None:
            self._canvasColumn.removeWidget(self._optionsBar)
            self._optionsBar.deleteLater()
        self._optionsBar = widget
        self._canvasColumn.insertWidget(0, widget)
        return widget

    def optionsBar(self):  # noqa: N802
        return self._optionsBar

    def setCanvas(self, widget: QWidget):  # noqa: N802
        if self._canvasWidget is not None:
            self._canvasColumn.removeWidget(self._canvasWidget)
            self._canvasWidget.deleteLater()
        self._canvasWidget = widget
        self._canvasColumn.insertWidget(self._canvasColumn.count() - 1, widget, 1)
        return widget

    def canvasWidget(self):  # noqa: N802
        return self._canvasWidget

    def addPanel(self, title: str, widget: QWidget, size: int | None = None,  # noqa: N802
                 name: str = "", stretch: int = 0):
        card = SimpleCardWidget(self.panelColumn)
        card.add_widget(_label(title, "body"))
        card.add_widget(widget)
        if size:
            card.setMinimumHeight(int(size))
        self.panelLayout.insertWidget(self.panelLayout.count() - 1, card, int(stretch))
        self._panels[name or title] = card
        if name:
            self.register(name, card)
        return card

    def panel(self, name: str):  # noqa: N802
        return self._panels.get(name)

    def panels(self) -> dict:
        return dict(self._panels)


# --------------------------------------------------------------------------- 托盘
class TrayShell(_ShellWindow):
    """托盘常驻：托盘图标 + 托盘菜单，关窗默认只收进托盘。"""

    def __init__(self, title: str = "", subtitle: str = "", parent=None,
                 footer: dict | None = None, state=LampState.OFF,
                 tooltip: str = "", quitOnClose: bool = False):
        super().__init__(parent)
        self._initWindow(title, subtitle, footer, state, defaultSize=(520, 380), isTray=True)

        self._mainWidget = None
        self._quitting = False
        self._quitOnClose = bool(quitOnClose)

        self.tray = QSystemTrayIcon(self)
        self.trayMenu = QMenu(self)
        self.tray.setContextMenu(self.trayMenu)
        self._trayActions: list = []

        if tooltip:
            self.setToolTip(tooltip)

        self.column.addWidget(self.footer)

    def setMainWidget(self, widget: QWidget):  # noqa: N802
        if self._mainWidget is not None:
            self.column.removeWidget(self._mainWidget)
            self._mainWidget.deleteLater()
        self._mainWidget = widget
        self.column.insertWidget(1, widget, 1)
        return widget

    def mainWidget(self):  # noqa: N802
        return self._mainWidget

    def setTrayIcon(self, icon):  # noqa: N802
        qicon = _icon(icon) or QIcon()
        self.tray.setIcon(qicon)
        self.setWindowIcon(qicon)
        return self

    def setToolTip(self, text: str):  # noqa: N802
        self.tray.setToolTip(text)
        return super().setToolTip(text)

    def addTrayAction(self, text: str, slot=None, checkable: bool = False,  # noqa: N802
                      separator: bool = False, name: str = ""):
        if separator:
            self.trayMenu.addSeparator()
            return None
        action = QAction(text, self)
        action.setCheckable(bool(checkable))
        if slot is not None:
            action.triggered.connect(slot)
        self.trayMenu.addAction(action)
        self._trayActions.append(action)
        if name:
            self.register(name, action)
        return action

    def trayActions(self):  # noqa: N802
        return list(self._trayActions)

    def start(self):
        """显示托盘图标（主窗先不弹）。"""
        self.tray.show()
        return self

    def showWindow(self):  # noqa: N802
        self.show()
        self.raise_()
        self.activateWindow()

    def hideWindow(self):  # noqa: N802
        self.hide()

    def toggleWindow(self):  # noqa: N802
        if self.isVisible():
            self.hideWindow()
        else:
            self.showWindow()

    def notify(self, title: str, message: str = "", msecs: int = 3000):
        self.tray.showMessage(title, message,
                              QSystemTrayIcon.MessageIcon.Information, int(msecs))

    def quit(self):  # noqa: N802
        self._quitting = True
        self.tray.hide()
        self.close()

    def closeEvent(self, event):  # noqa: N802
        if self._quitting or self._quitOnClose:
            event.accept()
            return
        event.ignore()
        self.hideWindow()
