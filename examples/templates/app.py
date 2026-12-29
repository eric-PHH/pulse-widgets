"""Template launcher — nine main-window shells, one JSON document.

Left column: the nine templates from ``docs/templates.json``. Right column: what the
template is, a button that opens the real shell as its own window, and the code that
reproduces it — ``exportBlueprintPython(spec)`` or the raw JSON spec, both copyable.

This is the fastest way to start a new HMI: pick the closest shell, copy the spec,
change the titles and widget names, run it. Swap the import name and the same spec
builds with ``pulseui`` (PyQt5) instead.

Run:  run.bat   (or ``python app.py``; add ``--dark`` for the dark palette)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if SRC.is_dir() and str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPalette  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QHBoxLayout,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from pulsewidgets import (  # noqa: E402
    Button,
    CaptionLabel,
    ComboBox,
    SimpleCardWidget,
    StrongBodyLabel,
    ThemeManager,
    buildFromBlueprint,
    exportBlueprintPython,
    isDarkTheme,
    setTheme,
    toggleTheme,
)

TEMPLATES_JSON = ROOT / "docs" / "templates.json"


def templatesPath() -> Path:
    """``docs/templates.json`` — from the checkout, or from the PyInstaller bundle."""
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        packed = Path(bundle) / "docs" / "templates.json"
        if packed.is_file():
            return packed
    return TEMPLATES_JSON


def loadTemplates(path: Path | None = None) -> list[dict]:
    """Read the nine template entries (``name`` / ``desc`` / ``spec``)."""
    data = json.loads((path or templatesPath()).read_text(encoding="utf-8"))
    return list(data["templates"])


def _tokens():
    return ThemeManager.instance().tokens


class TemplateLauncher(QWidget):
    """Template list + description + copyable code, and real shells on demand."""

    def __init__(self, entries: list[dict]) -> None:
        super().__init__(None)
        self._entries = entries
        self._buttons: list[Button] = []
        self._windows: dict[int, QWidget] = {}
        self._current = 0

        self.setWindowTitle("Pulse Widgets · 主窗体模板")
        self.resize(1240, 800)
        self.setMinimumSize(1000, 640)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._buildSidebar())
        root.addWidget(self._buildDetail(), 1)

        self._applyWindowColor()
        self._themeButton.setText("浅色" if isDarkTheme() else "深色")
        self._refreshCode()
        self.select(0)

    # -- sidebar --------------------------------------------------------
    def _buildSidebar(self) -> QWidget:
        card = SimpleCardWidget(None)
        card.setFixedWidth(236)
        card.setBorderRadius(0)
        body = card.content_layout()

        body.addWidget(StrongBodyLabel("主窗体模板"))
        body.addWidget(CaptionLabel("九种壳，一份 JSON"))
        body.addSpacing(8)

        for index, entry in enumerate(self._entries):
            button = Button(entry["name"], kind="subtle", minimum_width=204)
            button.setToolTip(entry["desc"])
            button.clicked.connect(lambda _=False, i=index: self.select(i))
            body.addWidget(button)
            self._buttons.append(button)

        body.addStretch(1)
        body.addWidget(CaptionLabel("docs/templates.json\nbuildFromBlueprint(spec)"))
        return card

    # -- detail ---------------------------------------------------------
    def _buildDetail(self) -> QWidget:
        panel = QWidget(None)
        column = QVBoxLayout(panel)
        column.setContentsMargins(14, 12, 14, 12)
        column.setSpacing(8)

        self._nameLabel = StrongBodyLabel("")
        self._descLabel = CaptionLabel("")
        self._metaLabel = CaptionLabel("")
        column.addWidget(self._nameLabel)
        column.addWidget(self._descLabel)

        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(self._metaLabel)
        row.addStretch(1)
        self._openButton = Button("打开窗口", kind="primary", minimum_width=96)
        self._openButton.clicked.connect(self._openCurrent)
        self._copyCodeButton = Button("复制代码", kind="secondary", minimum_width=88)
        self._copyCodeButton.clicked.connect(lambda: self._copy(self._code.toPlainText()))
        self._themeButton = Button("深色", kind="secondary", minimum_width=74)
        self._themeButton.clicked.connect(self._toggleTheme)
        row.addWidget(self._openButton)
        row.addWidget(self._copyCodeButton)
        row.addWidget(self._themeButton)
        column.addLayout(row)

        self._kindBox = ComboBox(None)
        self._kindBox.addItems(["Python 代码", "JSON spec"])
        self._kindBox.currentIndexChanged.connect(lambda _=0: self._refreshCode())
        self._kindBox.setFixedWidth(132)
        head = QHBoxLayout()
        head.addWidget(CaptionLabel("可复制的起点"))
        head.addStretch(1)
        head.addWidget(self._kindBox)
        column.addLayout(head)

        self._code = QPlainTextEdit(None)
        self._code.setReadOnly(True)
        self._code.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._code.setFont(QFont("Consolas", 9))
        column.addWidget(self._code, 1)

        self._foot = CaptionLabel(
            "改标题、改控件 name 就能变成本工程；把 import 换成 pulseui 即 PyQt5 版。"
        )
        column.addWidget(self._foot)
        return panel

    # -- actions --------------------------------------------------------
    def select(self, index: int) -> None:
        if not 0 <= index < len(self._entries):
            return
        self._current = index
        entry = self._entries[index]
        spec = entry["spec"]
        self._nameLabel.setText(entry["name"])
        self._descLabel.setText(entry["desc"])
        size = spec.get("size") or [0, 0]
        self._metaLabel.setText(
            f"shell · {spec.get('shell', '?')}    {size[0]}×{size[1]}    "
            f"{len(spec.get('pages', []))} 页 / {len(spec.get('docks', []))} 停靠 / "
            f"{len(spec.get('panels', []))} 面板"
        )
        for i, button in enumerate(self._buttons):
            button.set_kind("primary" if i == index else "subtle")
        self._refreshCode()

    def _refreshCode(self) -> None:
        entry = self._entries[self._current]
        if self._kindBox.currentIndex() == 0:
            text = exportBlueprintPython(entry["spec"])
        else:
            text = json.dumps(entry["spec"], ensure_ascii=False, indent=2)
        self._code.setPlainText(text)
        self._code.setStyleSheet(self._codeStyle())
        self._copyCodeButton.setText(self._copyLabel())

    def _copyLabel(self) -> str:
        return "复制代码" if self._kindBox.currentIndex() == 0 else "复制 spec"

    def _openCurrent(self) -> None:
        index = self._current
        window = self._windows.get(index)
        if window is not None:
            window.show()
            window.raise_()
            window.activateWindow()
            return
        window = buildFromBlueprint(self._entries[index]["spec"])
        window.show()
        if hasattr(window, "start"):          # TrayShell 需要 start() 才有托盘图标
            window.start()
        self._windows[index] = window

    def _copy(self, text: str) -> None:
        QGuiApplication.clipboard().setText(text)
        label = self._copyLabel()
        self._copyCodeButton.setText("已复制")
        QTimer.singleShot(1200, lambda: self._copyCodeButton.setText(label))

    def _toggleTheme(self) -> None:
        toggleTheme()
        for window in self._windows.values():
            window.close()
            window.deleteLater()
        self._windows.clear()
        self._applyWindowColor()
        self._refreshCode()
        self._themeButton.setText("浅色" if isDarkTheme() else "深色")

    # -- painting helpers ----------------------------------------------
    def _applyWindowColor(self) -> None:
        tokens = _tokens()
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(tokens.palette.bg))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(tokens.palette.text))
        self.setPalette(palette)
        self.setAutoFillBackground(True)
        if hasattr(self, "_code"):
            self._code.setStyleSheet(self._codeStyle())

    def _codeStyle(self) -> str:
        tokens = _tokens()
        return (
            "QPlainTextEdit {"
            f" background: {tokens.palette.card};"
            f" color: {tokens.palette.text};"
            f" border: 1px solid {tokens.palette.border};"
            " border-radius: 8px; padding: 10px; }"
        )

    def keyPressEvent(self, event) -> None:  # noqa: N802 - Qt naming
        if event.key() == Qt.Key.Key_T:       # T 键切明暗，方便比较两套配色
            self._toggleTheme()
            return
        super().keyPressEvent(event)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    app = QApplication.instance() or QApplication(argv)
    if "--dark" in argv:
        setTheme("dark")
    window = TemplateLauncher(loadTemplates())
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
