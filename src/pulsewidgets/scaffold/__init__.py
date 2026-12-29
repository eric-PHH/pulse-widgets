"""主窗体骨架：上位机整窗结构（七种壳 + 页头页脚）。

``HostShell`` / ``PanelShell`` 是多页与单页骨架；``MenuShell`` / ``ToolBarShell`` /
``DockShell`` / ``StudioShell`` / ``TrayShell`` 覆盖菜单栏、工具栏、可停靠、
编辑器式与托盘常驻五种窗口形态。选型与用法见 ``docs/main-window-shells.md``。
"""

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
    "HostShell",
    "LIGHT_BACKGROUND",
    "MenuShell",
    "PanelShell",
    "ShellFooter",
    "ShellHeader",
    "StudioShell",
    "ToolBarShell",
    "TrayShell",
]
