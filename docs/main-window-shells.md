# Main-window shells (pulsewidgets)

Seven window shells ship in `pulsewidgets.scaffold`, all exported from the package root:

| shell | what it looks like | when to use |
| --- | --- | --- |
| `HostShell` | sidebar + page stack + header + footer | overview / station / parameter pages |
| `PanelShell` | header + single body + footer | one station, one window |
| `MenuShell` | menu bar (File / View / Help) + page stack | classic desktop host software |
| `ToolBarShell` | top tool strip, right-hand widget bay | many icon actions, always visible |
| `DockShell` | central `QTabWidget` + four-way docks | multi-panel workbench (VS / Qt Creator) |
| `StudioShell` | tool box + options bar + canvas + panel column | editor, waveform annotation, cutting |
| `TrayShell` | tray icon + tray menu, close hides | background helpers (tray_base layout) |

Signatures mirror `pulseui.scaffold.shells` one-for-one — the point of the sibling packages is that
downstream code only swaps the import:

```python
from pulsewidgets import (DockShell, MenuShell, StudioShell, ToolBarShell, TrayShell,
                          LampState, StatusLamp)

toolbar = ToolBarShell("产线监视", "线体 A", footer={"left": "就绪", "clock": True})
toolbar.addTool(play_icon, on_run, "开始采集", checkable=True, name="start")   # QIcon
toolbar.addSeparator()
toolbar.addToolBarWidget(StatusLamp("在线", LampState.OK), pushRight=True)
toolbar.addPage("overview", page, "总览")
```

## What each shell gives you

```python
menu = MenuShell(title, subtitle, footer={"left": "就绪", "clock": True})
menu.addMenu("文件"); menu.addMenuAction("文件", "退出", on_quit, shortcut="Ctrl+Q")
menu.addMenuAction("视图", "开始采集", on_run, checkable=True, name="act_start")
menu.addPage("main", page, "主界面"); menu.goto("main"); menu.pages(); menu.menus()

bar = ToolBarShell(title, subtitle, footer=..., iconSize=18)
bar.addTool(icon, slot, "提示", checkable=True, name="")
bar.addSeparator(); bar.addToolBarWidget(widget, pushRight=True)
bar.makeToolBarStretch(widget); bar.toolActions(); bar.toolWidgets(); bar.setToolBarVisible(False)

dock = DockShell(title, subtitle, footer=...)
dock.addPage("scope", scope, "示波器")
dock.addDock("right", "通道参数", widget, size=300, name="dock_params")   # left/right/top/bottom
dock.dock("dock_params"); dock.docks(); dock.toggleDock("dock_params")

studio = StudioShell(title, subtitle, footer=..., toolWidth=46, panelWidth=280)
studio.addTool(icon, slot, "选择", checkable=True, name="")
studio.setOptionsBar(widget); studio.setCanvas(widget)
studio.addPanel("属性", widget, size=220, name="p1")
studio.setActiveTool(0); studio.tools(); studio.panels(); studio.panel("p1")

tray = TrayShell(title, subtitle, tooltip="声学采集", quitOnClose=False, footer=...)
tray.setMainWidget(body); tray.setTrayIcon(icon)
tray.addTrayAction("开始采集", on_start, name="tray_start")
tray.addTrayAction("-", None, separator=True)
tray.start(); tray.notify("标题", "内容"); tray.showWindow(); tray.hideWindow(); tray.toggleWindow()
```

All seven share `_ShellMixin`: `register(name, widget)` / `widget(name)` / `widgets()`,
`addCommand` / `commands()`, `setSubtitle` / `setState` / `setStatus` / `status()` / `setFooterRight`.

## Differences from pulseui

* `addTool(icon, ...)` expects a real `QIcon`; `"PLAY"`-style strings are ignored here because this
  package bundles no `PulseIcon` resources.
* `ToolBarShell` uses Qt's `QToolBar` (themed) instead of pulseui's fully painted strip; the
  `addTool` / `addSeparator` / `addToolBarWidget(pushRight=)` API is identical.
* The JSON blueprint layer (`buildFromBlueprint` / `exportBlueprintPython`) works here too since
  0.3.1, including all seven shells — see `docs/compat.md` and `docs/blueprint.md`.

Screenshots of the same seven shells (light theme) live in the sibling repo under
`examples/screenshots/09_host_shell.png` … `14_tray_shell.png`.
