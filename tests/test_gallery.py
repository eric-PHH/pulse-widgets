from pulsewidgets.gallery import GalleryWindow
from pulsewidgets.gallery.dashboard import DashboardPage
from pulsewidgets.gallery.pages import CardsPage, ControlsPage, IndustrialPage
from pulsewidgets.gallery.simulator import Simulator
from pulsewidgets.gallery.window import SECTIONS
from pulsewidgets.theme.manager import ThemeManager


def test_simulator_tick_emits_complete_payload(qtbot):
    simulator = Simulator(seed=11)
    payloads = []
    simulator.sample.connect(payloads.append)
    simulator.tick()
    assert len(payloads) == 1
    payload = payloads[0]
    for key in ("t", "cpu", "memory", "p50", "p95", "p99", "qps", "nodes", "burst"):
        assert key in payload
    assert len(payload["nodes"]) == 6


def test_dashboard_builds_and_updates(qtbot):
    page = DashboardPage()
    qtbot.addWidget(page)
    page.simulator.stop()
    page.resize(1440, 900)
    page.show()

    page.simulator.tick()
    assert len(page.p95_series.buffer) == 1
    assert page.gauge.value is not None
    # Stat cards animate from zero; let one event-loop step advance the tween.
    qtbot.wait(80)
    assert page.stat_cards["cpu"].display_value > 0
    assert page.bar_chart.display_values

    image = page.grab().toImage()
    assert image.width() == page.width()


def test_dashboard_pause_and_theme_controls(qtbot):
    page = DashboardPage()
    qtbot.addWidget(page)
    page.simulator.stop()
    page.resize(1200, 800)

    page.toggle_pause()
    assert page.pause_button.text() == "继续"
    page.toggle_pause()
    assert page.pause_button.text() == "暂停"

    before = page._manager.tokens.name
    page.toggle_theme()
    assert page._manager.tokens.name != before
    page.toggle_theme()
    assert page._manager.tokens.name == before


def test_embedded_dashboard_hides_its_toolbar(qtbot):
    page = DashboardPage(show_toolbar=False)
    qtbot.addWidget(page)
    page.simulator.stop()
    assert not hasattr(page, "pause_button")
    page.set_paused(True)
    assert page.simulator._timer.isActive() is False
    page.set_paused(False)


def test_gallery_builds_every_page(qtbot):
    window = GalleryWindow()
    qtbot.addWidget(window)
    window.resize(1320, 860)
    window.show()
    assert window.stack.count() == len(window.pages)
    # The sidebar adds one header row per section on top of the page rows.
    assert window.nav.count() == len(window.pages) + len(SECTIONS)
    assert window.nav.row_text(0) == "实时监控"

    for index, page in enumerate(window.pages):
        window.select_page(index)
        assert window.stack.currentWidget() is page
        assert window.title_label.text() == page.title
        image = page.grab().toImage()
        assert image.width() >= 1 and image.height() >= 1
    window.close()


def test_gallery_lists_the_new_pages(qtbot):
    window = GalleryWindow()
    qtbot.addWidget(window)
    kinds = [type(page) for page in window.pages]
    assert CardsPage in kinds
    assert IndustrialPage in kinds
    # Every page belongs to exactly one sidebar section.
    listed = [index for _, indices in SECTIONS for index in indices]
    assert sorted(listed) == list(range(len(window.pages)))
    window.close()


def test_gallery_theme_toggle_repaints_shell(qtbot):
    manager = ThemeManager.instance()
    manager.set_theme("light")
    window = GalleryWindow()
    qtbot.addWidget(window)
    window.resize(1200, 800)
    window.show()
    assert window.theme_button.text() == "暗色"
    manager.toggle()
    assert window.theme_button.text() == "亮色"
    manager.toggle()
    window.close()

def test_sidebar_is_the_navigation_sidebar(qtbot):
    window = GalleryWindow()
    qtbot.addWidget(window)
    window.resize(1200, 800)
    window.show()
    # The shell sits its own panel on the sidebar background, so no fill of its own.
    assert window.nav.surface() == "none"
    for index in range(len(window.pages)):
        window.select_page(index)
        assert window.nav.current_row() == window._nav_rows[index]
        assert window.stack.currentWidget() is window.pages[index]
    window.close()


def test_header_breadcrumb_follows_the_sidebar_section(qtbot):
    window = GalleryWindow()
    qtbot.addWidget(window)
    window.resize(1200, 800)
    window.show()
    window.select_page(8)  # 基础控件 lives under 外壳与控件
    assert window.crumb.path() == ["Pulse Widgets", "外壳与控件", "基础控件"]
    assert window.crumb.current_index() == 2
    # The section crumb goes back to the first page of that section.
    window.crumb.linkActivated.emit(1)
    assert window.stack.currentIndex() == 6
    assert window.crumb.path()[2] == "主题令牌"
    window.crumb.linkActivated.emit(0)
    assert window.stack.currentIndex() == 0
    window.close()


def test_pager_page_size_rewires_the_page_count(qtbot):
    page = ControlsPage()
    qtbot.addWidget(page)
    page._on_page_size(0)
    assert page.pager.page_count() == 17  # 168 rows at 10 per page
    assert page.pager.current_page() == 1
    page._on_page_size(2)
    assert page.pager.page_count() == 4
    assert page.pager_compact.page_count() == 4
    assert "共 168 条" in page.pager_state.text()
