"""AI 蓝图：schema / build / exportPython，外加九模板逐份构建验证。

``docs/templates.json`` 现在本仓也带一份（与 ``pulseui`` 同规格，源文件由主库的
``tools/export_templates.py`` 产出）；测试优先吃本仓那份，独立克隆也能跑，退到主库那份
仍可验证“一份文档两个包都能跑”。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PySide6.QtGui import QPixmap

import pulsewidgets
from pulsewidgets import (
    BLUEPRINT_EXAMPLE,
    BLUEPRINT_WIDGETS,
    BodyLabel,
    TableWidget,
    blueprintSchema,
    blueprintWidgetSpecs,
    buildFromBlueprint,
    exportBlueprintPython,
    populateBlueprint,
)

ROOT = Path(__file__).resolve().parents[1]
OWN_TEMPLATES = ROOT / "docs" / "templates.json"
SIBLING_TEMPLATES = ROOT.parent / "docs" / "templates.json"
TEMPLATES = OWN_TEMPLATES if OWN_TEMPLATES.exists() else SIBLING_TEMPLATES


def render(widget, width: int = 900, height: int = 600) -> QPixmap:
    widget.resize(width, height)
    pixmap = QPixmap(widget.size())
    widget.render(pixmap)
    return pixmap


def test_root_exports():
    for name in ("buildFromBlueprint", "exportBlueprintPython", "populateBlueprint",
                 "blueprintSchema", "blueprintWidgetSpecs", "BLUEPRINT_EXAMPLE",
                 "BLUEPRINT_WIDGETS"):
        assert hasattr(pulsewidgets, name)
        assert name in pulsewidgets.__all__


def test_schema():
    schema = blueprintSchema()
    assert schema["version"] == 2
    assert set(schema["shells"]) == {"host", "panel", "menu", "toolbar", "dock", "studio", "tray"}
    assert schema["spec"]["shell"].__contains__("toolbar")
    assert "StatusLamp" in schema["widgets"]
    assert "WaveScope" in schema["widgets"]


def test_widget_specs_are_reflected():
    specs = blueprintWidgetSpecs()
    assert len(specs) == len(BLUEPRINT_WIDGETS)
    assert specs["WaveScope"]["kwargs"]["kind"] == "sin"
    assert specs["StatusLamp"]["hints"]["state"].startswith("run")


def test_example_builds(qtbot):
    win = buildFromBlueprint(BLUEPRINT_EXAMPLE)
    qtbot.addWidget(win)
    assert win.pages() == ["overview"]
    assert win.widget("load") is not None
    assert not render(win).isNull()


def test_export_python_compiles():
    source = exportBlueprintPython(BLUEPRINT_EXAMPLE)
    compile(source, "blueprint_export", "exec")
    assert "buildFromBlueprint" in source
    assert "SPEC" in source


def test_populate_into_existing_shell(qtbot):
    from pulsewidgets import HostShell

    shell = HostShell("手建壳", "线体 A", footer={"left": "就绪"})
    qtbot.addWidget(shell)
    populateBlueprint(shell, BLUEPRINT_EXAMPLE)
    assert shell.widget("trend") is not None


@pytest.mark.skipif(not TEMPLATES.exists(), reason="需要主库 docs/templates.json")
def test_published_templates_build(qtbot):
    doc = json.loads(TEMPLATES.read_text(encoding="utf-8"))
    assert doc["version"] == 2
    built = []
    for template in doc["templates"]:
        win = buildFromBlueprint(template["spec"])
        qtbot.addWidget(win)
        assert not render(win).isNull(), template["name"]
        built.append(template["name"])
    assert len(built) == len(doc["templates"]) == 9
    assert {"host_three_pages", "toolbar_shell", "tray_shell"} <= set(built)


@pytest.mark.skipif(not TEMPLATES.exists(), reason="需要主库 docs/templates.json")
def test_published_templates_export(qtbot):
    doc = json.loads(TEMPLATES.read_text(encoding="utf-8"))
    for template in doc["templates"]:
        source = exportBlueprintPython(template["spec"])
        compile(source, f"export_{template['name']}", "exec")


@pytest.mark.skipif(not SIBLING_TEMPLATES.exists(), reason="需要主库 docs/templates.json")
def test_own_templates_match_sibling_specs():
    """本仓 templates.json 与 pulseui 那份的 spec 必须逐字一致，防止两库走散。"""
    own = json.loads(OWN_TEMPLATES.read_text(encoding="utf-8"))["templates"]
    sibling = json.loads(SIBLING_TEMPLATES.read_text(encoding="utf-8"))["templates"]
    assert [t["name"] for t in own] == [t["name"] for t in sibling]
    assert [t["spec"] for t in own] == [t["spec"] for t in sibling]


def test_labels_and_table(qtbot):
    label = BodyLabel("正文")
    qtbot.addWidget(label)
    table = TableWidget(0, 2)
    qtbot.addWidget(table)
    table.setColumnCount(3)
    table.setHorizontalHeaderLabels(["通道", "增益", "阈值"])
    table.setRowCount(1)
    table.setCell(0, 0, "CH1")
    assert table.columnCount() == 3
    assert table.item(0, 0).text() == "CH1"
