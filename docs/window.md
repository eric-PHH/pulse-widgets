# 窗口外壳 FramelessWindow

`FramelessWindow` 是 `QMainWindow` 的无边框版本：标题栏、三键、缩放边框、系统背景材质全部由
这个库自己接管，视觉上和数据控件是同一套 token。

```python
from pulsewidgets import FramelessWindow

window = FramelessWindow(
    backdrop="mica",                 # "solid" / "mica" / "mica_alt" / "acrylic"
    title="我的应用",
    subtitle="v1.0 · 无边框",
    min_size=(900, 600),
)
window.set_content(my_page)          # 任意 QWidget
window.resize(1200, 780)
window.show()
```

## 能力

| 能力 | 实现方式 | 说明 |
|---|---|---|
| 无边框 + 自绘标题栏 | `TitleBar`，QPainter 绘制 | 图标、标题、副标题、最小化/最大化/关闭 |
| 系统阴影与缩放 | 保留 `WS_THICKFRAME`，在 `WM_NCCALCSIZE` 里取消可视边框 | 阴影由 DWM 画，8 向缩放由系统处理 |
| 拖动与双击最大化 | `WM_NCHITTEST` 返回 `HTCAPTION` | 只有标题栏空白处是拖动区，按钮区仍是 `HTCLIENT` |
| Win11 贴靠布局 | 最大化按钮范围返回 `HTMAXBUTTON` | 悬停出贴靠浮层，`WM_NCLBUTTONUP` 里执行最大化/还原 |
| 系统背景材质 | `DwmSetWindowAttribute(DWMWA_SYSTEMBACKDROP_TYPE)` | Windows 10 退化为 `SetWindowCompositionAttribute` 亚克力 |
| 圆角与描边 | `DWMWA_WINDOW_CORNER_PREFERENCE` / `DWMWA_BORDER_COLOR` | Win11 圆角，去掉默认的 1 px 描边 |
| 深浅色同步 | `DWMWA_USE_IMMERSIVE_DARK_MODE` + 标题栏颜色 | 跟随 `ThemeManager`，切换主题即时生效 |
| 子控件配色 | 自动套用 `qpalette_for(tokens)` | 免得系统深色模式下 QLabel 白字刷在白底上 |
| 最大化时避开任务栏 | `WM_GETMINMAXINFO` + 客户区收缩 | 用 `SM_CXFRAME + SM_CXPADDEDBORDER` 计算收缩量 |

非 Windows 平台或 `offscreen` 平台上，所有原生调用自动变成 no-op，`backdrop` 退回 `solid`，
标题栏、缩放逻辑仍然可用（由 `Qt` 侧处理），因此可以在 Linux CI 里跑单元测试。

## macOS

macOS 上没有 DWM，等价的材质是 AppKit 的 `NSVisualEffectView`：一个插在 Qt 内容视图
**下方**的模糊层，桌面从它下面透出来。这个库在 macOS 上就是这么做的，Qt 侧不需要额外代码。

| Pulse 的 `backdrop` | `NSVisualEffectMaterial` |
|---|---|
| `mica` | `UnderWindowBackground`（21） |
| `mica_alt` | `Sidebar`（7） |
| `acrylic` | `Popover`（6） |
| `solid` | 移除视图，回到纯色背景 |

```bash
pip install "pulse-widgets[mac]"      # 需要 pyobjc-framework-Cocoa
```

`pyobjc` 是可选依赖：没装的时候 `available()` 为 `False`、`backdrop` 退回 `solid`，
其余功能不受影响。深浅色会同步到原生窗口外观（`NSAppearanceNameDarkAqua` /
`NSAppearanceNameAqua`），所以标题栏按钮和系统控件都跟着主题走。

实现在 `pulsewidgets.window.macos`，`available()` / `set_backdrop()` / `set_appearance()` /
`clear()` 四个函数，全部失败即返回 `False`，不抛异常。Linux 下没有对应的合成器通用接口，
继续走纯色回退。

## 主要 API

| 成员 | 说明 |
|---|---|
| `FramelessWindow(backdrop=..., title=..., subtitle=..., icon=..., resizable=True, show_title_bar=True, show_buttons=True, snap_layouts=True, title_height=40, min_size=(720, 480))` | 构造函数 |
| `window.content` | 内容区 `QWidget` |
| `window.content_layout` | 内容区布局，可直接 `addWidget` |
| `window.set_content(widget)` / `window.add_content(widget)` | 替换 / 追加内容 |
| `window.set_title(text)` / `set_subtitle(text)` / `set_icon(icon)` | 同时更新窗口属性与标题栏 |
| `window.toggle_maximized()` | 最大化 / 还原 |
| `window.backdrop` | 实际生效的材质（可能是回退后的 `solid`） |
| `window.title_bar` | `TitleBar` 实例，`show_title_bar=False` 时为 `None` |

## 标题栏

`TitleBar(parent=None, height=40, show_subtitle=True, show_buttons=True)`

| 成员 | 说明 |
|---|---|
| `set_title(text)` / `set_subtitle(text)` / `set_icon(QIcon\|QPixmap\|str)` | 内容 |
| `set_maximized(bool)` | 切换最大化图标（方块 ↔ 双框） |
| `set_opaque(bool)` | 是否自己画底色；Mica/亚克力窗口下为 `False` |
| `region_at(point)` | 返回 `"button"` / `"caption"` / `None`，用于命中测试 |
| `maximize_button_rect()` | 最大化按钮在标题栏坐标系里的矩形 |
| `minimizeRequested` / `maximizeRequested` / `closeRequested` | 三个信号 |

`TitleBarButton(role)` 单独也能用，`role` 取 `"minimize"` / `"maximize"` / `"close"`，
悬停、按下、关闭键的红色高亮都是自绘的。

## 关于背景材质

- `mica`：Win11 主窗口材质，跟随桌面壁纸，适合应用主窗口。
- `mica_alt`：Mica Alt，层次更明显，适合带标签页的窗口。
- `acrylic`：亚克力模糊，适合浮层、工具窗口。
- `solid`：纯 token 背景色，任何平台都一致。

材质是系统画的，`window.grab()` 抓不到它（抓的是内容区），所以截图里看到的是 `solid` 效果。

## 已知边界

- 运行时切换 `backdrop` 需要窗口重建，请在 `show()` 之前决定；`ThemeManager` 的深浅色可以随时切。
- 窗口使用 `WA_TranslucentBackground` 时不要给内容区再设不透明背景，否则材质被盖住。
- 极端情况下（某些第三方窗口管理器、远程桌面）DWM 阴影可能不出现，功能不受影响。