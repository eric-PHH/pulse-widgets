---
name: pulsewidgets-main-window
description: 用 pulsewidgets（PySide6 / MIT）快速搭工业上位机主窗体。给出一份 JSON 蓝图即得可运行主窗（host/panel/menu/toolbar/dock/studio/tray 七种壳）；平替 pulseui 只换包名。
version: 0.3.1
---

# 用 pulsewidgets 搭工业上位机主窗体

## 何时用哪个壳

| 需求 | shell |
| --- | --- |
| 多页：总览 / 工位 / 参数 / 日志 | `host` |
| 一工位一窗口，单页密排 | `panel` |
| 传统菜单栏（文件/视图/帮助） | `menu` |
| 按钮多、要图标动作 + 右端下拉筛选 | `toolbar` |
| 多面板同时看（VS/Creator 式） | `dock` |
| 编辑器式：工具 + 画布 + 属性面板 | `studio` |
| 后台常驻、托盘小工具 | `tray` |

## 最短路径（AI 抄这段就够）

```python
import pulsewidgets as pw

SPEC = {
    "version": 2, "shell": "host", "title": "声学检测", "subtitle": "线体 A",
    "size": [1180, 720], "state": "run",
    "footer": {"left": "就绪", "right": ""},
    "commands": [{"text": "开始", "primary": True, "name": "cmd_start"}],
    "pages": [{"route": "overview", "title": "总览", "layout": {
        "type": "row", "items": [
            {"widget": "WaveScope", "name": "trend", "min_height": 200, "stretch": 1},
            {"card": {"title": "判定", "layout": {"type": "column", "items": [
                {"widget": "StatusLamp", "state": "run"},
                {"widget": "ProgressRing", "value": 97},
            ]}}},
        ]}}],
}

win = pw.buildFromBlueprint(SPEC)      # -> QMainWindow
win.show()
```

## 现成模板（抄现成的比从零写快）

`docs/templates.json` 里九份 spec（与 pulseui 同规格）：`host_three_pages` 多页上位机、
`panel_station` 单工位、`menu_shell` 菜单栏、`toolbar_shell` 工具栏、`dock_shell` 可停靠、
`studio_shell` 编辑器式、`tray_shell` 托盘、`absolute_canvas` 绝对坐标、`minimal` 最小骨架。
最省事的路径：`examples\templates\run.bat` 选一个 → 复制右侧 spec → 改 `title` 和控件
`name` → `buildFromBlueprint(spec)` 跑起来。

## API

- `buildFromBlueprint(spec) -> QMainWindow`
- `populateBlueprint(shell, spec)`：自己已经 new 了壳，只填内容
- `exportBlueprintPython(spec) -> str`：**SPEC 常量 + build 调用**（不是展开式）
- `blueprintSchema()`、`blueprintWidgetSpecs()`、`BLUEPRINT_WIDGETS`、`BLUEPRINT_EXAMPLE`

## 37 个可用控件（`widget` 取值，`blueprintWidgetSpecs()` 为准）

按钮/输入：`PrimaryPushButton` `PushButton` `TransparentPushButton` `ToolButton` `SwitchButton`
`CheckBox` `ComboBox` `LineEdit` `SearchLineEdit` `SpinBox`

展示：`BodyLabel` `StrongBodyLabel` `CaptionLabel` `SubtitleLabel` `TitleLabel` `LargeTitleLabel`
`ProgressBar` `ProgressRing` `Slider` `TableWidget` `SimpleCardWidget` `HeaderCardWidget`

工业/脉冲：`StatusLamp` `SignalTower` `CycleTimer` `BarMeter` `LevelMeter` `DialGauge` `TankGauge`
`SpectrumBars` `TrendChart` `WaveScope` `VerdictPanel` `PulseTrain` `PulseRing` `PulseBeacon`
`PulseMark`

## 六个坑

1. `{'type': 'stretch'}`，不是 `{'widget': 'stretch'}`。
2. `ComboBox` 用 `"calls": [["addItems", [["A","B"]]]]`。
3. 页面 route 与控件 `name` 别同名（`trendpage` vs `trend`）。
4. 字符串图标走本包自带的 `pulsewidgets.icon`（23 个名字，如 `"PLAY"`），未知名字返回空 `QIcon`；真 `QIcon` 原样透传。
5. `TrayShell` 要 `shell.start()`；关闭默认收托盘。
6. 深色/浅色走 `setTheme`；截图脚本不要设 `QT_QPA_PLATFORM`，否则中文变方块（pytest 里才用 offscreen）。
