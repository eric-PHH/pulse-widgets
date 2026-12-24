"""``python -m pulsewidgets.window`` — a two-minute look at the window shell."""

from __future__ import annotations

import sys

from ..gallery.app import create_app
from .effects import available
from .frameless import FramelessWindow


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    app = create_app(argv)
    backdrop = "solid"
    for index, value in enumerate(argv):
        if value == "--backdrop" and index + 1 < len(argv):
            backdrop = argv[index + 1]
    window = FramelessWindow(
        backdrop=backdrop,
        title="Pulse Widgets",
        subtitle=f"无边框窗口 · 背景 {backdrop} · 系统特效{'可用' if available() else '不可用'}",
    )
    from ..widgets import LiveLineChart, StatCard

    card = StatCard()
    card.set_title("窗口外壳")
    card.set_value(100, animate=False)
    chart = LiveLineChart()
    chart.add_series("demo")
    for step in range(120):
        chart.append("demo", step * 0.5, 40 + 20 * ((step % 23) / 23))
    window.add_content(card)
    window.add_content(chart)
    window.resize(980, 620)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())