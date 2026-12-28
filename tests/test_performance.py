import time
from statistics import median

import pytest

from pulsewidgets import LiveLineChart
from pulsewidgets.core.scheduler import RepaintScheduler


@pytest.mark.slow
def test_dense_series_paint_median_under_budget(qtbot):
    chart = LiveLineChart()
    qtbot.addWidget(chart)
    for name in ("P50", "P95", "P99", "max"):
        chart.add_series(name, capacity=5000)
        chart.append_many(
            name,
            [
                (index * 60.0 / 5000.0, 80 + 40 * ((index * 7) % 101) / 101)
                for index in range(5000)
            ],
        )
    chart.set_window(60)
    chart.set_y_range(0, 200)
    chart.resize(900, 420)

    durations = []
    for _ in range(7):
        start = time.perf_counter()
        chart.render_to_image(900, 420)
        durations.append(time.perf_counter() - start)
    # 4 series x 5000 points. A 30 fps frame budget is 33 ms; the guard sits at
    # 25 ms, which leaves head-room for shared CI runners (~1.8x slower than a
    # developer machine) while still failing if the envelope optimisation regresses.
    assert median(durations) < 0.025


def test_idle_scheduler_has_zero_repaints(qtbot):
    chart = LiveLineChart()
    qtbot.addWidget(chart)
    chart.resize(400, 240)
    chart.show()
    qtbot.wait(80)

    scheduler = RepaintScheduler.instance()
    scheduler._flush()  # drain anything pending from construction/show
    before = scheduler.paint_count
    scheduler._flush()
    scheduler._flush()
    assert scheduler.paint_count == before
