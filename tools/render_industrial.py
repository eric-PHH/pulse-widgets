"""Render the industrial widget sheet used by docs/widgets.md.\n\nRun with the native Qt platform plugin (no QT_QPA_PLATFORM=offscreen), otherwise the\nChinese labels come out as empty boxes. Writes docs/images/industrial-{light,dark}.png.\n"""

from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path("src").resolve()))

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QGridLayout, QWidget

from pulsewidgets.theme.manager import ThemeManager
from pulsewidgets.widgets.industrial import (
    BarMeter,
    DialGauge,
    LampState,
    SignalTower,
    StatusLamp,
    TankGauge,
    TrendChart,
)

app = QApplication([])


def build() -> QWidget:
    root = QWidget()
    root.setAttribute(Qt.WA_StyledBackground, True)
    grid = QGridLayout(root)
    grid.setContentsMargins(28, 24, 28, 24)
    grid.setHorizontalSpacing(28)
    grid.setVerticalSpacing(20)

    lamp = StatusLamp("主轴 1", LampState.RUN, lampSize=16)
    lamp2 = StatusLamp("冷却泵", LampState.WARNING, lampSize=16, blinking=True)
    lamp3 = StatusLamp("急停", LampState.ERROR, lampSize=16)
    grid.addWidget(lamp, 0, 0)
    grid.addWidget(lamp2, 0, 1)
    grid.addWidget(lamp3, 0, 2)

    tower = SignalTower()
    tower.setLights(red=False, amber=True, green=True)
    tower.setTowerWidth(56)
    grid.addWidget(tower, 1, 0, 2, 1)

    bars = QWidget()
    bar_layout = QGridLayout(bars)
    bar_layout.setContentsMargins(0, 0, 0, 0)
    bar_layout.setVerticalSpacing(10)
    for row, (text, value, threshold) in enumerate(
        (("进给速度", 62, 80), ("主轴负载", 88, 80), ("油压", 34, 70))
    ):
        meter = BarMeter()
        meter.setText(text)
        meter.setUnit("%")
        meter.setRange(0, 100)
        meter.setThreshold(threshold)
        meter.setValue(value)
        meter.setFixedHeight(36)
        bar_layout.addWidget(meter, row, 0)
    grid.addWidget(bars, 1, 1, 1, 2)

    tank = TankGauge()
    tank.setTitle("料仓")
    tank.setUnit("%")
    tank.setRange(0, 100)
    tank.setLimits(20, 85)
    tank.setValue(64)
    grid.addWidget(tank, 2, 1)

    dial = DialGauge()
    dial.setTitle("转速")
    dial.setUnit("rpm")
    dial.setRange(0, 3000)
    dial.setValue(1840, animate=False)
    dial.setFixedSize(280, 280)
    grid.addWidget(dial, 2, 2, Qt.AlignCenter)

    trend = TrendChart()
    trend.setChannels(["温度", "压力", "振动"])
    trend.setYRange(0, 100)
    trend.setThresholds([75])
    for index in range(160):
        trend.append(40 + 26 * ((index % 47) / 47), channel=0, timestamp=index * 0.25)
        trend.append(58 + 14 * ((index % 31) / 31), channel=1, timestamp=index * 0.25)
        trend.append(30 + 10 * ((index % 23) / 23), channel=2, timestamp=index * 0.25)
    trend.setMinimumHeight(280)
    grid.addWidget(trend, 3, 0, 1, 3)

    root.resize(900, 760)
    return root


OUT = pathlib.Path("docs/images")
OUT.mkdir(parents=True, exist_ok=True)
manager = ThemeManager.instance()
widget = build()
widget.show()
app.processEvents()

for theme in ("light", "dark"):
    manager.set_theme(theme)
    app.processEvents()
    palette_hint = manager.tokens.palette
    widget.setAutoFillBackground(True)
    widget.setStyleSheet(f"background: {palette_hint.bg};")
    app.processEvents()
    pixmap = widget.grab()
    path = OUT / f"industrial-{theme}.png"
    pixmap.save(str(path))
    print("saved", path, pixmap.size())
