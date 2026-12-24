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

# after — one import line per module
from pulsewidgets.compat import PushButton, PrimaryPushButton, SwitchButton, setTheme, Theme
```

The promise is machine-checked. `compat/target_api.json` lists every name and method this
package guarantees, and `tests/test_api_parity.py` fails the build when one of them disappears.
To see how the table relates to the PyQt5 tree:

```
python tools/api_parity.py --scan ../pulseui
```

## Name map

| `pulseui` | here | notes |
|---|---|---|
| `PushButton` | `compat.PushButton` | `Button` with `kind="secondary"` |
| `PrimaryPushButton` | `compat.PrimaryPushButton` | `kind="primary"` |
| `TransparentPushButton` | `compat.TransparentPushButton` | `kind="subtle"` |
| `ToolButton` | `compat.ToolButton` | `IconButton` |
| `TransparentToolButton` | `compat.TransparentToolButton` | `IconButton` |
| `SwitchButton` | `compat.SwitchButton` | `checkedChanged` mirrors `toggled` |
| `CheckBox` / `RadioButton` | same names | `isChecked` / `setChecked` / `text` / `setText` |
| `ComboBox` | same name | `addItem(text, data, enabled)`, `item(index)` returns a `ComboEntry` |
| `LineEdit` | same name | `setError` / `isError` alias `set_error` / `is_error` |
| `PasswordLineEdit` / `SearchLineEdit` | same names | |
| `InfoBar` | same name | `info` / `success` / `warning` / `error` / `new` map onto `show_in` |
| `ProgressBar` | same name | `setVal` / `getVal` / `pause` / `resume` / `error` added |
| `ProgressRing` | same name | `setValue` / `value` |
| `RoundMenu` | `compat.RoundMenu` | `Menu`; `addAction` / `addSeparator` / `addMenu` / `exec` |
| `TabWidget` | `compat.TabWidget` | `TabView`; `addPage(widget, label, icon, routeKey)` |
| `BreadcrumbBar` | `compat.BreadcrumbBar` | `Breadcrumb`; `addItem(routeKey, text)`, `setCurrentItem` |
| `FramelessMainWindow` | `compat.FramelessMainWindow` | `FramelessWindow` |
| `Theme`, `setTheme`, `theme`, `toggleTheme`, `isDarkTheme` | `compat` | thin layer over `ThemeManager` |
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
