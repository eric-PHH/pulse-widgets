---
name: pulsewidgets-main-window
description: 用 pulsewidgets（PySide6 / MIT）快速搭工业上位机主窗体。给出一份 JSON 蓝图即得可运行主窗（host/panel/menu/toolbar/dock/studio/tray 七种壳）；平替 pulseui 只换包名。
version: 0.3.2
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

## 工业页面三段式（照这个排，AI 最容易出「像上位机」的界面）

一张页面分三层，别把卡片平铺进 grid：

0. **报警条**（可选但很值）：页面第一行放一条 `AlarmBar`，高 41（`compact` 约 33），
   写"当前最该被看见的那件事"——`level`（error/warning/ok/info）+ 文案 + 时间 + `count` 条数胶囊；
   `error` 自带呼吸，不用自己写定时器。
1. **KPI 条**：3 张卡一行，`min_height` 取 170~180（脉冲串放卡里要 132 才不会裁刻度）；
2. **主区**：左边波形/趋势 `stretch 3`，右边一列判定 + 负载，每张 `min_height` 170~200；
   窄栏（320 左右）里放 `CTHistogram` 看节拍分布很合适（上限药丸会自动挪位）；
3. **状态条**：走 `footer`，别塞进页面。

想让界面一眼"像产线在跑"，靠的是这几处语义，不是配色：KPI 卡补"良品 1247 · 不良 37"、
趋势挂 `"calls": [["setThresholds", [[[-35, "#b02a1f", "噪声上限"]]]]]`、
判定卡下面写"NG 主因：气隙超差 18 · 装配偏心 11"、负载卡写"报警上限：主轴 85% · 气耗 120 L/min"。

```python
{"type": "column", "spacing": 10, "items": [
    {"type": "row", "spacing": 10, "items": [
        {"card": {"title": "产线状态", "min_height": 176, "stretch": 2,
                  "layout": {"type": "row", "items": [{"widget": "StatusLamp", "state": "run"},
                                                     {"widget": "SignalTower", "stretch": 1}]}}},
        {"card": {"title": "良品率", "min_height": 176, "stretch": 2,
                  "layout": {"type": "row", "items": [{"widget": "PulseRing", "value": 97,
                                                      "unit": "%", "min_width": 130, "stretch": 1}]}}},
    ]},
    {"type": "row", "spacing": 10, "stretch": 1, "items": [
        {"card": {"title": "实时趋势", "stretch": 3, "fill": True,
                  "layout": {"type": "column", "items": [
                      {"widget": "TrendChart", "name": "trend", "series": ["振动 dB", "声压 dB"],
                       "min_value": -60, "max_value": 0, "stretch": 1}]}}},
        {"type": "column", "spacing": 10, "stretch": 1, "items": [
            {"card": {"title": "判定", "min_height": 190, "stretch": 1,
                      "layout": {"type": "column", "items": [
                          {"widget": "VerdictPanel", "name": "verdict", "verdict": "ok",
                           "min_height": 96, "stretch": 1}]}}},
        ]},
    ]},
]}
```

要点：卡片内写 `stretch` / `min_height` / `fill` / `row_span` / `column_span` / `min_width`，
它们与写在 widget 项上是同一套键，`fill: True` 才会把内容撑满卡片（默认顶对齐，下半会空）。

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

## 39 个可用控件（`widget` 取值，`blueprintWidgetSpecs()` 为准）

按钮/输入：`PrimaryPushButton` `PushButton` `TransparentPushButton` `ToolButton` `SwitchButton`
`CheckBox` `ComboBox` `LineEdit` `SearchLineEdit` `SpinBox`

展示：`BodyLabel` `StrongBodyLabel` `CaptionLabel` `SubtitleLabel` `TitleLabel` `LargeTitleLabel`
`ProgressBar` `ProgressRing` `Slider` `TableWidget` `SimpleCardWidget` `HeaderCardWidget`

工业/脉冲：`StatusLamp` `SignalTower` `CycleTimer` `AlarmBar` `CTHistogram` `BarMeter` `LevelMeter`
`DialGauge` `TankGauge` `SpectrumBars` `TrendChart` `WaveScope` `VerdictPanel` `PulseTrain`
`PulseRing` `PulseBeacon` `PulseMark`

## 六个坑

1. `{'type': 'stretch'}`，不是 `{'widget': 'stretch'}`。
2. `ComboBox` 用 `"calls": [["addItems", [["A","B"]]]]`。
3. 页面 route 与控件 `name` 别同名（`trendpage` vs `trend`）。
4. 字符串图标走本包自带的 `pulsewidgets.icon`（23 个名字，如 `"PLAY"`），未知名字返回空 `QIcon`；真 `QIcon` 原样透传。
5. `TrayShell` 要 `shell.start()`；关闭默认收托盘。
6. 深色/浅色走 `setTheme`；截图脚本不要设 `QT_QPA_PLATFORM`，否则中文变方块（pytest 里才用 offscreen）。
7. `{"card": {...}}` 的布局键要写在卡片内层（`{"card": {"title": ..., "stretch": 2, "column_span": 2}}`）；
   写在外层 `{"card": {...}, "stretch": 2}` 会被忽略 —— 这就是模板里 grid 右侧空格、脉冲被卡边裁掉的老原因。

## 深浅两套

同一份 spec 用 `--dark` 渲一遍就是深色版：`python tools/render_templates.py --dark`。壳层的页签条、停靠面板、菜单栏都按 token 上色，切 `ThemeManager.instance().set_theme("dark")` 之后不需要重建界面。
