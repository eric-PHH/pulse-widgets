# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.2] - 2026-12-30

### Added

- `AlarmBar` — the line-level alarm strip: level colour + icon + message + time + a count pill,
  with a breathing `error` state; `compact` variant for dense layouts (`setAlarm`, `clear`).
- `CTHistogram` — cycle-time spread: binned bars, a mean line, a red CT limit with a pill label,
  bins past the limit tinted red, and samples / mean / P95 in the header (`setSamples`, `addSample`).
- Both widgets are registered in `buildFromBlueprint` (39 widgets now), exported from
  `pulsewidgets.widgets`, and covered by `tests/test_alarm_ct_widgets.py`.
- `examples/templates/` — **template launcher** demo (`app.py` + `app.md` + `run.bat` /
  `build.bat` / `templates.spec`): lists the nine templates, opens the selected shell as its own
  window via `buildFromBlueprint`, and shows the copyable Python source or JSON spec for it.
- `docs/templates.json` — the nine template specs shipped in this repo (same document as
  `pulseui`'s; both packages build it), so the launcher and `buildFromBlueprint` work after a clone.
- Screenshots `docs/images/demo-templates-launcher.png` / `-dark.png`.

### Changed

- `TrendChart` grid ticks now also appear on negative spans (the old `int()` truncation dropped
  every tick below zero), the time axis shows `0s` instead of `-0s`, and threshold labels are
  drawn as pills above the line instead of bare text over it — mirrors `pulseui`.
- The nine template specs gained industrial semantics: an alarm strip on the overview / scope /
  canvas pages, KPI captions (target, last piece, NG main cause), a `-35 dB` threshold line on
  every trend, and a CT histogram in the narrow parameter dock.
- **Nine templates re-laid-out as industrial three bands** (KPI row → main area → status bar):
  the KPI row uses 176 px cards (a `CycleTimer`/`PulseTrain` inside one was being clipped), the
  main area keeps a `stretch 3` trend plus a `stretch 1` verdict/load column, and every card sets
  `fill: True` so content no longer sticks to the top half.

## [0.3.1] - 2026-12-29
### Added
- **JSON blueprint layer** (`pulsewidgets.scaffold`, also at the package root as
  `buildFromBlueprint` / `populateBlueprint` / `exportBlueprintPython` / `blueprintSchema` /
  `blueprintWidgetSpecs`, plus `BLUEPRINT_EXAMPLE` and `BLUEPRINT_WIDGETS`). Independent MIT
  implementation over the same 37-widget whitelist as `pulseui`, so `docs/templates.json` builds
  unchanged in either package. All seven shells are supported (`host` / `panel` / `menu` /
  `toolbar` / `dock` / `studio` / `tray`). `exportBlueprintPython` emits the spec plus a
  `buildFromBlueprint(SPEC)` call instead of expanded literal calls, because string icons have to
  be resolved locally.
- **Labels and table primitives**: `BodyLabel` `StrongBodyLabel` `CaptionLabel` `SubtitleLabel`
  `TitleLabel` `LargeTitleLabel`, `TableWidget` and `SpinBox` — the whitelist gap the blueprint
  needed.
- **Named vector icons** (`pulsewidgets.icon` / `iconNames`, exported from the root): 23
  QPainter-drawn glyphs (`play`, `pause`, `stop`, `sync`, `refresh`, `search`, `save`, `heart`,
  `home`, `settings`, `camera`, `power`, `bell`, `edit`, `delete`, `folder`, `chart`, plus
  `add` / `close` / `check`) tinted by the theme. String icons such as ``icon="PLAY"`` now work
  in shells (`ToolBarShell` draws them white on its dark strip); real ``QIcon`` passes through.
- `tools/render_templates.py` regenerates nine template screenshots into `docs/images/`.
- `docs/blueprint.md` and `docs/skills/main-window-blueprint/SKILL.md` (AI-facing cheat sheet).
- `tests/test_blueprint.py`: builds and exports all nine published templates from
  `../docs/templates.json`.
## [Unreleased]
## [0.3.0] - 2026-12-29
### Added
- **Five more window shells** (`pulsewidgets.scaffold`, exported from the package root):
  `MenuShell` (menu bar + page stack), `ToolBarShell` (tool strip with a right-aligned widget bay),
  `DockShell` (central `QTabWidget` + four-way `QDockWidget`s), `StudioShell` (tool box + options
  bar + canvas + panel column) and `TrayShell` (`QSystemTrayIcon` + tray menu, closing hides the
  window). Signatures mirror `pulseui.scaffold.shells`, so swapping the package name still works;
  icons are `QIcon` only (no bundled `PulseIcon`).
- **`HostShell` / `PanelShell` main-window scaffolds** (`pulsewidgets.scaffold`, also exported
  from the package root): `HostShell` is a multi-page production host window — sidebar, header with
  a state lamp and command buttons, page stack, and a status footer with an optional clock;
  `PanelShell` is the single-page variant for one-station windows, sharing `ShellHeader` /
  `ShellFooter`. Same constructors, methods and registry (`register` / `widget` / `widgets`) as
  `pulseui`, so a call site only changes its import line — except string icons, which are ignored
  here (no bundled icon resources: pass a `QIcon`) and `addPage(position=...)`, which is accepted
  but unused. Screenshot: `docs/images/scaffold-{light,dark}.png`, tests:
  `tests/test_shell_scaffold.py`. The JSON blueprint tooling (`buildFromBlueprint`,
  `exportBlueprintPython`, `blueprintSchema`) and the Designer stay `pulseui`-only for now, with
  the reason documented in `docs/compat.md`.
- **Four more industrial widgets**, written natively (no pulseui code is shared): `LevelMeter`
  (segmented LED level meter — per-zone colours, peak hold, OVL flag, 1..n channels),
  `SpectrumBars` (1/3-octave spectrum with a dB grid, peak line and
  `colorMode="accent" | "level"`), `VerdictPanel` (OK/NG verdict slab with counts, yield rate and
  optional blinking) and `CycleTimer` (takt timer that flips to the error colour past its
  target). Names, keywords and methods match `pulseui`, which received the same four widgets,
  so the pair stays a drop-in swap. Rendering: `docs/images/industrial-extras-{light,dark}.png`,
  tests: `tests/test_industrial_extras.py`.
- **A `pulse` widget group that turns the package name into a visual motif**, again mirrored in
  `pulseui`: `PulseRing` (breathing ring with a progress arc, an indeterminate sweep and
  one-shot ripple via `pulse()`), `PulseBeacon` (state-coloured radar waves with an adjustable
  period, re-using the `LampState` semantics), `PulseTrain` (trigger square-wave train with
  period, duty, trigger ticks and a pulse counter, scrolling right-to-left so the right edge is
  *now*) and `PulseMark` (ECG-style waveform with word and tagline for splashes and title
  bars, plus the `pulse_envelope()` helper). Rendering:
  `docs/images/pulse-widgets-{light,dark}.png`, tests: `tests/test_pulse_widgets.py`.
- **`WaveScope`, a single-channel scope that draws the signal itself**: `sin`, `square`, `tri`,
  `saw`, `pulse`, `ecg`, `chirp` and `noise`, with a visible-cycle count (`frequency`),
  amplitude, duty (square / pulse), DC offset, phase and an optional `setAnimated(True)` sweep,
  plus the `sampleWave(kind, t, duty, frequency)` helper so callers can sample the same curves
  without a widget. `PulseTrain` now samples its square wave pixel by pixel and tints the high
  intervals, so the drawn duty finally matches the `占空 25% (0.100 s)` read-out. Rendering:
  `docs/images/wave-widgets-{light,dark}.png`, card on the gallery's industrial page, tests in
  `tests/test_pulse_widgets.py`.
- **`WaveScope` grew into a 1..4-channel mini scope.** `WaveScope(..., channels=2)` and
  `setChannels(n)` (new channels clone the previous one at 0.7 amplitude), per-channel
  `setChannel(i, kind=…, frequency=…, duty=…, amplitude=…, offset=…)`, `channel(i)` copies,
  `vpp(i)` / `rms(i)` / `measure(i)` read-outs and a bottom row of `CHn 2.00Vpp 0.71RMS` that
  shrinks to fit. Channel 1 follows the accent colour, then orange / green / violet, and every
  read-out uses its channel colour. The single-channel API (`kind()`, `setKind()`,
  `setDuty()`, …) still forwards to channel 1, so existing code keeps working.
- **Scope front-panel controls**: `timeBase` / `setTimeBase()` (one division in seconds, 8 per
  screen) with a `timeBaseText()` read-out that switches between s / ms / µs; `triggerLevel` /
  `setTriggerLevel(0..1)` draws an amber level line, a right-edge marker and a dot on every
  channel-1 crossing, with `triggerEdge` `"rise"` / `"fall"`; and `setRunning(False)` / `single()`
  freeze the sweep while the read-outs stay on screen. The in-screen badge shows `RUN` / `STOP`
  plus the time base, and is skipped when the plot is shorter than 110 px so small tiles stay clean.
## [0.2.0] — 2026-12-28
### Added
- **pulseui spellings on the package root.** `from pulsewidgets import PushButton,
  PrimaryPushButton, TransparentPushButton, ToolButton, TransparentToolButton, SwitchButton,
  RoundMenu, TabWidget, BreadcrumbBar, FramelessMainWindow, Theme, setTheme, toggleTheme,
  isDarkTheme, themeColor, setThemeColor` now all work, so moving from the PyQt5 sibling is a
  one-word change in the import line — no call-site edits. Guaranteed by
  `tests/test_naming_compat.py` and `tests/test_api_coverage.py`.
- **`themeColor()` / `setThemeColor(color)`** and `save=` / `lazy=` keyword arguments on
  `setTheme` / `toggleTheme`, matching `pulseui`'s signatures (both keyword arguments are
  accepted and ignored: this package keeps no on-disk config).
- **`src/pulsewidgets/theme/tokens.json` + `theme/spec.py`** — palette, series, radius,
  spacing, typography and motion now live in one JSON file that the theme is built from.
  `tests/test_token_spec.py` fails if a constant drifts from the file, and its `cross_lib`
  block keeps `success` / `warning` / `error` byte-identical with pulseui's
  `PulseSystemColor`.
- **Coverage gate against pulseui** — `compat/pulseui_surface.json` (frozen copy of
  `pulseui`'s `docs/api_snapshot.json`), `compat/coverage_baseline.json` and
  `tools/api_coverage.py` (`--missing`, `--sync`, `--baseline`, `--json`). Current numbers:
  36/291 class names, 5/21 module-level functions, 289/390 methods on shared classes.
- `system_accent()` / `system_accent_hex()` — the accent colour Windows is currently
  using, read from `Explorer\Accent\AccentColorMenu` with the DWM registry value and
  `DwmGetColorizationColor()` as fallbacks. `None` on every other platform, no extra
  dependency (`ctypes` + lazily imported `winreg`).
- `ThemeManager.follow_system_accent()` — adopt the OS accent colour, returning `False`
  instead of raising when the platform does not expose one.
- macOS window backdrops (`pulsewidgets.window.macos`): `FramelessWindow` now inserts an
  `NSVisualEffectView` below the Qt content view, mapping `mica` to
  `UnderWindowBackground`, `mica_alt` to `Sidebar` and `acrylic` to `Popover`, and syncs
  `NSAppearance` with the active theme. New optional extra `pulse-widgets[mac]`
  (`pyobjc-framework-Cocoa`); without it the window falls back to a solid background.
- `ComboBox` — a drop-down field painted like the rest of the library, with a `Qt.Popup`
  list that draws its own card, shadow, selection tint, tick and scroll thumb. Keyboard
  navigation (arrows skip disabled rows, Home/End, Enter, Esc), wheel selection,
  `max_visible_items`, and the `QComboBox`-shaped API (`addItem(s)` / `insertItem` /
  `removeItem` / `clear` / `findText` / `findData` / `itemText` / `itemData` /
  `setItemEnabled` / `setCurrentIndex` / `setCurrentText`), plus `activated` /
  `textActivated` alongside `currentIndexChanged`.
- `LineEdit` / `PasswordLineEdit` / `SearchLineEdit` — themed single-line inputs that keep
  the native `QLineEdit` core, so the caret, selection, undo, clipboard, validators and
  CJK IME composition are untouched, while the frame, focus ring and error state are
  painted with the theme tokens. Buttons (clear, hold-to-reveal eye, search) are
  hit-tested inside the editor rather than added as child widgets — a child button would
  steal focus and break IME mid-word. `SearchLineEdit` emits `searched(str)` / `cleared`.
- `Menu` / `MenuItem` — popup menu built as a `Qt.Popup` widget that paints its own card,
  rows, checkmarks, shortcut column, submenu arrow and scroll thumb (`QMenu` / `QAction`
  free). Commands, checkable rows, separators and submenus; arrow-key navigation that
  skips separators and disabled rows; screen-edge flipping; `exec()` for a blocking
  `MenuItem | None`, `popup()` / `popup_at_widget()` for the non-blocking path.
- `InfoBar` — semantic message banner (`info` / `success` / `warning` / `error`) with a
  hand-drawn glyph disc, title, single-line detail, optional text action and close button.
  `start()` slides it in, `close()` fades it out, `auto_close_ms` counts down only while the
  pointer is away; `show_in(parent, …)` mounts it as a top-centred overlay that follows
  parent resizes and stacks newer bars below the visible ones.
- `TabView` / `TabEntry` — tab strip plus page area without `QTabWidget`: the active label
  takes the accent colour and an underline slides to it in 160 ms. Close buttons per tab
  or for the whole strip (shown on the active or hovered tab only, and
  `tabCloseRequested` leaves the removal to you), pinned tabs, disabled tabs skipped by
  keyboard navigation, `document_mode` for evenly shared widths, and sideways scrolling
  when the tabs overflow. Pages are plain widgets in a `QStackedWidget`, so each keeps
  its state while hidden.
- `NavigationSidebar` / `NavItem` — side navigation of section headers and items: sections
  fold down to their header height (their rows stop taking space and stop being hit),
  items take an optional `QIcon` and a badge pill, and the selection is an accent pill
  with a left bar that slides to the new row in 150 ms. Keyboard: `Up`/`Down` walk the
  items, `Left`/`Right` fold and unfold the current section, `Home`/`End` jump to the
  ends, `Enter` emits `itemActivated` again for the current row.
- `Breadcrumb` / `Crumb` — the trail to the current page: ancestors in the secondary
  colour and clickable (`linkActivated`, the current step is inert), the leaf in the text
  colour and bold, `truncate_to()` for the usual "went back one level" response. When the
  path is wider than the control the root and the last steps stay and the middle folds
  into a `…`.
- `Pagination` — 1-based pager with `‹ ›` arrows, `…` ranges and a filled accent pill on
  the current page. Folds to `max_buttons` slots (first and last always shown), clicking a
  `…` walks the window, arrows grey out at the ends, `pageChanged(page)` on any change,
  arrow keys / `Home` / `End` from the keyboard.
- `NavigationSidebar(surface=...)` also takes `"none"`, which paints no background at all so
  the panel can sit on a container the theme does not own.
- Industrial widgets (`pulsewidgets.widgets.industrial`), ported from the author's PyQt5
  library with the same signatures: `StatusLamp` (glow, `LampState`, blinking),
  `SignalTower`, `BarMeter`, `TankGauge`, `DialGauge`, `TrendChart`, on a shared
  `IndustrialWidget` base that follows the theme font and repaints on theme change.
- `pulsewidgets.compat` — the `pulseui` name map: `PushButton`, `PrimaryPushButton`,
  `TransparentPushButton`, `ToolButton`, `TransparentToolButton`, `SwitchButton`,
  `RoundMenu`, `TabWidget`, `BreadcrumbBar`, `FramelessMainWindow`, `Theme` and
  `setTheme` / `theme` / `toggleTheme` / `isDarkTheme`. `compat/target_api.json` records the
  promise and `tests/test_api_parity.py` enforces it; `tools/api_parity.py --scan` compares
  the table against a `pulseui` checkout.
- pulseui spellings on the existing widgets: `InfoBar.info/success/warning/error/new`,
  `LineEdit.setError/isError`, `ProgressBar.setVal/getVal/pause/resume/error/setError/isError`,
  `StatusLamp.setText/state/lampSize/blinking`, `Breadcrumb.addItem/setCurrentItem/popItem`,
  `TabView.addPage/currentWidget/setMovable`, `ComboBox.item`, `Menu.addSeparator/addMenu`,
  `Button.setIcon/icon`.
- `CardWidget`, `SimpleCardWidget`, `HeaderCardWidget` — rounded surfaces with an optional
  shadow, an optional `clicked` hover state and a title row, holding ordinary widgets in
  `body`. Same names and methods as `pulseui` (`setClickEnabled` / `setBorderRadius` /
  `setShadowEnabled` / `setTitle`).
- `InfoBadge` — count / status pill with `level` colours, a bare-dot form for empty text and
  `attach_to(target, position)`, which pins it in a corner and follows resizes.
- `Pivot` / `PivotItem` / `SegmentedWidget` — `routeKey`-based tab strip with a 180 ms sliding
  underline, hover and keyboard handling; `SegmentedWidget` keeps the same API and paints a
  rounded track with a filled pill.
- `Slider` — hand-drawn horizontal or vertical level control with `valueChanged` /
  `sliderMoved` / `sliderReleased` / `clicked`, click-to-jump, wheel and keyboard stepping.
- Gallery: a `卡片与切换` page (cards, badges, both switchers, two sliders) and an
  `工业控件` page (lamps, signal tower, meters, gauges, trend chart), plus
  `tools/render_cards.py` and `docs/images/cards-{light,dark}.png`.
- `FramelessWindow` — main window without the system frame: self-drawn `TitleBar`, DWM
  shadow, 8-way resize, Win11 snap layouts, Mica / Mica Alt / Acrylic backdrops with a
  Windows 10 acrylic fallback, dark title bar and theme-synced caption colours. Falls back
  to a solid themed background on non-Windows platforms.
- `TitleBar` / `TitleBarButton` — icon, title, subtitle and the three caption buttons
  drawn with the active theme tokens; usable standalone.
- `qpalette_for(tokens)` — matching `QPalette` so plain Qt children (labels, edits) follow
  the active theme instead of the system palette.
- Gallery page `窗口外壳 FramelessWindow` with sample windows per backdrop.
- `Button` / `IconButton` / `Tag` — four button kinds (`primary`, `secondary`, `subtle`,
  `danger`), icon buttons and coloured pills, all painted with hover, press and focus
  states; `clicked` signal, keyboard activation.
- `Switch` / `CheckBox` / `RadioButton` / `RadioGroup` — animated knob, tick and dot,
  `setChecked(value, animate=False)` for instant state, exclusive groups.
- `ProgressBar` / `ProgressRing` — determinate and indeterminate bars, tweened ring with a
  centred percentage.
- `ControlWidget` — public base class with theme subscription and interaction state for
  your own controls.
- Gallery page `基础控件 Buttons & Inputs`.
### Changed
- `Theme` members now carry pulseui's values — `Theme.LIGHT.value == "Light"` instead of
  `"light"`, so serialised themes and `pulseui`'s own enum compare equal.
  `setTheme("dark")` / `setTheme(Theme.DARK)` behave exactly as before.
- `tests/conftest.py` now guarantees a `QApplication` before any test runs; running
  `tests/test_compat.py` on its own used to abort the process when a widget was built
  without one.
- The gallery sidebar is now the library's own `NavigationSidebar` (grouped into 实时监控 /
  图表 / 外壳与控件) instead of a `QListWidget`, so the gallery is a real consumer of the
  navigation it ships. The `QListWidget#nav` rules are gone from the shell stylesheet.
- The gallery header carries a `Breadcrumb` too (`Pulse Widgets › 外壳与控件 › 基础控件`),
  fed from the same section table the sidebar uses; the section crumb jumps to that
  section's first page.
- Renamed to keep the `pulseui` names free for the compatibility layer: the small inline
  indicator is `LampChip` (was `StatusLamp`, which now means the industrial lamp), the
  navigation panel is `NavigationSidebar`, the tab row type is `TabEntry` and the combo row
  type is `ComboEntry`.
- **Default accent now matches `pulseui`:** `#009FAA` in the light theme, `#29F1FF` in the
  dark one, with hover/pressed derived exactly the way pulseui derives them (`#00B7C3` /
  `#008A94`, `#4FF3FF` / `#24D2DE`). `series[0]` follows suit, so a chart drawn with the
  stock palette looks the same in both libraries — moving a project over changes the
  package name and nothing else, colours included. `system_accent()` is unaffected: it
  still reports the accent Windows is actually using, and `follow_system_accent()` still
  overrides the default on purpose.
## [0.1.0] — 2026-12-24
First public release.
### Added
- `LiveLineChart` — multi-series streaming line chart with sliding time window, fixed or
  auto Y range, threshold bands, hover crosshair, legend, pause/freeze, min/max envelope
  downsampling for dense data.
- `RadialGauge` — arc and needle modes, zone colouring, target marker, tweened values,
  alarm blink, custom number formatter.
- `StatCard` — animated KPI value, delta pill with better/worse semantics, sparkline,
  status dot, clickable cards, compact layout for small sizes.
- `LiveBarChart` — vertical and horizontal bars, tweened heights, max highlight, value
  labels, hover tooltip.
- `StatusLamp` and `AlarmBadge` — semantic status colours with optional pulse, alarm count
  with blink levels and an `acknowledged` signal.
- `ChartWidget` — public base class with theme tokens, cached card background,
  `render_to_image()` and automatic scheduler registration.
- `ThemeManager` — light/dark palettes from semantic tokens, accent overrides,
  `follow_system()`, `themeChanged` signal.
- `RepaintScheduler` — dirty-flag coalescing at 30 fps; idle widgets repaint zero times.
- Thread-safe `SeriesRingBuffer` with bisect slicing for monotonic timestamps.
- Gallery application (`pulse-widgets` / `python -m pulsewidgets.gallery`) with one page
  per widget and a composed dashboard, shipped inside the wheel.
- Offscreen test suite: geometry, scales, ring buffer, every widget rendered in both
  themes, layer-boundary enforcement, idle-repaint and dense-paint performance guards.
- Packaging: PEP 621 metadata, PEP 561 `py.typed`, MIT license, GitHub Actions CI and
  trusted-publishing release workflow.
[Unreleased]: https://github.com/eric-PHH/pulse-widgets/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/eric-PHH/pulse-widgets/releases/tag/v0.2.0
[0.1.0]: https://github.com/eric-PHH/pulse-widgets/releases/tag/v0.1.0
