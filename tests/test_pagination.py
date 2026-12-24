from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QKeyEvent, QMouseEvent, QPainter

from pulsewidgets.controls.pagination import ELLIPSIS, PAGE, Pagination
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


def key(widget, code):
    widget.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, code, Qt.KeyboardModifier.NoModifier))


def click_cell(pager, kind, value):
    for cell_kind, cell_value, x, width in pager._cells():
        if cell_kind == kind and (kind in ("prev", "next") or cell_value == value):
            click(pager, (x + width / 2, pager.height() / 2))
            return
    raise AssertionError(f"no {kind} cell")


class TestDefaults:
    def test_single_page(self, qtbot):
        pager = Pagination()
        qtbot.addWidget(pager)
        assert pager.page_count() == 1
        assert pager.current_page() == 1

    def test_current_is_clamped_to_the_range(self, qtbot):
        pager = Pagination(page_count=5, current=99)
        qtbot.addWidget(pager)
        assert pager.current_page() == 5
        pager.set_current_page(0)
        assert pager.current_page() == 1

    def test_zero_pages_paints_nothing(self, qtbot):
        pager = Pagination(page_count=0)
        qtbot.addWidget(pager)
        assert pager._cells() == []
        assert pager.current_page() == 1


class TestPaging:
    def test_set_current_page_emits(self, qtbot):
        pager = Pagination(page_count=10)
        qtbot.addWidget(pager)
        seen = []
        pager.pageChanged.connect(seen.append)
        pager.set_current_page(4)
        assert seen == [4]
        pager.set_current_page(4)
        assert seen == [4]

    def test_next_and_previous(self, qtbot):
        pager = Pagination(page_count=3, current=2)
        qtbot.addWidget(pager)
        pager.next_page()
        assert pager.current_page() == 3
        pager.next_page()
        assert pager.current_page() == 3
        pager.previous_page()
        assert pager.current_page() == 2

    def test_start_and_end_flags(self, qtbot):
        pager = Pagination(page_count=2, current=1)
        qtbot.addWidget(pager)
        assert pager.is_at_start()
        assert not pager.is_at_end()
        pager.next_page()
        assert pager.is_at_end()

    def test_set_page_count_keeps_the_page_when_it_still_exists(self, qtbot):
        pager = Pagination(page_count=9, current=7)
        qtbot.addWidget(pager)
        pager.set_page_count(12)
        assert pager.current_page() == 7

    def test_set_page_count_clamps_the_page(self, qtbot):
        pager = Pagination(page_count=9, current=8)
        qtbot.addWidget(pager)
        pager.set_page_count(3)
        assert pager.current_page() == 3

    def test_set_page_count_can_reposition(self, qtbot):
        pager = Pagination(page_count=9, current=8)
        qtbot.addWidget(pager)
        pager.set_page_count(20, current=2)
        assert pager.current_page() == 2


class TestWindow:
    def test_short_lists_show_every_page(self, qtbot):
        pager = Pagination(page_count=6, current=3)
        qtbot.addWidget(pager)
        assert pager.pages() == [1, 2, 3, 4, 5, 6]

    def test_long_list_near_the_start(self, qtbot):
        pager = Pagination(page_count=50, current=2)
        qtbot.addWidget(pager)
        assert pager.pages() == [1, 2, 3, 4, 5, -1, 50]

    def test_long_list_near_the_end(self, qtbot):
        pager = Pagination(page_count=50, current=49)
        qtbot.addWidget(pager)
        assert pager.pages() == [1, -1, 46, 47, 48, 49, 50]

    def test_long_list_in_the_middle_folds_both_sides(self, qtbot):
        pager = Pagination(page_count=50, current=25)
        qtbot.addWidget(pager)
        assert pager.pages() == [1, -1, 24, 25, 26, -1, 50]

    def test_max_buttons_is_respected(self, qtbot):
        pager = Pagination(page_count=100, current=50, max_buttons=7)
        qtbot.addWidget(pager)
        assert len(pager.pages()) <= 7
        pager.set_max_buttons(9)
        assert len(pager.pages()) <= 9
        assert pager.current_page() in pager.pages()

    def test_current_page_is_always_on_show(self, qtbot):
        pager = Pagination(page_count=80, max_buttons=5)
        qtbot.addWidget(pager)
        for page in range(1, 81):
            pager.set_current_page(page)
            assert page in pager.pages()

    def test_max_buttons_has_a_floor(self, qtbot):
        pager = Pagination(page_count=50, max_buttons=1)
        qtbot.addWidget(pager)
        assert pager.max_buttons() == 5


class TestInteraction:
    def test_clicking_a_page_number(self, qtbot):
        pager = Pagination(page_count=9, current=1)
        qtbot.addWidget(pager)
        pager.resize(pager.sizeHint())
        seen = []
        pager.pageChanged.connect(seen.append)
        click_cell(pager, PAGE, 3)
        assert pager.current_page() == 3
        assert seen == [3]

    def test_clicking_the_current_page_does_nothing(self, qtbot):
        pager = Pagination(page_count=9, current=2)
        qtbot.addWidget(pager)
        pager.resize(pager.sizeHint())
        seen = []
        pager.pageChanged.connect(seen.append)
        click_cell(pager, PAGE, 2)
        assert seen == []

    def test_clicking_prev_and_next(self, qtbot):
        pager = Pagination(page_count=9, current=4)
        qtbot.addWidget(pager)
        pager.resize(pager.sizeHint())
        click_cell(pager, "next", 0)
        assert pager.current_page() == 5
        click_cell(pager, "prev", 0)
        assert pager.current_page() == 4

    def test_prev_at_the_start_is_inert(self, qtbot):
        pager = Pagination(page_count=9, current=1)
        qtbot.addWidget(pager)
        pager.resize(pager.sizeHint())
        click_cell(pager, "prev", 0)
        assert pager.current_page() == 1

    def test_right_ellipsis_walks_forward(self, qtbot):
        pager = Pagination(page_count=50, current=25)
        qtbot.addWidget(pager)
        pager.resize(pager.sizeHint())
        cells = [cell for cell in pager._cells() if cell[0] == ELLIPSIS]
        forward = [cell for cell in cells if cell[1] == -2]
        click(pager, (forward[0][2] + forward[0][3] / 2, pager.height() / 2))
        assert pager.current_page() == 30

    def test_left_ellipsis_walks_back(self, qtbot):
        pager = Pagination(page_count=50, current=25)
        qtbot.addWidget(pager)
        pager.resize(pager.sizeHint())
        cells = [cell for cell in pager._cells() if cell[0] == ELLIPSIS]
        backward = [cell for cell in cells if cell[1] == -1]
        click(pager, (backward[0][2] + backward[0][3] / 2, pager.height() / 2))
        assert pager.current_page() == 20

    def test_keyboard(self, qtbot):
        pager = Pagination(page_count=9, current=4)
        qtbot.addWidget(pager)
        key(pager, Qt.Key.Key_Right)
        assert pager.current_page() == 5
        key(pager, Qt.Key.Key_Left)
        assert pager.current_page() == 4
        key(pager, Qt.Key.Key_End)
        assert pager.current_page() == 9
        key(pager, Qt.Key.Key_Home)
        assert pager.current_page() == 1

    def test_clicking_empty_space_does_nothing(self, qtbot):
        pager = Pagination(page_count=9, current=1)
        qtbot.addWidget(pager)
        pager.resize(pager.sizeHint().width() + 60, pager.height())
        seen = []
        pager.pageChanged.connect(seen.append)
        click(pager, (pager.width() - 2, pager.height() / 2))
        assert seen == []


class TestGeometry:
    def test_size_hint_matches_the_cells(self, qtbot):
        pager = Pagination(page_count=9, current=1)
        qtbot.addWidget(pager)
        cells = pager._cells()
        assert pager.sizeHint().width() == int(cells[-1][2] + cells[-1][3])
        assert pager.sizeHint().height() == pager.height()

    def test_cells_do_not_overlap(self, qtbot):
        pager = Pagination(page_count=50, current=25)
        qtbot.addWidget(pager)
        cells = pager._cells()
        for left, right in zip(cells, cells[1:], strict=False):
            assert left[2] + left[3] <= right[2]


class TestRendering:
    def test_painting_never_raises(self, qtbot):
        pager = Pagination(page_count=50, current=25)
        qtbot.addWidget(pager)
        pager.resize(pager.sizeHint())
        for theme in ("light", "dark"):
            ThemeManager.instance().set_theme(theme)
            for page in (1, 2, 25, 49, 50):
                pager.set_current_page(page)
                image = QImage(pager.size(), QImage.Format.Format_ARGB32)
                image.fill(0)
                painter = QPainter(image)
                pager.paint_control(painter, QRectF(pager.rect()))
                painter.end()
                assert not image.isNull()

    def test_hover_paints(self, qtbot):
        pager = Pagination(page_count=9, current=1)
        qtbot.addWidget(pager)
        pager.resize(pager.sizeHint())
        cell = pager._cells()[2]
        event = QMouseEvent(
            QEvent.Type.MouseMove,
            QPointF(cell[2] + cell[3] / 2, pager.height() / 2),
            QPointF(cell[2] + cell[3] / 2, pager.height() / 2),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        )
        pager.mouseMoveEvent(event)
        assert pager._hover is not None
        image = QImage(pager.size(), QImage.Format.Format_ARGB32)
        image.fill(0)
        painter = QPainter(image)
        pager.paint_control(painter, QRectF(pager.rect()))
        painter.end()
        assert not image.isNull()
