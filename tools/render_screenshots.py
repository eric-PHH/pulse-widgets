"""Regenerate ``docs/images`` from the gallery.

    python tools/render_screenshots.py

The window is shown briefly with the native platform plugin (the offscreen plugin has no
system fonts, so text would come out as boxes), every page is left on screen long enough
for its seeded feed to fill the plots, and the result is grabbed. Widget close-ups use
``render_to_image`` so they stay crisp at any DPI.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.pop("QT_QPA_PLATFORM", None)  # force the native plugin for real fonts

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QEventLoop, QPoint, QRect, QTimer  # noqa: E402

from pulsewidgets.gallery.app import create_app  # noqa: E402
from pulsewidgets.gallery.window import GalleryWindow  # noqa: E402
from pulsewidgets.theme.manager import ThemeManager  # noqa: E402

OUT = ROOT / "docs" / "images"


def pump(milliseconds: int) -> None:
    """Run the event loop for a while so timers and tweens advance."""
    loop = QEventLoop()
    QTimer.singleShot(milliseconds, loop.quit)
    loop.exec()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    create_app([])
    theme = ThemeManager.instance()
    window = GalleryWindow()
    window.resize(1320, 860)
    window.show()
    pump(400)

    # Full-window shots of the dashboard page in both themes. Ten seconds of
    # feed means the plot holds a calm stretch plus the simulated burst.
    window.select_page(0)
    pump(10_000)
    for name in ("light", "dark"):
        theme.set_theme(name)
        pump(1600)
        assert window.grab().toImage().save(str(OUT / f"gallery-{name}.png"))

    # Widget close-ups, light theme. Each page is shown first so its feed fills
    # the plots (a hidden page does not stream), then rendered offscreen.
    theme.set_theme("light")
    pump(200)
    pages = window.pages
    close_ups = (
        (1, "line-light.png", lambda: pages[1].chart.render_to_image(720, 380)),
        (2, "gauge-light.png", lambda: pages[2].arc.render_to_image(340, 340)),
        (3, "card-light.png", lambda: pages[3].cards[0].render_to_image(320, 190)),
        (4, "bars-light.png", lambda: pages[4].chart.render_to_image(560, 320)),
    )
    for index, filename, render in close_ups:
        window.select_page(index)
        pump(1500)
        assert render().save(str(OUT / filename)), filename

    # Controls page, cropped out of the whole window so the shell background and
    # the QSS text colours come along.
    controls_index = next(
        index for index, page in enumerate(window.pages) if page.title.startswith("基础控件")
    )
    window.select_page(controls_index)
    pump(400)
    page = window.pages[controls_index]
    origin = page.mapTo(window, QPoint(0, 0))
    region = window.grab().toImage().copy(QRect(origin, page.size()))
    assert region.save(str(OUT / "controls-light.png"))

    # The window shell, shown as its own frameless window.
    from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

    from pulsewidgets.widgets import StatCard
    from pulsewidgets.window import FramelessWindow

    for name in ("light", "dark"):
        theme.set_theme(name)
        window = FramelessWindow(
            backdrop="solid",
            title="Pulse Widgets",
            subtitle="无边框窗口 · 自绘标题栏 · 系统阴影",
            min_size=(480, 260),
        )
        body = QWidget()
        column = QVBoxLayout(body)
        column.setContentsMargins(16, 16, 16, 16)
        column.setSpacing(12)
        card = StatCard()
        card.set_title("窗口内容区")
        card.set_value(72, animate=False)
        card.set_unit("%")
        card.set_sparkline([40, 55, 48, 62, 70, 66, 72])
        card.setFixedHeight(170)
        note = QLabel("把任意 QWidget 放进 set_content(...)，标题栏、缩放和主题都由窗口接管。")
        note.setWordWrap(True)
        column.addWidget(card)
        column.addWidget(note)
        column.addStretch(1)
        window.set_content(body)
        window.resize(760, 300)
        window.show()
        pump(500)
        assert window.grab().toImage().save(str(OUT / f"window-{name}.png"))
        window.close()
    theme.set_theme("light")

    print(f"wrote {len(list(OUT.glob('*.png')))} images to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())