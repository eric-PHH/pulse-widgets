"""主窗体骨架：HostShell / PanelShell / ShellHeader / ShellFooter。"""

from __future__ import annotations

import pytest
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

import pulsewidgets
from pulsewidgets import (
    HostShell,
    LampState,
    PanelShell,
    ShellFooter,
    ShellHeader,
    Theme,
    setTheme,
)


def render(widget, width: int, height: int) -> QPixmap:
    widget.resize(width, height)
    pixmap = QPixmap(widget.size())
    widget.render(pixmap)
    return pixmap


def test_root_exports():
    for name in ("HostShell", "PanelShell", "ShellHeader", "ShellFooter"):
        assert hasattr(pulsewidgets, name)
    assert "HostShell" in pulsewidgets.__all__


def test_header(qtbot):
    header = ShellHeader("声学检测", "线体 A", LampState.RUN)
    qtbot.addWidget(header)

    assert header.title() == "声学检测"
    assert header.subtitle() == "线体 A"
    assert header.state() is LampState.RUN

    header.setSubtitle("线体 B")
    assert header.subtitle() == "线体 B"
    header.setSubtitle("")
    assert header.subtitleLabel.isHidden()

    header.setState("error", "气密 NG")
    assert header.state() is LampState.ERROR
    header.setStateText("已复位")

    clicked = []
    button = header.addCommand("开始采集", lambda *_: clicked.append(button), primary=True,
                            name="cmdStart")
    assert header.commands() == [button]
    assert button.objectName() == "cmdStart"
    button.click()
    assert clicked == [button]

    assert header.addCommand("停止").objectName() == ""

    header.clearCommands()
    assert header.commands() == []


def test_header_rejects_unknown_state(qtbot):
    header = ShellHeader("x")
    qtbot.addWidget(header)
    with pytest.raises(ValueError):
        header.setState("炸了")


def test_footer(qtbot):
    footer = ShellFooter("就绪", "v0.2", clock=True)
    qtbot.addWidget(footer)
    assert footer.status() == "就绪"
    assert footer.rightLabel.text()

    footer.setStatus("运行中")
    footer.setRightText("v0.3")
    assert footer.status() == "运行中"
    assert footer.rightLabel.text() == "v0.3"

    footer.setClockEnabled(False)
    footer.setClockEnabled(True)
    assert footer._timer is not None


def test_host_pages(qtbot):
    host = HostShell("声学检测", "线体 A", footer={"left": "就绪", "clock": True})
    qtbot.addWidget(host)

    first, second = QWidget(), QWidget()
    host.addPage("overview", first, "总览")
    host.addPage("params", second, "参数")

    assert host.pages() == ["overview", "params"]
    assert host.currentRoute() == "overview"
    assert host.widget("overview") is first

    host.goto("params")
    assert host.stackedWidget.currentWidget() is second
    assert host.currentRoute() == "params"
    assert host.status() == "就绪"

    with pytest.raises(KeyError):
        host.goto("missing")


def test_host_nav_signal_switches_page(qtbot):
    host = HostShell()
    qtbot.addWidget(host)
    host.addPage("a", QWidget(), "A")
    host.addPage("b", QWidget(), "B")

    host.nav.set_current_row(1)
    assert host.currentRoute() == "b"


def test_host_commands_and_state(qtbot):
    host = HostShell("线体 B", "双工位")
    qtbot.addWidget(host)

    hit = []
    button = host.addCommand("开始", lambda *_: hit.append(button), primary=True)
    host.setSubtitle("线体 C")
    host.setState("ok", "首件 OK")
    host.setFooterRight("v0.2.0")

    assert host.commands() == [button]
    button.click()
    assert hit == [button]
    assert host.header.subtitle() == "线体 C"
    assert host.header.state() is LampState.OK
    assert host.footer.rightLabel.text() == "v0.2.0"


def test_panel_shell(qtbot):
    panel = PanelShell("检测工位 2", "声学")
    qtbot.addWidget(panel)

    body = QWidget()
    assert panel.setBody(body) is body
    assert panel.body() is body
    assert panel.bodyLayout.count() == 1

    replacement = QWidget()
    panel.setBody(replacement)
    assert panel.body() is replacement

    row = QHBoxLayout()
    row.addWidget(QLabel("新增一行"))
    assert panel.addRow(row) is row

    panel.setStatus("待料")
    panel.setState("warning", "来料等待")
    assert panel.status() == "待料"
    assert panel.header.state() is LampState.WARNING


@pytest.mark.parametrize("theme", [Theme.LIGHT, Theme.DARK])
def test_render_shells(qtbot, theme):
    setTheme(theme)
    host = HostShell("声学检测", "线体 A", footer={"left": "就绪"})
    qtbot.addWidget(host)
    host.addPage("overview", QWidget(), "总览")
    host.addPage("params", QWidget(), "参数")
    assert not render(host, 1000, 700).isNull()

    panel = PanelShell("工位 2", "声学")
    qtbot.addWidget(panel)
    panel.setBody(QWidget())
    assert not render(panel, 420, 300).isNull()
    setTheme(Theme.LIGHT)


def test_page_body_is_kept_after_theme_switch(qtbot):
    host = HostShell()
    qtbot.addWidget(host)
    page = QWidget()
    host.addPage("main", page, "主页")
    setTheme(Theme.DARK)
    setTheme(Theme.LIGHT)
    assert host.stackedWidget.currentWidget() is page

