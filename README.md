# Pulse-Widgets

**Real-time dashboard widgets for PySide6 — streaming charts, gauges, KPI cards and status lights, drawn entirely with QPainter.**

English | [简体中文](README.zh-CN.md)

[![PyPI](https://img.shields.io/pypi/v/pulse-widgets)](https://pypi.org/project/pulse-widgets/)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://pypi.org/project/pulse-widgets/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![CI](https://github.com/eric-PHH/pulse-widgets/actions/workflows/ci.yml/badge.svg)](https://github.com/eric-PHH/pulse-widgets/actions/workflows/ci.yml)

![Gallery, light theme](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/gallery-light.png)

```bash
pip install pulse-widgets
pulse-widgets        # or: python -m pulsewidgets.gallery
```

---

## Same names, different license

`pulseui` (`pulse-ui-pyqt`) is the author's PyQt5 sibling: same class names, same method
names, same `Theme` values — GPL-3.0-or-later because PyQt5 is. This package is the MIT /
PySide6 twin, drawn independently (no code, QSS or icons copied from the GPL tree).

```python
from pulseui import PushButton, PrimaryPushButton, SwitchButton, setTheme, themeColor
from pulsewidgets import PushButton, PrimaryPushButton, SwitchButton, setTheme, themeColor
```

Changing the package name is the whole migration. `pulseui` owns the naming (`docs/naming.md`
in the sibling repository); this package mirrors it, and CI enforces both the promise
(`compat/target_api.json`) and coverage (`tools/api_coverage.py --baseline`).

## Why another widget library?

Most Qt dashboard code ends up as a pile of QSS files, pixmap icons and per-widget theme
hacks that break at 150 % DPI, or when someone asks for a different brand colour. This
library takes the opposite route:

- **Pure QPainter.** Every widget is drawn from primitives. No QSS theme files, no images,
  no icon fonts, no asset folders. One dependency: `PySide6-Essentials`.
- **Built for streaming data.** A lock-protected ring buffer takes samples from worker
  threads, a dirty-flag scheduler coalesces repaints at 30 fps, and idle widgets repaint
  **zero** times (a test asserts it).
- **Dense data stays fast.** Above two samples per pixel a series collapses into a min/max
  envelope, so 5 000 points per series still render in about 10 ms per frame.
- **One theme object rules them all.** `ThemeManager` publishes semantic tokens (palette,
  typography, motion, shape). Switch light/dark or change the accent colour and every
  widget re-renders immediately, including its cached card background.
- **Export without screenshots.** `render_to_image(w, h, dpr=2)` returns a clean PNG for
  reports, PDFs and test baselines at any pixel density.
- **HMI vocabulary.** Threshold bands, zoned gauges, target markers, alarm badges and
  status lamps — the vocabulary of production-line dashboards, not of chart demos.

## Installation

```bash
pip install pulse-widgets
```

- Python 3.10+
- `PySide6-Essentials >= 6.8` (installed automatically). The full `PySide6` distribution
  works too — only `QtCore`, `QtGui` and `QtWidgets` are imported.

## Quick start

```python
from PySide6.QtWidgets import QApplication
from pulsewidgets import LiveLineChart, ThemeManager, Threshold

app = QApplication([])
ThemeManager.instance().set_theme("dark")

chart = LiveLineChart()
chart.add_series("cpu", color="#5B8DEF")
chart.set_window(60)                                # seconds of history on screen
chart.set_thresholds([Threshold(200, 400, "warning")])
chart.resize(720, 360)
chart.show()

for i in range(50):                                 # later: call this from a QTimer
    chart.append("cpu", i * 0.1, 30 + (i * 7) % 25)

app.exec()
```

Samples are appended as `(timestamp_seconds, value)`. `NaN` and `±Inf` are dropped,
timestamps may arrive slightly out of order, and `append` is safe to call from a worker
thread — only property changes and painting must stay on the GUI thread.

## Widgets

| Widget | What it does | Highlights |
|---|---|---|
| `LiveLineChart` | Multi-series streaming line chart | time window, auto/fixed Y range, threshold bands, hover crosshair, envelope downsampling, pause/freeze |
| `RadialGauge` | Arc or needle gauge | coloured zones, target marker, tweened value, alarm blink, custom formatter |
| `StatCard` | KPI card | animated value, delta pill with better/worse colouring, sparkline, status dot, clickable |
| `LiveBarChart` | Vertical / horizontal bars | tweened heights, max highlight, value labels, hover tooltip |
| `LampChip` | Semantic indicator | ok / info / warning / error / offline, optional pulse |
| `StatusLamp` / `SignalTower` | Industrial lamps | glow + breathing, `LampState` enum, red/amber/green tower with buzzer |
| `BarMeter` / `TankGauge` / `DialGauge` | Industrial readouts | threshold ticks, peak hold, limit lines, zone-coloured pointer dial with animated travel |
| `TrendChart` | Industrial scrolling trend | multiple channels, thresholds, grid, legend |
| `LevelMeter` / `SpectrumBars` | Industrial level display | LED segments split into zones with peak hold and OVL; 1/3-octave bars with dB grid, peak line, accent or level colouring |
| `VerdictPanel` / `CycleTimer` | Pass/fail and takt time | OK/NG verdict slab with counts and yield rate, blinking; cycle timer that turns red past its target |
| `AlarmBar` / `CTHistogram` | Line-level alarm strip and cycle-time spread | `AlarmBar(`'warning'`, text, time=..., count=3)` breathes on `error`; `CTHistogram` bins CT samples with a mean line and a red CT limit |
| `PulseRing` / `PulseBeacon` | Pulse-motif feedback | breathing ring with a progress arc and one-shot ripples; beacon with state-coloured radar waves and an adjustable period |
| `PulseTrain` / `PulseMark` | Trigger pulses, brand mark | square-wave trigger train with period, duty and trigger ticks scrolling right-to-left; ECG-style mark with word and tagline |
| `WaveScope` | Mini digital scope, 1–4 channels | sine / square / triangle / saw / pulse / ECG / chirp / noise, per-channel visible-cycle count, duty, amplitude and DC offset; overlaid channels get their own colour and a Vpp / RMS read-out row; optional trigger-level line with amber crossing dots, a time-base read-out, RUN / STOP freeze, optional animated sweep, plus the `sampleWave()` helper |
| `AlarmBadge` | Unacknowledged-alarm pill | blinking, levels, click-to-acknowledge signal |
| `ChartWidget` | Base class for your own widgets | theme tokens, cached card background, `render_to_image`, scheduler hook-up |
| `FramelessWindow` | Window shell | self-drawn title bar, DWM shadow, 8-way resize, Win11 Mica / Acrylic backdrop, snap layouts, theme-synced dark title bar |
| `TitleBar` / `TitleBarButton` | Title bar parts | icon + title + subtitle, caption buttons with hover / press states, works standalone |
| `Button` / `IconButton` / `Tag` | Form controls | four button kinds, icon buttons, coloured pills — hover, press, focus drawn by hand |
| `Switch` / `CheckBox` / `RadioButton` | Toggles | animated knobs and ticks, `RadioGroup` keeps a set exclusive |
| `ComboBox` | Drop-down | self-drawn popup with shadow and rounded corners, keyboard nav, disabled rows skipped, capped visible rows |
| `LineEdit` / `PasswordLineEdit` / `SearchLineEdit` | Text input | native editing (caret, undo, CJK IME), painted frame with focus ring and error state, clear / hold-to-reveal / search buttons hit-tested in-line |
| `Menu` / `MenuItem` | Popup menu | self-drawn card and rows, submenus, checkable rows, shortcut column, arrow-key nav, screen-edge flip, scroll thumb |
| `InfoBar` | Message banner | four semantic kinds, hand-drawn glyph disc, optional action and close, slide-in / fade-out, auto-close that pauses on hover, `show_in()` for a stacking toast overlay |
| `TabView` / `TabEntry` | Tabs | self-drawn strip with a sliding accent underline, per-tab close buttons, pinned tabs, keyboard nav, sideways scroll when the tabs overflow, any widget as a page |
| `NavigationSidebar` / `NavItem` | Side navigation | sections that fold, icon and badge per row, accent pill plus a left bar that slides between rows, keyboard nav |
| `Breadcrumb` / `Crumb` | Breadcrumb trail | clickable ancestors, bold current step, `truncate_to()` to go back, middle folds into `…` when narrow |
| `Pagination` | Pager | 1-based, `‹ ›` arrows, `…` ranges that walk the window, accent pill on the current page, `max_buttons` slots |
| `ProgressBar` / `ProgressRing` | Progress | determinate and indeterminate, tweened ring with a centred percentage |
| `CardWidget` / `SimpleCardWidget` / `HeaderCardWidget` | Card surfaces | rounded fill, border and shadow painted by hand, optional `clicked` hover state, body layout for any children |
| `InfoBadge` | Count / status pill | level colours, bare dot for empty text, `attach_to()` pins it in a corner and follows resizes |
| `Pivot` / `SegmentedWidget` | Tab switchers | `routeKey` items with a 180 ms sliding underline, or the same API drawn as a filled segmented pill |
| `Slider` | Level control | horizontal or vertical, click-to-jump, wheel and keyboard stepping, accent fill with a growing handle |

The four industrial widgets added after `TrendChart` are drawn from the same palette:

![Industrial extras, light theme](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/industrial-extras-light.png)

The `Pulse*` four turn the package name into a visual motif — a breathing ring, a radar beacon,
a trigger train and an ECG mark:

![Pulse motif, light theme](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/pulse-widgets-light.png)

`WaveScope` draws the signal itself — sine, square, triangle, saw, pulse, ECG, chirp and noise.
Overlay up to four of them on one scan: CH1 follows the accent colour, CH2 orange, CH3 green,
CH4 violet, and the Vpp / RMS row underneath uses the same colours. Turn on a trigger level and every
crossing gets an amber dot; the in-screen badge tells you RUN / STOP and the time base:

![Wave scopes, light theme](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/wave-widgets-light.png)

## Window shell

`FramelessWindow` keeps the native `WS_THICKFRAME` (so DWM still draws the shadow and
handles resizing), answers `WM_NCCALCSIZE` / `WM_NCHITTEST` itself, and paints a title bar
with the same tokens as the widgets. On Windows 11 it can ask the system for Mica, Mica
Alt or Acrylic; everywhere else it falls back to the solid theme colour.

```python
from pulsewidgets import FramelessWindow

window = FramelessWindow(backdrop="mica", title="My app", subtitle="v1.0")
window.set_content(my_page)
window.resize(1200, 780)
window.show()
```

![Window shell, light theme](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/window-light.png)

Details: [`docs/window.md`](docs/window.md).

## Host window scaffold

Building a whole HMI by hand means assembling the same four things every time: a sidebar, a header
with the line name and a few command buttons, a page stack, and a status bar. `HostShell` is that
skeleton — fill it with your own pages:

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

`PanelShell` is the single-page variant (header + body + footer, no sidebar) for one-station
windows or for embedding. Both share `ShellHeader` / `ShellFooter`, keep a name registry
(`register()` / `widget()` / `widgets()`), and take the same arguments as `pulseui`, so the only
change when swapping packages is the import line.

![Host window scaffold, light theme](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/scaffold-light.png)

Icons: no icon files ship with this package — `icon("PLAY")` draws one at runtime with
`QPainter` (23 names: `PLAY`, `PAUSE`, `STOP`, `SYNC`, `REFRESH`, `SEARCH`, `SAVE`, `HEART`,
`HOME`, `SETTINGS`, `CAMERA`, `POWER`, `BELL`, `EDIT`, `DELETE`, `FOLDER`, `CHART`, plus
`ADD` / `CLOSE` / `CHECK`), tinted by the theme, so `icon="HOME"` works in shells and toolbars.
A real `QIcon` still passes through untouched.

## Seven shells, one JSON document

`HostShell` and `PanelShell` come with five more siblings, all matching
`pulseui.scaffold.shells` signature for signature:

| `shell` | Layout | Use it for |
|---|---|---|
| `host` | sidebar + header + page stack + status bar | multi-page HMI (overview / station / params / log) |
| `panel` | header + one body + status bar | one station per window |
| `menu` | menu bar + header + page stack | classic desktop tools |
| `toolbar` | dark icon strip + header + page stack | action-heavy screens, channel picker on the right |
| `dock` | central tabs + four-way `QDockWidget`s | multi-pane workbench (VS / Creator style) |
| `studio` | tool box + options bar + canvas + panel column | editor-style, one object at a time |
| `tray` | tray icon + show/hide + tray menu + notifications | background sampling, always-on tools |

| Toolbar | Dock | Studio |
|---|---|---|
| ![Toolbar shell](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/template-toolbar_shell.png) | ![Dock shell](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/template-dock_shell.png) | ![Studio shell](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/template-studio_shell.png) |

The **blueprint layer** turns a JSON document into any of those shells — and the same
`docs/templates.json` that `pulseui` ships builds here unchanged, all nine templates:

```python
import json, pulsewidgets as pw

spec = json.load(open("docs/templates.json"))["templates"][3]["spec"]   # toolbar_shell
win = pw.buildFromBlueprint(spec)        # -> QMainWindow
win.show()

pw.exportBlueprintPython(spec)           # runnable .py source (SPEC + build call)
pw.blueprintSchema()                     # shells / widgets / spec / layout keys
```

Details: [`docs/blueprint.md`](docs/blueprint.md) and the AI-facing
[`docs/skills/main-window-blueprint/SKILL.md`](docs/skills/main-window-blueprint/SKILL.md).
The only difference from `pulseui`: `exportBlueprintPython` emits the spec plus a
`buildFromBlueprint(SPEC)` call instead of expanded literal calls, because string icons are
resolved locally. See [`docs/compat.md`](docs/compat.md).

To click through them instead of reading specs: `examples/templates/run.bat` opens the **template
launcher** — nine templates on the left, “open window” builds the selected shell as its own
window (tray included), and the right pane hands you the copy-pasteable Python source or JSON
spec. Rename the titles and widget `name`s and it is your HMI.

![Template launcher](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/demo-templates-launcher.png)

## Gallery

The gallery ships inside the wheel: `pulse-widgets` (or `python -m pulsewidgets.gallery`)
opens every widget with live data, a control row and a copy-pasteable snippet.

![Gallery, dark theme](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/gallery-dark.png)

| | |
|---|---|
| ![Line chart](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/line-light.png) | ![Gauge](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/gauge-light.png) |
| ![Stat card](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/card-light.png) | ![Bar chart](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/bars-light.png) |

![Form controls](https://raw.githubusercontent.com/eric-PHH/pulse-widgets/main/docs/images/controls-light.png)

## Theming

```python
from pulsewidgets import ThemeManager

theme = ThemeManager.instance()
theme.set_theme("dark")        # "light" | "dark"
theme.toggle()
theme.set_accent("#FF6A00")    # any accent colour
theme.follow_system()          # follow the OS light/dark setting
```

Widgets subscribe to `themeChanged`, so custom widgets built on `ChartWidget` inherit the
same behaviour:

```python
from pulsewidgets import ChartWidget

class MyTile(ChartWidget):
    def paint_content(self, painter, rect):
        painter.fillRect(rect, self.tokens.palette.accent)   # tokens are always current
```

Tokens cover `palette` (bg / surface / card / text / semantic colours / grid / axis),
`typography` (display / title / body / caption / value), `motion` (durations) and `shape`
(radii, spacing, border width). More in [docs/theming.md](docs/theming.md).

## Offscreen export

```python
image = chart.render_to_image(1200, 480, dpr=2.0)   # 2400 × 960 physical pixels
image.save("report.png")
```

Works for every widget, needs no visible window, and is what the test suite uses to verify
that something was actually painted.

## Performance

Measured with `pytest -m slow` (offscreen raster, 900 × 420, four series × 5 000 points,
CPython 3.14 / PySide6 6.12 on a laptop):

| Case | Cost |
|---|---|
| 4 × 5 000 points, envelope path | ~10 ms per frame |
| Idle widget, nothing changed | 0 repaints |

The scheduler ticks at 30 fps and only repaints widgets that were marked dirty, so a
dashboard full of charts costs nothing until data actually arrives.

## Architecture

```
data    → stdlib only        ring buffer, series, running stats
core    → QtCore/QtGui only  scales, geometry, tweening, scheduler, paint helpers
theme   → QtGui + stdlib     semantic tokens, light/dark palettes, ThemeManager
widgets → QtWidgets          six widgets, all QPainter
gallery → widgets            demo window shipped in the wheel
```

Layer boundaries are enforced by a test, so `data` never imports Qt and `core` never
imports `QtWidgets`.

## Compatibility

Qt 6 only — Qt 5 / PyQt5 are intentionally out of scope. The suite runs on CPython
3.10–3.13 in CI (offscreen) and is developed on Windows 11 with PySide6 6.12.

Windows is the primary target: DWM backdrops, snap layouts and the resize loop are all
native there. macOS gets its own backdrop through `NSVisualEffectView`, installed with
the optional extra `pip install "pulse-widgets[mac]"` (needs `pyobjc-framework-Cocoa`);
without it — and on Linux — the window falls back to a painted solid background.

### Drop-in names for `pulseui`

`pulseui` is the same author's PyQt5 library (GPL-3.0-or-later). `pulsewidgets.compat`
exposes the same class, method and signal names — `PushButton`, `PrimaryPushButton`,
`SwitchButton`, `RoundMenu`, `TabWidget`, `BreadcrumbBar`, `FramelessMainWindow`, `Theme`,
`setTheme` and friends — so porting is one import line per module. Widgets written against
`pulseui` under their own names (`CardWidget`, `InfoBadge`, `Pivot`, `SegmentedWidget`,
`Slider`, the industrial family) are exported from both `pulsewidgets` and
`pulsewidgets.compat`, with the same `routeKey` / `setClickEnabled` / `attach_to` style
methods. The implementations stay independent, and the promise is enforced by
`compat/target_api.json` plus `tests/test_api_parity.py`. Details and the intentional gaps:
[docs/compat.md](docs/compat.md).

## Roadmap

- [ ] Zoom & pan on `LiveLineChart` (wheel + drag)
- [ ] `Heatmap` and `Histogram` widgets
- [x] Windows 11 accent-colour extraction (`ThemeManager.follow_system_accent()`)
- [ ] Qt Designer plugin wrapper (promote-to custom widget)

Ideas and PRs are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## Development

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"          # Windows
# source .venv/bin/activate && pip install -e ".[dev]"   # macOS / Linux

python -m pytest -q            # unit + offscreen widget tests
python -m pytest -q -m slow    # performance smoke tests
python -m ruff check src tests
python tools/render_screenshots.py   # regenerate docs/images
```

## License

MIT — see [LICENSE](LICENSE). The code was written from scratch against the public Fluent
Design language; it contains no GPL community code and no copied QSS, icons or fonts.