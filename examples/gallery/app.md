# app.py — 控件画廊桌面演示

`app.py` 是 Pulse-Widgets 的画廊启动器。它加载 `src/pulsewidgets` 后打开
`GalleryWindow`，左边栏切换七个页面，右上角切换明暗主题与强调色。

## 作用

- 演示全部六个控件：`LiveLineChart`、`RadialGauge`、`StatCard`、`LiveBarChart`、
  `StatusLamp`、`AlarmBadge`，外加一块由它们组成的监控看板
- 每个页面都带实时模拟数据、控制条和可直接复制的示例代码
- 页面隐藏时自动停止数据源，所以切到别的页面不占 CPU

## 运行

```bat
run.bat
```

或直接调用解释器：

```bat
"E:\Eric\venv_python\venv_someDemo\Scripts\python.exe" app.py
```

`app.py` 会把仓库的 `src` 目录插入 `sys.path`，因此不需要先 `pip install`。
安装过 `Pulse-Widgets` 后也可以用等价命令：

```bat
pulse-widgets
```

## 依赖

| 依赖 | 版本 | 说明 |
|---|---|---|
| Python | 3.10+ | 项目虚拟环境为 `E:\Eric\venv_python\venv_someDemo` |
| PySide6-Essentials | ≥ 6.8 | 控件库唯一运行时依赖 |
| PyInstaller | ≥ 6 | 仅 `build.bat` 打包时需要 |

## 打包

```bat
build.bat
```

产物在 `dist\PulseWidgetsGallery\PulseWidgetsGallery.exe`（onedir 结构，exe 与
`_internal` 同目录，不要做成单文件）。图标由 `tools\make_icon.py` 生成到
`gallery.ico`，与窗口运行时图标一致。

## 文件

| 文件 | 说明 |
|---|---|
| `app.py` | 启动器，负责 `sys.path` 与 `main()` |
| `gallery.spec` | PyInstaller 打包配置（onedir，隐藏导入 gallery 子模块） |
| `run.bat` | 直接运行，默认用 `venv_someDemo` 的解释器 |
| `build.bat` | 调用 PyInstaller 按 spec 打包 |
| `gallery.ico` | 打包与窗口图标 |

## 常见问题

- **黑窗口一闪就没了**：用 `run.bat` 运行前先在命令行执行一次，能看到真实报错。
- **提示找不到 PySide6**：`venv_someDemo` 里没装，执行
  `python -m pip install PySide6-Essentials`。
- **打包后界面变白**：确认 spec 里的 `hiddenimports` 未被删改，画廊页面是动态导入的。