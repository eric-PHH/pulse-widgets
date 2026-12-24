"""A frameless main window with a themed title bar and optional system backdrop.

The window keeps a real ``WS_THICKFRAME`` on Windows so the compositor still
draws a drop shadow and performs the resize loop, then removes the visible
frame in ``WM_NCCALCSIZE`` and answers ``WM_NCHITTEST`` itself.

On macOS a translucent window is backed by an ``NSVisualEffectView`` placed
below the Qt content view, which is the platform's own Mica equivalent. Every
other platform degrades to a plain frameless window with a painted background.
"""

from __future__ import annotations

import contextlib
import ctypes
from ctypes import wintypes

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QWidget

from ..core.paint import qpalette_for
from ..theme.manager import ThemeManager
from . import effects, macos
from .titlebar import TitleBar

# --- WM_NCHITTEST results ----------------------------------------------------
HTNOWHERE = 0
HTCLIENT = 1
HTCAPTION = 2
HTMINBUTTON = 8
HTMAXBUTTON = 9
HTLEFT = 10
HTRIGHT = 11
HTTOP = 12
HTTOPLEFT = 13
HTTOPRIGHT = 14
HTBOTTOM = 15
HTBOTTOMLEFT = 16
HTBOTTOMRIGHT = 17

WM_NCCALCSIZE = 0x0083
WM_NCHITTEST = 0x0084
WM_GETMINMAXINFO = 0x0024
WM_NCLBUTTONUP = 0x00A2

RESIZE_BORDER = 6


def hit_test_point(rect: QRect, x: int, y: int, border: int = RESIZE_BORDER) -> int:
    """Position of a screen point inside ``rect`` as a ``WM_NCHITTEST`` code.

    Pure geometry so it can be unit-tested without a native window. Corner
    zones win over edges, edges win over the client area.
    """
    if not rect.contains(x, y):
        return HTNOWHERE
    left = x < rect.left() + border
    right = x >= rect.right() + 1 - border
    top = y < rect.top() + border
    bottom = y >= rect.bottom() + 1 - border
    if top and left:
        return HTTOPLEFT
    if top and right:
        return HTTOPRIGHT
    if bottom and left:
        return HTBOTTOMLEFT
    if bottom and right:
        return HTBOTTOMRIGHT
    if left:
        return HTLEFT
    if right:
        return HTRIGHT
    if top:
        return HTTOP
    if bottom:
        return HTBOTTOM
    return HTCLIENT


class FramelessWindow(QMainWindow):
    """Main window without the system frame, with a Pulse title bar.

    ``backdrop`` selects the window material: ``"solid"`` paints the theme
    background, ``"mica"`` / ``"mica_alt"`` / ``"acrylic"`` ask Windows 11 for
    the matching system backdrop and fall back to ``solid`` elsewhere.
    """

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        backdrop: str = "auto",
        title: str = "",
        subtitle: str = "",
        icon=None,
        resizable: bool = True,
        show_title_bar: bool = True,
        show_buttons: bool = True,
        snap_layouts: bool = True,
        title_height: int = 40,
        min_size: tuple[int, int] = (720, 480),
    ) -> None:
        super().__init__(parent)
        if backdrop not in ("auto", "solid", "mica", "mica_alt", "acrylic"):
            raise ValueError(f"unknown backdrop: {backdrop!r}")
        self._backdrop_request = backdrop
        self._backdrop = "solid"
        self._resizable = resizable
        self._snap_layouts = snap_layouts
        self._native_applied = False
        self._manager = ThemeManager.instance()

        flags = (
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setWindowFlags(flags)
        self.setMinimumSize(*min_size)
        if backdrop != "solid":
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        root = QWidget(self)
        root.setObjectName("pulseWindowRoot")
        column = QVBoxLayout(root)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)

        self.title_bar: TitleBar | None = None
        if show_title_bar:
            self.title_bar = TitleBar(root, height=title_height, show_buttons=show_buttons)
            self.title_bar.minimizeRequested.connect(self.showMinimized)
            self.title_bar.maximizeRequested.connect(self.toggle_maximized)
            self.title_bar.closeRequested.connect(self.close)
            self.title_bar.set_title(title)
            self.title_bar.set_subtitle(subtitle)
            self.title_bar.set_icon(icon)
            column.addWidget(self.title_bar)

        self.content = QWidget(root)
        self.content.setObjectName("pulseWindowContent")
        self._content_layout = QVBoxLayout(self.content)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(0)
        column.addWidget(self.content, 1)
        self.setCentralWidget(root)

        self._manager.themeChanged.connect(self._on_theme_changed)
        self._apply_palette()
        self._update_title_bar()

    # -- public API -----------------------------------------------------
    @property
    def backdrop(self) -> str:
        """The backdrop actually in use (may be ``solid`` after a fallback)."""
        return self._backdrop

    @property
    def content_layout(self) -> QVBoxLayout:
        return self._content_layout

    def set_content(self, widget: QWidget) -> None:
        """Replace the content area with a single widget."""
        while self._content_layout.count():
            item = self._content_layout.takeAt(0)
            child = item.widget()
            if child is not None:
                child.setParent(None)
        self._content_layout.addWidget(widget)

    def add_content(self, widget: QWidget) -> None:
        self._content_layout.addWidget(widget)

    def set_title(self, text: str) -> None:
        self.setWindowTitle(text)
        if self.title_bar is not None:
            self.title_bar.set_title(text)

    def set_subtitle(self, text: str) -> None:
        if self.title_bar is not None:
            self.title_bar.set_subtitle(text)

    def set_icon(self, icon) -> None:
        self.setWindowIcon(icon)
        if self.title_bar is not None:
            self.title_bar.set_icon(icon)

    def toggle_maximized(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    # -- painting -------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._backdrop == "solid":
            painter.fillRect(self.rect(), QColor(self._manager.tokens.palette.bg))
        painter.end()

    def _on_theme_changed(self, _tokens) -> None:
        self._apply_palette()
        self._sync_native_theme()
        self.update()

    def _apply_palette(self) -> None:
        """Give plain Qt children (labels, edits) the themed colours."""
        palette = qpalette_for(self._manager.tokens)
        self.setPalette(palette)
        self.content.setPalette(palette)
        for widget in (self.title_bar, self.content):
            if widget is not None:
                widget.setAutoFillBackground(False)

    def _sync_native_theme(self) -> None:
        if not self._native_applied:
            return
        dark = self._manager.tokens.name == "dark"
        if not effects.IS_WINDOWS:
            if macos.available():
                macos.set_appearance(self, dark)
            return
        hwnd = effects.hwnd_of(self)
        if not hwnd:
            return
        effects.set_dark_mode(hwnd, dark)
        palette = self._manager.tokens.palette
        effects.set_caption_colors(hwnd, QColor(palette.bg), QColor(palette.text))

    def _update_title_bar(self) -> None:
        if self.title_bar is None:
            return
        self.title_bar.set_maximized(self.isMaximized())
        self.title_bar.set_opaque(self._backdrop == "solid")

    # -- Qt events ------------------------------------------------------
    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if not self._native_applied:
            self._apply_native()
            self._native_applied = True
        self._update_title_bar()

    def changeEvent(self, event) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == event.Type.WindowStateChange:
            self._update_title_bar()

    def closeEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            self._manager.themeChanged.disconnect(self._on_theme_changed)
        super().closeEvent(event)

    # -- native integration ---------------------------------------------
    def _apply_native(self) -> None:
        if not effects.IS_WINDOWS:
            self._apply_mac_backdrop()
            return
        if not effects.available():
            self._backdrop = "solid"
            self._update_title_bar()
            return
        hwnd = effects.hwnd_of(self)
        if not hwnd:
            self._backdrop = "solid"
            return
        effects.add_thick_frame(hwnd, self._resizable)
        effects.set_corner_preference(hwnd, effects.DWMWCP_ROUND)
        effects.set_border_color(hwnd, None)
        kind = "mica" if self._backdrop_request == "auto" else self._backdrop_request
        palette = self._manager.tokens.palette
        applied = effects.set_backdrop(hwnd, kind, QColor(palette.bg))
        self._backdrop = kind if applied else "solid"
        self._sync_native_theme()
        self._update_title_bar()

    def _apply_mac_backdrop(self) -> None:
        """macOS: ``NSVisualEffectView`` below the Qt content view."""
        if not macos.available():
            self._backdrop = "solid"
            self._update_title_bar()
            return
        kind = "mica" if self._backdrop_request == "auto" else self._backdrop_request
        if kind == "solid":
            macos.clear(self)
            self._backdrop = "solid"
            self._update_title_bar()
            return
        dark = self._manager.tokens.name == "dark"
        applied = macos.set_backdrop(self, kind, dark)
        self._backdrop = kind if applied else "solid"
        self._update_title_bar()

    # -- message handling -----------------------------------------------
    def nativeEvent(self, event_type, message):  # noqa: N802
        if not effects.IS_WINDOWS:
            return super().nativeEvent(event_type, message)
        try:
            msg = wintypes.MSG.from_address(int(message))
        except Exception:
            return super().nativeEvent(event_type, message)

        if msg.message == WM_NCCALCSIZE and msg.wParam:
            self._adjust_client_rect(msg)
            return True, 0
        if msg.message == WM_NCHITTEST:
            return self._handle_hit_test(msg)
        if msg.message == WM_GETMINMAXINFO:
            return self._handle_minmax(msg)
        if (
            msg.message == WM_NCLBUTTONUP
            and self._snap_layouts
            and int(msg.wParam) == HTMAXBUTTON
        ):
            self.toggle_maximized()
            return True, 0
        return super().nativeEvent(event_type, message)

    def _adjust_client_rect(self, msg) -> None:
        """Keep a maximized frameless window inside the monitor work area."""
        if not self.isMaximized():
            return
        try:
            params = ctypes.cast(
                msg.lParam, ctypes.POINTER(_NCCALCSIZE_PARAMS)
            ).contents
            rect = params.rgrc[0]
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]
            frame_x = user32.GetSystemMetrics(32) + user32.GetSystemMetrics(92)
            frame_y = user32.GetSystemMetrics(33) + user32.GetSystemMetrics(92)
            rect.left += frame_x
            rect.right -= frame_x
            rect.top += frame_y
            rect.bottom -= frame_y
        except Exception:
            return

    def _handle_hit_test(self, msg):
        x = ctypes.c_short(msg.lParam & 0xFFFF).value
        y = ctypes.c_short((msg.lParam >> 16) & 0xFFFF).value
        rect = self._native_rect()
        code = hit_test_point(
            rect, x, y, max(RESIZE_BORDER, int(RESIZE_BORDER * self._dpr()))
        ) if self._resizable else HTCLIENT
        if code == HTCLIENT and self._is_caption_point(x, y, rect):
            code = HTCAPTION
        return True, code

    def _handle_minmax(self, msg):
        try:
            info = ctypes.cast(msg.lParam, ctypes.POINTER(_MINMAXINFO)).contents
            dpr = self._dpr()
            info.ptMinTrackSize.x = int(self.minimumWidth() * dpr)
            info.ptMinTrackSize.y = int(self.minimumHeight() * dpr)
        except Exception:
            return False, 0
        return True, 0

    # -- helpers --------------------------------------------------------
    def _dpr(self) -> float:
        handle = self.windowHandle()
        return handle.devicePixelRatio() if handle is not None else 1.0

    def _native_rect(self) -> QRect:
        hwnd = effects.hwnd_of(self)
        try:
            rect = wintypes.RECT()
            ctypes.windll.user32.GetWindowRect(  # type: ignore[attr-defined]
                wintypes.HWND(hwnd), ctypes.byref(rect)
            )
            return QRect(rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)
        except Exception:
            return self.geometry()

    def _is_caption_point(self, x: int, y: int, rect: QRect) -> bool:
        """True when a screen point lands on draggable title bar area."""
        if self.title_bar is None:
            return False
        dpr = self._dpr()
        local = QPoint(int((x - rect.left()) / dpr), int((y - rect.top()) / dpr))
        bar_point = local - self.title_bar.pos()
        region = self.title_bar.region_at(bar_point)
        if region != "caption":
            return False
        return not (self._snap_layouts and self._in_maximize_button(bar_point))

    def _in_maximize_button(self, bar_point: QPoint) -> bool:
        if self.title_bar is None:
            return False
        return self.title_bar.maximize_button_rect().contains(bar_point)

    def _hit_test_window_point(self, point: QPoint) -> int:
        """Test a point in *window logical coordinates* (used by tests)."""
        rect = self.rect()
        code = hit_test_point(
            rect,
            point.x(),
            point.y(),
            max(RESIZE_BORDER, int(RESIZE_BORDER * self._dpr())),
        )
        if code != HTCLIENT or self.title_bar is None:
            return code
        bar_point = point - self.title_bar.pos()
        if self._snap_layouts and self._in_maximize_button(bar_point):
            return HTMAXBUTTON
        if self.title_bar.region_at(bar_point) == "caption":
            return HTCAPTION
        return HTCLIENT


class _RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class _NCCALCSIZE_PARAMS(ctypes.Structure):
    _fields_ = [
        ("rgrc", _RECT * 3),
        ("lppos", ctypes.c_void_p),
    ]


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _MINMAXINFO(ctypes.Structure):
    _fields_ = [
        ("ptReserved", _POINT),
        ("ptMaxSize", _POINT),
        ("ptMaxPosition", _POINT),
        ("ptMinTrackSize", _POINT),
        ("ptMaxTrackSize", _POINT),
    ]


__all__ = ["FramelessWindow", "hit_test_point"]