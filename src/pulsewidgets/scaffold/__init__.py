"""主窗体骨架：上位机整窗结构（七种壳 + 页头页脚 + AI 蓝图）。

``HostShell`` / ``PanelShell`` 是多页与单页骨架；``MenuShell`` / ``ToolBarShell`` /
``DockShell`` / ``StudioShell`` / ``TrayShell`` 覆盖菜单栏、工具栏、可停靠、
编辑器式与托盘常驻五种窗口形态。

蓝图三入口：:func:`build` 建窗、:func:`exportPython` 导 py、:func:`schema` 机器清单；
包根另有 ``buildFromBlueprint`` / ``exportBlueprintPython`` / ``populateBlueprint`` /
``blueprintSchema`` 这几个与 ``pulseui`` 同名的别名。选型与用法见
``docs/main-window-shells.md``。
"""

from .blueprint import (
    EXAMPLE,
    HINTS,
    LAYOUTS,
    SHELLS,
    WIDGETS,
    build,
    buildLayout,
    exportPython,
    makeWidget,
    populate,
    schema,
    splitProps,
    widgetSpecs,
)
from .shell import (
    DARK_BACKGROUND,
    LIGHT_BACKGROUND,
    HostShell,
    PanelShell,
    ShellFooter,
    ShellHeader,
)
from .shells import (
    DockShell,
    MenuShell,
    StudioShell,
    ToolBarShell,
    TrayShell,
)

__all__ = [
    "DARK_BACKGROUND",
    "DockShell",
    "EXAMPLE",
    "HINTS",
    "HostShell",
    "LAYOUTS",
    "LIGHT_BACKGROUND",
    "MenuShell",
    "PanelShell",
    "SHELLS",
    "ShellFooter",
    "ShellHeader",
    "StudioShell",
    "ToolBarShell",
    "TrayShell",
    "WIDGETS",
    "build",
    "buildLayout",
    "exportPython",
    "makeWidget",
    "populate",
    "schema",
    "splitProps",
    "widgetSpecs",
]
