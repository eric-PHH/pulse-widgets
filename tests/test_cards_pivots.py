"""Cards, info badges, pivots and sliders — pulseui names, our own painting."""

from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QLabel, QWidget

from pulsewidgets.controls import (
    CardWidget,
    HeaderCardWidget,
    InfoBadge,
    Pivot,
    SegmentedWidget,
    SimpleCardWidget,
    Slider,
)
from pulsewidgets.theme.manager import ThemeManager


def render(widget, width: int, height: int):
    widget.resize(width, height)
    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    widget.render(painter, QPoint(0, 0))
    painter.end()
    return pixmap.toImage()


def alpha_ratio(image) -> float:
    total = image.width() * image.height()
    if total <= 0:
        return 0.0
    counted = sum(
        1
        for y in range(0, image.height(), 3)
        for x in range(0, image.width(), 3)
        if image.pixelColor(x, y).alpha() > 0
    )
    sampled = ((image.width() + 2) // 3) * ((image.height() + 2) // 3)
    return counted / max(1, sampled)


# ----------------------------------------------------------------- cards
def test_card_widget_paints_and_clicks(qtbot):
    card = CardWidget()
    qtbot.addWidget(card)
    seen = []
    card.clicked.connect(lambda: seen.append(True))
    card.setClickEnabled(True)
    assert card.isClickEnabled() is True

    card.setBorderRadius(12)
    assert card.getBorderRadius() == 12
    card.setShadowEnabled(False)
    assert card.isShadowEnabled() is False

    assert alpha_ratio(render(card, 240, 140)) > 0.5

    card.resize(240, 140)
    qtbot.mouseClick(card, Qt.MouseButton.LeftButton)
    assert seen == [True]


def test_card_content_and_surfaces(qtbot):
    card = CardWidget()
    qtbot.addWidget(card)
    label = QLabel("内容")
    card.add_widget(label)
    assert card.body.indexOf(label) >= 0
    assert card.content_layout() is card.body

    replacement = QLabel("替换")
    card.set_content(replacement)
    assert card.body.indexOf(label) == -1
    assert card.body.indexOf(replacement) >= 0


def test_simple_card_has_no_shadow(qtbot):
    card = SimpleCardWidget()
    qtbot.addWidget(card)
    assert card.isShadowEnabled() is False
    assert alpha_ratio(render(card, 200, 120)) > 0.5


def test_header_card_title(qtbot):
    card = HeaderCardWidget("实时曲线")
    qtbot.addWidget(card)
    assert card.title() == "实时曲线"
    card.setTitle("趋势")
    assert card.title() == "趋势"
    card.resize(300, 200)
    assert alpha_ratio(render(card, 300, 200)) > 0.5


# ----------------------------------------------------------------- badge
def test_info_badge_levels_and_text(qtbot):
    badge = InfoBadge.info(3)
    qtbot.addWidget(badge)
    assert badge.text() == "3"
    badge.setText(12)
    assert badge.text() == "12"
    badge.setLevel("error")
    assert badge.level() == "error"

    assert alpha_ratio(render(badge, 40, 24)) > 0.2


def test_info_badge_dot_and_constructors(qtbot):
    dot = InfoBadge.success()
    qtbot.addWidget(dot)
    assert dot.text() == ""
    assert alpha_ratio(render(dot, 24, 24)) > 0.2

    custom = InfoBadge.custom("新", "#0a0", "#0c0")
    qtbot.addWidget(custom)
    assert custom.level() == "custom"
    assert InfoBadge.warning("!").level() == "warning"


def test_info_badge_follows_target(qtbot):
    host = QWidget()
    qtbot.addWidget(host)
    host.resize(200, 100)
    badge = InfoBadge.attension(1, parent=host)
    badge.attach_to(host, "top-right")
    host.resize(320, 160)
    qtbot.wait(30)
    assert badge.parent() is host
    assert badge.pos().x() >= 0 and badge.pos().y() >= 0


# ----------------------------------------------------------------- pivot
def test_pivot_items_and_current(qtbot):
    pivot = Pivot()
    qtbot.addWidget(pivot)
    seen = []
    pivot.currentItemChanged.connect(seen.append)

    pivot.addItem("home", "首页")
    pivot.addItem("ops", "运营")
    pivot.addItem("log", "日志")
    assert pivot.count() == 3
    assert pivot.currentRouteKey() == "home"
    assert pivot.item("ops").text == "运营"

    pivot.setCurrentItem("log")
    assert pivot.currentRouteKey() == "log"
    assert pivot.currentIndex() == 2
    assert seen == ["log"]

    pivot.setItemText("log", "记录")
    assert pivot.item("log").text == "记录"

    pivot.removeWidget("ops")
    assert pivot.count() == 2
    assert pivot.route_keys() == ["home", "log"]

    pivot.clear()
    assert pivot.count() == 0
    assert pivot.currentItem() is None


def test_pivot_widget_items_and_geometry(qtbot):
    pivot = Pivot()
    qtbot.addWidget(pivot)
    label = QLabel("设置")
    pivot.addWidget("cfg", label)
    assert pivot.widget("cfg") is label
    assert pivot.item("cfg").text == "设置"

    pivot.setIndicatorLength(40)
    assert pivot.indicatorLength() == 40
    rect = pivot.currentIndicatorGeometry()
    assert rect.width() == 40

    pivot.resize(320, 40)
    assert pivot.sizeHint().height() == 40
    assert alpha_ratio(render(pivot, 320, 40)) > 0.05


def test_pivot_click_switches(qtbot):
    pivot = Pivot()
    qtbot.addWidget(pivot)
    pivot.addItem("a", "AAAA", onClick=lambda: None)
    pivot.addItem("b", "BBBB")
    pivot.resize(240, 40)

    rects = pivot._item_rects()
    qtbot.mouseClick(pivot, Qt.MouseButton.LeftButton, pos=rects[1].center().toPoint())
    assert pivot.currentRouteKey() == "b"


def test_segmented_widget_paints_pill(qtbot):
    seg = SegmentedWidget()
    qtbot.addWidget(seg)
    seg.addItem("d", "日")
    seg.addItem("w", "周")
    seg.addItem("m", "月")
    assert seg.count() == 3
    seg.setCurrentItem("w")
    assert seg.currentRouteKey() == "w"

    pill = seg.indicator_rect(1)
    assert pill.width() > 0
    assert alpha_ratio(render(seg, 260, 38)) > 0.3


# ----------------------------------------------------------------- slider
def test_slider_value_range_and_signals(qtbot):
    slider = Slider(minimum=0, maximum=100, value=20)
    qtbot.addWidget(slider)
    seen = []
    slider.valueChanged.connect(seen.append)

    assert slider.value() == 20
    slider.setValue(60)
    assert slider.value() == 60
    slider.setValue(500)
    assert slider.value() == 100

    slider.setRange(10, 20)
    assert (slider.minimum(), slider.maximum()) == (10, 20)
    assert slider.value() == 20
    assert seen[-1] == 20


def test_slider_click_and_keys(qtbot):
    slider = Slider(maximum=10)
    qtbot.addWidget(slider)
    slider.resize(220, 32)

    qtbot.mouseClick(slider, Qt.MouseButton.LeftButton, pos=QPoint(200, 16))
    assert slider.value() > 5

    slider.setValue(5)
    qtbot.keyClick(slider, Qt.Key.Key_Right)
    assert slider.value() == 6
    qtbot.keyClick(slider, Qt.Key.Key_Home)
    assert slider.value() == 0
    qtbot.keyClick(slider, Qt.Key.Key_End)
    assert slider.value() == 10


def test_slider_vertical_and_paint(qtbot):
    slider = Slider(orientation=Qt.Orientation.Vertical, maximum=50, value=25)
    qtbot.addWidget(slider)
    assert slider.orientation() == Qt.Orientation.Vertical
    assert alpha_ratio(render(slider, 32, 200)) > 0.05

    horizontal = Slider(maximum=100, value=50)
    qtbot.addWidget(horizontal)
    assert alpha_ratio(render(horizontal, 240, 32)) > 0.05


def test_new_controls_keep_working_in_dark_theme(qtbot):
    manager = ThemeManager.instance()
    original = manager.tokens.name
    manager.set_theme("dark")
    try:
        pivot = Pivot()
        qtbot.addWidget(pivot)
        pivot.addItem("a", "暗色")
        seg = SegmentedWidget()
        qtbot.addWidget(seg)
        seg.addItem("b", "分段")
        assert alpha_ratio(render(pivot, 200, 40)) > 0.05
        assert alpha_ratio(render(seg, 200, 38)) > 0.3
    finally:
        manager.set_theme(original)
