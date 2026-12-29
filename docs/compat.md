# Compatibility with `pulseui` (PyQt5)

`pulseui` is the same author's PyQt5 library, licensed GPL-3.0-or-later and distributed as
`pulse-ui-pyqt`. This package is MIT / PySide6. The two are meant to be interchangeable at the
source level: same class names, same method names, same signal names. Point an import at
`pulsewidgets` and the call sites keep working.

Only the **names** are shared. Every implementation here is independent: pure `QPainter`, no QSS
stylesheet tree, no bundled icon resources, no `pyrcc` output. Nothing is copied from the GPL
tree.

```python
# before
from pulseui import PushButton, PrimaryPushButton, SwitchButton, setTheme, Theme

# after — the package name changes, nothing else does
from pulsewidgets import PushButton, PrimaryPushButton, SwitchButton, setTheme, Theme
```

`pulseui` owns the naming; this package mirrors it, including enum *values*
(`Theme.LIGHT == "Light"`, not `"light"`) and the `save=` / `lazy=` keyword arguments that
`setTheme` / `toggleTheme` accept there.

The promise is machine-checked twice:

- `compat/target_api.json` lists every name and method this package guarantees, and
  `tests/test_api_parity.py` fails the build when one of them disappears.
- `tests/test_api_coverage.py` asserts those names import **from the package root**, and
  that coverage against the full `pulseui` surface never regresses
  (`compat/coverage_baseline.json`).

```
python tools/api_coverage.py                    # coverage report
python tools/api_coverage.py --missing          # every pulseui name we do not serve yet
python tools/api_coverage.py --sync ../docs/api_snapshot.json    # refresh the frozen surface
python tools/api_parity.py --scan ../pulseui                     # AST-level comparison
```

## Name map

| `pulseui` | here | notes |
|---|---|---|
| `PushButton` | `PushButton` | `Button` with `kind="secondary"` |
| `PrimaryPushButton` | `PrimaryPushButton` | `kind="primary"` |
| `TransparentPushButton` | `TransparentPushButton` | `kind="subtle"` |
| `ToolButton` | `ToolButton` | `IconButton` |
| `TransparentToolButton` | `TransparentToolButton` | `IconButton` |
| `SwitchButton` | `SwitchButton` | `checkedChanged` mirrors `toggled` |
| `CheckBox` / `RadioButton` | same names | `isChecked` / `setChecked` / `text` / `setText` |
| `ComboBox` | same name | `addItem(text, data, enabled)`, `item(index)` returns a `ComboEntry` |
| `LineEdit` | same name | `setError` / `isError` alias `set_error` / `is_error` |
| `PasswordLineEdit` / `SearchLineEdit` | same names | |
| `InfoBar` | same name | `info` / `success` / `warning` / `error` / `new` map onto `show_in` |
| `ProgressBar` | same name | `setVal` / `getVal` / `pause` / `resume` / `error` added |
| `ProgressRing` | same name | `setValue` / `value` |
| `RoundMenu` | `RoundMenu` | `Menu`; `addAction` / `addSeparator` / `addMenu` / `exec` |
| `TabWidget` | `TabWidget` | `TabView`; `addPage(widget, label, icon, routeKey)` |
| `BreadcrumbBar` | `BreadcrumbBar` | `Breadcrumb`; `addItem(routeKey, text)`, `setCurrentItem` |
| `FramelessMainWindow` | `FramelessMainWindow` | `FramelessWindow`; exported flat by `pulseui` since 0.3.2 |
| `Theme`, `setTheme`, `theme`, `toggleTheme`, `isDarkTheme` | same names | thin layer over `ThemeManager`; `save=` / `lazy=` accepted and ignored |
| `themeColor`, `setThemeColor` | same names | `QColor` accent getter/setter over `ThemeManager.set_accent` |
| `StatusLamp`, `SignalTower`, `BarMeter`, `TankGauge`, `DialGauge`, `TrendChart` | `pulsewidgets.widgets.industrial` | same signatures, same `LampState` enum |
| `CardWidget` / `SimpleCardWidget` / `HeaderCardWidget` | same names | `setClickEnabled` / `setBorderRadius` / `setShadowEnabled` / `title` |
| `InfoBadge` | same name | `make` / `info` / `success` / `attension` / `warning` / `error` / `custom`, `attach_to` |
| `Pivot` / `PivotItem` / `SegmentedWidget` | same names | `addItem(routeKey, text)` / `addWidget` / `setCurrentItem` / `currentRouteKey` |
| `Slider` | same name | `setValue` / `setRange` / `setOrientation` / `setThemeColor` / `grooveLength` |

Two names that used to collide now belong to `pulseui` semantics:

- `StatusLamp` is the industrial lamp (glow, `LampState`, blinking). The small inline chip that
  this package shipped first is now `LampChip`.
- `NavigationPanel` / `TabItem` / `ComboItem` were internal row types here, so they were renamed
  to `NavigationSidebar` / `TabEntry` / `ComboEntry` to keep the `pulseui` names free.

## Intentional gaps

These exist in `pulseui` and are **not** planned here — they are tied to a design this package
deliberately avoids:

- `_rc/resource.py` and `PulseIcon` — the 7 MB of embedded SVG/base64 icons.
- `theme.style_sheet` and the `ThemeColor` palette — the QSS theme layer.
- Everything under `QtWebEngine`.
- Linux/GTK window effects (the reference implementation is 144 lines of `pass`).
- `NavigationInterface` (collapsible route-key sidebar), `SpinBox`, `TextEdit`,
  `SeparatorWidget`, the `SettingCard` family, the `DatePicker` family and `MediaPlayer` —
  real widgets that need a ported implementation, tracked as follow-up work rather than
  aliased.

Methods that are accepted for source compatibility but have no visual effect here are documented
where they are defined: `ProgressBar.setUseAni` and `TabView.setMovable`. Icon arguments
(`addPage(..., icon=...)`, `PushButton(..., icon=...)`) are stored and drawn where the widget
supports icons; `TabView` does not paint tab icons yet.

## Main-window scaffolds

`HostShell`, `PanelShell`, `ShellHeader` and `ShellFooter` exist in both packages with the same
constructors, the same methods and the same page/registry API, so a line-for-line swap works:

```python
host = HostShell("声学检测", "线体 A · 三工位", footer={"left": "就绪", "clock": True})
host.addCommand("开始采集", on_start, primary=True)
host.addPage("overview", page, "总览")
host.setState("run", "运行中")
```

Two differences stay inside this package on purpose:

- **Icons.** `pulseui` maps `icon="HOME"` to an entry of its `PulseIcon` enum. This package bundles
  no icon resources, so a string icon is ignored; pass a real `QIcon` if you want one drawn
  (`addPage(..., icon=QIcon(...))`, `addCommand(..., icon=QIcon(...))`).
- **Sidebar position.** `addPage(..., position=...)` and `transparent=` are accepted and ignored:
  the sidebar here is a flat `NavigationSidebar`, always top-level, no grouped sections.

`pulseui`'s second-generation tooling — the JSON blueprint (`buildFromBlueprint`,
`exportBlueprintPython`, `blueprintSchema`) and the Qt-Designer-like `tools/designer.py` — is
`pulseui`-only for now. The blueprint widget whitelist is keyed by pulseui's class names, and this
package has no `BodyLabel` / `CaptionLabel` / `TableWidget` family to map them onto; shipping a
half-mapping would break the "same document, either package" promise instead of keeping it.


### Five more window shells (0.3.0)

`MenuShell` / `ToolBarShell` / `DockShell` / `StudioShell` / `TrayShell` mirror
`pulseui.scaffold.shells` signature for signature, so swapping the package name still works:

| shell | pulseui | pulsewidgets |
| --- | --- | --- |
| `MenuShell` | menu bar + page stack | same |
| `ToolBarShell` | custom Painted tool strip, `pushRight=` | Qt `QToolBar` inside the window, same API |
| `DockShell` | `QDockWidget` + central `QTabWidget` | same |
| `StudioShell` | tool box + options bar + canvas + panel column | same |
| `TrayShell` | `QSystemTrayIcon` + tray menu, close hides | same |

Two differences, consistent with the icon rule above:

* `addTool(icon, ...)` takes a `QIcon`; `'PLAY'`-style strings are ignored (no `PulseIcon` here).
* `StudioShell.addTool` draws a `QToolButton` instead of `TransparentToolButton`; visuals follow the
  theme tokens, behaviour (checkable / exclusive) is the same.

The blueprint layer (`buildFromBlueprint` / `exportBlueprintPython`) still has no
`menu` / `toolbar` / `dock` / `studio` / `tray` branches here — that stays `pulseui`-only until the
widget whitelist can be mapped 1:1.
