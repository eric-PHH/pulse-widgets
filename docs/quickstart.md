# Quick start

## 1. Install

```bash
pip install pulse-widgets
```

`PySide6-Essentials` comes with it. If your application already uses full `PySide6`, both
can coexist — this library only imports `QtCore`, `QtGui` and `QtWidgets`.

Check the install:

```bash
python -c "import pulsewidgets; print(pulsewidgets.__version__)"
pulse-widgets        # opens the gallery
```

## 2. First widget

```python
import sys

from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from pulsewidgets import LiveLineChart, StatCard, ThemeManager

app = QApplication(sys.argv)
ThemeManager.instance().set_theme("dark")

window = QWidget()
layout = QVBoxLayout(window)

card = StatCard()
card.set_title("吞吐")
card.set_unit("req/s")
card.set_value(1280, animate=False)

chart = LiveLineChart()
chart.add_series("qps")
chart.set_window(30)

layout.addWidget(card)
layout.addWidget(chart)

window.resize(880, 520)
window.show()
sys.exit(app.exec())
```

## 3. Feed live data

Widgets never poll. You push samples, they repaint on the shared scheduler tick:

```python
from PySide6.QtCore import QTimer

clock = {"t": 0.0}

def sample() -> None:
    clock["t"] += 0.1
    chart.append("qps", clock["t"], 1200 + 180 * ((clock["t"] * 3) % 1))

timer = QTimer()
timer.timeout.connect(sample)
timer.start(100)          # 10 Hz — the chart can take far more
```

Pushing faster than the display refreshes is fine: the ring buffer keeps the newest
`capacity` samples (default 5 000 per series) and the scheduler coalesces repaints at
30 fps.

### From a worker thread

`append` / `append_many` take a lock and are safe from any thread. Everything else —
`set_window`, `set_thresholds`, `set_value`, resizing — belongs on the GUI thread.

```python
import threading

def producer() -> None:
    for i in range(1000):
        chart.append("qps", i * 0.01, 1100 + i % 90)

threading.Thread(target=producer, daemon=True).start()
```

If your source is already batched (a database query, a CSV replay), use `append_many`
with an iterable of `(t, value)` — one lock acquisition instead of one per sample.

## 4. Pick a theme

```python
from pulsewidgets import ThemeManager

ThemeManager.instance().set_theme("light")
ThemeManager.instance().set_accent("#00B294")
```

Palettes are semantic (`palette.accent`, `palette.warning`, …), so widgets you write
yourself follow the same switch. See [theming.md](theming.md).

## 5. Put it in a report

No window, no screenshot tool:

```python
image = chart.render_to_image(1400, 420, dpr=2.0)
image.save("monthly-report.png")
```

## 6. Discover the rest

```bash
pulse-widgets
```

Every page of the gallery has live data, a control row and a snippet you can copy
directly into your project. The full API is in [widgets.md](widgets.md).

## Common pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| Chart stays empty | Series never added | `chart.add_series("name")` before `append` |
| Everything looks washed out | Colours set from a stale theme | Read `self.tokens` inside `paint_content`, never cache it |
| CPU at 100 % with no data | A custom widget calls `update()` on a timer | Mark dirty with `request_repaint()` instead; idle widgets then cost nothing |
| Text clipped at 150 % DPI | Fixed pixel font sizes | Use `self.font(tokens.typography.body)` so Qt scales it |
| `RuntimeError: Internal C++ object already deleted` | A widget outlived its parent | Keep widgets parented; the base class unregisters itself from the scheduler on close |