"""Prove that "swap the package name" really is the whole migration.

The same snippet runs against either library; only the ``from … import`` line differs::

    python tools/swap_proof.py pulseui        # needs PyQt5
    python tools/swap_proof.py pulsewidgets   # needs PySide6

Run each in its own process — PyQt5 and PySide6 cannot be imported together.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import sys

SNIPPET = """
from {pkg} import (
    CardWidget,
    InfoBar,
    LineEdit,
    PrimaryPushButton,
    ProgressBar,
    PushButton,
    SwitchButton,
    TabWidget,
    Theme,
    setTheme,
    themeColor,
)

setTheme(Theme.DARK)
assert themeColor().isValid(), "themeColor() must return a colour"

edit = LineEdit()
edit.setText("abc")
assert edit.text() == "abc"

bar = ProgressBar()
bar.setVal(42)
assert bar.getVal() == 42

button = PushButton("确定")
primary = PrimaryPushButton("保存")
switch = SwitchButton()
tabs = TabWidget()
card = CardWidget()

print("OK", "{pkg}", themeColor().name(), type(button).__name__, type(tabs).__name__)
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", choices=["pulseui", "pulsewidgets"])
    args = parser.parse_args()

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    if args.package == "pulseui":
        # the sibling repository sits next to this one: <repo>/pulseui
        sibling_root = pathlib.Path(__file__).resolve().parents[2]
        if (sibling_root / "pulseui").exists():
            sys.path.insert(0, str(sibling_root))

        from PyQt5.QtWidgets import QApplication
    else:
        from PySide6.QtWidgets import QApplication

    app = QApplication([])  # noqa: F841 - must stay alive while widgets exist

    code = SNIPPET.format(pkg=args.package)
    exec(compile(code, "<swap-proof>", "exec"), {"__name__": "swap_proof"})
    return 0


if __name__ == "__main__":
    sys.exit(main())
