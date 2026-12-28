from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QMouseEvent, QPainter

from pulsewidgets.controls.breadcrumb import ELLIPSIS, ELLIPSIS_W, Breadcrumb
from pulsewidgets.theme.manager import ThemeManager


def click(widget, point):
    event = QMouseEvent(
        QEvent.Type.MouseButtonPress,
        QPointF(point[0], point[1]),
        QPointF(point[0], point[1]),
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.mousePressEvent(event)


def move(widget, point):
    event = QMouseEvent(
        QEvent.Type.MouseMove,
        QPointF(point[0], point[1]),
        QPointF(point[0], point[1]),
        Qt.MouseButton.NoButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.mouseMoveEvent(event)


def make_trail(qtbot, *texts, width=520):
    crumb = Breadcrumb()
    qtbot.addWidget(crumb)
    crumb.add_items(texts or ("采集", "通道 1", "标定记录"))
    crumb.resize(width, crumb.height())
    return crumb


class TestStructure:
    def test_items_and_path(self, qtbot):
        crumb = make_trail(qtbot)
        assert crumb.count() == 3
        assert crumb.path() == ["采集", "通道 1", "标定记录"]
        assert crumb.item(0).text == "采集"
        assert crumb.item(9) is None

    def test_the_last_added_step_is_current(self, qtbot):
        crumb = Breadcrumb()
        qtbot.addWidget(crumb)
        crumb.add_item("采集")
        assert crumb.current_index() == 0
        crumb.add_item("下一级")
        # The leaf is the page you are on; go back with set_current_index().
        assert crumb.current_index() == 1

    def test_set_path_puts_current_on_the_last_step(self, qtbot):
        crumb = make_trail(qtbot)
        crumb.set_path(["A", "B"])
        assert crumb.path() == ["A", "B"]
        assert crumb.current_index() == 1
        assert crumb.current_text() == "B"

    def test_set_path_replaces_everything(self, qtbot):
        crumb = make_trail(qtbot)
        crumb.set_path(["只有一步"])
        assert crumb.count() == 1

    def test_clear(self, qtbot):
        crumb = make_trail(qtbot)
        crumb.clear()
        assert crumb.count() == 0
        assert crumb.current_index() == -1
        assert crumb.current_text() == ""

    def test_set_item_text(self, qtbot):
        crumb = make_trail(qtbot)
        crumb.set_item_text(1, "通道 2")
        assert crumb.path()[1] == "通道 2"
        crumb.set_item_text(9, "不存在")

    def test_data_round_trip(self, qtbot):
        crumb = Breadcrumb()
        qtbot.addWidget(crumb)
        crumb.add_item("采集", data={"id": 1})
        assert crumb.item(0).data == {"id": 1}


class TestCurrent:
    def test_set_current_index_emits(self, qtbot):
        crumb = make_trail(qtbot)
        seen = []
        crumb.currentChanged.connect(seen.append)
        crumb.set_current_index(1)
        assert crumb.current_index() == 1
        assert seen == [1]

    def test_set_current_index_without_emit(self, qtbot):
        crumb = make_trail(qtbot)
        seen = []
        crumb.currentChanged.connect(seen.append)
        crumb.set_current_index(2, emit=False)
        assert crumb.current_index() == 2
        assert seen == []

    def test_set_current_index_same_value_is_silent(self, qtbot):
        crumb = make_trail(qtbot)
        seen = []
        crumb.currentChanged.connect(seen.append)
        crumb.set_current_index(crumb.current_index())
        assert seen == []

    def test_set_current_index_out_of_range_is_ignored(self, qtbot):
        crumb = make_trail(qtbot)
        before = crumb.current_index()
        crumb.set_current_index(7)
        crumb.set_current_index(-5)
        assert crumb.current_index() == before

    def test_truncate_to_drops_the_tail(self, qtbot):
        crumb = make_trail(qtbot, "采集", "通道 1", "标定记录", "第 3 页")
        crumb.truncate_to(1)
        assert crumb.path() == ["采集", "通道 1"]
        assert crumb.current_index() == 1
        assert crumb.current_text() == "通道 1"

    def test_truncate_to_emits_once_and_only_on_change(self, qtbot):
        crumb = make_trail(qtbot, "A", "B", "C")
        seen = []
        crumb.currentChanged.connect(seen.append)
        crumb.truncate_to(1)
        assert seen == [1]
        crumb.truncate_to(1)
        assert seen == [1]

    def test_truncate_to_out_of_range(self, qtbot):
        crumb = make_trail(qtbot)
        crumb.truncate_to(9)
        assert crumb.count() == 3


class TestInteraction:
    def test_clicking_an_ancestor_emits_its_index(self, qtbot):
        crumb = make_trail(qtbot)
        seen = []
        crumb.linkActivated.connect(seen.append)
        cell = crumb._cells()[0]
        click(crumb, (cell[1] + cell[2] / 2, crumb.height() / 2))
        assert seen == [0]

    def test_the_current_step_is_not_clickable(self, qtbot):
        crumb = make_trail(qtbot)
        seen = []
        crumb.linkActivated.connect(seen.append)
        index, x, width = crumb._cells()[-1]
        assert index == crumb.current_index()
        click(crumb, (x + width / 2, crumb.height() / 2))
        assert seen == []

    def test_disabled_step_is_not_clickable(self, qtbot):
        crumb = Breadcrumb()
        qtbot.addWidget(crumb)
        crumb.add_item("采集", enabled=False)
        crumb.add_item("当前")
        crumb.resize(400, crumb.height())
        seen = []
        crumb.linkActivated.connect(seen.append)
        cell = crumb._cells()[0]
        click(crumb, (cell[1] + cell[2] / 2, crumb.height() / 2))
        assert seen == []

    def test_clicking_empty_space_does_nothing(self, qtbot):
        crumb = make_trail(qtbot)
        seen = []
        crumb.linkActivated.connect(seen.append)
        click(crumb, (crumb.width() - 1, crumb.height() / 2))
        assert seen == []

    def test_hover_marks_ancestors_only(self, qtbot):
        crumb = make_trail(qtbot)
        index, x, width = crumb._cells()[0]
        move(crumb, (x + width / 2, crumb.height() / 2))
        assert crumb._hover == index
        index, x, width = crumb._cells()[-1]
        move(crumb, (x + width / 2, crumb.height() / 2))
        assert crumb._hover == -1


class TestGeometry:
    def test_size_hint_covers_the_whole_trail(self, qtbot):
        crumb = make_trail(qtbot)
        assert crumb.sizeHint().width() > 0
        assert crumb.sizeHint().height() == crumb.height()
        # A narrow widget still asks for the natural width.
        crumb.resize(40, crumb.height())
        assert crumb.sizeHint().width() > 40

    def test_wide_widget_shows_every_step(self, qtbot):
        crumb = make_trail(qtbot)
        assert [cell[0] for cell in crumb._cells()] == [0, 1, 2]

    def test_narrow_widget_folds_the_middle(self, qtbot):
        crumb = make_trail(qtbot, "采集", "通道 1", "标定记录", "第 3 页", width=190)
        cells = crumb._cells()
        indexes = [cell[0] for cell in cells]
        assert cells[0][0] == 0
        assert cells[-1][0] == crumb.current_index()
        # Font metrics differ per platform (DejaVu vs Segoe UI), so 190 px either
        # fits the whole four-step trail or folds it — but it must never produce
        # more than one ellipsis cell, and the two ends stay fixed.
        assert indexes == [0, 1, 2, 3] or indexes.count(ELLIPSIS) == 1, indexes

    def test_folded_cells_fit_inside_the_widget(self, qtbot):
        crumb = make_trail(qtbot, *[f"第 {i} 级目录名" for i in range(9)], width=260)
        cells = crumb._cells()
        right = max(x + width for _index, x, width in cells)
        assert right <= crumb.width()
        assert [cell[0] for cell in cells].count(ELLIPSIS) == 1

    def test_a_single_step_too_wide_still_fits(self, qtbot):
        crumb = make_trail(
            qtbot, "一个非常非常非常长的当前页名称", width=60
        )
        cells = crumb._cells()
        assert len(cells) == 1
        assert cells[0][1] + cells[0][2] <= crumb.width() + 1

    def test_empty_trail_has_no_cells(self, qtbot):
        crumb = Breadcrumb()
        qtbot.addWidget(crumb)
        assert crumb._cells() == []


class TestRendering:
    def test_painting_never_raises(self, qtbot):
        crumb = make_trail(qtbot)
        for theme in ("light", "dark"):
            ThemeManager.instance().set_theme(theme)
            for width in (520, 260, 120, 40):
                crumb.resize(width, crumb.height())
                image = QImage(crumb.size(), QImage.Format.Format_ARGB32)
                image.fill(0)
                painter = QPainter(image)
                crumb.paint_control(painter, QRectF(crumb.rect()))
                painter.end()
                assert not image.isNull()

    def test_folded_ellipsis_column_is_reserved(self, qtbot):
        assert ELLIPSIS_W > 0
        crumb = make_trail(qtbot, *[f"第 {i} 级" for i in range(8)], width=200)
        assert any(cell[0] == ELLIPSIS for cell in crumb._cells())
