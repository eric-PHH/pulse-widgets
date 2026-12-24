"""Gallery shell: sidebar navigation, per-page demos, theme controls."""

from __future__ import annotations

import contextlib

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..theme.manager import ThemeManager
from .pages import (
    BarChartPage,
    ControlsPage,
    DashboardGalleryPage,
    GaugePage,
    LineChartPage,
    StatCardPage,
    StatusPage,
    ThemePage,
    WindowPage,
)
from .style import shell_qss

ACCENTS = ("#0078D4", "#5B8DEF", "#00B294", "#8B5CF6", "#FF6A00", "#C42B1C")


class GalleryWindow(QMainWindow):
    """Browse every widget family in one window, in both themes."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Pulse Widgets Gallery")
        self._manager = ThemeManager.instance()
        self.pages = [
            DashboardGalleryPage(),
            LineChartPage(),
            GaugePage(),
            StatCardPage(),
            BarChartPage(),
            StatusPage(),
            ThemePage(),
            WindowPage(),
            ControlsPage(),
        ]
        self._build()
        self._manager.themeChanged.connect(self._apply_theme)
        self._apply_theme(self._manager.tokens)
        self.nav.setCurrentRow(0)

    # -- construction ---------------------------------------------------
    def _build(self) -> None:
        shell = QWidget()
        shell.setObjectName("shell")
        row = QHBoxLayout(shell)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self._build_sidebar())
        row.addWidget(self._build_content(), 1)
        self.setCentralWidget(shell)

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(232)
        column = QVBoxLayout(sidebar)
        column.setContentsMargins(14, 20, 14, 16)
        column.setSpacing(4)

        brand = QLabel("Pulse Widgets")
        brand.setObjectName("brand")
        meta = QLabel(f"v{__version__} · PySide6")
        meta.setObjectName("brandMeta")
        column.addWidget(brand)
        column.addWidget(meta)
        column.addSpacing(14)

        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        self.nav.setFrameShape(QFrame.Shape.NoFrame)
        self.nav.setCursor(Qt.CursorShape.PointingHandCursor)
        for page in self.pages:
            self.nav.addItem(page.title.split(" ")[0])
        self.nav.currentRowChanged.connect(self._on_page_changed)
        column.addWidget(self.nav, 1)

        footer = QLabel("纯 QPainter 绘制\n除 PySide6 外零依赖")
        footer.setObjectName("hint")
        column.addWidget(footer)
        return sidebar

    def _build_content(self) -> QWidget:
        content = QWidget()
        column = QVBoxLayout(content)
        column.setContentsMargins(26, 18, 26, 18)
        column.setSpacing(12)

        self.title_label = QLabel()
        self.title_label.setObjectName("pageTitle")
        self.subtitle_label = QLabel()
        self.subtitle_label.setObjectName("pageSubtitle")

        heading = QVBoxLayout()
        heading.setSpacing(2)
        heading.addWidget(self.title_label)
        heading.addWidget(self.subtitle_label)

        self.theme_button = QPushButton()
        self.theme_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_button.clicked.connect(self._manager.toggle)

        header = QHBoxLayout()
        header.setSpacing(10)
        header.addLayout(heading)
        header.addStretch(1)
        header.addWidget(self._build_accent_row())
        header.addWidget(self.theme_button)
        column.addLayout(header)

        self.stack = QStackedWidget()
        for page in self.pages:
            self.stack.addWidget(page)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self.stack)
        column.addWidget(scroll, 1)
        return content

    def _build_accent_row(self) -> QWidget:
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        for color in ACCENTS:
            swatch = QPushButton()
            swatch.setObjectName("accentSwatch")
            swatch.setFixedSize(18, 18)
            swatch.setCursor(Qt.CursorShape.PointingHandCursor)
            swatch.setToolTip(f"强调色 {color}")
            swatch.setStyleSheet(
                f"background: {color}; border-radius: 9px;"
                " border: 1px solid rgba(0, 0, 0, 0.18);"
            )
            swatch.clicked.connect(
                lambda _checked=False, value=color: self._manager.set_accent(value)
            )
            row.addWidget(swatch)
        reset = QPushButton("默认色")
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        reset.clicked.connect(lambda: self._manager.set_accent(None))
        row.addWidget(reset)
        return holder

    # -- behaviour ------------------------------------------------------
    def _on_page_changed(self, index: int) -> None:
        if index < 0:
            return
        self.stack.setCurrentIndex(index)
        page = self.pages[index]
        self.title_label.setText(page.title)
        self.subtitle_label.setText(page.subtitle)

    def select_page(self, index: int) -> None:
        """Switch pages by index (used by screenshots and tests)."""
        self.nav.setCurrentRow(index)

    def _apply_theme(self, tokens) -> None:
        self.setStyleSheet(shell_qss(tokens))
        self.theme_button.setText("亮色" if tokens.name == "dark" else "暗色")

    def closeEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            self._manager.themeChanged.disconnect(self._apply_theme)
        for page in self.pages:
            page.stop_streaming()
        super().closeEvent(event)


__all__ = ["ACCENTS", "GalleryWindow"]