"""Names that mirror the author's PyQt5 library ``pulseui``."""

from __future__ import annotations

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget

from pulsewidgets import Breadcrumb, ComboBox, InfoBar, LineEdit, Menu, ProgressBar, TabView
from pulsewidgets.compat import (
    BreadcrumbBar,
    FramelessMainWindow,
    PrimaryPushButton,
    PushButton,
    RoundMenu,
    SwitchButton,
    TabWidget,
    Theme,
    ToolButton,
    TransparentPushButton,
    TransparentToolButton,
    isDarkTheme,
    setTheme,
    theme,
    toggleTheme,
)
from pulsewidgets.theme.manager import ThemeManager
from pulsewidgets.window import FramelessWindow


def test_theme_helpers_drive_the_theme_manager():
    manager = ThemeManager.instance()
    original = manager.tokens.name

    setTheme(Theme.DARK)
    assert isDarkTheme() is True
    assert theme() is Theme.DARK

    setTheme("light")
    assert isDarkTheme() is False
    assert theme() is Theme.LIGHT

    toggleTheme()
    assert isDarkTheme() is True

    manager.set_theme(original)


def test_button_family_maps_kinds():
    assert PushButton("确定").kind() == "secondary"
    assert PrimaryPushButton("保存").kind() == "primary"
    assert TransparentPushButton("取消").kind() == "subtle"

    tool = ToolButton()
    tool.setIcon(QIcon())
    assert tool.kind() == "subtle"
    assert TransparentToolButton().kind() == "subtle"


def test_button_click_still_fires(qtbot):
    button = PrimaryPushButton("开始")
    qtbot.addWidget(button)
    with qtbot.waitSignal(button.clicked, timeout=500):
        button.click()


def test_switch_button_exposes_checked_changed(qtbot):
    switch = SwitchButton()
    qtbot.addWidget(switch)
    seen = []
    switch.checkedChanged.connect(seen.append)
    switch.toggleChecked()
    assert seen == [True]
    switch.toggleChecked()
    assert seen == [True, False]


def test_aliases_point_at_the_same_behaviour():
    assert issubclass(RoundMenu, Menu)
    assert issubclass(TabWidget, TabView)
    assert issubclass(BreadcrumbBar, Breadcrumb)
    assert issubclass(FramelessMainWindow, FramelessWindow)


def test_breadcrumb_route_key_api(qtbot):
    bar = BreadcrumbBar()
    qtbot.addWidget(bar)
    bar.addItem("root", "首页")
    bar.addItem("ops", "运营")
    bar.addItem("detail", "明细")
    assert bar.count() == 3
    assert bar.currentItem().text == "明细"

    bar.setCurrentItem("ops")
    assert bar.currentItem().text == "运营"

    bar.setItemText("ops", "运维")
    assert bar.item("ops").text == "运维"

    bar.popItem()
    assert bar.count() == 2


def test_tab_widget_page_api(qtbot):
    tabs = TabWidget()
    qtbot.addWidget(tabs)
    page = QWidget()
    index = tabs.addPage(page, "监控", routeKey="monitor")
    assert index == 0
    assert tabs.currentWidget() is page
    assert tabs.tabText(0) == "监控"
    assert tabs.widget(0) is page

    tabs.addTab(QWidget(), "报表")
    tabs.setCurrentIndex(1)
    assert tabs.currentIndex() == 1
    tabs.setTabText(1, "报表 2")
    assert tabs.tabText(1) == "报表 2"
    tabs.removeTab(1)
    assert tabs.count() == 1


def test_info_bar_static_constructors(qtbot):
    host = QWidget()
    qtbot.addWidget(host)
    host.resize(640, 480)

    bar = InfoBar.success("保存成功", "配置已写入", parent=host)
    assert bar is not None
    assert bar.title() == "保存成功"
    assert bar.content() == "配置已写入"
    assert bar.kind() == "success"

    warn = InfoBar.warning("温度偏高", "", parent=host)
    assert warn is not None and warn.kind() == "warning"
    assert InfoBar.info("提示", "", parent=None) is None


def test_line_edit_error_aliases(qtbot):
    field = LineEdit()
    qtbot.addWidget(field)
    field.setError(True)
    assert field.isError() is True
    assert field.is_error() is True


def test_progress_bar_value_aliases(qtbot):
    bar = ProgressBar(maximum=200)
    qtbot.addWidget(bar)
    bar.setVal(80)
    assert bar.getVal() == 80
    bar.pause()
    assert bar.isPaused() is True
    bar.resume()
    assert bar.isPaused() is False
    bar.setError(True)
    assert bar.isError() is True
    bar.error()
    assert bar.isError() is True


def test_combo_item_accessor(qtbot):
    combo = ComboBox()
    qtbot.addWidget(combo)
    combo.addItem("A", "a")
    assert combo.item(0).text == "A"
    assert combo.item(5) is None
