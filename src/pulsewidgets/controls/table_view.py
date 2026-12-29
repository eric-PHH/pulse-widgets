"""表格与控制类小件：``TableWidget`` / ``SpinBox``。

``pulseui`` 里这两件在 ``widgets.container.table_view`` 与 ``widgets.basic`` 下，类名与用法
一致：``TableWidget`` 是 ``QTableWidget`` 的薄封装，``setColumnCount`` 等原生方法照用。
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QAbstractItemView, QSpinBox, QTableWidget, QTableWidgetItem, QWidget

from ..core.paint import font_for
from ..theme.manager import ThemeManager


class TableWidget(QTableWidget):
    """主题化的 ``QTableWidget``：交替行底色、整行选择、按主题字体。"""

    def __init__(self, rows: int = 0, columns: int = 0, parent: QWidget | None = None):
        super().__init__(rows, columns, parent)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setShowGrid(False)
        self._apply_theme()
        ThemeManager.instance().themeChanged.connect(self._apply_theme)

    def _apply_theme(self, tokens=None) -> None:
        tokens = tokens or ThemeManager.instance().tokens
        self.setFont(font_for(tokens, tokens.typography.body))
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Base, QColor(tokens.palette.surface))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(tokens.palette.card))
        palette.setColor(QPalette.ColorRole.Text, QColor(tokens.palette.text))
        self.setPalette(palette)

    def setCell(self, row: int, column: int, value) -> QTableWidgetItem:  # noqa: N802
        """便捷写法：填一格并返回 item。"""
        item = QTableWidgetItem(str(value))
        self.setItem(row, column, item)
        return item


class SpinBox(QSpinBox):
    """主题字体的 ``QSpinBox``（``minimum`` / ``maximum`` / ``value`` 与 Qt 原生一致）。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._apply_theme()
        ThemeManager.instance().themeChanged.connect(self._apply_theme)

    def _apply_theme(self, tokens=None) -> None:
        tokens = tokens or ThemeManager.instance().tokens
        self.setFont(font_for(tokens, tokens.typography.body))
