# Architecture and performance notes

## Layers

```
┌──────────────────────────────────────────────────────────────┐
│ gallery   demo window, one page per widget (ships in wheel)   │
├──────────────────────────────────────────────────────────────┤
│ widgets   LiveLineChart · RadialGauge · StatCard ·            │
│           LiveBarChart · StatusLamp · AlarmBadge              │
│           all QtWidgets + QPainter                            │
├──────────────────────────────────────────────────────────────┤
│ theme     ThemeTokens, palettes, ThemeManager (QtGui + stdlib)│
├──────────────────────────────────────────────────────────────┤
│ core      LinearScale, geometry, Tween, RepaintScheduler,     │
│           paint helpers (QtCore/QtGui only)                   │
├──────────────────────────────────────────────────────────────┤
│ data      SeriesRingBuffer, Series, TimeWindow, RunningStats  │
│           (stdlib only)                                       │
└──────────────────────────────────────────────────────────────┘
```

`tests/test_widgets_offscreen.py` parses every module with `ast` and fails if `data`
imports Qt, `core` imports `QtWidgets`, `theme` imports `QtWidgets`, or `widgets` imports
the gallery. The layering is therefore a build-time invariant, not a convention.

## Repaint pipeline

```
worker thread ──append()──▶ SeriesRingBuffer ─┐
                                              │
                     request_repaint() ───────┤
                                              ▼
                                  RepaintScheduler (30 fps QTimer)
                                              │  drains dirty set
                                              ▼
                                        QWidget.update()
                                              │
                                              ▼
                            paintEvent → paint_content(painter, rect)
```

Two details make this cheap:

1. **Coalescing.** `mark_dirty` writes into a dict keyed by `id(widget)` guarded by a
   lock, so a thousand appends between two ticks cost one repaint. The tick calls
   `update()` once per dirty widget and clears the set.
2. **Idle is free.** A widget that was not marked dirty is never repainted. With no data
   arriving and no interaction, the scheduler's timer fires but does nothing — the test
   `test_idle_scheduler_has_zero_repaints` asserts `paint_count` does not move.

The scheduler also drops widgets that are hidden or destroyed (`weakref`), and
`pause()` / `resume()` let an application freeze the whole dashboard, e.g. when the user
opens a modal dialog or a settings page.

## Threading model

| Operation | Thread |
|---|---|
| `append`, `append_many` on a chart | any thread (ring buffer takes a lock) |
| `SeriesRingBuffer.items()`, `slice_since` | any thread (returns a copy) |
| Everything else — setters, painting, resizing | GUI thread only |

The lock is held only for the deque mutation or copy, never during painting, so a busy
producer cannot stall the UI.

## Dense data

Two samples per pixel is the point where extra detail becomes invisible. Above it the
chart switches to a min/max envelope:

```
5 000 samples ──▶ 150 columns (min,max) ──▶ one filled path
```

The envelope keeps the extrema — a spike cannot disappear — while the path stays short
enough to rasterise in a couple of milliseconds. Mapping every raw sample to a pixel first
would dominate the frame, so downsampling happens on values, before `LinearScale.map`.

## Text and chrome caching

The card background (fill, border, shadow) is renderered into a `QPixmap` and reused until
size, DPI, theme name or accent colour changes. Axis ticks and labels are drawn every
frame, but they are cheap compared to a filled path.

## Measuring it yourself

```bash
python -m pytest -q -m slow -s
```

The slow test builds four series × 5 000 points, renders 900 × 420 seven times and asserts
the median is under 12 ms. On a 2024-era laptop running CPython 3.14 / PySide6 6.12 in
offscreen raster mode the median is ~10 ms; a real windowed run is usually faster because
the compositor keeps the backing store.

If you extend a widget with expensive painting, add a case to that file — the budget is a
guard, not a benchmark.

## File map

| Path | Contents |
|---|---|
| `src/pulsewidgets/data/ring.py` | `SeriesRingBuffer`: deque + lock + bisect slicing |
| `src/pulsewidgets/data/series.py` | `Series` metadata, `TimeWindow` math |
| `src/pulsewidgets/core/scale.py` | `LinearScale`, nice ticks, number/time formatting |
| `src/pulsewidgets/core/geometry.py` | polar/arc points, min/max downsampling |
| `src/pulsewidgets/core/animation.py` | easing curves and `Tween` |
| `src/pulsewidgets/core/scheduler.py` | `RepaintScheduler` |
| `src/pulsewidgets/core/paint.py` | font cache, text, card, semantic colours |
| `src/pulsewidgets/theme/` | tokens, palettes, `ThemeManager` |
| `src/pulsewidgets/widgets/` | the six widgets and `ChartWidget` |
| `src/pulsewidgets/gallery/` | demo window (`python -m pulsewidgets.gallery`) |

The original design rationale, including rejected alternatives, is in [design.md](design.md).