# Widget reference

Every widget is a `QWidget`, accepts a `parent`, and repaints itself through the shared
`RepaintScheduler`. Methods below are the public surface; anything starting with `_` is
internal and may change.

- [Common base](#common-base)
- [LiveLineChart](#livelinechart)
- [RadialGauge](#radialgauge)
- [StatCard](#statcard)
- [LiveBarChart](#livebarchart)
- [LampChip](#statuslamp)
- [AlarmBadge](#alarmbadge)
- [Controls](#controls)
- [Helpers](#helpers)

---

## Common base

`ChartWidget(parent=None, framed=True)` — subclass this to build your own card-shaped,
theme-aware, self-drawing widget.

| Member | Description |
|---|---|
| `tokens` | Current `ThemeTokens` from `ThemeManager` (always live) |
| `font(spec)` | `QFont` for a `FontSpec` such as `tokens.typography.title` |
| `request_repaint()` | Mark dirty; the scheduler paints it on the next tick |
| `card_rect()` / `content_rect()` | Card bounds / inner content bounds |
| `paint_content(painter, rect)` | **Override** to draw; `painter` is already antialiased |
| `paint_overlay(painter)` | Optional second pass, e.g. hover tooltips |
| `render_to_image(w, h, dpr=1.0)` | Offscreen `QImage` at any pixel density |
| `framed` | `False` draws edge-to-edge without card background |

```python
class SparklineTile(ChartWidget):
    def paint_content(self, painter, rect):
        painter.setPen(QColor(self.tokens.palette.accent))
        painter.drawLine(rect.topLeft(), rect.bottomRight())
```

The base class subscribes to `themeChanged`, caches the card background per
(size, DPR, theme, accent), and unregisters itself from the scheduler when closed.

---

## LiveLineChart

Multi-series streaming line chart with a sliding time window.

```python
chart = LiveLineChart()
series = chart.add_series("cpu", color="#5B8DEF", capacity=5000)
```

| Method | Description |
|---|---|
| `add_series(name, color=None, capacity=5000)` | Create (or return existing) series; returns `Series` |
| `remove_series(name)` | Drop a series |
| `append(name, t, value)` | Append one sample; thread-safe |
| `append_many(name, points)` | Append an iterable of `(t, value)` under one lock |
| `set_window(seconds)` | Visible history in seconds; `None` shows everything |
| `set_follow(bool)` | `True` keeps the window glued to the newest sample |
| `freeze(t=None)` / `unfreeze()` | Hold the window at a timestamp / release it |
| `set_y_range(lo, hi)` | Fixed Y range; pass `None, None` for auto |
| `set_thresholds([Threshold, ...])` | Coloured bands behind the series |
| `set_show_area(bool)` | Gradient fill under the line (default on) |
| `set_show_grid(bool)` / `set_show_legend(bool)` / `set_crosshair(bool)` | Chrome toggles |
| `pause()` / `resume()` | Freeze the window and show a "paused" badge |

`Threshold(lo, hi, level="warning", label="")` — `level` is one of `success`, `warning`,
`error`, `info`, `normal`.

`Series` exposes `name`, `color`, `visible`, `width`, `area` and the underlying `buffer`
(a `SeriesRingBuffer`), so you can flag a series off or make it thicker at runtime.

**Behaviour notes**

- `NaN` / `±Inf` are dropped at the buffer, never painted.
- Timestamps may arrive slightly out of order; the buffer detects the unsorted case and
  sorts before slicing (the monotonic case takes a `bisect` fast path).
- Above two samples per pixel the series renders as a min/max envelope — visual detail is
  preserved, cost stays bounded.
- Auto Y range includes thresholds, so a band never falls outside the plot.

---

## RadialGauge

Arc or needle gauge with zones, a target marker and tweened values.

```python
gauge = RadialGauge()
gauge.set_range(0, 100)
gauge.set_zones([Zone(0, 60, "success"), Zone(60, 85, "warning"), Zone(85, 100, "error")])
gauge.set_target(80)
gauge.set_value(72, animate=True)
```

| Method | Description |
|---|---|
| `set_range(lo, hi)` | Value range (invalid ranges are coerced) |
| `set_value(value, animate=True)` | `None` shows `--` and stops the tween |
| `set_zones([Zone, ...])` | `Zone(start, end, level="success")` |
| `set_mode("arc" \| "needle")` | Filled arc or a needle from the centre |
| `set_start_angle(deg)` / `set_sweep(deg)` | Default 225° / −270° (opens at the bottom) |
| `set_thickness(ratio)` | Track width as a fraction of the radius, 0.05–0.40 |
| `set_target(value)` | Small radial tick outside the track |
| `set_label(text)` / `set_unit(text)` | Caption above the value / unit under it |
| `set_formatter(fn)` | `float -> str`, used for value, min and max |
| `set_blink_on_alarm(bool)` | Pulse the arc on `warning` / `error` |
| `value` / `display_value` | Target value / currently tweened value |

---

## StatCard

KPI tile: animated number, delta pill, sparkline, status dot, optional click.

```python
card = StatCard()
card.set_title("在线节点")
card.set_subtitle("最近 5 分钟")
card.set_value(1280, animate=True)
card.set_unit("req/s")
card.set_delta(0.082, better="up")
card.set_sparkline([900, 1050, 1180, 1100, 1280])
card.set_clickable(True)
card.clicked.connect(open_detail)
```

| Method | Description |
|---|---|
| `set_title(text)` / `set_subtitle(text)` | Two header lines; long text is elided |
| `set_value(value, animate=True)` | `float` tweens, `str` shows as-is, `None` shows `--` |
| `set_unit(text)` | Unit drawn at the baseline of the value |
| `set_delta(delta, better="up")` | Ratio (0.082 → `▲ +8.2%`); `better` decides green/red |
| `set_sparkline(values \| Series \| None)` | Trend line, last 400 points kept |
| `set_trend(bool)` | Show or hide the sparkline |
| `set_status(level)` | Dot colour: `normal`, `success`, `warning`, `error` |
| `set_clickable(bool)` | Hand cursor plus `clicked` signal |
| `display_value` | Currently displayed (tweened) number |

Cards shrink gracefully: under 168 × 98 px the subtitle and sparkline disappear and the
font steps down until the number fits.

---

## LiveBarChart

Vertical or horizontal bars with tweened heights.

```python
bars = LiveBarChart()
bars.set_categories(["node-01", "node-02", "node-03"])
bars.set_values([760, 990, 1120], animate=True)
```

| Method | Description |
|---|---|
| `set_categories(names)` | Fixed X (or Y) slots |
| `set_values(values, animate=True)` | Sequence aligned with categories, or a `{name: value}` mapping |
| `set_orientation("vertical" \| "horizontal")` | Layout direction |
| `set_value_formatter(fn)` | Number formatting for labels and tooltips |
| `set_highlight_max(bool)` | Emphasise the largest bar |
| `set_show_values(bool)` | Numbers above bars / right of them |
| `categories` / `display_values` | Current names / tweened values |

Negative and non-finite values are clamped to zero — this widget is meant for counts and
throughput, not for signed deltas.

---

## LampChip

Small semantic indicator with optional breathing.

| Method | Description |
|---|---|
| `set_state(state)` | `ok`, `info`, `warning`, `error`, `offline` (unknown → `offline`) |
| `set_text(text)` | Label to the right; empty means a bare dot |
| `set_compact(bool)` | 26 × 24 px dot without text |
| `set_pulse(bool)` | Breathe while in `warning` / `error` |

## AlarmBadge

Pill showing the number of unacknowledged alarms.

| Method | Description |
|---|---|
| `set_count(count)` | `0` shows "正常" (or hides, see below) |
| `set_level(level)` | `info`, `success`, `warning`, `error`, `offline`, `normal` |
| `set_blink(bool)` | Blink while `count > 0` and level is `error` |
| `set_show_normal(bool)` | `False` hides the pill entirely when the count is zero |
| `acknowledged` | Signal emitted on click |
| `count` | Current count |

---

## Industrial widgets

`pulsewidgets.widgets.industrial` — the shop-floor family, ported from the author's PyQt5
library so `pulseui` call sites keep working. All of them derive from `IndustrialWidget`, which
takes the body font from the theme and repaints when the theme changes.

![Industrial widgets](images/industrial-light.png)

`LampState` covers `OFF / IDLE / RUN / OK / WARNING / ERROR`; every setter also accepts the
plain string. Shared helpers live in `widgets/industrial/base.py`
(`stateColor`, `asLampState`, `niceStep`, `formatValue`, `drawPen`, `withAlpha`, `mix`,
`polarPoint`).

### StatusLamp

Round lamp plus one line of text; blinking only animates the glow, the label stays readable.

| Method | Description |
|---|---|
| `StatusLamp(text="", state=LampState.OFF, parent=None, lampSize=14, blinking=False)` | |
| `setText(text)` / `text()` | Label to the right of the lamp |
| `setState(state)` / `state()` | `LampState` or `"ok"` / `"error"` / … |
| `setLampSize(px)` / `lampSize()` | Lamp diameter, minimum 6 |
| `setBlinking(bool)` / `isBlinking()` | Breathing glow while running / warning / error |

### SignalTower

Stacked red / amber / green tower with an optional buzzer body.

| Method | Description |
|---|---|
| `setLights(red=False, amber=False, green=False)` / `lights()` | Light states |
| `setRed(on)` / `setAmber(on)` / `setGreen(on)` | Individual lights |
| `setBuzzer(on)` / `buzzer()` | Buzzer indicator |
| `setTowerWidth(px)` / `towerWidth()` | Tower width |

### BarMeter

Horizontal level bar with a peak marker and a threshold tick.

| Method | Description |
|---|---|
| `setText(text)` / `setUnit(unit)` | Left label / right unit |
| `setRange(minimum, maximum)` / `setValue(value, trackPeak=True)` | |
| `peak()` / `clearPeak()` | Peak-hold marker |
| `setThreshold(value, color=None)` | Threshold tick |
| `setBarHeight(px)` / `setPeakVisible(bool)` / `setDecimals(n)` | Geometry and readout |

### TankGauge

Vertical tank with level fill and low/high limit lines.

| Method | Description |
|---|---|
| `setTitle(title)` / `setUnit(unit)` | |
| `setRange(minimum, maximum)` / `setValue(value)` / `value()` | |
| `setLimits(low, high)` / `limits()` | Dashed limit lines |
| `setFillColor(color)` / `setDecimals(n)` | |

### DialGauge

Pointer dial with coloured zones, animated travel and a centred readout.

| Method | Description |
|---|---|
| `setTitle(title)` / `setUnit(unit)` | |
| `setRange(minimum, maximum)` / `setValue(value, animate=True)` / `value()` | |
| `setDisplayValue(value)` / `getDisplayValue()` | Override the big number without moving the pointer |
| `setThresholds(thresholds)` / `setAnimated(bool)` | Zone colouring / animation |

### TrendChart

Multi-channel scrolling trend with thresholds, grid and legend.

| Method | Description |
|---|---|
| `setChannels(names, colors=None)` / `channels()` | Channel list |
| `append(value, channel=0, timestamp=None)` / `appendMany(*values, timestamp=None)` | Feed samples |
| `latest(channel=0)` / `clear()` | Last sample / reset |
| `setWindow(seconds)` / `setYRange(min, max)` | Visible span / fixed Y range |
| `setThresholds([(value, color, label), ...])` | Horizontal lines; bare numbers are accepted |
| `setGridVisible(bool)` | |

---

## Controls

Form controls from `pulsewidgets.controls` — same tokens, same interaction states, no
stylesheets of yours to keep in sync. All of them derive from `ControlWidget`, which
handles theme subscription, hover/press tracking and keyboard focus rings.

### Button

```python
from pulsewidgets import Button

save = Button("保存", kind="primary")
save.clicked.connect(do_save)
```

| Member | Description |
|---|---|
| `Button(text="", parent=None, kind="secondary", icon=None, minimum_width=0)` | Constructor |
| `kind` | `primary` (accent fill), `secondary` (outlined), `subtle` (text only), `danger` (error fill) |
| `setText(text)` / `text()` | Label |
| `set_kind(kind)` | Raises `ValueError` on unknown kinds |
| `set_icon(QIcon)` | 16 px leading icon |
| `clicked` | Signal, also emitted by `click()`, `Enter` and `Space` |
| `IconButton(icon)` | 32 × 32 square variant |

### Tag

| Member | Description |
|---|---|
| `Tag(text="", parent=None, kind="neutral")` | 22 px pill with a coloured dot |
| `kind` | `info` / `success` / `warning` / `error` / `neutral` |
| `setText(text)` / `set_kind(kind)` | Update in place |

### Switch, CheckBox, RadioButton, RadioGroup

| Member | Description |
|---|---|
| `Switch(text="", checked=False)` | 40 × 20 track, animated 14 px knob |
| `CheckBox(text="", checked=False)` | 18 px box with a drawn tick |
| `RadioButton(text="", checked=False)` | 18 px circle, clicking an unchecked one selects it |
| `RadioGroup()` | Keeps members exclusive; `add(button)`, `changed(int)`, `current_index()` |
| `setChecked(bool, animate=True)` / `isChecked()` / `toggle()` | Shared API |
| `toggled(bool)` | Shared signal |

### ComboBox

Rounded field with a self-drawn popup — no `QComboBox`, no `QAction` list, no native
drop-down, so the popup keeps its radius and shadow under a dark theme.

```python
combo = ComboBox(placeholder="请选择机种")
combo.addItems(["G1612", "G1614", "G1701"])
combo.setItemEnabled(2, False)
combo.activated.connect(on_pick)
```

| Member | Description |
|---|---|
| `ComboBox(items=None, placeholder="", max_visible_items=8)` | Constructor; items are `str` or `ComboEntry` |
| `addItem` / `addItems` / `insertItem` / `removeItem` / `clear` / `count` | Item list |
| `currentIndex` / `setCurrentIndex(i)` | `-1` clears the field |
| `currentText` / `setCurrentText` / `currentData` | Current values |
| `findText` / `findData` / `itemText` / `itemData` | Lookup by value |
| `setItemEnabled` / `isItemEnabled` | Disabled rows are skipped by the keyboard |
| `currentIndexChanged` / `activated` / `textActivated` | Any change / user picks / user picks, by text |

`ComboEntry(text, data=None, enabled=True)` is the row type returned by the lookups.

### LineEdit, PasswordLineEdit, SearchLineEdit

The editing core stays native `QLineEdit`: caret, selection, undo, clipboard and — most
importantly — CJK IME composition keep working. Only the chrome is painted: rounded
frame, focus ring, error state, and the clear / reveal / search buttons. The buttons are
hit-tested inside the editor rather than added as child widgets, because a child button
would steal focus and break IME mid-word.

```python
from pulsewidgets import LineEdit, PasswordLineEdit, SearchLineEdit

name = LineEdit("1 号工位", placeholder="必填", clear_button=True)
name.set_error(not name.text().strip())      # red frame, no dialog needed

pwd = PasswordLineEdit(placeholder="登录口令")   # hold the eye to reveal

find = SearchLineEdit()
find.searched.connect(run_query)             # Enter and the magnifier both fire it
```

| Member | Description |
|---|---|
| `LineEdit(text="", placeholder="", clear_button=False, error=False)` | Constructor |
| `set_error(bool)` / `is_error()` | Error frame |
| `set_clear_button_enabled(bool)` / `setClearButtonEnabled` | X button, shown while focused and non-empty |
| `PasswordLineEdit(text="", placeholder="")` | Masked field with a hold-to-reveal eye |
| `is_password_visible()` / `set_password_visible(bool)` | Reveal state; the caret position is kept |
| `SearchLineEdit(text="", placeholder="搜索", clear_button=True)` | Field with a magnifier |
| `searched(str)` / `cleared` | Emitted on search with text / on search while empty |
| `search()` | Trigger the same path programmatically |

Everything `QLineEdit` offers works unchanged: `text()`, `setText()`, `textChanged`,
`textEdited`, `returnPressed`, validators, input masks, `setEchoMode`, `undo()`.

The field paints its own panel, so it switches off the style's opaque one with a single
widget-local rule (`background: transparent; border: none;`). Without it, the Windows 11
style — or any stylesheet on an ancestor — paints a square native text-field background
straight over the rounded frame. That rule is applied to the field itself and never
propagates to your widgets.

### Menu

A popup menu that is a `Qt.Popup` widget painting its own card, rows, checkmarks,
shortcut column, submenu arrow and scroll thumb — no `QMenu`, no `QAction` list, so it
matches the rest of the library instead of the platform look.

```python
from pulsewidgets import Menu
from PySide6.QtCore import QPoint

menu = Menu()
menu.add_item("新建窗口", shortcut="Ctrl+N", callback=open_window)
menu.add_check_item("显示网格", checked=True, callback=set_grid)
menu.add_separator()
export = menu.add_menu("导出")          # returns the child Menu
export.add_item("CSV…", shortcut="Ctrl+E", callback=save_csv)

item = menu.exec(event.globalPos())      # blocks, returns the picked MenuItem
menu.popup(pos)                          # or non-blocking, reports through triggered
menu.popup_at_widget(button)             # hang it under a widget; below=False opens upward
```

| Member | Description |
|---|---|
| `add_item(text, shortcut="", icon=None, checkable=False, checked=False, enabled=True, data=None, callback=None)` | Append a row; returns the `MenuItem` (`addAction` is the Qt spelling) |
| `add_check_item(text, checked=False, ...)` | Shorthand for a checkable row |
| `add_menu(title, enabled=True)` | Append a submenu row and return the child `Menu` |
| `add_separator()` / `add_items(items)` | Divider row / bulk append |
| `insert_item(index, item)` / `remove_item(item)` / `clear()` | Edit the list |
| `count()` / `items()` / `item_at(i)` / `find_text(text)` / `is_empty()` | Read it back |
| `popup(pos=None)` / `popup_at_widget(widget, below=True)` / `exec(pos=None)` | Show it |
| `activate(index)` / `result()` | Run a row programmatically / the item `exec` returned |
| `triggered(item)` / `toggled(item, checked)` / `aboutToShow()` | Signals; rebuild the item list in `aboutToShow` |

`MenuItem` carries `text`, `shortcut`, `icon`, `checkable`, `checked`, `enabled`,
`separator`, `submenu`, `data` and `callback`. Because `triggered` hands the whole item
back, a menu generated in a loop can tell its rows apart through `data` alone.

**Behaviour notes**

- Arrow keys move the highlight and skip separators and disabled rows; `Right` / `Enter`
  opens a submenu, `Left` / `Esc` closes; `Home` / `End` jump to the ends.
- The menu flips up and left when it would leave the screen, and scrolls (with a thumb)
  when the list is taller than the screen.
- A submenu opens on hover and closes with its parent; picking a row that has a submenu
  opens it instead of triggering.
- Clicking outside closes it — `Qt.Popup` does that, no global event filter needed.

### InfoBar

A message banner in the four semantic levels, painted like everything else: a level-tinted
icon disc with a hand-drawn glyph, a title, a single-line detail, an optional text action
and an optional close button.

```python
from pulsewidgets import InfoBar

# As a toast stack at the top of a window: slides in, stacks, auto-closes.
InfoBar.show_in(window, "设备掉线", "COM9 无响应，已自动重连",
                kind="error", action="重试", on_action=reconnect, auto_close_ms=4000)

# Or as a plain row inside a layout.
bar = InfoBar("标定通过", "灵敏度 112.4 mV/g", kind="success")
layout.addWidget(bar)
bar.start()          # slide-in animation; optional, the row is visible anyway
```

| Member | Description |
|---|---|
| `InfoBar(title, content="", kind="info", action="", on_action=None, closable=True, parent=None)` | Build one |
| `set_title(text)` / `set_content(text)` / `set_kind(kind)` | Update in place (`info` / `success` / `warning` / `error`) |
| `set_action(text, callback=None)` / `set_closable(bool)` | Optional trailing pieces |
| `start(auto_close_ms=0)` / `close()` | Slide in, and optionally fade out after a delay |
| `pause_auto_close()` / `resume_auto_close()` | Hold and restart the countdown (hover does this by itself) |
| `action_triggered()` / `closed()` | Signals |
| `InfoBar.show_in(parent, title, content="", kind="info", action="", on_action=None, auto_close_ms=0, closable=True)` | Classmethod: mount as a top-centred overlay of `parent` |

**Behaviour notes**

- The overlay keeps itself centred, follows `parent` resizes through an event filter, and
  stacks later bars `HEIGHT + OVERLAY_GAP` below the visible ones. Closing one pulls the
  ones under it back up.
- Hovering a button pauses the auto-close countdown and resumes with the time that was
  left, measured with `time.monotonic()` rather than a fresh full delay.
- The icon glyph flips to the page colour on bright level colours (dark-theme warning
  yellow, error pink) so it never washes out.
- Width follows the text up to `MAX_WIDTH` (520 px); past that the detail line elides.

### TabView

A tab strip over a page area, both drawn and laid out without `QTabWidget`: the
active label takes the accent colour, an underline slides to it with a 160 ms
ease, and any `QWidget` you already have can be a page.

```python
from pulsewidgets import TabView

tabs = TabView(closable=True)
tabs.add_tab("监控看板", dashboard)          # any QWidget
tabs.add_tab("告警记录", alarm_table)
tabs.set_tab_closable(1, False)              # pin this one: no close button
tabs.tabCloseRequested.connect(tabs.remove_tab)   # closing stays your call
tabs.set_current_index(1)                    # the underline slides across
```

| Member | Description |
|---|---|
| `TabView(closable=False, document_mode=False)` | Build one; `closable` is the default for every tab |
| `add_tab(text, widget=None, closable=None, data=None)` / `insert_tab(index, …)` | Add a page (an empty `QWidget` is created when you pass none) |
| `remove_tab(index)` / `clear()` | Drop a page; the widget is unparented and deleted |
| `count()` / `tabs()` / `widget(index)` / `widgets()` / `index_of(widget)` | Read the list back |
| `tab_text` / `set_tab_text` / `tab_data` / `set_tab_data` | Per-tab content |
| `set_tab_enabled(index, bool)` | Grey out a tab and keep it unselectable |
| `set_tab_closable(index, bool)` / `set_tabs_closable(bool)` | Close buttons per tab or for the strip |
| `current_index()` / `set_current_index(index, animate=True)` / `set_current_widget(widget)` | Selection |
| `activate_next()` / `activate_previous()` | Step, skipping disabled tabs |
| `set_document_mode(bool)` | Share the strip width evenly between tabs |
| `currentChanged(int)` / `tabCloseRequested(int)` / `tabAdded(int)` / `tabRemoved(int)` | Signals |

Qt spellings are available too: `addTab`, `insertTab`, `removeTab`, `tabText`,
`setTabText`, `setTabEnabled`, `setTabsClosable`, `currentIndex`,
`setCurrentIndex`, `indexOf`, `setDocumentMode`.

**Behaviour notes**

- The close button only appears on the active or hovered tab, so a resting strip
  stays quiet; `tabCloseRequested` fires and the page stays put until you remove it.
- Middle-click on a closable tab sends the same request; on a pinned tab it does nothing.
- Arrow keys, `Home` / `End` walk the strip; selecting a tab that has scrolled out
  of view brings it back, and the mouse wheel scrolls the strip sideways when the
  tabs overflow.
- Pages live in a `QStackedWidget`, so each one keeps its own state while hidden.

### NavigationSidebar

Side navigation built from rows: section headers that fold, items that can carry
an icon and a badge, and a selection highlight (accent pill plus a left-hand bar)
that animates vertically instead of jumping.

```python
from pulsewidgets import NavigationSidebar

nav = NavigationSidebar(surface="card", width=196)   # surface: "bg", "card" or a hex
nav.add_section("采集")
nav.add_item("监控看板", icon=board_icon)          # any QIcon, or none
nav.add_item("告警记录", badge="3")                # count pill on the right
nav.add_section("配置")
nav.add_item("诊断日志", enabled=False)
nav.set_current_row(1)
nav.itemActivated.connect(open_page)
```

| Member | Description |
|---|---|
| `NavigationSidebar(surface="bg", width=208)` | Build one; `surface` is what it paints behind the rows |
| `add_section(title, foldable=True)` / `add_item(text, icon=None, data=None, badge="", enabled=True)` | Append rows; both return the row index |
| `count()` / `row(i)` / `row_text(i)` / `is_section(i)` / `set_row_text(i, text)` | Read and edit rows |
| `set_badge(i, text)` / `set_row_enabled(i, bool)` | Badge and enabled state |
| `set_section_folded(i, folded, notify=True)` / `toggle_section(i)` / `is_section_folded(i)` | Folding |
| `current_row()` / `set_current_row(i, animate=True)` / `current_data()` | Selection |
| `select_next()` / `select_previous()` | Step, skipping headers and disabled rows |
| `surface()` / `set_surface(value)` | Background: `"bg"`, `"card"` or a hex colour |
| `currentChanged(int)` / `itemActivated(int)` / `sectionToggled(int, bool)` | Signals |

**Behaviour notes**

- A folded section takes only its header height, and its items are neither drawn
  nor hit-tested; the selection keeps its index, so the highlight simply returns
  when the section opens again.
- `itemActivated` fires on click and on `Enter`, and also when you click the row
  that is already current — that is the "re-open this page" case.
- Keyboard: `Up` / `Down` walk the visible items, `Left` folds and `Right` unfolds
  the section you are in, `Home` / `End` jump to the ends.
- The highlight only animates when the target row was already on screen; after a
  fold that moves rows around it snaps, which keeps it from sliding from a stale
  position.
- `surface` is what the panel paints behind the rows: `"bg"` for the theme
  background, `"card"` for the card colour, any hex, or `"none"` to paint nothing
  at all — that last one is what to use on a sidebar whose background the theme
  does not own. The gallery shell uses it for its own sidebar.

### Breadcrumb

Where you are, and how you got there.

```python
from pulsewidgets import Breadcrumb

trail = Breadcrumb()
trail.add_items(["采集", "通道 1", "标定记录"])   # the last step is "current"
trail.linkActivated.connect(lambda i: trail.truncate_to(i))
```

| Member | Description |
|---|---|
| `add_item(text, data=None, enabled=True)` / `add_items(texts)` | Append steps; the step just added becomes current |
| `set_path(texts)` | Replace the whole trail, current = last |
| `count()` / `item(i)` / `path()` / `set_item_text(i, text)` | Read and edit |
| `current_index()` / `current_text()` / `set_current_index(i, emit=True)` | Which step is "here" |
| `truncate_to(index, emit=True)` | Cut everything after `index` — the usual response to a click |
| `linkActivated(int)` / `currentChanged(int)` | Signals |

**Behaviour notes**

- The current step is drawn in the text colour and bold and does not react to the
  mouse; every other enabled step turns accent on hover and emits `linkActivated`
  on press. The control never navigates on its own.
- When the trail is wider than the widget, the root stays and the steps closest to
  the current one are kept, with the rest folded into a `…`. If even the root and
  the leaf cannot fit, only the current step is shown, elided.
- `sizeHint()` is the natural width of the whole trail, so a breadcrumb in a
  toolbar will not squeeze itself until the layout makes it.

### Pagination

```python
from pulsewidgets import Pagination

pager = Pagination(page_count=42, current=7, max_buttons=7)
pager.pageChanged.connect(reload_page)      # 1-based
```

| Member | Description |
|---|---|
| `Pagination(page_count=1, current=1, max_buttons=7)` | Build one; pages are 1-based |
| `page_count()` / `set_page_count(n, current=None)` | Total pages, current clamped into range |
| `current_page()` / `set_current_page(page, emit=True)` | Position |
| `next_page()` / `previous_page()` / `is_at_start()` / `is_at_end()` | Stepping |
| `max_buttons()` / `set_max_buttons(n)` | How many page slots the pager may take, `…` included |
| `pages()` | The slots on show, `-1` for a folded range — handy for tests |
| `pageChanged(int)` | Emitted whenever the page actually changes |

**Behaviour notes**

- First and last are always shown, and the window around the current page shrinks
  as it approaches an end: `1 … 6 [7] 8 … 42` becomes `1 2 3 4 5 … 42` near the
  start and `1 … 38 39 40 41 [42]` at the end.
- Clicking a `…` walks the window by `max_buttons - 2`, which is the only way to
  cover a long range without a page-size selector.
- The arrows grey out at the ends instead of disappearing, so the control keeps its
  width. Arrow keys, `Home` and `End` work from the keyboard.

### ProgressBar, ProgressRing

| Member | Description |
|---|---|
| `ProgressBar(value=0, maximum=100, height=6)` | Rounded track and fill |
| `set_indeterminate(bool)` | Sliding chunk animation for unknown progress |
| `ProgressRing(value=0, size=96, thickness=8)` | Arc with a centred percentage |
| `setValue(value, animate=True)` | Tweened to the new value |

### CardWidget, SimpleCardWidget, HeaderCardWidget

![Cards, badges, pivots and sliders](../images/cards-light.png)

```python
from pulsewidgets import CardWidget, HeaderCardWidget, SimpleCardWidget

card = CardWidget()
card.add_widget(LineEdit(placeholder="工位名称"))
card.setClickEnabled(True)            # 整块卡片可点，发 clicked
card.clicked.connect(open_detail)

panel = HeaderCardWidget("通道 2")     # 标题行 + 分隔线
panel.add_widget(chart)
```

| Member | Description |
|---|---|
| `CardWidget(radius=None, shadow=True, padding=14)` | Rounded surface with a soft shadow |
| `add_widget(w)` / `body` / `content_layout()` | Where children go (a `QVBoxLayout`) |
| `set_content(w)` | Drop everything and host one widget |
| `setClickEnabled(bool)` / `isClickEnabled()` | Hover lifts the surface and emits `clicked` |
| `setBorderRadius(r)` / `getBorderRadius()` | Corner radius |
| `setShadowEnabled(bool)` / `isShadowEnabled()` | Shadow on/off |
| `SimpleCardWidget(...)` | Same, no shadow — for cards nested in cards |
| `HeaderCardWidget(title="")` / `title()` / `setTitle(str)` | Card with a 46 px title row |

**Behaviour notes**

- The card only paints; children are ordinary Qt widgets in `body`, so any layout
  works. `setClickEnabled(True)` does not swallow child clicks — a button inside a
  clickable card still gets its own presses.
- There is no stylesheet involved: the surface, border and shadow are drawn in
  `paint_control`, so the card follows `ThemeManager` switches for free.

### InfoBadge

| Member | Description |
|---|---|
| `InfoBadge(text="", level="info", color=None)` | Pill with a count or a short word |
| `make(text, parent=None, level="info", target=None, position="topright")` | Build + pin in one call |
| `info` / `success` / `attension` / `warning` / `error` / `custom` | Level shortcuts |
| `setText(str)` / `text()` | Empty text renders an 18 px dot |
| `setLevel(str)` / `level()` | `info`, `success`, `warning`, `error`, `attension`, `offline`, `custom` |
| `setColor(c)` / `setCustomBackgroundColor(light, dark=None)` | Fixed fill (theme-aware is left to the palette) |
| `attach_to(target, position="topright")` | Follows `target` on resize via an event filter |

`position` accepts `topright`, `topleft`, `bottomright`, `bottomleft`, `left`, `right`.

### Pivot, SegmentedWidget

| Member | Description |
|---|---|
| `Pivot(font_size=None)` | Underlined tab strip |
| `addItem(routeKey, text="", onClick=None, icon=None)` | Append a tab |
| `addWidget(routeKey, widget, onClick=None)` | Text taken from `widget.text()` / `title()` |
| `insertItem` / `insertWidget` / `removeWidget(routeKey)` / `clear()` | Structure |
| `item(routeKey)` / `widget(routeKey)` / `setItemText(routeKey, text)` / `count()` / `route_keys()` | Access |
| `currentItem()` / `currentRouteKey()` / `setCurrentItem(routeKey)` / `currentIndex()` | Selection |
| `setIndicatorLength(px)` / `indicatorLength()` / `setIndicatorColor(c)` / `setItemFontSize(px)` | Styling |
| `currentIndicatorGeometry()` | Where the underline currently sits (tests, tooltips) |
| `SegmentedWidget(font_size=None)` | Same API, drawn as a rounded track with a filled pill |

**Behaviour notes**

- Switching animates the underline over 180 ms; the first item is selected
  silently when it is added (no `currentItemChanged`), later changes do emit.
- Left/Right (and Up/Down) move between tabs, hover turns the label to the text
  colour, and `onClick` runs after the signal.
- `SegmentedWidget` reuses every `Pivot` method — only the painting differs.

### Slider

| Member | Description |
|---|---|
| `Slider(orientation=Horizontal, minimum=0, maximum=100, value=0, single_step=1)` | Level control |
| `setValue(v)` / `value()` / `setRange(a, b)` / `minimum()` / `maximum()` | Value |
| `setOrientation(o)` | Horizontal or vertical |
| `setThemeColor(c)` / `setSingleStep(n)` / `pageStep()` / `grooveLength()` | Styling and metrics |
| `valueChanged(int)` / `sliderMoved(int)` / `sliderReleased()` / `clicked()` | Signals |

**Behaviour notes**

- Clicking the groove jumps the handle there; dragging emits `sliderMoved` as well
  as `valueChanged`; the wheel and the arrow keys step by `single_step`.
- The handle grows on hover and the fill is the accent colour, so a slider picked
  up from the gallery looks native next to `ProgressBar`.

---

## Helpers

Useful when you build custom widgets on the same data and paint primitives.

```python
from pulsewidgets.data.ring import SeriesRingBuffer      # thread-safe (t, value) deque
from pulsewidgets.data.series import Series, TimeWindow  # series metadata, window math
from pulsewidgets.data.stats import RunningStats         # count / total / min / max / avg
from pulsewidgets.core.scale import LinearScale, nice_ticks, format_number, format_time
from pulsewidgets.core.geometry import arc_points, polar_point, minmax_downsample
from pulsewidgets.core.animation import Tween, Easing
from pulsewidgets.core.paint import draw_text, elided, paint_card, level_color, with_alpha
from pulsewidgets.core.scheduler import RepaintScheduler
```

- `LinearScale(domain_min, domain_max, range_min, range_max)` supports inverted ranges, so
  a Y axis can be built bottom-to-top; `.map(value)` → pixel, `.invert(pixel)` → value.
- `nice_ticks(lo, hi, target=5)` picks 1/2/5-based ticks; `format_number` compacts to
  K/M/B.
- `minmax_downsample(values, columns)` collapses a pixel column into its min/max pair.
- `Tween(start, end, duration_ms)` with `Easing.linear / ease_out_cubic /
  ease_in_out_cubic` drives every built-in animation on a 16 ms `QTimer`.
- `RepaintScheduler.instance()` exposes `mark_dirty(widget)`, `pause()`, `resume()`,
  `set_target_fps(fps)` and a `paint_count` counter used by the performance tests.