"""Gallery shell: sidebar navigation, per-page demos, theme controls.

The sidebar is the library's own ``NavigationSidebar`` rather than a ``QListWidget``
— the gallery is the first consumer of every control it shows.
"""

from __future__ import annotations

import contextlib

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import __version__
from ..controls.breadcrumb import Breadcrumb
from ..controls.navigation import NavigationSidebar
from ..theme.manager import ThemeManager
from .pages import (
    BarChartPage,
    CardsPage,
    ControlsPage,
    DashboardGalleryPage,
    GaugePage,
    IndustrialPage,
    LineChartPage,
    StatCardPage,
    StatusPage,
    ThemePage,
    WindowPage,
)
from .style import shell_qss

ACCENTS = ("#009FAA", "#0078D4", "#5B8DEF", "#00B294", "#8B5CF6", "#FF6A00", "#C42B1C")

# Sidebar sections, in the order they appear: (caption, page indices).
SECTIONS = (
    ("实时监控", (0, 1, 2, 5)),
    ("图表", (3, 4)),
    ("外壳与控件", (6, 7, 8, 9)),
    ("工业控件", (10,)),
)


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
            CardsPage(),
            IndustrialPage(),
        ]
        self._nav_rows: list[int] = [0] * len(self.pages)
        # Which sidebar section a page belongs to, and where its first page is —
        # that is what the header breadcrumb navigates back to.
        self._section_of_page: dict[int, str] = {}
        self._section_first: dict[str, int] = {}
        for caption, indices in SECTIONS:
            self._section_first[caption] = indices[0]
            for index in indices:
                self._section_of_page[index] = caption
        self._crumb_targets = [0, 0]
        self._build()
        self._manager.themeChanged.connect(self._apply_theme)
        self._apply_theme(self._manager.tokens)
        self.select_page(0)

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

        self.nav = NavigationSidebar(surface="none", width=204)
        for caption, indices in SECTIONS:
            self.nav.add_section(caption)
            for index in indices:
                row = self.nav.add_item(self.pages[index].title.split(" ")[0], data=index)
                self._nav_rows[index] = row
        self.nav.currentChanged.connect(self._on_nav_row_changed)
        self.nav.itemActivated.connect(self._on_nav_row_changed)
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

        self.crumb = Breadcrumb()
        self.crumb.linkActivated.connect(self._on_crumb)

        self.title_label = QLabel()
        self.title_label.setObjectName("pageTitle")
        self.subtitle_label = QLabel()
        self.subtitle_label.setObjectName("pageSubtitle")

        heading = QVBoxLayout()
        heading.setSpacing(2)
        heading.addWidget(self.crumb)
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
    def _on_nav_row_changed(self, row: int) -> None:
        data = self.nav.row(row).data if self.nav.row(row) is not None else None
        if isinstance(data, int):
            self._show_page(data)

    def _show_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        page = self.pages[index]
        section = self._section_of_page.get(index, "")
        self._crumb_targets = [0, self._section_first.get(section, 0)]
        self.crumb.set_path(["Pulse Widgets", section, page.title.split(" ")[0]])
        self.title_label.setText(page.title)
        self.subtitle_label.setText(page.subtitle)

    def _on_crumb(self, index: int) -> None:
        if 0 <= index < len(self._crumb_targets):
            self.select_page(self._crumb_targets[index])

    def select_page(self, index: int) -> None:
        """Switch pages by index (used by screenshots and tests)."""
        self.nav.set_current_row(self._nav_rows[index])
        # The panel only emits on an actual change, so set the page either way.
        if self.stack.currentIndex() != index:
            self._show_page(index)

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