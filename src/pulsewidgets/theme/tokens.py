from __future__ import annotations

from dataclasses import dataclass, field, replace

from PySide6.QtGui import QColor


@dataclass(frozen=True)
class Palette:
    bg: str
    surface: str
    card: str
    border: str
    text: str
    text_secondary: str
    text_disabled: str
    accent: str
    accent_hover: str
    accent_pressed: str
    success: str
    warning: str
    error: str
    grid: str
    axis: str
    overlay: str
    shadow: str

    def color(self, name: str) -> QColor:
        return QColor(getattr(self, name))


@dataclass(frozen=True)
class FontSpec:
    size: int
    weight: int = 400


@dataclass(frozen=True)
class Typography:
    family: tuple[str, ...] = (
        "Segoe UI Variable",
        "Segoe UI",
        "Microsoft YaHei UI",
        "sans-serif",
    )
    display: FontSpec = FontSpec(28, 600)
    title: FontSpec = FontSpec(20, 600)
    body: FontSpec = FontSpec(14, 400)
    caption: FontSpec = FontSpec(12, 400)
    value: FontSpec = FontSpec(32, 600)


@dataclass(frozen=True)
class Motion:
    fast_ms: int = 150
    normal_ms: int = 200
    slow_ms: int = 300
    frame_ms: int = 16


@dataclass(frozen=True)
class Shape:
    radius_control: float = 4.0
    radius_card: float = 8.0
    spacing_xs: float = 4.0
    spacing_s: float = 8.0
    spacing_m: float = 12.0
    spacing_l: float = 16.0
    spacing_xl: float = 24.0
    border_width: float = 1.0


@dataclass(frozen=True)
class ThemeTokens:
    name: str
    palette: Palette
    series: tuple[str, ...]
    typography: Typography = field(default_factory=Typography)
    motion: Motion = field(default_factory=Motion)
    shape: Shape = field(default_factory=Shape)

    def with_accent(self, color: str) -> ThemeTokens:
        base = QColor(color)
        palette = replace(
            self.palette,
            accent=base.name(),
            accent_hover=base.lighter(115).name(),
            accent_pressed=base.darker(115).name(),
        )
        return replace(self, palette=palette)
