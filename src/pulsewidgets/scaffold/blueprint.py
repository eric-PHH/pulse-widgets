"""AI 蓝图：一份 JSON 描述整窗，``build`` 直接建窗、``exportPython`` 导源码。

和 ``pulseui.scaffold.blueprint`` 同一套 spec 语义，同一份 ``docs/templates.json`` 两边都能跑::

    from pulseui import buildFromBlueprint, exportBlueprintPython, blueprintSchema
    from pulsewidgets import buildFromBlueprint, exportBlueprintPython, blueprintSchema

七种壳全部支持（host / panel / menu / toolbar / dock / studio / tray），布局小语言一致：

* ``{'widget': 'StatusLamp', 'name': 'lamp', 'text': '运行', 'state': 'run'}``
* ``{'widget': 'ComboBox', 'calls': [['addItems', [['A', 'B']]]]}``
* ``{'card': {'title': '卡片名', 'layout': {...}}}``
* ``{'type': 'row' | 'column' | 'grid', 'items': [...]}``、``{'type': 'stretch'}``

与 ``pulseui`` 的差异：本包没有 ``PulseIcon`` 资源，spec 里 ``icon: 'PLAY'`` 这类字符串会被
忽略（控件照样建出来，只是不画图标）；要图标请在代码里直接给 ``QIcon``。
"""

from __future__ import annotations

import inspect
import pprint
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..compat import (
    PrimaryPushButton,
    PushButton,
    SwitchButton,
    Theme,
    ToolButton,
    TransparentPushButton,
    setTheme,
)
from ..controls.card import HeaderCardWidget, SimpleCardWidget
from ..controls.combo_box import ComboBox
from ..controls.label import (
    BodyLabel,
    CaptionLabel,
    LargeTitleLabel,
    StrongBodyLabel,
    SubtitleLabel,
    TitleLabel,
)
from ..controls.line_edit import LineEdit, SearchLineEdit
from ..controls.progress import ProgressBar, ProgressRing
from ..controls.slider import Slider
from ..controls.table_view import SpinBox, TableWidget
from ..controls.toggle import CheckBox
from ..icons import icon as namedIcon
from ..widgets.industrial.alarm_bar import AlarmBar
from ..widgets.industrial.bar_meter import BarMeter
from ..widgets.industrial.ct_histogram import CTHistogram
from ..widgets.industrial.cycle_timer import CycleTimer
from ..widgets.industrial.dial_gauge import DialGauge
from ..widgets.industrial.level_meter import LevelMeter
from ..widgets.industrial.signal_tower import SignalTower
from ..widgets.industrial.spectrum_bars import SpectrumBars
from ..widgets.industrial.status_lamp import LampState, StatusLamp
from ..widgets.industrial.tank_gauge import TankGauge
from ..widgets.industrial.trend_chart import TrendChart
from ..widgets.industrial.verdict_panel import VerdictPanel
from ..widgets.pulse.beacon import PulseBeacon
from ..widgets.pulse.mark import PulseMark
from ..widgets.pulse.ring import PulseRing
from ..widgets.pulse.scope import WaveScope
from ..widgets.pulse.train import PulseTrain
from .shell import HostShell, PanelShell, _state
from .shells import DockShell, MenuShell, StudioShell, ToolBarShell, TrayShell

SHELLS = {
    "host": "多页上位机：左侧导航 + 页头 + 页面栈 + 状态条，适合总览/工位/参数分页",
    "panel": "单页工位面板：页头 + 内容区 + 状态条，无导航，适合一工位一窗口",
    "menu": "菜单栏主窗体：顶部菜单 + 页头 + 页面栈 + 状态条，传统桌面上位机",
    "toolbar": "工具栏主窗体：顶部图标动作 + 页头 + 页面栈 + 状态条，右端可挂下拉框",
    "dock": "可停靠工作台：中央标签页 + 四周停靠面板，VS / Qt Creator 式多面板布局",
    "studio": "编辑器式：左侧工具箱 + 中央画布 + 右侧面板列 + 顶部工具选项条",
    "tray": "托盘小工具：常驻托盘 + 主窗显示/隐藏 + 托盘菜单 + 系统通知",
}

WIDGETS = {
    "CaptionLabel": CaptionLabel,
    "BodyLabel": BodyLabel,
    "StrongBodyLabel": StrongBodyLabel,
    "SubtitleLabel": SubtitleLabel,
    "TitleLabel": TitleLabel,
    "LargeTitleLabel": LargeTitleLabel,
    "PushButton": PushButton,
    "PrimaryPushButton": PrimaryPushButton,
    "TransparentPushButton": TransparentPushButton,
    "ToolButton": ToolButton,
    "LineEdit": LineEdit,
    "SearchLineEdit": SearchLineEdit,
    "ComboBox": ComboBox,
    "Slider": Slider,
    "CheckBox": CheckBox,
    "SwitchButton": SwitchButton,
    "SpinBox": SpinBox,
    "ProgressBar": ProgressBar,
    "ProgressRing": ProgressRing,
    "TableWidget": TableWidget,
    "SimpleCardWidget": SimpleCardWidget,
    "HeaderCardWidget": HeaderCardWidget,
    "StatusLamp": StatusLamp,
    "SignalTower": SignalTower,
    "DialGauge": DialGauge,
    "TankGauge": TankGauge,
    "BarMeter": BarMeter,
    "TrendChart": TrendChart,
    "LevelMeter": LevelMeter,
    "SpectrumBars": SpectrumBars,
    "VerdictPanel": VerdictPanel,
    "CycleTimer": CycleTimer,
    "AlarmBar": AlarmBar,
    "CTHistogram": CTHistogram,
    "PulseRing": PulseRing,
    "PulseBeacon": PulseBeacon,
    "PulseTrain": PulseTrain,
    "PulseMark": PulseMark,
    "WaveScope": WaveScope,
}

HINTS = {
    "StatusLamp": {"state": "run / ok / warning / error / idle / off；text 是灯旁的说明"},
    "SignalTower": {"red": "布尔", "amber": "布尔", "green": "布尔", "buzzer": "布尔"},
    "CheckBox": {"checked": "布尔，等价于 setChecked"},
    "SwitchButton": {"checked": "布尔，等价于 setChecked"},
    "SpinBox": {"value": "setValue；minimum / maximum 也是构造后可设的键"},
    "ProgressBar": {"value": "0..100，setValue"},
    "ProgressRing": {"value": "0..100，setValue"},
    "ComboBox": {"items": "不要直接写 items，用 calls: [['addItems', [['A', 'B']]]]"},
    "TableWidget": {
        "calls": "先用 calls 建表：['setColumnCount', [3]]、"
        "['setHorizontalHeaderLabels', [['通道', '增益', '阈值']]]"
    },
    "BarMeter": {"value": "setValue，0..maximum"},
    "DialGauge": {"value": "setValue，0..maximum"},
    "TankGauge": {"value": "setValue，0..maximum"},
    "LevelMeter": {"value": "setValue，dB，常用 -60..0"},
    "SpectrumBars": {"value": "setValue，传 dB 数组"},
    "TrendChart": {"series": "点数数组，按时间顺序进通道 0"},
    "VerdictPanel": {"verdict": "ok / ng，等价于 setVerdict('ok')"},
    "CycleTimer": {"elapsed": "秒数，等价于 setElapsed"},
    "AlarmBar": {"level": "error / warning / ok / info",
                 "text": "消息正文", "time": "右侧时间文本",
                 "count": "累计条数胶囊", "compact": "紧凑高度"},
    "WaveScope": {
        "kind": "sin / square / tri / saw / pulse / noise / chirp / ecg",
        "channels": "1..4",
        "timeBase": "秒/格",
        "triggerLevel": "0..1 或 null",
    },
    "PushButton": {"icon": "本包无 PulseIcon，字符串图标忽略；要图标请直接给 QIcon"},
    "PrimaryPushButton": {"icon": "本包无 PulseIcon，字符串图标忽略；要图标请直接给 QIcon"},
}

LAYOUTS = ("row", "column", "grid", "card", "absolute")

_SIMPLE = ("widget", "name", "calls", "series", "tooltip", "stretch", "align", "row_span",
           "column_span", "x", "y")
_SIZES = (("width", "setFixedWidth"), ("height", "setFixedHeight"),
          ("min_width", "setMinimumWidth"), ("min_height", "setMinimumHeight"),
          ("max_width", "setMaximumWidth"), ("max_height", "setMaximumHeight"))

_ALIGN_RUNTIME = {
    "left": Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
    "center": Qt.AlignmentFlag.AlignCenter,
    "right": Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
    "top": Qt.AlignmentFlag.AlignTop,
    "bottom": Qt.AlignmentFlag.AlignBottom,
}


def _signature(cls) -> dict:
    """取一个类的构造参数清单（跳过 self/parent），schema 与拆分逻辑共用。"""
    try:
        sig = inspect.signature(cls.__init__)
    except (ValueError, TypeError):
        return {}
    params: dict[str, Any] = {}
    for name, param in sig.parameters.items():
        if name in ("self", "parent"):
            continue
        default = param.default
        if default is inspect.Parameter.empty:
            params[name] = ""
        elif isinstance(default, (int, float, str, bool)) or default is None:
            params[name] = default
        else:
            params[name] = str(default)
    return params


def widgetSpecs() -> dict:
    """全部可用控件的构造签名与便利键。"""
    return {name: {"kwargs": _signature(cls), "hints": HINTS.get(name, {})}
            for name, cls in WIDGETS.items()}


def schema() -> dict:
    """机器可读的界面清单：给 AI 直接读，不用看界面。"""
    return {
        "version": 2,
        "shells": SHELLS,
        "layouts": {
            "row": "横排，items 依次放，可给 stretch",
            "column": "竖排，items 依次放，可给 stretch",
            "grid": "网格，需要 columns，items 按顺序填格，可给 row_span / column_span",
            "card": "圆角卡片，用 title / subtitle 起头，内容放进它自己的 layout",
        },
        "item": {
            "widget": "WIDGETS 里的类名",
            "name": "同名 objectName，之后用 shell.widget(name) 取",
            "其余键": "构造参数优先，否则 setXxx；state 走 LampState",
            "calls": "['method', [args...]]，例如 ['setThresholds', [[0, 80, '#1f7a3d']]]",
            "series": "TrendChart 的初始数据点",
            "stretch/align/row_span/column_span": "摆放",
            "width/height/min_*/max_*": "尺寸，单位 px",
        },
        "spec": {
            "version": 2,
            "shell": "host | panel | menu | toolbar | dock | studio | tray",
            "title": "窗口标题（托盘壳里是主窗标题）",
            "subtitle": "页头副标题",
            "size": "[宽, 高]",
            "theme": "light | dark",
            "state": "页头状态灯：off/idle/run/ok/warning/error",
            "footer": {"left": "状态文本", "right": "版本号", "clock": "true 显示时钟"},
            "commands": [{"text": "按钮文字", "primary": True, "icon": "（本包忽略字符串图标）",
                          "command": "btn_start"}],
            "pages": [{"route": "overview", "title": "总览", "icon": "HOME", "layout": "<布局>"}],
            "layout": "panel 专用：顶层内容布局",
            "menus": "menu 壳专用：[{title, actions: [{text, command, shortcut, checkable}]}]",
            "toolbar": "toolbar 壳专用：[{icon, tooltip, command, checkable}]，"
                       '{"separator": true} 插竖分隔线',
            "icon_size": "toolbar 壳专用：工具栏图标像素，默认 18",
            "docks": "dock 壳专用：[{area: left|right|bottom|top, title, size, name, layout}]",
            "tools": "studio 壳专用：[{icon, tooltip, command, checkable}]（左侧工具箱）",
            "options_bar": "studio 壳专用：顶部选项条布局；toolbar 壳里变工具栏右端控件条",
            "canvas": "studio 壳专用：{layout}，中央画布内容",
            "panels": "studio 壳专用：[{title, size, name, layout}]（右侧面板列）",
            "tray": "tray 壳专用：{tooltip, icon, quit_on_close, actions: [{text, command}]}",
            "main": "tray 壳专用：{layout}，主窗内容",
        },
        "widgets": widgetSpecs(),
        "example": EXAMPLE,
    }


def _icon(value):
    """图标：``QIcon`` 原样返回；字符串走内置矢量图标工厂（``pulsewidgets.icon``）。"""
    if isinstance(value, QIcon):
        return value
    if isinstance(value, str) and value.strip():
        return namedIcon(value)
    return None


def splitProps(cls, props: dict):
    """把条目拆成 (构造 kwargs, 事后 setter)。"""
    params = _signature(cls)
    kwargs, pending = {}, {}
    for key, value in props.items():
        if key in _SIMPLE or key in [name for name, _ in _SIZES]:
            continue
        if key == "icon":
            icon = _icon(value)
            if icon is not None:
                pending["icon"] = icon
            continue
        if key == "state" and issubclass(cls, StatusLamp):
            value = _state(value)
        if key in params:
            kwargs[key] = value
        else:
            pending[key] = value
    return kwargs, pending


def makeWidget(entry: dict) -> QWidget:
    """按一条蓝图条目建控件：构造、属性、尺寸、初始数据、附加调用。"""
    name = entry.get("widget")
    cls = WIDGETS.get(name)
    if cls is None:
        raise ValueError(f"unknown widget: {name!r}")

    kwargs, pending = splitProps(cls, entry)
    widget = cls(**kwargs)

    if entry.get("name"):
        widget.setObjectName(entry["name"])
    if entry.get("tooltip"):
        widget.setToolTip(entry["tooltip"])

    for key, value in pending.items():
        if key == "icon":
            widget.setIcon(value)
            continue
        setter = "set" + key[:1].upper() + key[1:]
        if not hasattr(widget, setter):
            raise ValueError(f"{name} has no setter for {key!r}")
        getattr(widget, setter)(value)

    for value in entry.get("series", []):
        widget.append(value)

    for call in entry.get("calls", []):
        method = call[0]
        args = call[1] if len(call) > 1 else []
        if not hasattr(widget, method):
            raise ValueError(f"{name} has no method {method!r}")
        getattr(widget, method)(*args)

    for key, setter in _SIZES:
        if entry.get(key):
            getattr(widget, setter)(int(entry[key]))
    return widget


def _layoutOf(spec: dict):
    kind = spec.get("type", "column")
    if kind == "row":
        return QHBoxLayout()
    if kind == "grid":
        return QGridLayout()
    if kind == "column":
        return QVBoxLayout()
    raise ValueError(f"unknown layout: {kind!r}")


def _headLabel(cls, text: str):
    """卡片标题这类单行文字：垂直方向别被卡片剩余高度拉长。"""
    label = cls(text)
    label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
    return label


def _buildCard(spec: dict, shell):
    """建一张卡片：标题行 + 内容布局。"""
    frame = SimpleCardWidget()
    frame.setBorderRadius(int(spec.get("radius", 10)))
    if spec.get("name"):
        shell.register(spec["name"], frame)

    layout = frame.content_layout()
    margin = int(spec.get("margin", 16))
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(int(spec.get("spacing", 10)))

    if spec.get("title"):
        head = QHBoxLayout()
        head.setSpacing(8)
        head.addWidget(_headLabel(StrongBodyLabel, spec["title"]))
        if spec.get("subtitle"):
            head.addWidget(_headLabel(CaptionLabel, spec["subtitle"]))
        head.addStretch(1)
        layout.addLayout(head)

    if spec.get("layout"):
        fill = bool(spec.get("fill", False))
        if spec["layout"].get("type") == "absolute":
            raise ValueError("卡片里不支持 absolute 布局，请用 row / column / grid")
        layout.addLayout(buildLayout(spec["layout"], shell), 1 if fill else 0)
        if not fill:
            layout.addStretch(1)
    return frame


def buildLayout(spec: dict, shell):
    """递归建布局，返回布局对象。"""
    layout = _layoutOf(spec)
    margins = [int(v) for v in spec.get("margins", [0, 0, 0, 0])]
    layout.setContentsMargins(margins[0], margins[1], margins[2], margins[3])
    layout.setSpacing(int(spec.get("spacing", 8)))

    columns = max(1, int(spec.get("columns", 2)))
    index = 0
    for item in spec.get("items", []):
        kind = item.get("type")
        if kind == "stretch" and "widget" not in item and "card" not in item:
            if isinstance(layout, QGridLayout):
                layout.setRowStretch(index, 1)
            else:
                layout.addStretch(1)
            continue
        if kind and "widget" not in item and "card" not in item:
            nested = buildLayout(item, shell)
            if isinstance(layout, QGridLayout):
                layout.addLayout(nested, index // columns, index % columns)
            else:
                layout.addLayout(nested, int(item.get("stretch", 0)))
            index += 1
            continue

        isCard = "card" in item
        widget = _buildCard(item["card"], shell) if isCard else makeWidget(item)
        if not isCard and item.get("name"):
            shell.register(item["name"], widget)

        # 卡片的 layout 键写在 card 里（stretch / row_span / column_span / 尺寸），
        # 和普通控件一样生效，否则 grid 里跨列、行里拉伸都摆不动。
        props = item["card"] if isCard else item
        if isCard:
            for key, setter in _SIZES:
                if props.get(key):
                    getattr(widget, setter)(int(props[key]))

        if isinstance(layout, QGridLayout):
            row, column = index // columns, index % columns
            layout.addWidget(widget, row, column,
                             int(props.get("row_span", 1)), int(props.get("column_span", 1)))
        else:
            align = _ALIGN_RUNTIME.get(props.get("align", ""))
            stretch = int(props.get("stretch", 0))
            if align is None:
                layout.addWidget(widget, stretch)
            else:
                layout.addWidget(widget, stretch, align)
        index += 1
    return layout


def buildAbsolute(spec: dict, shell):
    """自由摆放：按 ``x / y / width / height`` 把控件丢进一块空白画布。"""
    holder = QWidget()
    holder.setMinimumSize(int(spec.get("width", 0)), int(spec.get("height", 0)))
    for item in spec.get("items", []):
        widget = makeWidget(item)
        if item.get("name"):
            shell.register(item["name"], widget)
        size = widget.sizeHint()
        widget.setParent(holder)
        widget.setGeometry(int(item.get("x", 0)), int(item.get("y", 0)),
                           int(item.get("width", size.width())),
                           int(item.get("height", size.height())))
        widget.show()
    return holder


def _pageBody(spec: dict, shell, margins: int = 12):
    """页面容器：外面留一圈边距，里面是蓝图布局；absolute 布局不留边距。"""
    body = QWidget()
    outer = QVBoxLayout(body)
    if spec.get("type") == "absolute":
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(buildAbsolute(spec, shell), 1)
        return body
    outer.setContentsMargins(margins, margins, margins, margins)
    outer.addLayout(buildLayout(spec, shell))
    return body


def populate(shell, spec: dict):
    """把蓝图里的命令、页面、菜单、停靠面板、工具箱、托盘动作灌进一个已建好的壳。"""
    for command in spec.get("commands", []):
        shell.addCommand(command.get("text", ""), None,
                         bool(command.get("primary", False)),
                         _icon(command.get("icon")),
                         command.get("command", ""))

    for menu in spec.get("menus", []) if hasattr(shell, "addMenu") else []:
        qmenu = shell.addMenu(menu.get("title", ""))
        for action in menu.get("actions", []):
            shell.addMenuAction(qmenu, action.get("text", ""), None,
                               action.get("shortcut", ""),
                               bool(action.get("checkable", False)),
                               bool(action.get("separator", False)),
                               action.get("command", ""))

    for page in spec.get("pages", []):
        layout = page.get("layout", {"type": "column"})
        shell.addPage(page.get("route", ""), _pageBody(layout, shell),
                      page.get("title", ""), page.get("icon", "HOME"))

    for tool in spec.get("toolbar", []):
        if tool.get("separator") or tool.get("text") == "-":
            shell.addSeparator()
            continue
        shell.addTool(tool.get("icon"), None, tool.get("tooltip", ""),
                      bool(tool.get("checkable", False)), tool.get("command", ""))

    for dock in spec.get("docks", []) if hasattr(shell, "addDock") else []:
        body = _pageBody(dock.get("layout", {"type": "column"}), shell, margins=0)
        shell.addDock(dock.get("area", "right"), dock.get("title", ""), body,
                      dock.get("size"), dock.get("name", ""))

    if spec.get("tools") and hasattr(shell, "addTool"):
        for tool in spec["tools"]:
            shell.addTool(tool.get("icon"), None, tool.get("tooltip", ""),
                          bool(tool.get("checkable", False)), tool.get("command", ""))
    if spec.get("options_bar"):
        body = _pageBody(spec["options_bar"], shell, margins=0)
        if hasattr(shell, "setOptionsBar"):
            shell.setOptionsBar(body)
        elif hasattr(shell, "addToolBarWidget"):
            shell.addToolBarWidget(body, pushRight=True)
    if spec.get("canvas") and hasattr(shell, "setCanvas"):
        shell.setCanvas(_pageBody(spec["canvas"], shell, margins=0))
    for panel in spec.get("panels", []) if hasattr(shell, "addPanel") else []:
        body = _pageBody(panel.get("layout", {"type": "column"}), shell, margins=0)
        shell.addPanel(panel.get("title", ""), body, panel.get("size"), panel.get("name", ""))

    tray = spec.get("tray", {})
    if tray and hasattr(shell, "addTrayAction"):
        if tray.get("tooltip"):
            shell.setToolTip(tray["tooltip"])
        icon = _icon(tray.get("icon"))
        if icon is not None:
            shell.setTrayIcon(icon)
        for action in tray.get("actions", []):
            shell.addTrayAction(action.get("text", ""), None,
                                bool(action.get("checkable", False)),
                                bool(action.get("separator", False)),
                                action.get("command", ""))
        if tray.get("show_main", True) is False:
            shell.hideWindow()
    if spec.get("main") and hasattr(shell, "setMainWidget"):
        shell.setMainWidget(_pageBody(spec["main"], shell, margins=0))

    size = spec.get("size")
    if size:
        shell.resize(int(size[0]), int(size[1]))
    return shell


def build(spec: dict, parent=None):
    """按蓝图建窗口，返回对应壳的实例。"""
    if spec.get("theme"):
        setTheme(Theme.DARK if spec["theme"] == "dark" else Theme.LIGHT)

    title = spec.get("title", "")
    subtitle = spec.get("subtitle", "")
    footer = spec.get("footer", {})
    state = _state(spec["state"]) if isinstance(spec.get("state"), str) else LampState.OFF
    kind = spec.get("shell", "host")

    if kind == "host":
        shell = HostShell(title, subtitle, parent, mica=bool(spec.get("mica", False)),
                          footer=footer, state=state)
    elif kind == "panel":
        shell = PanelShell(title, subtitle, parent, footer=footer, state=state)
        if spec.get("layout"):
            shell.setBody(_pageBody(spec["layout"], shell, margins=0))
    elif kind == "menu":
        shell = MenuShell(title, subtitle, parent, footer=footer, state=state)
    elif kind == "toolbar":
        shell = ToolBarShell(title, subtitle, parent, footer=footer, state=state,
                             iconSize=int(spec.get("icon_size", 18)))
    elif kind == "dock":
        shell = DockShell(title, subtitle, parent, footer=footer, state=state)
    elif kind == "studio":
        shell = StudioShell(title, subtitle, parent, footer=footer, state=state,
                            toolWidth=int(spec.get("tool_width", 46)),
                            panelWidth=int(spec.get("panel_width", 280)))
    elif kind == "tray":
        tray = spec.get("tray", {})
        shell = TrayShell(title, subtitle, parent, footer=footer, state=state,
                          tooltip=tray.get("tooltip", ""),
                          quitOnClose=bool(tray.get("quit_on_close", False)))
    else:
        raise ValueError(f"unknown shell: {kind!r}")

    return populate(shell, spec)


def exportPython(spec: dict) -> str:
    """导出一份可直接运行的 ``.py``：内嵌 spec，改数据即可改界面。

    ``pulseui`` 版导出的是完全展开的 ``addPage / addDock`` 代码；本包选择「内嵌 spec +
    构建器」的形式，理由是本包没有 ``PulseIcon`` 枚举要翻译，展开代码读起来并不比 spec 清楚。
    """
    body = pprint.pformat(spec, width=96, sort_dicts=False)
    return f'''# coding: utf-8
"""由蓝图导出：改下面的 SPEC 就能改界面，``build_window()`` 直接可跑。"""

from PySide6.QtWidgets import QApplication

from pulsewidgets import buildFromBlueprint

SPEC = {body}


def build_window():
    """建窗并把业务钩子接上（用 win.widget('名字') 取控件）。"""
    win = buildFromBlueprint(SPEC)
    # 例：win.widget('trend').append(42.0)
    return win


if __name__ == '__main__':
    import sys

    app = QApplication(sys.argv)
    window = build_window()
    window.show()
    sys.exit(app.exec())
'''


EXAMPLE = {
    "version": 2,
    "shell": "host",
    "title": "声学检测上位机",
    "subtitle": "线体 A · 三工位",
    "size": [1180, 760],
    "state": "run",
    "footer": {"left": "采集就绪", "clock": True},
    "commands": [{"text": "开始采集", "primary": True, "command": "start"}],
    "pages": [
        {"route": "overview", "title": "总览", "icon": "HOME",
         "layout": {"type": "column", "items": [
             {"card": {"title": "产线状态", "layout": {"type": "row", "spacing": 12, "items": [
                 {"widget": "StatusLamp", "name": "lamp_run", "text": "运行", "state": "run"},
                 {"widget": "BarMeter", "name": "load", "text": "主轴负载", "maximum": 100,
                  "unit": "%", "value": 62},
                 {"widget": "PulseRing", "name": "rate", "value": 97, "unit": "%",
                  "text": "直通率"},
             ]}}},
             {"card": {"title": "实时趋势", "stretch": 1,
                       "layout": {"type": "column", "items": [
                           {"widget": "TrendChart", "name": "trend",
                            "channels": ["CH1", "CH2"], "min_height": 220, "stretch": 1},
                       ]}}},
         ]}},
    ],
}
