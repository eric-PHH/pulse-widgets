# app.py — 主窗体模板启动台

`app.py` 是 pulsewidgets 的“模板启动台”：左边列九种主窗体壳，右边给出该模板的说明、
可复制的源码，以及一个「打开窗口」按钮——点下去就是真实运行的上位机窗口，不是截图。

用途很直接：要开新上位机时，挑一个最像的模板，复制 spec，改标题和控件 `name`，
就得到自己的工程。把 `from pulsewidgets import ...` 换成 `from pulseui import ...`，
同一份 spec 在 PyQt5 版里照样构建（两个包命名、API、视觉同源）。

## 界面

- **左侧**：`docs/templates.json` 里的九个模板名，点了就切换
- **右上**：模板名、一句话说明、`shell · 类型  尺寸  页/停靠/面板数量`
- **右上按钮**：
  - `打开窗口` — 用 `buildFromBlueprint(spec)` 建出真实的壳并独立显示（`TrayShell` 会补 `start()` 起托盘）；再点一次是把它提到前面
  - `复制代码` — 复制当前视图内容（Python 源码或 JSON spec）
  - `深色 / 浅色` — 换主题并重建（也可以直接按 `T` 键）
- **右下**：代码视图，`Python 代码` / `JSON spec` 两档切换，等宽字体只读

## 运行

```bat
run.bat
```

或：

```bat
E:\Eric\venv_python\venv_someDemo\Scripts\python.exe app.py
```

加 `--dark` 直接进深色：

```bat
run.bat --dark
```

## 打包

```bat
build.bat
```

输出 `dist\PulseWidgetsTemplates\PulseWidgetsTemplates.exe`（onedir，不 onefile）。
`templates.spec` 把 `docs/templates.json` 作为 datas 塞进 `_internal\docs\`，
`app.py` 里 `templatesPath()` 会优先读打包内的那份，所以 exe 可以整体拷走运行。

## 文件

| 文件 | 作用 |
| --- | --- |
| `app.py` | 启动台（列表 + 说明 + 代码视图 + 打开窗口） |
| `app.md` | 本说明 |
| `run.bat` | 用项目 venv 直接跑源码 |
| `build.bat` | PyInstaller 打包（onedir） |
| `templates.spec` | 打包配置：入口、图标、datas |
| `templates.ico` | exe / 窗口图标 |

## 依赖

- `docs/templates.json` — 九份 spec（与 pulseui 同一份规格，两个包都能 build）
- `pulsewidgets`（源码运行时自动把 `src` 加进 `sys.path`）

## 常用改动点

- 想加自己的模板：往 `docs/templates.json` 的 `templates` 里再塞一条 `{name, desc, spec}`，列表自动多一个
- 想看某个模板导出的独立工程：代码视图第一档就是 `exportBlueprintPython(spec)` 的结果，粘出去就能跑
- 想改视觉基准：改 `theme/tokens.json`（不在这个 demo 里）
