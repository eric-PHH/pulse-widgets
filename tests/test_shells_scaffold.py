"""五种新主窗体壳：MenuShell / ToolBarShell / DockShell / StudioShell / TrayShell。"""

from __future__ import annotations

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QWidget

import pulsewidgets
from pulsewidgets import (
    BarMeter,
    DockShell,
    LampState,
    MenuShell,
    StatusLamp,
    StudioShell,
    Theme,
    ToolBarShell,
    TrayShell,
    setTheme,
)


def render(widget, width: int, height: int) -> QPixmap:
    widget.resize(width, height)
    pixmap = QPixmap(widget.size())
    widget.render(pixmap)
    return pixmap


def test_root_exports():
    for name in ("MenuShell", "ToolBarShell", "DockShell", "StudioShell", "TrayShell"):
        assert hasattr(pulsewidgets, name)
        assert name in pulsewidgets.__all__


def test_menu_shell(qtbot):
    shell = MenuShell("菜单壳", "线体 A", footer={"left": "就绪", "clock": True})
    qtbot.addWidget(shell)
    shell.addMenu("文件")
    action = shell.addMenuAction("文件", "退出", None, shortcut="Ctrl+Q")
    shell.addPage("main", StatusLamp("运行", LampState.RUN), "主界面")

    assert action is not None
    assert shell.pages() == ["main"]
    assert "文件" in shell.menus()
    shell.goto("main")
    assert not render(shell, 560, 380).isNull()


def test_menu_action_registered(qtbot):
    shell = MenuShell("菜单壳")
    qtbot.addWidget(shell)
    shell.addMenu("视图")
    shell.addMenuAction("视图", "开始采集", None, checkable=True, name="act_start")
    action = shell.widget("act_start")
    assert action is not None and action.isCheckable()


def test_toolbar_shell(qtbot):
    shell = ToolBarShell("工具栏壳", "工位 1", footer={"left": "就绪"}, iconSize=18)
    qtbot.addWidget(shell)
    action = shell.addTool(None, None, "开始", checkable=True, name="start")
    shell.addSeparator()
    widget = shell.addToolBarWidget(BarMeter("负载", 0, 100, "%"), pushRight=True)
    shell.addPage("main", StatusLamp("在线", LampState.OK), "主界面")

    assert action is not None and action.isCheckable()
    assert shell.toolActions() == [action]
    assert widget in shell.toolWidgets()
    assert shell.pages() == ["main"]
    shell.setToolBarVisible(False)
    assert not render(shell, 560, 360).isNull()


def test_dock_shell(qtbot):
    shell = DockShell("停靠壳", "线体 B", footer={"left": "就绪"})
    qtbot.addWidget(shell)
    shell.addPage("scope", StatusLamp("示波器", LampState.RUN), "示波器")
    dock = shell.addDock("right", "通道参数", BarMeter("增益", 0, 60, "dB"),
                         size=220, name="d1")
    shell.addDock("bottom", "运行日志", BarMeter("日志", 0, 1, ""), size=120)

    assert dock is not None and shell.dock("d1") is dock
    assert len(shell.docks()) == 2
    shell.toggleDock("d1")
    shell.toggleDock("d1")
    assert not render(shell, 640, 420).isNull()


def test_studio_shell(qtbot):
    shell = StudioShell("标注台", "工位 3", footer={"left": "就绪"})
    qtbot.addWidget(shell)
    tool = shell.addTool(None, None, "选择", checkable=True, name="tool_pick")
    shell.setOptionsBar(BarMeter("幅值", 0, 100, "%"))
    canvas = shell.setCanvas(StatusLamp("画布", LampState.RUN))
    panel = shell.addPanel("属性", BarMeter("脉宽", 0, 100, "%"), size=200, name="p1")

    assert tool is not None and shell.tools() == [tool]
    assert shell.optionsBar() is not None
    assert shell.canvasWidget() is canvas
    assert panel is not None and shell.panel("p1") is panel
    assert not render(shell, 680, 440).isNull()


def test_tray_shell(qtbot):
    shell = TrayShell("采集助手", "常驻", footer={"left": "常驻"}, tooltip="声学采集")
    qtbot.addWidget(shell)
    body = shell.setMainWidget(StatusLamp("采集服务", LampState.RUN))
    shell.addTrayAction("开始采集", None, name="tray_start")
    shell.addTrayAction("-", None, separator=True)

    assert shell.mainWidget() is body
    assert len(shell.trayActions()) == 1
    assert shell.widget("tray_start") is not None
    assert not render(shell, 420, 320).isNull()


def test_shells_render_both_themes(qtbot):
    for theme in (Theme.LIGHT, Theme.DARK):
        setTheme(theme)
        for cls, size in ((MenuShell, (520, 360)), (ToolBarShell, (520, 340)),
                          (DockShell, (600, 400)), (StudioShell, (640, 400)),
                          (TrayShell, (420, 300))):
            shell = cls("测试", "线体 A", footer={"left": "就绪"})
            qtbot.addWidget(shell)
            if hasattr(shell, "addPage"):
                shell.addPage("main", QWidget(), "主界面")
            assert not render(shell, *size).isNull()
    setTheme(Theme.LIGHT)
