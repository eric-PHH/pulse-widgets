"""Render the industrial extras (level meter, spectrum, verdict, cycle timer).

Writes docs/images/industrial-extras-{light,dark}.png so the docs can show the four
new widgets next to the older industrial ones.

Run from the repository root:  python tools/render_industrial_extras.py
"""

from __future__ import annotations

import pathlib

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QHBoxLayout, QWidget

from pulsewidgets import (
    CycleTimer,
    LevelMeter,
    SpectrumBars,
    ThemeManager,
    VerdictPanel,
)

OUT = pathlib.Path("docs/images")
THEMES = ("light", "dark")


def build() -> QWidget:
    root = QWidget()
    root.setFixedSize(1000, 330)
    row = QHBoxLayout(root)
    row.setContentsMargins(16, 16, 16, 16)
    row.setSpacing(18)

    mic = LevelMeter("MIC 1", -60, 0, "dB")
    mic.setFixedWidth(104)
    mic.setValue(-18.4)

    vib = LevelMeter("振动", -60, 0, "dB", channels=2)
    vib.setFixedWidth(146)
    vib.setValues(-26.0, -11.5)

    spec = SpectrumBars(("125", "250", "500", "1k", "2k", "4k"), -60, 0, "dB")
    spec.setValues(-42, -31, -27, -35, -48, -52)

    verdict = VerdictPanel("外观检测")
    verdict.setFixedWidth(180)
    verdict.setOkCount(38)
    verdict.setNgCount(2)
    verdict.setVerdict(True)

    timer = CycleTimer("单件节拍", target=12.0, unit="s")
    timer.setFixedWidth(200)
    timer.setElapsed(9.4)

    row.addWidget(mic)
    row.addWidget(vib)
    row.addWidget(spec, 2)
    row.addWidget(verdict)
    row.addWidget(timer)
    return root


def main() -> None:
    app = QApplication.instance() or QApplication([])
    OUT.mkdir(parents=True, exist_ok=True)
    manager = ThemeManager.instance()
    for theme in THEMES:
        manager.set_theme(theme)
        widget = build()
        tokens = manager.tokens
        palette = widget.palette()
        palette.setColor(QPalette.Window, QColor(tokens.palette.bg))
        widget.setPalette(palette)
        widget.setAutoFillBackground(True)
        widget.show()
        app.processEvents()
        path = OUT / f"industrial-extras-{theme}.png"
        assert widget.grab().toImage().save(str(path))
        print("saved", path, widget.size())
        widget.close()


if __name__ == "__main__":
    main()
