# Gallery

The gallery is a real application, not a screenshot set: it ships inside the wheel and
runs against your installed version.

```bash
pip install pulse-widgets
pulse-widgets                      # console script
python -m pulsewidgets.gallery     # module entry point
```

## What is inside

| Page | Shows |
|---|---|
| 监控看板 / Dashboard | All five widget families composed into one board, fed by a deterministic 10 Hz simulator |
| 实时折线图 / LiveLineChart | Three series, window picker, area/grid/threshold toggles, freeze, hover crosshair |
| 仪表盘 / RadialGauge | Arc and needle gauges, zone colouring, target marker, two sliders |
| 统计卡片 / StatCard | Four KPI cards, delta pills, sparklines, status dot switch, click feedback |
| 条形图 / LiveBarChart | Vertical/horizontal, max highlight, value labels, hover tooltip |
| 状态与告警 / LampChip + AlarmBadge | Five lamps with per-lamp state pickers, alarm badge with count slider and acknowledge |
| 主题令牌 / Theme tokens | Palette chips, typography ladder, accent swatches in the header |
| 窗口外壳 / FramelessWindow | Frameless shell with its own title bar next to a plain window for comparison |
| 基础控件 / Controls | Buttons, tags, toggles, combo, inputs, menu, info bar, tabs, navigation, breadcrumb, pager, progress |
| 卡片与切换 / Cards & switchers | Card surfaces, info badges, `Pivot` and `SegmentedWidget`, two `Slider`s |
| 工业控件 / Industrial | Lamps, signal tower, bar meters, tank gauge, dial gauge and a three-channel trend chart |

The header holds the light/dark switch and six accent colours; the sidebar switches pages.
Each page starts its feed only while visible and stops it on hide, so browsing costs
nothing.

Every page ends with a snippet box: the code that produces exactly what you see, ready to
paste.

## Using it as a starting point

The gallery is ordinary application code — copy a page and delete what you do not need.

```python
from pulsewidgets.gallery import GalleryWindow
from pulsewidgets.gallery.app import create_app

app = create_app([])
window = GalleryWindow()
window.select_page(1)          # open a specific page
window.show()
app.exec()
```

For a dashboard-only app, skip the shell and embed the board:

```python
from pulsewidgets.gallery.dashboard import DashboardPage

board = DashboardPage(show_toolbar=False)   # no heading, no theme/pause buttons
board.set_paused(False)
```

## Regenerating the README images

```bash
python tools/render_screenshots.py
```

The script drives the gallery offscreen, walks every page in both themes, and writes PNGs
into `docs/images/`. It is deterministic: the simulator is seeded, so images only change
when the code does.

## Adding a page

1. Subclass `pages.DemoPage`, set `title`, `subtitle`, `snippet`.
2. Build widgets into `self.body`; override `start_streaming` / `stop_streaming` if the
   page animates.
3. Append the class to the `pages` list in `gallery/window.py`.

Keep the page self-contained: no globals, no assumptions about which page was open before.