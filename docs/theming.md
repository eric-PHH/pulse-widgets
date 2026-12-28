# Theming

All appearance flows from one immutable `ThemeTokens` object owned by a
`ThemeManager` singleton. Widgets never read colours from a file, an environment variable
or a stylesheet; they read `self.tokens` while painting.

## Where the numbers live

`src/pulsewidgets/theme/tokens.json` is the only place colours, radius, spacing, typography
and motion are written down. `theme/spec.py` reads that file and builds the frozen
dataclasses; `light.py` / `dark.py` / `series.py` are one-line bindings to it, so nothing
else in the package holds a colour constant.

```bash
python -m pytest tests/test_token_spec.py     # fails when a value drifts from the file
```

The same file carries `cross_lib`, which keeps `success` / `warning` / `error` byte-identical
with the PyQt5 sibling `pulseui` (`pulseui/theme/color.py :: PulseSystemColor`). Retheming is
one edit plus a test run: change `tokens.json`, run the test, regenerate the gallery images.

## Switching

```python
from pulsewidgets import ThemeManager

theme = ThemeManager.instance()

theme.set_theme("dark")        # "light" | "dark"; ValueError on anything else
theme.toggle()                 # back and forth
theme.set_accent("#FF6A00")    # any colour; None restores the palette default
theme.follow_system()          # pick light/dark from QGuiApplication.styleHints()
theme.follow_system_accent()   # adopt the OS accent colour (Windows)
```

Every change emits `themeChanged(tokens)`. `ChartWidget` handles it by dropping its cached
card background and requesting a repaint, so switching is instant even with dozens of
widgets on screen.

## What a theme contains

```python
tokens.name          # "light" | "dark"
tokens.palette       # Palette  — see below
tokens.typography    # Typography — font stack + five FontSpec sizes
tokens.motion        # Motion  — fast_ms=150, normal_ms=200, slow_ms=300, frame_ms=16
tokens.shape         # Shape   — radius_control, radius_card, spacing_*, border_width
```

### Palette

| Field | Role |
|---|---|
| `bg` | Window background |
| `surface` | Sidebars, toolbars, input backgrounds |
| `card` | Widget card fill |
| `border` | 1 px separators and card outlines |
| `text`, `text_secondary`, `text_disabled` | Three levels of text |
| `accent`, `accent_hover`, `accent_pressed` | Interactive accent ramp |
| `success`, `warning`, `error` | Semantic states |
| `grid`, `axis` | Chart chrome |
| `overlay` | Tooltip / badge background (semi-transparent) |
| `shadow` | Card shadow (semi-transparent) |

`set_accent()` rewrites `accent`, `accent_hover` (lighter 15 %) and `accent_pressed`
(darker 15 %) together, so a custom brand colour still has hover and pressed states.

## Following the system accent

```python
from pulsewidgets import ThemeManager, system_accent

system_accent()                      # QColor('#0078d4') on stock Windows, or None elsewhere
ThemeManager.instance().follow_system_accent()
```

On Windows the colour is read from `HKCU\…\Explorer\Accent\AccentColorMenu` — the value
the Settings app itself writes — with `HKCU\…\DWM\AccentColor` and
`DwmGetColorizationColor()` as fallbacks. Registry accents are stored as `0xAABBGGRR`;
the alpha byte is a blend leftover and is dropped, because an accent is only ever used
as an opaque tint here.

`follow_system_accent()` returns `True` when it applied a colour and `False` when the
platform exposes none (macOS, Linux, offscreen Qt) or the lookup failed, in which case
the current accent is left alone. Check the return value if you want to fall back to a
brand colour:

```python
if not theme.follow_system_accent():
    theme.set_accent("#FF6A00")
```

The accent is read live, not cached, so a user changing it in Settings and re-triggering
the call picks up the new value. There is no automatic watcher — call it on startup, and
again when your own settings page is re-opened.

### Typography

| Spec | Size / weight | Where it is used |
|---|---|---|
| `display` | 28 / 600 | StatCard value |
| `title` | 20 / 600 | Card titles, page headings |
| `body` | 14 / 400 | Labels, legend |
| `caption` | 12 / 400 | Axis ticks, units, hints |
| `value` | 32 / 600 | Gauge centre number (scaled to the radius) |

The font stack is `Segoe UI Variable → Segoe UI → Microsoft YaHei UI → sans-serif`, which
resolves sensibly on Windows and degrades to the platform sans elsewhere. Build fonts with
`self.font(tokens.typography.body)` rather than fixed `QFont("...", 12)`: point sizes are
DPI-independent and the family falls back correctly.

## Writing a themed custom widget

```python
from PySide6.QtCore import QRectF
from pulsewidgets import ChartWidget
from pulsewidgets.core.paint import draw_text


class TemperatureTile(ChartWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 21.5

    def set_value(self, value: float) -> None:
        self._value = value
        self.request_repaint()          # never call update() directly

    def paint_content(self, painter, rect: QRectF) -> None:
        tokens = self.tokens
        draw_text(
            painter,
            rect,
            f"{self._value:.1f} °C",
            self.font(tokens.typography.display),
            tokens.palette.color("text"),
        )
```

Rules that keep the illusion intact:

1. Read `self.tokens` **inside** `paint_content`; caching a token object freezes the theme.
2. Use `level_color(tokens, level)` for semantic colours instead of hard-coded values.
3. Use `with_alpha(color, 30)` for translucent fills rather than `rgba()` strings.
4. Call `request_repaint()`; the scheduler batches it into the next 30 fps tick.

## Themes in tests

```python
ThemeManager.instance().set_theme("dark")
image = widget.render_to_image(400, 200)     # verify both themes without a desktop
```

`tests/test_widgets_offscreen.py` renders every widget in both themes to PNG, which is the
cheapest way to catch a colour that only breaks on the other background.

## Brand series colours

`tokens.series` is the default palette for chart series that are not given an explicit
colour. If your brand needs a fixed set, pass it per series — that stays stable across
light/dark switches:

```python
for name, color in (("qps", "#C42B1C"), ("errors", "#0F7B0F"), ("latency", "#0078D4")):
    chart.add_series(name, color=color)
```