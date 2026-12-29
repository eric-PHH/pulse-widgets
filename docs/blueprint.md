# 蓝图（JSON → 主窗体）· pulsewidgets

一句话：**写一份 JSON，就能得到一个能跑的上位机主窗体。**

`pulsewidgets` 从 0.3.1 起自带蓝图层（独立实现，MIT，无 GPL 代码）。与 `pulseui` 侧同语义、
同名 API、同一份 `docs/templates.json`——**同一份文档，两个包都能构建**。

```python
import json, pulsewidgets as pw

spec = json.load(open("docs/templates.json"))["templates"][3]["spec"]   # toolbar_shell
win  = pw.buildFromBlueprint(spec)
win.show()
```

## 1. 七个壳

| `shell` | 形态 | 适合 |
| --- | --- | --- |
| `host` | 左侧导航 + 页头 + 页面栈 + 状态条 | 多页上位机（总览 / 工位 / 参数 / 日志） |
| `panel` | 页头 + 单页内容 + 状态条 | 一工位一窗口 |
| `menu` | 顶部菜单 + 页头 + 页面栈 | 传统桌面上位机 |
| `toolbar` | 顶部图标动作 + 页头 + 页面栈，右端可挂下拉/搜索 | 操作密集，按钮要多 |
| `dock` | 中央标签页 + 四周 `QDockWidget` | 多面板工作台（VS / Creator 式） |
| `studio` | 左工具箱 + 中央画布 + 右面板列 + 顶部选项条 | 编辑器式、一次盯一个对象 |
| `tray` | 托盘常驻 + 主窗显示/隐藏 + 托盘菜单 + 通知 | 后台采数、常驻小工具 |

## 2. spec 顶层键

```
version  shell  title  subtitle  size  theme  state  footer
commands                                          # 页头右侧命令按钮
pages / layout                                    # host, panel, menu, toolbar
menus                                             # menu
toolbar  icon_size  options_bar                   # toolbar
docks                                             # dock
tools  options_bar  canvas  panels                # studio
tray  main                                        # tray
```

## 3. 布局小语言

```python
{"widget": "WaveScope", "name": "trend", "render": {"kind": "sin"}, "min_height": 200}
{"widget": "Button", "text": "开始采集", "calls": [["setEnabled", [True]]]}
{"type": "row", "items": [...], "stretch": 1}
{"type": "column" | "grid" | "stretch", "items": [...]}
{"card": {"title": "脉冲", "body": "...", "layout": {"type": "column", "items": [...]}}}
{"type": "absolute", "items": [{"widget": ..., "x": 12, "y": 40, "width": 300, "height": 160}]}
```

公共键：`name`、`min_width` / `min_height` / `max_width`、`stretch`、`row_span` / `column_span`、
`align`；卡片还有 `fill`（内容是否撑满卡片，默认 `False` 会顶对齐、下半留空）。

**卡片内也认这套键**——写在外层会被忽略，这是老版本模板右侧空格 / 脉冲被裁的根因：

```python
{"card": {"title": "实时趋势", "stretch": 3, "fill": True, "min_height": 260,
          "layout": {"type": "column", "items": [{"widget": "TrendChart", "stretch": 1}]}}}
```

## 4. 三段式：工业页面该怎么排

上位机页面不是「卡片塞进 grid」，而是三条带：KPI 条 → 主区 → 状态条（状态条走 `footer`）。

| 带 | 内容 | 尺寸 |
| --- | --- | --- |
| KPI 条 | 产线状态 / 良品率（`PulseRing`）/ 单件节拍（`CycleTimer`）3 张卡 | `min_height` 170~180；卡里放 `PulseTrain` 要 112 |
| 主区 | 波形或趋势 `stretch 3` + 右列判定 / 负载 `stretch 1` | 判定 / 负载每张 `min_height` 170~190 |
| 状态条 | 一句话状态 + 版本或时钟 | `footer` |

`docs/templates.json` 里九份模板全部按这个排，照着改最快。

## 5. API

```python
pw.blueprintSchema()          # dict：shells / widgets / spec / layout / hints
pw.blueprintWidgetSpecs()     # 37 个控件的 {默认 kwargs, hints}
pw.BLUEPRINT_WIDGETS          # {类名: 类}
pw.BLUEPRINT_EXAMPLE          # 最小可跑 spec（host 壳）
pw.buildFromBlueprint(spec)   # -> QMainWindow
pw.populateBlueprint(shell, spec)   # 往自己手搭的壳里填内容
pw.exportBlueprintPython(spec)      # -> 可运行 .py 源码字符串
```

`exportBlueprintPython` 与本仓库外的展开式不同：这里输出 **SPEC 常量 + `buildFromBlueprint(SPEC)`**。
原因是 spec 里的字符串图标要在本地解析（本包没有 `PulseIcon`），展开成字面调用反而会丢图标。

## 6. 六个坑（照抄会踩）

1. `{'widget': 'stretch'}` 非法 → 用 `{'type': 'stretch'}`。
2. `ComboBox` 没有 items setter → `"calls": [["addItems", [["A", "B"]]]]`。
3. 页面 route 别和控件 `name` 撞：页面叫 `trendpage`，控件叫 `trend`（`findChild` 会先命中容器）。
4. 字符串图标在这里**直接忽略**（无 `PulseIcon`）：要图标就传 `QIcon`，或先 `pw.icon("PLAY")` 之类自备。
5. `TrayShell` 必须 `start()` 才有托盘图标；窗口 `closeEvent` 默认收进托盘，不退出进程。
6. 布局键写在 `{"card": {...}}` 的**内层**；写在外层（`{"card": {...}, "stretch": 2}`）会被忽略，表现为 grid 右侧空格、卡片内容顶对齐留半屏空白。

## 7. 九份现成模板

`docs/templates.json`（与 pulseui 同规格，两个包都能构建）：`host_three_pages`、`panel_station`、
`menu_shell`、`toolbar_shell`、`dock_shell`、`studio_shell`、`tray_shell`、`absolute_canvas`、
`minimal`。`tests/test_blueprint.py` 会用这份文件逐份构建 + 导出编译，保证两边不会走散。

想动手试：`examples\templates\run.bat` 打开模板启动台 —— 左边九个模板，右边「打开窗口」
直接用 `buildFromBlueprint` 建出真实窗口（`tray` 会补 `start()`），旁边就是可复制的
Python 源码 / JSON spec。

模板本身在 pulseui 主库维护（`tools/export_templates.py` 生成），本仓库这份由
`python tools/sync_templates.py`（在主库根目录跑）派生，只改 `generated_by` / `how_to` 两个说明字段；
`python tools/sync_templates.py --check` 校验有没有走散。截图由 `tools/render_templates.py` 出，
里面会给 `TrendChart` 灌一屏静态数据，否则截图上的趋势是空网格。
