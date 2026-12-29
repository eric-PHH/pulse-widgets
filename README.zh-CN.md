# Pulse-Widgets

**面向 PySide6 的实时看板控件库 —— 流式折线、仪表盘、KPI 卡片、状态灯，全部纯 QPainter 手绘。**

[English](README.md) | 简体中文

[![PyPI](https://img.shields.io/pypi/v/pulse-widgets)](https://pypi.org/project/pulse-widgets/)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://pypi.org/project/pulse-widgets/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

![画廊 · 亮色主题](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/gallery-light.png)

```bash
pip install pulse-widgets
pulse-widgets        # 或者：python -m pulsewidgets.gallery
```

---

## 为什么再造一套控件

做监控看板，最后往往是几十个 QSS 文件、一堆位图图标，加上每个控件各写一套换肤逻辑；一到 150% 缩放就错位，客户一说要换品牌色就全盘重来。这套控件反过来做：

- **纯 QPainter 绘制。** 没有一个 QSS 皮肤、没有图片、没有图标字体、没有资源目录。唯一依赖是 `PySide6-Essentials`。
- **为流式数据而生。** 线程安全的环形缓冲区接收工作线程送来的采样，脏标记调度器把重绘合并到 30 fps；空闲控件重绘次数为 **0**（有测试断言守着）。
- **密集数据不卡。** 每像素超过两个采样点时，序列自动收敛成 min/max 包络；4 条 5000 点的曲线单帧约 10 ms。
- **一个主题对象管全局。** `ThemeManager` 发布语义令牌（配色、字号、动效、圆角）。切换明暗或更换强调色，所有控件（包括缓存的卡片背景）立即重绘。
- **出图不用截图。** `render_to_image(w, h, dpr=2)` 直接给出任意像素密度的干净 PNG，报告、PDF、测试基线都能用。
- **工业 HMI 语义。** 阈值区间带、分区仪表、目标刻度、告警角标、状态灯 —— 这是产线看板的词汇，不是图表演示的词汇。

## 安装

```bash
pip install pulse-widgets
```

- Python 3.10+
- `PySide6-Essentials >= 6.8`（自动安装）。装完整的 `PySide6` 也可以，代码只用到 `QtCore`、`QtGui`、`QtWidgets`。

## 快速上手

```python
from PySide6.QtWidgets import QApplication
from pulsewidgets import LiveLineChart, ThemeManager, Threshold

app = QApplication([])
ThemeManager.instance().set_theme("dark")

chart = LiveLineChart()
chart.add_series("cpu", color="#5B8DEF")
chart.set_window(60)                                # 屏幕上保留多少秒历史
chart.set_thresholds([Threshold(200, 400, "warning")])
chart.resize(720, 360)
chart.show()

for i in range(50):                                 # 实际使用放在 QTimer 里
    chart.append("cpu", i * 0.1, 30 + (i * 7) % 25)

app.exec()
```

数据以 `(时间戳秒, 数值)` 追加；`NaN`、`±Inf` 会被丢弃，时间戳轻微乱序也能处理，`append` 可以在工作线程调用 —— 只有属性修改和绘制必须留在 GUI 线程。

## 控件一览

| 控件 | 用途 | 要点 |
|---|---|---|
| `LiveLineChart` | 多序列实时折线 | 时间窗口、自动/固定 Y 轴、阈值带、悬停十字线、包络降采样、暂停冻结 |
| `RadialGauge` | 弧形 / 指针仪表 | 分区配色、目标标记、数值缓动、告警呼吸、自定义格式化 |
| `StatCard` | KPI 卡片 | 数值缓动、环比胶囊（上升/下降语义配色）、迷你趋势、状态圆点、可点击 |
| `LiveBarChart` | 竖向 / 横向条形 | 高度缓动、最大值高亮、数值标签、悬停提示 |
| `LampChip` | 状态指示灯 | ok / info / warning / error / offline，可呼吸 |
| `StatusLamp` / `SignalTower` | 工业信号灯 | 光晕 + 呼吸，`LampState` 枚举，红/黄/绿三色塔与蜂鸣器 |
| `BarMeter` / `TankGauge` / `DialGauge` | 工业数显 | 阈值刻度、峰值保持、上下限虚线、分区着色指针表带缓动 |
| `TrendChart` | 工业趋势图 | 多通道、阈值线、网格、图例 |
| `LevelMeter` / `SpectrumBars` | 工业电平显示 | 分段 LED 分区着色、峰值保持、OVL 过载；1/3 倍频程柱带 dB 网格、峰值线与按电平着色 |
| `VerdictPanel` / `CycleTimer` | 判定与节拍 | OK/NG 大字、计数与良率、闪烁；节拍计时超目标转红 |
| `PulseRing` / `PulseBeacon` | Pulse 母题反馈 | 呼吸环 + 进度弧 + 一次性扩散波纹；信标按状态色周期外扩、周期可调 |
| `PulseTrain` / `PulseMark` | 触发脉冲与品牌标记 | 方波触发串带周期/占空/触发打点自右向左滚动；ECG 波形 + 字标 + 标语 |
| `WaveScope` | 迷你数字示波器，1–4 通道 | 正弦 / 方波 / 三角 / 锯齿 / 脉冲 / 心电 / 扫频 / 噪声，每通道独立可见周期数、占空比、幅度、直流偏移；多路叠加自带配色和底部 Vpp / RMS 读数行；可选触发电平线（穿越点打琥珀色标记）、横向标尺读数、RUN / STOP 冻结与扫动动画，另有 `sampleWave()` 取样本 |
| `AlarmBadge` | 未确认告警角标 | 闪烁、等级、点击确认信号 |
| `ChartWidget` | 自绘控件基类 | 主题令牌、卡片背景缓存、`render_to_image`、自动接入重绘调度 |
| `FramelessWindow` | 窗口外壳 | 自绘标题栏、DWM 阴影、8 向缩放、Win11 Mica / 亚克力背景、贴靠布局、深色标题栏同步 |
| `TitleBar` / `TitleBarButton` | 标题栏与三键 | 图标 + 标题 + 副标题，悬停/按下态自绘，可单独使用 |
| `Button` / `IconButton` / `Tag` | 表单控件 | 四种按钮形态、图标按钮、彩色标签，悬停/按下/焦点全部自绘 |
| `Switch` / `CheckBox` / `RadioButton` | 开关类 | 拨动与勾选带缓动，`RadioGroup` 负责互斥 |
| `ComboBox` | 下拉选择 | 自绘弹层（带阴影与圆角）、键盘导航、禁用项自动跳过、可设最大可见行数 |
| `LineEdit` / `PasswordLineEdit` / `SearchLineEdit` | 输入框 | 编辑内核保留原生 QLineEdit（光标、撤销、中文输入法），边框与焦点环、错误态自绘，清除 / 按住显示 / 搜索按钮在框内命中测试 |
| `Menu` / `MenuItem` | 弹出菜单 | 自绘卡片与行，支持子菜单、勾选项、快捷键列、方向键导航、贴边翻转、超长滚动 |
| `InfoBar` | 消息条 | 四种语义状态、自绘图标字形、可选操作与关闭，滑入淡出、悬停暂停自动关闭，`show_in()` 可做顶部堆叠浮层 |
| `TabView` / `TabEntry` | 页签 | 自绘页签条，强调色下划线滑动切换，单页可固定不给关闭按钮，方向键导航，溢出时横向滚动，页签内容可以是任意控件 |
| `NavigationSidebar` / `NavItem` | 侧边导航 | 分组可折叠，行可带图标与计数胶囊，选中态是强调色胶囊 + 左侧竖条并纵向滑动，支持方向键 |
| `Breadcrumb` / `Crumb` | 面包屑 | 上级可点、当前加粗，`truncate_to()` 回退一级，宽度不够时中段折成 `…` |
| `Pagination` | 分页 | 1 起页，`‹ ›` 箭头，`…` 点击按窗口步进，当前页强调色胶囊，`max_buttons` 控槽位 |
| `ProgressBar` / `ProgressRing` | 进度 | 确定进度与不确定动画，环形进度带居中百分比 |
| `CardWidget` / `SimpleCardWidget` / `HeaderCardWidget` | 卡片 | 圆角填充、边框、阴影全部自绘，可开启 `clicked` 悬停态，内容放 `body` |
| `InfoBadge` | 计数徽标 | 分级别配色，空文本画成圆点，`attach_to()` 钉在任意控件角上并跟随缩放 |
| `Pivot` / `SegmentedWidget` | 切换条 | `routeKey` 条目 + 180 ms 滑动下划线；同 API 的分段控件画成圆角胶囊 |
| `Slider` | 滑块 | 横竖皆可，点击跳转、滚轮与键盘步进，强调色填充 + 悬停放大的手柄 |

## 窗口外壳

`FramelessWindow` 保留原生 `WS_THICKFRAME`（这样 DWM 才会画阴影、系统才会处理缩放），
自己在 `WM_NCCALCSIZE` / `WM_NCHITTEST` 里去掉可视边框并接管命中测试，标题栏和控件共用一套
主题令牌。Windows 11 上可以向系统申请 Mica / Mica Alt / 亚克力材质，其它平台退回纯色背景。

```python
from pulsewidgets import FramelessWindow

window = FramelessWindow(backdrop="mica", title="我的应用", subtitle="v1.0")
window.set_content(my_page)
window.resize(1200, 780)
window.show()
```

![窗口外壳 · 亮色](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/window-light.png)

细节见 [`docs/window.md`](docs/window.md)。

## 上位机主窗体骨架

从头搭一个上位机，每次都要拼四样东西：侧边导航、带产线名和命令按钮的页头、页面栈、
状态条。`HostShell` 就是这套骨架，你只管往里塞自己的页面：

```python
from pulsewidgets import HostShell, TrendChart

host = HostShell("声学检测上位机", "线体 A · 三工位", footer={"left": "就绪", "clock": True})
host.addCommand("开始采集", on_start, primary=True)
host.addCommand("停止", on_stop)
host.setState("run", "运行中")

page = TrendChart(channels=["CH1", "CH2"])
host.addPage("overview", page, "总览")
host.addPage("params", settings_page, "参数")
host.goto("params")
```

`PanelShell` 是单页版（页头 + 内容区 + 状态条，没有侧栏），一个工位一个窗口、或者嵌进别的
界面时用。两者共用 `ShellHeader` / `ShellFooter`，带控件登记表（`register()` / `widget()` /
`widgets()`），构造参数与 `pulseui` 一致——平替时只改 import 那一行。

![上位机主窗体骨架 · 亮色](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/scaffold-light.png)

图标：本包不带图标文件，`icon("PLAY")` 由 `QPainter` 现画（23 个名字：`PLAY`、`PAUSE`、
`STOP`、`SYNC`、`REFRESH`、`SEARCH`、`SAVE`、`HEART`、`HOME`、`SETTINGS`、`CAMERA`、
`POWER`、`BELL`、`EDIT`、`DELETE`、`FOLDER`、`CHART`，另有 `ADD` / `CLOSE` / `CHECK`），
颜色跟随主题，所以 `icon="HOME"` 在壳和工具栏里都能用；传 `QIcon` 依旧原样透传。

## 七种主窗体，一份 JSON

`HostShell`、`PanelShell` 之外还有五种，签名与 `pulseui.scaffold.shells` 逐个对齐：
`MenuShell`（菜单栏）、`ToolBarShell`（深色图标工具条 + 右端下拉）、`DockShell`（中央标签页 +
四向停靠面板）、`StudioShell`（工具箱 + 选项条 + 画布 + 面板列）、`TrayShell`（托盘常驻）。

| 工具栏 | 可停靠 | 编辑器式 |
|---|---|---|
| ![工具栏壳](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/template-toolbar_shell.png) | ![停靠壳](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/template-dock_shell.png) | ![编辑器壳](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/template-studio_shell.png) |

**蓝图层**（0.3.1 起）：写一份 JSON 就得到一个能跑的主窗体，而且 `pulseui` 仓库里那份
`docs/templates.json` 九份模板在本包原样构建：

```python
import json, pulsewidgets as pw

spec = json.load(open("docs/templates.json"))["templates"][3]["spec"]   # toolbar_shell
win = pw.buildFromBlueprint(spec)        # -> QMainWindow
win.show()
```

`exportBlueprintPython` 输出的是「SPEC 常量 + `buildFromBlueprint(SPEC)`」的可运行源码
（不是展开成字面量调用，因为字符串图标要在本地解析）。详见
[`docs/blueprint.md`](docs/blueprint.md)、[`docs/compat.md`](docs/compat.md) 和给 AI 用的
[`docs/skills/main-window-blueprint/SKILL.md`](docs/skills/main-window-blueprint/SKILL.md)。

想看真的、不是截图：`examples\templates\run.bat` 打开**模板启动台**——左边九个模板，
点「打开窗口」就把选中的壳当成独立窗口建出来（`tray` 会自动起托盘图标），右边那栏直接给出
可复制的 Python 源码或 JSON spec，改标题和控件 `name` 就是自己的上位机。

![模板启动台](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/demo-templates-launcher.png)

## 控件画廊

画廊随 wheel 一起发布：装完直接 `pulse-widgets`（或 `python -m pulsewidgets.gallery`），每个控件都有实时数据、控制条和可直接复制的示例代码。

![画廊 · 暗色主题](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/gallery-dark.png)

| | |
|---|---|
| ![折线图](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/line-light.png) | ![仪表盘](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/gauge-light.png) |
| ![统计卡片](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/card-light.png) | ![条形图](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/bars-light.png) |

![表单控件](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/controls-light.png)

## 主题

```python
from pulsewidgets import ThemeManager

theme = ThemeManager.instance()
theme.set_theme("dark")        # "light" | "dark"
theme.toggle()
theme.set_accent("#FF6A00")    # 任意强调色
theme.follow_system()          # 跟随系统深浅色
```

所有控件订阅 `themeChanged`，基于 `ChartWidget` 扩展自己的控件也自动获得同样的能力：

```python
from pulsewidgets import ChartWidget

class MyTile(ChartWidget):
    def paint_content(self, painter, rect):
        painter.fillRect(rect, self.tokens.palette.accent)   # 取到的永远是最新令牌
```

令牌覆盖 `palette`（背景/表面/卡片/文字/语义色/网格/坐标轴）、`typography`（display/title/body/caption/value）、`motion`（动效时长）与 `shape`（圆角、间距、线宽）。详见 [docs/theming.md](docs/theming.md)。

## 离屏出图

```python
image = chart.render_to_image(1200, 480, dpr=2.0)   # 物理像素 2400 × 960
image.save("report.png")
```

所有控件都支持，不需要窗口可见；测试套件也用它来断言"确实画出了东西"。

## 性能

`pytest -m slow` 的实测（离屏光栅、900 × 420、4 序列 × 5000 点、CPython 3.14 / PySide6 6.12、笔记本）：

| 场景 | 开销 |
|---|---|
| 4 × 5000 点，走包络路径 | 约 10 ms/帧 |
| 控件空闲、数据无变化 | 0 次重绘 |

调度器以 30 fps 心跳，只重绘被标记为脏的控件，所以一屏图表在没数据时几乎不耗 CPU。

## 分层结构

```
data    → 仅标准库        环形缓冲、序列、滑动统计
core    → 仅 QtCore/QtGui 刻度、几何、缓动、调度器、绘制辅助
theme   → QtGui + 标准库  语义令牌、明暗配色、ThemeManager
widgets → QtWidgets       六个控件，全部 QPainter
gallery → widgets         随包发布的演示窗口
```

层间依赖由测试守住：`data` 不导入 Qt，`core` 不导入 `QtWidgets`。

## 兼容性

只支持 Qt 6，Qt 5 / PyQt5 不在范围内。CI 在 CPython 3.10–3.13 上离屏跑全部测试，开发环境为 Windows 11 + PySide6 6.12。

主要目标是 Windows：DWM 材质、贴靠布局、缩放循环都是原生实现。macOS 用 `NSVisualEffectView` 做同等材质，需要可选依赖 `pip install "pulse-widgets[mac]"`（即 `pyobjc-framework-Cocoa`）；没装时以及 Linux 上，窗口回退为纯色背景。

### 与 `pulseui` 同名可平替

`pulseui` 是同一作者的 PyQt5 版本（GPL-3.0-or-later）。`pulsewidgets.compat` 提供同一套类名、方法名与信号名 —— `PushButton`、`PrimaryPushButton`、`SwitchButton`、`RoundMenu`、`TabWidget`、`BreadcrumbBar`、`FramelessMainWindow`、`Theme`、`setTheme` 等 —— 迁移时每个模块只改一行 import，实现仍是各自的。用 `pulseui` 原名写的控件（`CardWidget`、`InfoBadge`、`Pivot`、`SegmentedWidget`、`Slider` 以及工业那一组）也从 `pulsewidgets` 和 `pulsewidgets.compat` 直接导出，`routeKey` / `setClickEnabled` / `attach_to` 这类写法一致。承诺由 `compat/target_api.json` 加 `tests/test_api_parity.py` 机器校验，对照表与明确不做的部分见 [docs/compat.md](docs/compat.md)。

## 路线图

- [ ] `LiveLineChart` 滚轮缩放与拖拽平移
- [ ] `Heatmap` 与 `Histogram` 控件
- [x] 提取 Windows 11 系统强调色（`ThemeManager.follow_system_accent()`）
- [ ] Qt Designer 插件（promote-to 自定义控件）

欢迎提 issue 和 PR，见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 开发

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"          # Windows
# source .venv/bin/activate && pip install -e ".[dev]"   # macOS / Linux

python -m pytest -q            # 单元 + 离屏控件测试
python -m pytest -q -m slow    # 性能冒烟测试
python -m ruff check src tests
python tools/render_screenshots.py   # 重新生成 docs/images
```

## 许可证

MIT，见 [LICENSE](LICENSE)。代码按公开的 Fluent Design 语言从零实现，不含 GPL 社区代码，也没有拷贝任何 QSS、图标或字体。