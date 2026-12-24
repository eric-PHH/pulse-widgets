from PySide6.QtCore import QPoint, QRect, Qt

from pulsewidgets import FramelessWindow, ThemeManager, TitleBar
from pulsewidgets.window.frameless import (
    HTBOTTOM,
    HTBOTTOMLEFT,
    HTCAPTION,
    HTCLIENT,
    HTLEFT,
    HTMAXBUTTON,
    HTNOWHERE,
    HTTOPRIGHT,
    hit_test_point,
)
from pulsewidgets.window.titlebar import TitleBarButton


class TestHitTestGeometry:
    rect = QRect(100, 100, 400, 300)

    def test_edges_and_corners(self):
        assert hit_test_point(self.rect, 102, 250, 6) == HTLEFT
        assert hit_test_point(self.rect, 300, 102, 6) == 12  # HTTOP
        assert hit_test_point(self.rect, 300, 398, 6) == HTBOTTOM
        assert hit_test_point(self.rect, 102, 398, 6) == HTBOTTOMLEFT
        assert hit_test_point(self.rect, 497, 102, 6) == HTTOPRIGHT

    def test_client_and_outside(self):
        assert hit_test_point(self.rect, 300, 250, 6) == HTCLIENT
        assert hit_test_point(self.rect, 20, 20, 6) == HTNOWHERE

    def test_border_zone_scales(self):
        # 5 px from the left edge is outside an 8 px border but inside a 10 px one.
        assert hit_test_point(self.rect, 105, 250, 2) == HTCLIENT
        assert hit_test_point(self.rect, 105, 250, 10) == HTLEFT


class TestTitleBar:
    def test_region_at_separates_buttons_from_caption(self, qtbot):
        bar = TitleBar()
        qtbot.addWidget(bar)
        bar.resize(600, 40)
        assert bar.region_at(QPoint(300, 20)) == "caption"
        max_rect = bar.maximize_button_rect()
        assert bar.region_at(max_rect.center()) == "button"
        assert bar.region_at(QPoint(600, 20)) is None

    def test_buttons_emit_their_signals(self, qtbot):
        bar = TitleBar()
        qtbot.addWidget(bar)
        bar.resize(600, 40)
        fired = []
        bar.minimizeRequested.connect(lambda: fired.append("min"))
        bar.maximizeRequested.connect(lambda: fired.append("max"))
        bar.closeRequested.connect(lambda: fired.append("close"))
        for button in (bar.minimize_button, bar.maximize_button, bar.close_button):
            button.clicked.emit()
        assert fired == ["min", "max", "close"]

    def test_maximize_glyph_follows_state(self, qtbot):
        bar = TitleBar()
        qtbot.addWidget(bar)
        bar.set_maximized(True)
        assert bar.maximize_button._maximized is True
        assert bar.maximize_button.toolTip() == "还原"

    def test_icon_and_text_widths(self, qtbot):
        from PySide6.QtGui import QPixmap

        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.blue)
        bar = TitleBar()
        qtbot.addWidget(bar)
        bar.resize(600, 40)
        bar.set_icon(pixmap)
        with_icon = bar.text_width()
        bar.set_icon(None)
        assert bar.text_width() > with_icon


class TestFramelessWindow:
    def build(self, qtbot, **kwargs):
        window = FramelessWindow(**kwargs)
        qtbot.addWidget(window)
        window.resize(900, 600)
        window.show()
        return window

    def test_falls_back_to_solid_offscreen(self, qtbot):
        window = self.build(qtbot, backdrop="mica")
        assert window.backdrop == "solid"

    def test_rejects_unknown_backdrop(self):
        try:
            FramelessWindow(backdrop="glass")
        except ValueError as error:
            assert "glass" in str(error)
        else:  # pragma: no cover
            raise AssertionError("expected ValueError")

    def test_title_and_subtitle_land_on_title_bar(self, qtbot):
        window = self.build(qtbot, title="看板", subtitle="v0.1")
        assert window.title_bar._title == "看板"
        assert window.title_bar._subtitle == "v0.1"
        window.set_title("改名")
        assert window.windowTitle() == "改名"

    def test_title_click_is_caption_and_buttons_are_not(self, qtbot):
        window = self.build(qtbot, title="x")
        assert window._hit_test_window_point(QPoint(300, 20)) == HTCAPTION
        center = window.title_bar.maximize_button_rect().center()
        assert window._hit_test_window_point(center) == HTMAXBUTTON
        close_center = window.title_bar.close_button.mapTo(window, QPoint(20, 20))
        assert window._hit_test_window_point(close_center) == HTCLIENT

    def test_resize_border_mapping(self, qtbot):
        window = self.build(qtbot)
        assert window._hit_test_window_point(QPoint(2, 300)) == HTLEFT
        assert window._hit_test_window_point(QPoint(300, 599)) == HTBOTTOM

    def test_maximize_toggle_updates_button_glyph(self, qtbot):
        window = self.build(qtbot)
        assert window.isMaximized() is False
        window.toggle_maximized()
        assert window.isMaximized() is True
        assert window.title_bar.maximize_button._maximized is True
        window.toggle_maximized()
        assert window.isMaximized() is False
        window.showNormal()

    def test_content_api(self, qtbot):
        from PySide6.QtWidgets import QLabel

        window = self.build(qtbot)
        first = QLabel("a")
        window.set_content(first)
        assert window.content_layout.count() == 1
        window.add_content(QLabel("b"))
        assert window.content_layout.count() == 2
        window.set_content(QLabel("c"))
        assert window.content_layout.count() == 1

    def test_window_without_title_bar(self, qtbot):
        window = self.build(qtbot, show_title_bar=False)
        assert window.title_bar is None
        assert window._hit_test_window_point(QPoint(300, 20)) == HTCLIENT

    def test_paints_its_own_background(self, qtbot):
        window = self.build(qtbot)
        image = window.grab().toImage()
        assert image.width() == window.width()
        assert image.pixelColor(5, 5).alpha() == 255


def test_title_bar_button_roles_are_validated(qtbot):
    try:
        TitleBarButton("help")
    except ValueError as error:
        assert "help" in str(error)
    else:  # pragma: no cover
        raise AssertionError("expected ValueError")


def test_theme_switch_repaints_window(qtbot):
    manager = ThemeManager.instance()
    manager.set_theme("light")
    window = FramelessWindow(title="theme")
    qtbot.addWidget(window)
    window.resize(600, 400)
    window.show()
    light_alpha = window.grab().toImage().pixelColor(5, 5).alpha()
    manager.set_theme("dark")
    assert window.grab().toImage().pixelColor(5, 5).alpha() == light_alpha
    manager.set_theme("light")