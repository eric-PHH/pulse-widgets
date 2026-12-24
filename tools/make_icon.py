"""Render ``examples/gallery/gallery.ico`` with QPainter + Pillow.

    python tools/make_icon.py

The icon is a rounded tile with the accent gauge arc — the same shape the gallery
window shows, so the taskbar icon and the window match.
"""

from __future__ import annotations

import math
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "examples" / "gallery" / "gallery.ico"
SIZES = (16, 24, 32, 48, 64, 128, 256)

from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402


def render(size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    scale = size / 256.0
    tile = QRectF(8 * scale, 8 * scale, 240 * scale, 240 * scale)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0F1B2D"))
    painter.drawRoundedRect(tile, 52 * scale, 52 * scale)

    center = QPointF(size / 2.0, size / 2.0 + 12 * scale)
    radius = 78 * scale
    track = QPen(QColor("#2A3A52"), max(1.0, 18 * scale))
    track.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(track)
    painter.drawArc(
        QRectF(center.x() - radius, center.y() - radius, radius * 2, radius * 2),
        225 * 16,
        -270 * 16,
    )

    value = QPen(QColor("#5B8DEF"), max(1.0, 18 * scale))
    value.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(value)
    painter.drawArc(
        QRectF(center.x() - radius, center.y() - radius, radius * 2, radius * 2),
        225 * 16,
        int(-270 * 0.72 * 16),
    )

    needle = QPainterPath()
    needle.moveTo(center)
    angle = 225 - 270 * 0.72
    rad = math.radians(angle)
    needle.lineTo(
        center.x() + (radius - 10 * scale) * math.cos(rad),
        center.y() - (radius - 10 * scale) * math.sin(rad),
    )
    needle_pen = QPen(
        QColor("#FFFFFF"),
        max(1.0, 8 * scale),
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
    )
    painter.setPen(needle_pen)
    painter.drawPath(needle)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#FFFFFF"))
    painter.drawEllipse(center, 7 * scale, 7 * scale)
    painter.end()
    return image


def to_png_file(image: QImage, path: Path) -> Path:
    if not image.save(str(path), "PNG"):
        raise RuntimeError(f"could not save {path}")
    return path


def main() -> int:
    import tempfile

    from PIL import Image

    QApplication([])
    with tempfile.TemporaryDirectory() as tmp:
        png = to_png_file(render(256), Path(tmp) / "icon.png")
        base = Image.open(png).convert("RGBA")
        base.save(TARGET, format="ICO", sizes=[(size, size) for size in SIZES])
    print(f"wrote {TARGET} ({', '.join(str(size) for size in SIZES)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())