import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget

from pulsewidgets import (
    Button,
    CheckBox,
    ProgressBar,
    ProgressRing,
    RadioButton,
    RadioGroup,
    Switch,
    Tag,
)
from pulsewidgets.controls.button import IconButton
from pulsewidgets.theme.manager import ThemeManager


def paint(widget, width=160, height=40):
    widget.resize(width, height)
    return widget.grab().toImage()


class TestButton:
    def test_click_signal(self, qtbot):
        button = Button("保存", kind="primary")
        qtbot.addWidget(button)
        seen = []
        button.clicked.connect(lambda: seen.append(1))
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
        assert seen == [1]

    def test_disabled_button_ignores_click(self, qtbot):
        button = Button("禁用")
        qtbot.addWidget(button)
        button.setEnabled(False)
        seen = []
        button.clicked.connect(lambda: seen.append(1))
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
        assert seen == []

    def test_programmatic_click(self, qtbot):
        button = Button("确定")
        qtbot.addWidget(button)
        seen = []
        button.clicked.connect(lambda: seen.append(1))
        button.click()
        assert seen == [1]

    def test_unknown_kind_rejected(self, qtbot):
        button = Button("x")
        qtbot.addWidget(button)
        with pytest.raises(ValueError):
            button.set_kind("ghost")

    def test_size_hint_follows_text(self, qtbot):
        button = Button("短")
        qtbot.addWidget(button)
        narrow = button.sizeHint().width()
        button.setText("一段明显更长的按钮文案")
        assert button.sizeHint().width() > narrow

    @pytest.mark.parametrize("theme", ["light", "dark"])
    def test_every_kind_paints(self, qtbot, theme):
        ThemeManager.instance().set_theme(theme)
        for kind in ("primary", "secondary", "subtle", "danger"):
            button = Button("操作", kind=kind)
            qtbot.addWidget(button)
            image = paint(button)
            assert image.width() == 160
            assert image.pixelColor(80, 20).alpha() > 0
        ThemeManager.instance().set_theme("light")

    def test_icon_button_keeps_square(self, qtbot):
        button = IconButton()
        qtbot.addWidget(button)
        assert button.size() == button.sizeHint()
        assert button.sizeHint().width() == 32


class TestTag:
    def test_kinds_and_size(self, qtbot):
        tag = Tag("运行中", kind="success")
        qtbot.addWidget(tag)
        assert tag.kind() == "success"
        tag.set_kind("error")
        assert tag.height() == 22
        assert paint(tag, 90, 22).pixelColor(45, 11).alpha() > 0

    def test_unknown_kind_rejected(self, qtbot):
        tag = Tag("x")
        qtbot.addWidget(tag)
        with pytest.raises(ValueError):
            tag.set_kind("purple")


class TestToggleFamily:
    def test_switch_emits_toggled(self, qtbot):
        switch = Switch("夜间模式")
        qtbot.addWidget(switch)
        seen = []
        switch.toggled.connect(seen.append)
        switch.setChecked(True)
        assert seen == [True]
        assert switch.isChecked() is True
        switch.setChecked(True)  # no duplicate signal
        assert seen == [True]

    def test_switch_animates_to_end(self, qtbot):
        switch = Switch()
        qtbot.addWidget(switch)
        switch.setChecked(True, animate=False)
        assert switch._progress == 1.0
        switch.setChecked(False, animate=False)
        assert switch._progress == 0.0

    def test_checkbox_toggle_by_click(self, qtbot):
        box = CheckBox("显示网格")
        qtbot.addWidget(box)
        qtbot.mouseClick(box, Qt.MouseButton.LeftButton)
        assert box.isChecked() is True
        qtbot.mouseClick(box, Qt.MouseButton.LeftButton)
        assert box.isChecked() is False

    def test_radio_stays_checked_when_clicked(self, qtbot):
        radio = RadioButton("10 Hz")
        qtbot.addWidget(radio)
        radio.setChecked(True, animate=False)
        qtbot.mouseClick(radio, Qt.MouseButton.LeftButton)
        assert radio.isChecked() is True

    def test_radio_group_is_exclusive(self, qtbot):
        group = RadioGroup()
        qtbot.addWidget(group)
        first, second, third = (RadioButton(text) for text in ("a", "b", "c"))
        for radio in (first, second, third):
            group.add(radio)
        first.setChecked(True, animate=False)
        third.setChecked(True, animate=False)
        assert third.isChecked() is True
        assert first.isChecked() is False
        assert group.current_index() == 2

    @pytest.mark.parametrize("theme", ["light", "dark"])
    def test_toggles_paint(self, qtbot, theme):
        ThemeManager.instance().set_theme(theme)
        for widget in (
            Switch("开关", checked=True),
            CheckBox("勾选", checked=True),
            RadioButton("单选", checked=True),
        ):
            qtbot.addWidget(widget)
            image = paint(widget, 180, 24)
            assert image.pixelColor(6, 12).alpha() > 0
        ThemeManager.instance().set_theme("light")


class TestProgress:
    def test_bar_clamps_value(self, qtbot):
        bar = ProgressBar(value=200)
        qtbot.addWidget(bar)
        assert bar.value() == 100
        bar.setValue(-5)
        assert bar.value() == 0

    def test_indeterminate_starts_and_stops_timer(self, qtbot):
        bar = ProgressBar()
        qtbot.addWidget(bar)
        bar.set_indeterminate(True)
        assert bar._timer.isActive() is True
        bar.set_indeterminate(False)
        assert bar._timer.isActive() is False

    def test_ring_value_and_label(self, qtbot):
        ring = ProgressRing(value=37, size=100)
        qtbot.addWidget(ring)
        assert ring.value() == 37
        ring.setValue(120, animate=False)
        assert ring.value() == 100
        image = paint(ring, 100, 100)
        assert image.pixelColor(50, 50).alpha() > 0

    def test_progress_paints_full_width(self, qtbot):
        bar = ProgressBar(value=50)
        qtbot.addWidget(bar)
        image = paint(bar, 200, 6)
        assert image.pixelColor(5, 3).alpha() > 0
        assert image.pixelColor(195, 3).alpha() > 0


def test_controls_do_not_import_gallery():
    import ast
    from pathlib import Path

    root = Path(__file__).parents[1] / "src" / "pulsewidgets" / "controls"
    for path in root.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            modules = []
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module]
            for module in modules:
                assert "gallery" not in module, f"{path.name} imports {module}"


def test_controls_work_inside_plain_window(qtbot):
    container = QWidget()
    qtbot.addWidget(container)
    Button("a", container)
    Switch("b", container)
    container.resize(200, 100)
    assert container.grab().toImage().width() == 200