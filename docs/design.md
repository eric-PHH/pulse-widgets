# Pulse-Widgets 实时数据可视化控件库 — 设计

日期：2026-12-23（2026-12-24 随 v0.1.0 开源修订）
状态：已实施，v0.1.0 以 MIT 许可发布
定位：开源控件库（PyPI 发布名 `Pulse-Widgets`，导入名 `pulsewidgets`）
参考：`PyQt-Fluent-Widgets` 公开 Gallery（仅参考交互与视觉，未使用其中任何代码或资产）、`VogueControl`（工程范式：Controls + DemoApp + Tests + docs）

## 1. 目标与定位

`Pulse-Widgets`（导入名 `pulsewidgets`）是面向 PySide6 桌面应用的**实时数据可视化控件库**。首版聚焦“实时监控 / 看板”场景，做一套可以持续扩展的底座 + 5 个旗舰控件，并用一个监控看板 Demo 验证整体体验。

差异化：

1. **真·实时**：环形缓冲 + 帧合并调度 + min-max 抽稀；数据暂停或窗口隐藏时零重绘、零 CPU。
2. **Fluent 亮/暗双主题**：所有颜色来自语义 token，整库即时换肤；不依赖 QSS。
3. **纯 QPainter 矢量自绘**：运行时仅依赖 PySide6；高 DPI 清晰；屏幕渲染与离屏导出走同一条绘制路径。

### 非目标（本版不做）

- 不做地图、3D、关系图、桑基图、树图等重型图表
- 不做 ECharts / QtWebEngine 路线，不做代码编辑器、聊天、图像处理
- 不做无边框窗口 / Mica 桌面外壳，Demo 用普通 `QMainWindow`
- 不做 GPU 后端（仅预留 `RenderBackend` 抽象位）
- 不做授权 / 激活 / 安装器
- 不做多进程渲染、不做触屏手势
- 不做高对比度 / 色盲专用主题（色板保证色弱可辨，但不做专用模式）

## 2. 技术基线

| 项 | 决定 |
|---|---|
| 绑定 | PySide6 ≥ 6.8（在 6.12.x 验证），LGPL，商业友好 |
| Python | 3.10 ~ 3.14（开发机 3.14 验证） |
| 运行时依赖 | 仅 PySide6；不引入 numpy / pandas / pyqtgraph / QtCharts |
| 构建 | `pyproject.toml` + hatchling；`src/` 布局 |
| 测试 | pytest + pytest-qt，`QT_QPA_PLATFORM=offscreen` 无头运行 |
| 代码规范 | ruff（format + lint） |
| 绘制 | 100% QPainter；不使用 QSS 样式表（唯一例外：`LineEdit` 内部一行 `background: transparent; border: none;`，用来关掉系统样式画在自绘圆角框上的方形输入框底，见 `docs/widgets.md`） |
| 字体 | 系统字体族回退，不打包字体文件 |
| 命名 | 包 `Pulse-Widgets`，导入 `pulsewidgets`，命名空间 `pulsewidgets` |

## 3. 工程布局

```
Pulse-Widgets/
├─ pyproject.toml
├─ README.md
├─ src/pulsewidgets/
│  ├─ __init__.py                 # 公共 API 汇总导出
│  ├─ py.typed
│  ├─ theme/
│  │  ├─ tokens.py                # ThemeTokens / Palette / Typography / Motion（frozen dataclass）
│  │  ├─ light.py                 # 亮色 token
│  │  ├─ dark.py                  # 暗色 token
│  │  ├─ series.py                # 图表系列色板（亮/暗两套）
│  │  └─ manager.py               # ThemeManager（QObject，themeChanged 信号）
│  ├─ core/
│  │  ├─ paint.py                 # PainterScope、路径缓存、圆角/阴影、文本基线
│  │  ├─ animation.py             # Easing、Tween、AnimationDriver（时钟可注入）
│  │  ├─ scheduler.py             # RepaintScheduler：脏标记 + 帧节流 + 暂停
│  │  ├─ scale.py                 # nice ticks、线性/时间轴映射、数值/时间格式化
│  │  └─ geometry.py              # 极坐标、弧段、min-max 抽稀
│  ├─ data/
│  │  ├─ ring.py                  # SeriesRingBuffer（线程安全）
│  │  ├─ series.py                # Series / TimeWindow
│  │  └─ stats.py                 # min/max/avg/last/delta/trend（增量维护）
│  └─ widgets/
│     ├─ base.py                  # ChartWidget 基类
│     ├─ line_chart.py            # LiveLineChart
│     ├─ gauge.py                 # RadialGauge
│     ├─ stat_card.py             # StatCard + Sparkline
│     ├─ bar_chart.py             # LiveBarChart
│     └─ status.py                # StatusLamp / AlarmBadge
│  └─ gallery/                   # 随包发布的画廊（python -m pulsewidgets.gallery）
│     ├─ app.py                  # 入口
│     ├─ window.py               # 侧边栏 + 页栈 + 主题/强调色控制
│     ├─ pages.py                # 每个控件一页
│     ├─ dashboard.py            # 组合看板
│     └─ simulator.py            # 10Hz 模拟数据源
├─ examples/gallery/             # 打包运行三件套（app.py / app.md / build.bat / run.bat / gallery.spec）
├─ tools/                        # render_screenshots.py、make_icon.py
├─ tests/
│  ├─ conftest.py                 # offscreen 平台、qapp fixture
│  ├─ test_ring.py  test_scale.py  test_geometry.py  test_theme.py
│  ├─ test_animation.py  test_scheduler.py  test_stats_series.py
│  ├─ test_gallery.py
│  ├─ test_widgets_offscreen.py
│  └─ out/                        # 视觉回归 PNG（非 golden，已 gitignore）
├─ docs/                          # quickstart / widgets / theming / architecture / gallery
└─ .gitignore
```

分层依赖规则（由测试静态检查保证）：

```
data   → 仅标准库（禁止 import PySide6）
core   → 仅 PySide6.QtCore / QtGui（禁止 import QtWidgets）
theme  → 仅 QtGui（QColor/QFont）+ 标准库
widgets→ core + data + theme + QtWidgets
demo   → widgets
```

## 4. 架构

### 4.1 theme

`ThemeTokens` 为 frozen dataclass，包含四组：

- `Palette`：`bg`、`surface`、`card`、`border`、`text`、`text_secondary`、`text_disabled`、`accent`、`accent_hover`、`accent_pressed`、`success`、`warning`、`error`、`grid`、`axis`、`overlay`（提示框背景）、`shadow`
- `Typography`：`display`(28/600)、`title`(20/600)、`body`(14/400)、`caption`(12/400)、`mono_value`(32/600)；字体族回退链 `Segoe UI Variable → Segoe UI → Microsoft YaHei UI → sans-serif`
- `Motion`：`fast`=150ms、`normal`=200ms、`slow`=300ms，标准缓出
- `Shape`：`radius_control`=4、`radius_card`=8、`spacing_xs/s/m/l`=4/8/12/16/24、`border_width`=1

`ThemeManager`：

- 单例（`ThemeManager.instance()`），持有当前 `ThemeTokens` 与系列色板
- `set_theme("light"|"dark")`、`toggle()`、`themeChanged = Signal(object)`
- `set_accent(QColor)` 可在当前主题上覆盖强调色，派生 hover/pressed 变体
- `follow_system()` 可选（读 `QStyleHints.colorScheme()`，不可用则回退 light）
- 控件在 `showEvent` 订阅、`hideEvent` 取消订阅；析构时断开

### 4.2 core

- `paint.py`：`PainterScope` 上下文管理器（保存/恢复 pen/brush/font/antialias）；`rounded_rect_path(w,h,r)` 带缓存；`draw_text` 统一基线与省略号；`draw_card(painter, rect, tokens, elevation)` 绘制 Fluent 卡片（填充、1px 边框、两级柔和阴影）
- `animation.py`：`Easing`（linear/ease_out_cubic/ease_in_out_cubic）；`Tween` 持 `start/end/duration/clock`，`value_at(now)`；`AnimationDriver` 内部 `QTimer` 于 16ms 步进，无运行中 Tween 时自动停止；测试可注入 `ManualClock`
- `scheduler.py`：`RepaintScheduler` 单例持一组弱引用控件；控件 `mark_dirty()` 后由 33ms（30fps，可配置）节流定时器统一 `update()`；`pause()`/`resume()`；隐藏控件自动跳过；暴露 `paint_count` 计数器供测试断言“空闲零重绘”
- `scale.py`：`nice_ticks(lo, hi, target_count)` 1-2-5 步进；`LinearScale` / `TimeScale`（`domain → pixel` 双向映射）；`format_number`（K/M/B，保留位数）；`format_time`（`mm:ss` / `HH:mm:ss` 按窗口长度）
- `geometry.py`：`polar_to_cartesian`、`arc_segment_path`、`minmax_downsample(xs, ys, columns)` 返回每列 `(x, y_min, y_max)` 包络，保证极值不丢

### 4.3 data

`SeriesRingBuffer`：

- 定长 `array('d')` 两条（时间戳、数值）或 Python list；`append(t, v)` 在 `threading.Lock` 下写入，O(1)
- `extend(pts)` 批量；`slice_since(t0)` 返回窗口内数据（时间有序，二分定位起点）
- `latest(n)`、`clear()`、`__len__`、`capacity`
- 时间戳回退（乱序/重复）时按“后写覆盖”语义追加，不抛异常
- `NaN/Inf` 在入口过滤，不进入缓冲

`Series`：`name`、`color`（None 时用主题系列色板按序分配）、`visible`、`width`、`area`、`buffer`

`TimeWindow`：`seconds`（None=全部）、`follow`（跟随最新）、`frozen_at`（冻结时刻）；`freeze()`/`unfreeze()`；冻结后新数据仍进入缓冲，只影响视图

`stats.py`：`RunningStats` 维护 `min/max/sum/count/last`，支持 `reset`；`delta()`、`trend()` 基于最近窗口

### 4.4 widgets

`ChartWidget(QWidget)` 基类职责：

- 主题订阅、字体缓存（按 token 签名失效）
- 内容区计算（`content_rect`，含边距/图例/轴标签预留）
- **背景层缓存**：卡片底、圆角、描边、阴影绘制到 `QPixmap`（按 `devicePixelRatio` 分配），主题/尺寸/DPI 变化才失效；网格、坐标轴、时间标签随窗口滚动，逐帧重绘（开销很小）
- **动态层**：每帧只绘制曲线/指针/柱体/数值
- 空状态（无数据/暂停）居中提示
- 悬停跟踪（`setMouseTracking(True)`）、十字线、最近点命中（阈值 8px）
- `render_to_image(width, height, dpr=1.0) -> QImage`：离屏走同一条绘制路径
- `resizeEvent` 置脏；`devicePixelRatioF` 变化时重建缓存

### 4.5 实时刷新链路

```
任意线程：series.append(ts, v) 或 chart.append(name, ts, v)
        → 环形缓冲写入（加锁）
        → scheduler.mark_dirty(widget)（原子 flag，不直接跨线程 update）
UI 线程：RepaintScheduler 33ms 合并 → widget.update()
        → paintEvent：
            静态层 QPixmap 命中缓存 → drawPixmap
            动态层：
              取窗口数据 → 视口宽度像素列数 × 2 阈值判断
              需要时 minmax_downsample → 绘制线/面积
              仪表/卡片只做 Tween 插值绘制
```

约束：

- 30fps 是默认上限；`set_target_fps(15|30|60)`
- 暂停/隐藏/无动画 → 调度器无定时器运行
- 不在 `paintEvent` 内做数据拷贝以外的分配大户操作；路径对象复用
- 跨线程只保证 `append` / `extend` 安全；改主题、加系列等结构变更必须在 UI 线程

### 4.6 线程模型

- 数据写入：任意线程（锁保护）
- 结构变更（`add_series`、`set_*`）：主线程（文档明示）
- 重绘：主线程
- 不使用 `QThread`、不做渲染线程；着色与绘制都在 UI 线程完成

## 5. 主题规范

| Token | Light | Dark |
|---|---|---|
| bg | `#F3F3F3` | `#202020` |
| surface | `#FFFFFF` | `#2B2B2B` |
| card | `#FFFFFF` | `#2D2D2D` |
| border | `rgba(0,0,0,0.08)` | `rgba(255,255,255,0.08)` |
| text | `#1A1A1A` | `#FFFFFF` |
| text_secondary | `#5C5C5C` | `#A6A6A6` |
| accent | `#0078D4` | `#60CDFF` |
| success | `#0F7B0F` | `#6CCB5F` |
| warning | `#9D5D00` | `#FCE100` |
| error | `#C42B1C` | `#FF99A4` |
| grid | `#E5E5E5` | `#3A3A3A` |
| axis | `#C7C7C7` | `#4A4A4A` |

系列色板（8 色，亮暗分别校准）：

- Light：`#0078D4 #D83B01 #107C10 #6B3FA0 #00838F #C42B1C #8A6D00 #B04A8C`
- Dark：`#4CC2FF #FF8C5A #6CCB5F #C08BFF #3CC7D0 #FF99A4 #FCE100 #FF8AD0`

对比度：正文与背景、次级文字与卡片背景均满足 WCAG AA（≥4.5:1）；由测试断言。

## 6. 控件规格

### 6.1 LiveLineChart

API：

```python
add_series(name: str, color: QColor | None = None, capacity: int = 5000) -> Series
remove_series(name: str) -> None
append(name: str, t: float, v: float) -> None        # 线程安全
append_many(name: str, pts: Sequence[tuple[float, float]]) -> None
set_window(seconds: float | None)                     # None = 全部
set_follow(follow: bool)                              # 跟随最新
freeze(t: float | None = None) / unfreeze()
set_y_range(lo: float | None, hi: float | None)       # 双 None = 自动
set_thresholds(zones: Sequence[Threshold])            # Threshold(lo, hi, level, label)
set_show_area(bool=True) / set_show_grid(bool=True)
set_show_legend(bool=True) / set_crosshair(bool=True)
pause() / resume()
```

行为：

- 时间轴按窗口生成 nice ticks；窗口 < 10s 显示秒+毫秒，否则 `mm:ss`
- Y 轴自动量程取当前可见数据 min/max 外扩 5%；全零时 ±1
- 阈值区间画横向色带（success/warning/error 低透明度），不遮挡曲线
- 悬停：竖直十字线 + 各系列最近点圆点 + 顶部提示框（系列名/值/时间）
- 图例右上角，超过 4 项换行；隐藏系列不绘制
- 空数据：保留网格与轴，居中“无数据”；暂停：右上角“已暂停”胶囊
- 抽稀：可见点数 > 内容区像素宽×2 时启用 min-max 包络绘制
- 线宽 1.5~3px（token），面积填充为垂直线性渐变（accent→透明）

### 6.2 RadialGauge

API：

```python
set_range(lo: float, hi: float)
set_value(value: float, animate: bool = True)
set_zones(zones: Sequence[Zone])          # Zone(start, end, level)
set_start_angle(deg: float = 225) / set_sweep(deg: float = -270)   # 0°=3点钟方向，顺时针为负
set_thickness(ratio: float = 0.18)        # 轨道宽度占半径比例
set_mode("arc" | "needle")
set_label(text: str) / set_unit(text: str)
set_target(value: float | None)           # 目标刻度标记
set_blink_on_alarm(bool = True)
```

行为：

- 轨道底 + 分区弧（success/warning/error 色）+ 主刻度（nice ticks，小刻度可关）
- `arc` 模式：数值弧从起点填充到当前值；`needle` 模式：细指针 + 中心数值
- 值变化 200ms ease-out 补间；越界钳位；`NaN/Inf` 忽略
- 进入 error/ warning 分区时可选数值脉冲（透明度呼吸，1.2s 循环）
- 中心显示格式化数值 + 单位；底部显示量程端点
- 无数据（value=None）：轨道灰色，中心显示 `--`

### 6.3 StatCard（含内嵌 Sparkline）

API：

```python
set_title(text) / set_subtitle(text)
set_value(value: float | str, animate: bool = True)
set_unit(text) / set_formatter(callable)
set_delta(delta: float | None, better: "up" | "down" | "none" = "up")
set_trend(visible: bool)
set_sparkline(values: Sequence[float] | Series | None)
set_status(level: "normal" | "success" | "warning" | "error")
set_clickable(bool)    # 点击发出 clicked 信号
```

行为：

- Fluent 卡片：`card` 底色、1px `border`、`radius_card`、底部两级柔和阴影
- 布局：标题（caption/secondary）→ 大数值（mono_value）+ 单位（caption）→ 涨跌胶囊（success/error，带箭头）→ 底部迷你趋势线（占剩余高度，最小 24px）
- Sparkline 无坐标轴，仅折线 + 渐变面积；点数 > 宽度×2 时抽稀
- 数值变化 200ms 数字滚动（整数位滚动，保留小数位不跳）
- 尺寸 < 180×110 时隐藏 subtitle 与 sparkline（响应式降级）

### 6.4 LiveBarChart

API：

```python
set_categories(categories: Sequence[str])
set_values(values: Sequence[float] | Mapping[str, float], animate: bool = True)
set_orientation("vertical" | "horizontal")
set_value_formatter(callable)
set_highlight_max(bool = True)
set_show_values(bool = True)
```

行为：

- 圆角柱（radius 4）+ 槽底轨道（border 色低透明度）；柱色按系列色板或单色 accent
- 值变化时柱长 200ms 补间；新增/删除类目即时重排
- 垂直：底部类目标签自动省略 + 悬停提示全名；水平：左侧标签右对齐
- 最大值柱高亮（accent 亮阶）；数值标签显示在柱端
- 空数据：空状态文案

### 6.5 StatusLamp / AlarmBadge

```python
StatusLamp: set_state("ok"|"info"|"warning"|"error"|"offline")
            set_text(str) / set_compact(bool) / set_pulse(bool)
AlarmBadge: set_count(int) / set_level(...) / set_blink(bool)
            acknowledged = Signal()    # 点击发出
```

行为：

- Lamp：12px 圆点（发光外环），warning/error 可呼吸脉冲（1.2s）；compact 模式只画点
- Badge：圆角胶囊，计数 + 级别色；count=0 时隐藏或显示“正常”（可配）；error 级别可闪烁
- 颜色全部来自语义 token，换肤即时生效

## 7. Demo 应用

`python -m demo.app` 启动 1440×900 监控看板：

- 顶栏：标题“Pulse 监控看板”、主题切换开关（亮/暗）、暂停/继续按钮
- 第一行：4 张 `StatCard`（CPU 使用率、内存、P95 延迟、QPS），带迷你趋势
- 第二行左侧：`LiveLineChart` 三系列（P50/P95/P99 延迟，60s 窗口，阈值 200/400ms）
- 第二行右侧：`RadialGauge`（CPU 负载，分区 0–60/60–85/85–100）
- 第三行左侧：`LiveBarChart`（6 个节点 QPS）
- 第三行右侧：状态区（4 个 `StatusLamp` + 1 个 `AlarmBadge`）
- `simulator.py`：10Hz `QTimer` 生成正弦 + 噪声 + 每 20s 一次突发；数据通过 `chart.append` 注入
- 顶栏暂停会同时暂停调度器与模拟器，恢复后数据从暂停点继续（不补历史）

## 8. 错误处理与边界

- 数值入口统一过滤 `NaN` / `±Inf`；无效值忽略而非抛异常
- 量程为零自动扩张 ±1；`lo >= hi` 钳位为 `lo, lo+1`
- 窗口长度 ≤ 0 视为按全部数据处理
- 控件尺寸 0 或未显示时 `paintEvent` 直接返回
- 环形缓冲 capacity < 2 时抛出 `ValueError`（构造期错误，运行期不再抛）
- 时间戳乱序 / 重复：按追加顺序存储，窗口切片仍返回按时间排序的视图
- 主题切换期间不崩溃：字体/路径缓存按签名重建，失败则回退默认字体
- `Dispose` 语义：Python 侧断开信号、注销调度器、释放缓存 pixmap（`closeEvent` + `__del__` 兜底）

## 9. 性能预算

- 目标场景：4 系列 × 5000 点、60s 窗口、30fps，内容区约 900×400
- 每帧 `paintEvent` < 8ms（开发机实测，pytest 中标记为 slow 的性能测试）
- 空闲（无新数据、无动画）：0 次重绘 / 秒（调度器计数断言）
- 内存：环形缓冲固定上限；每控件缓存 pixmap ≤ 2 倍内容区像素
- `import pulsewidgets` < 100ms（不含 PySide6 导入）；Wheel 构建无额外数据文件

## 10. 测试与验收

测试（全部无头，`QT_QPA_PLATFORM=offscreen`）：

- `test_ring`：容量回绕、顺序、`slice_since` 边界、多线程并发 append 不丢不重、capacity 非法值
- `test_scale`：nice ticks 覆盖常用量程、`format_number`、`format_time`
- `test_geometry`：min-max 抽稀保留峰谷、列数正确、弧段角度
- `test_stats`：增量 min/max/avg 与全量重算一致
- `test_theme`：亮/暗 token 合法、系列色板数量、正文/次级文字 WCAG AA 对比度
- `test_animation`：ManualClock 下 Tween 端点/中点、越界钳位、Driver 无动画时停止
- `test_scheduler`：合并计数、暂停后 0 次、隐藏控件跳过
- `test_widgets_offscreen`：5 个控件 `render_to_image` 非空像素占比在合理区间；主题切换后取样像素变化；resize 后不破图；DPR=1.25/2.0 正常
- 视觉回归 PNG 输出到 `tests/out/`（light/dark × 各控件），只做占比/主要色采样断言，不做逐像素 golden

验收：

1. `pytest -q` 全绿
2. Demo 可启动，10Hz 更新流畅，亮/暗即时切换，暂停/恢复正常
3. 性能预算达标（帧时间与空闲重绘计数）
4. 运行时依赖仅 PySide6；`python -m build` 打出 wheel
5. `tests/out/` 出图目视无破面、无颜色错乱

## 11. 实施顺序

1. 脚手架：`pyproject.toml`、目录、`.gitignore`、pytest/ruff 配置、空包可导入
2. `theme`：tokens + 亮/暗 + 系列色板 + ThemeManager + 对比度测试
3. `core`：scale / geometry / paint / animation / scheduler + 单测
4. `data`：ring / series / stats + 单测（含线程测试）
5. `widgets/base.py`：ChartWidget、静态层缓存、离屏导出、主题订阅
6. `LiveLineChart` + 悬停/阈值/抽稀 + 离屏测试
7. `RadialGauge` + `StatCard/Sparkline` + 动画测试
8. `LiveBarChart` + `StatusLamp/AlarmBadge`
9. Demo 看板 + 模拟器；视觉打磨
10. 性能测试、README、PNG 回归、收尾

## 12. 关键决策记录

| 问题 | 决定 |
|---|---|
| 绑定选择 | PySide6（LGPL，商业友好），不用 PyQt6 |
| 绘制路线 | 100% QPainter 自绘，不用 QSS / QtCharts / WebEngine |
| 输入框的 QLineEdit 内核 | 保留原生编辑内核（光标 / 撤销 / 中文输入法无法自绘复刻），只换外壳；系统样式的方形输入底用控件自身一行 QSS 关掉，不外泄 |
| 第三方依赖 | 运行时零依赖（不引入 numpy） |
| 刷新机制 | 30fps 帧合并调度 + 脏标记；空闲零重绘 |
| 数据存储 | 定长环形缓冲 + 线程锁；结构变更限主线程 |
| 大数据绘制 | 像素列 min-max 包络抽稀，保留尖峰 |
| 缓存 | 卡片背景层 QPixmap 缓存；随时间滚动的网格/轴逐帧轻量重绘 |
| 主题 | 语义 token + ThemeManager 单例 + 信号；亮/暗内置 |
| 原型边界 | 只做实时监控场景的 5 个控件 + Demo，不做全图表类型 |

## 13. 已知限制

- 仅 2D；无 GPU、无 3D
- 跨线程只保证数据追加安全；控件属性变更需在主线程
- 窗口冻结后恢复不补绘缺失区间（数据仍在缓冲中，但视图直接跳到最新）
- 文本与图例采用系统字体，外观随系统字体版本略有差异
- 无触屏手势、无键盘导航、无高对比度模式
- 抽稀使用 min-max 包络，极端密集数据下曲线看起来比原始数据“厚”

## 14. 许可与原创性

- v0.1.0 起以 MIT 许可证开源，许可证文件见仓库根目录 `LICENSE`
- 未复制 `PyQt-Fluent-Widgets`（GPLv3）的任何代码、QSS、图标、字体或图片资产；仅参考其公开交互范式与 Fluent Design 设计语言
- 未从 Pro 二进制中提取任何资源；控件命名、API、绘制实现均为原创
