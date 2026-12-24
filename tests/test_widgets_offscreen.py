import ast
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPainter, QPixmap

from pulsewidgets import (
    AlarmBadge,
    LiveBarChart,
    LiveLineChart,
    RadialGauge,
    StatCard,
    StatusLamp,
    Threshold,
    Zone,
)
from pulsewidgets.theme.manager import ThemeManager

OUT_DIR = Path(__file__).parent / "out"


def build_widgets(qtbot):
    line = LiveLineChart()
    qtbot.addWidget(line)
    for name, offset in (("P50", 0.0), ("P95", 40.0), ("P99", 90.0)):
        line.add_series(name)
        for index in range(240):
            line.append(name, index * 0.25, 60 + offset + 20 * ((index % 37) / 37))
    line.set_window(60)
    line.set_thresholds([Threshold(200, 400, "warning")])

    gauge = RadialGauge()
    qtbot.addWidget(gauge)
    gauge.set_value(64, animate=False)
    gauge.set_zones([Zone(0, 60, "success"), Zone(60, 85, "warning"), Zone(85, 100, "error")])
    gauge.set_unit("%")

    card = StatCard()
    qtbot.addWidget(card)
    card.set_title("QPS")
    card.set_value(1280, animate=False)
    card.set_delta(0.08)
    card.set_sparkline([900, 1050, 1180, 1100, 1280])

    bars = LiveBarChart()
    qtbot.addWidget(bars)
    bars.set_categories(["a", "b", "c", "d"])
    bars.set_values([120, 300, 180, 260], animate=False)

    lamp = StatusLamp()
    qtbot.addWidget(lamp)
    lamp.set_text("API 网关")
    lamp.set_state("warning")

    badge = AlarmBadge()
    qtbot.addWidget(badge)
    badge.set_count(2)

    return {
        "line": line,
        "gauge": gauge,
        "card": card,
        "bars": bars,
        "lamp": lamp,
        "badge": badge,
    }


def render(widget, width: int, height: int):
    if hasattr(widget, "render_to_image"):
        return widget.render_to_image(width, height)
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
    counted = 0
    for y in range(0, image.height(), 3):
        for x in range(0, image.width(), 3):
            if image.pixelColor(x, y).alpha() > 0:
                counted += 1
    sampled = ((image.width() + 2) // 3) * ((image.height() + 2) // 3)
    return counted / max(1, sampled)


def test_every_widget_paints_nonempty(qtbot):
    widgets = build_widgets(qtbot)
    sizes = {
        "line": (520, 320),
        "gauge": (320, 320),
        "card": (280, 170),
        "bars": (460, 260),
        "lamp": (160, 24),
        "badge": (64, 24),
    }
    for name, widget in widgets.items():
        image = render(widget, *sizes[name])
        assert image.width() >= 1 and image.height() >= 1
        assert alpha_ratio(image) > 0.01, name


def test_dpr_export_uses_physical_pixels(qtbot):
    chart = LiveLineChart()
    qtbot.addWidget(chart)
    chart.add_series("cpu")
    chart.append("cpu", 0.0, 10)
    chart.append("cpu", 1.0, 20)
    image = chart.render_to_image(360, 240, dpr=1.25)
    assert image.width() == 450
    assert image.height() == 300
    assert image.devicePixelRatio() == 1.25


def test_resize_keeps_rendering(qtbot):
    chart = LiveLineChart()
    qtbot.addWidget(chart)
    chart.add_series("cpu")
    for index in range(100):
        chart.append("cpu", index * 0.1, index)
    for width, height in ((200, 120), (700, 420), (320, 200)):
        image = chart.render_to_image(width, height)
        assert image.width() == width


def test_png_exports_for_both_themes(qtbot):
    manager = ThemeManager.instance()
    widgets = build_widgets(qtbot)
    sizes = {
        "line": (640, 360),
        "gauge": (340, 340),
        "card": (300, 180),
        "bars": (480, 280),
        "lamp": (180, 28),
        "badge": (70, 28),
    }
    OUT_DIR.mkdir(exist_ok=True)
    for theme in ("light", "dark"):
        manager.set_theme(theme)
        for name, widget in widgets.items():
            image = render(widget, *sizes[name])
            assert image.save(str(OUT_DIR / f"{name}-{theme}.png"))
    manager.set_theme("light")


def _imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.append(node.module)
    return modules


def test_layer_import_boundaries():
    root = Path(__file__).parents[1] / "src" / "pulsewidgets"
    bans = {
        "data": ("PySide6",),
        "core": ("PySide6.QtWidgets",),
        "theme": ("PySide6.QtWidgets",),
        "widgets": ("pulsewidgets.gallery", "gallery"),
    }
    for package, forbidden in bans.items():
        for path in (root / package).rglob("*.py"):
            for module in _imported_modules(path):
                for prefix in forbidden:
                    assert not (module == prefix or module.startswith(prefix + ".")), (
                        f"{path.relative_to(root)} imports {module}"
                    )
