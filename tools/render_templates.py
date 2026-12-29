"""Render the nine published blueprints to ``docs/images/template-*.png``.

    python tools/render_templates.py [--only toolbar_shell]

Specs come from the sibling repo's ``docs/templates.json`` (the same file ``pulseui`` ships),
so these pictures double as proof that one document drives both packages. The native platform
plugin is used on purpose: the offscreen plugin has no system fonts and Chinese text would turn
into boxes.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

os.environ.pop("QT_QPA_PLATFORM", None)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402

from pulsewidgets import Theme, TrendChart, buildFromBlueprint, setTheme  # noqa: E402
from pulsewidgets.gallery.app import create_app  # noqa: E402

OUT = ROOT / "docs" / "images"
TEMPLATES = ROOT / "docs" / "templates.json"


def pump(milliseconds: int) -> None:
    loop = QEventLoop()
    QTimer.singleShot(milliseconds, loop.quit)
    loop.exec()


def seedCharts(window) -> None:
    """模板里只写了通道名，截图不该是空网格：给每块趋势灌一屏形状。"""
    for chart in window.findChildren(TrendChart):
        channels = max(1, len(getattr(chart, "_names", []) or []))
        for i in range(48):
            stamp = -11.0 + i * 0.24
            values = [(-32 if k == 0 else -38) + 7 * math.sin(i * 0.4 + 1.1 * k)
                      for k in range(channels)]
            chart.appendMany(*values, timestamp=stamp)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="", help="只渲染这一份模板")
    parser.add_argument("--dark", action="store_true", help="深色主题")
    args = parser.parse_args(argv)

    doc = json.loads(TEMPLATES.read_text(encoding="utf-8"))
    specs = {t["name"]: t["spec"] for t in doc["templates"]}

    OUT.mkdir(parents=True, exist_ok=True)
    app = create_app([])  # noqa: F841
    setTheme(Theme.DARK if args.dark else Theme.LIGHT)
    suffix = "-dark" if args.dark else ""

    names = [n for n in specs if not args.only or n == args.only]
    for name in names:
        spec = dict(specs[name])
        spec["theme"] = "dark" if args.dark else "light"
        window = buildFromBlueprint(spec)
        seedCharts(window)
        width, height = (spec.get("size") or [1100, 700])[:2]
        window.show()
        pump(120)
        hint = window.minimumSizeHint()
        window.resize(max(int(width), hint.width()), max(int(height), hint.height()))
        pump(320)
        target = OUT / f"template-{name}{suffix}.png"
        window.grab().save(str(target))
        window.close()
        window.deleteLater()
        pump(60)
        print("saved", target.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
