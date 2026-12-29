"""命名矢量图标 —— 本包对 ``pulseui.PulseIcon`` 的 MIT 替身。

pulseui 打包了一套 SVG 图标并用枚举名引用（``icon='PLAY'``）。本包不带资源文件，
改为在运行时用 ``QPainter`` 画：名字一样、颜色跟随主题 ``text`` token。

>>> from pulsewidgets import icon
>>> button.setIcon(icon("PLAY"))
>>> iconNames()[:4]
['add', 'bell', 'camera', 'check']

未知名字返回空 ``QIcon``（不会抛异常），先用 :func:`iconNames` 核对。
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

from .theme.manager import ThemeManager

_CACHE: dict[tuple, QIcon] = {}


def _tint(color: str | QColor | None = None) -> QColor:
    if color is None:
        return QColor(ThemeManager.instance().tokens.palette.text)
    return QColor(color) if not isinstance(color, QColor) else color


def _pen(color: QColor, width: float = 1.7) -> QPen:
    pen = QPen(color)
    pen.setWidthF(width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


# ---------------------------------------------------------------- 各图标
def _draw_play(p: QPainter, r: QRectF, c: QColor) -> None:
    path = QPainterPath()
    path.moveTo(r.left() + r.width() * 0.18, r.top() + r.height() * 0.06)
    path.lineTo(r.right() - r.width() * 0.06, r.center().y())
    path.lineTo(r.left() + r.width() * 0.18, r.bottom() - r.height() * 0.06)
    path.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    p.drawPath(path)


def _draw_pause(p: QPainter, r: QRectF, c: QColor) -> None:
    bar = r.width() * 0.22
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    p.drawRoundedRect(QRectF(r.left() + r.width() * 0.16, r.top(), bar, r.height()), 2, 2)
    p.drawRoundedRect(
        QRectF(r.right() - r.width() * 0.16 - bar, r.top(), bar, r.height()), 2, 2)


def _draw_stop(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    p.drawRoundedRect(r.adjusted(r.width() * 0.08, r.height() * 0.08,
                                -r.width() * 0.08, -r.height() * 0.08), 3, 3)


def _draw_refresh(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(r, 40 * 16, 280 * 16)
    tip = QRectF(r.right() - r.width() * 0.30, r.top(), r.width() * 0.30, r.height() * 0.30)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    path = QPainterPath()
    path.moveTo(tip.left(), tip.top())
    path.lineTo(tip.right(), tip.center().y())
    path.lineTo(tip.left(), tip.bottom())
    path.closeSubpath()
    p.drawPath(path)


def _draw_search(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(r.adjusted(0, 0, -r.width() * 0.34, -r.height() * 0.34))
    p.drawLine(QPointF(r.left() + r.width() * 0.62, r.top() + r.height() * 0.62),
               QPointF(r.right(), r.bottom()))


def _draw_save(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    mid = r.center().x()
    p.drawLine(QPointF(mid, r.top()), QPointF(mid, r.top() + r.height() * 0.62))
    path = QPainterPath()
    path.moveTo(mid - r.width() * 0.20, r.top() + r.height() * 0.46)
    path.lineTo(mid, r.top() + r.height() * 0.68)
    path.lineTo(mid + r.width() * 0.20, r.top() + r.height() * 0.46)
    path.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    p.drawPath(path)
    p.setPen(_pen(c))
    p.drawLine(QPointF(r.left() + r.width() * 0.10, r.bottom()),
               QPointF(r.right() - r.width() * 0.10, r.bottom()))


def _draw_heart(p: QPainter, r: QRectF, c: QColor) -> None:
    path = QPainterPath()
    top = r.top() + r.height() * 0.28
    path.moveTo(r.center().x(), r.bottom())
    path.cubicTo(QPointF(r.left() - r.width() * 0.04, top + r.height() * 0.18),
                 QPointF(r.left() + r.width() * 0.10, r.top() - r.height() * 0.05),
                 QPointF(r.center().x(), top))
    path.cubicTo(QPointF(r.right() - r.width() * 0.10, r.top() - r.height() * 0.05),
                 QPointF(r.right() + r.width() * 0.04, top + r.height() * 0.18),
                 QPointF(r.center().x(), r.bottom()))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    p.drawPath(path)


def _draw_home(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    roof = r.top() + r.height() * 0.42
    p.drawLine(QPointF(r.left(), roof), QPointF(r.center().x(), r.top()))
    p.drawLine(QPointF(r.center().x(), r.top()), QPointF(r.right(), roof))
    p.drawLine(QPointF(r.left() + r.width() * 0.10, roof),
               QPointF(r.left() + r.width() * 0.10, r.bottom()))
    p.drawLine(QPointF(r.right() - r.width() * 0.10, roof),
               QPointF(r.right() - r.width() * 0.10, r.bottom()))
    p.drawLine(QPointF(r.left() + r.width() * 0.10, r.bottom()),
               QPointF(r.right() - r.width() * 0.10, r.bottom()))


def _draw_settings(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(r.adjusted(r.width() * 0.24, r.height() * 0.24,
                             -r.width() * 0.24, -r.height() * 0.24))
    for i in range(6):
        angle = math.radians(30 + i * 60)
        outer = QPointF(r.center().x() + math.cos(angle) * r.width() * 0.50,
                        r.center().y() + math.sin(angle) * r.height() * 0.50)
        inner = QPointF(r.center().x() + math.cos(angle) * r.width() * 0.34,
                        r.center().y() + math.sin(angle) * r.height() * 0.34)
        p.drawLine(inner, outer)


def _draw_camera(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    body = r.adjusted(0, r.height() * 0.20, 0, 0)
    p.drawRoundedRect(body, 3, 3)
    p.drawLine(QPointF(r.left() + r.width() * 0.30, r.top() + r.height() * 0.20),
               QPointF(r.left() + r.width() * 0.40, r.top()))
    p.drawLine(QPointF(r.left() + r.width() * 0.40, r.top()),
               QPointF(r.left() + r.width() * 0.58, r.top()))
    p.drawEllipse(QRectF(body.center().x() - body.width() * 0.17,
                         body.center().y() - body.height() * 0.17,
                         body.width() * 0.34, body.height() * 0.34))


def _draw_power(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(r, -60 * 16, 300 * 16)
    p.drawLine(QPointF(r.center().x(), r.top()),
               QPointF(r.center().x(), r.center().y() + r.height() * 0.08))


def _draw_bell(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    path = QPainterPath()
    path.moveTo(r.left(), r.top() + r.height() * 0.70)
    path.cubicTo(QPointF(r.left(), r.top() + r.height() * 0.20),
                 QPointF(r.center().x(), r.top()),
                 QPointF(r.center().x(), r.top()))
    path.cubicTo(QPointF(r.center().x(), r.top()),
                 QPointF(r.right(), r.top() + r.height() * 0.20),
                 QPointF(r.right(), r.top() + r.height() * 0.70))
    p.drawPath(path)
    p.drawLine(QPointF(r.left(), r.top() + r.height() * 0.70),
               QPointF(r.right(), r.top() + r.height() * 0.70))
    p.drawLine(QPointF(r.center().x(), r.top() + r.height() * 0.86),
               QPointF(r.center().x(), r.top() + r.height() * 0.94))


def _draw_plus(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.drawLine(QPointF(r.center().x(), r.top()), QPointF(r.center().x(), r.bottom()))
    p.drawLine(QPointF(r.left(), r.center().y()), QPointF(r.right(), r.center().y()))


def _draw_close(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.drawLine(QPointF(r.left(), r.top()), QPointF(r.right(), r.bottom()))
    p.drawLine(QPointF(r.right(), r.top()), QPointF(r.left(), r.bottom()))


def _draw_check(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.drawLine(QPointF(r.left() + r.width() * 0.08, r.center().y()),
               QPointF(r.left() + r.width() * 0.36, r.bottom() - r.height() * 0.10))
    p.drawLine(QPointF(r.left() + r.width() * 0.36, r.bottom() - r.height() * 0.10),
               QPointF(r.right() - r.width() * 0.06, r.top() + r.height() * 0.14))


def _draw_sync(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(r, 10 * 16, 150 * 16)     # 上弧：左 → 右
    p.drawArc(r, 190 * 16, 150 * 16)   # 下弧：右 → 左
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    for cx, cy, direction in ((r.right(), r.top() + r.height() * 0.30, -1),
                              (r.left(), r.bottom() - r.height() * 0.30, 1)):
        tip = QPainterPath()
        tip.moveTo(QPointF(cx, cy - r.height() * 0.13 * direction))
        tip.lineTo(QPointF(cx + r.width() * 0.16 * direction, cy))
        tip.lineTo(QPointF(cx, cy + r.height() * 0.13 * direction))
        tip.closeSubpath()
        p.drawPath(tip)


def _draw_edit(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    path = QPainterPath()
    path.moveTo(r.left() + r.width() * 0.10, r.bottom() - r.height() * 0.10)
    path.lineTo(r.left() + r.width() * 0.22, r.bottom() - r.height() * 0.10)
    path.lineTo(r.right() - r.width() * 0.06, r.top() + r.height() * 0.22)
    path.lineTo(r.right() - r.width() * 0.22, r.top() + r.height() * 0.06)
    p.drawPath(path)
    p.drawLine(QPointF(r.left() + r.width() * 0.10, r.bottom() - r.height() * 0.10),
               QPointF(r.left() + r.width() * 0.10, r.bottom()))


def _draw_delete(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(QPointF(r.left(), r.top() + r.height() * 0.22),
               QPointF(r.right(), r.top() + r.height() * 0.22))
    p.drawLine(QPointF(r.left() + r.width() * 0.32, r.top() + r.height() * 0.22),
               QPointF(r.left() + r.width() * 0.32, r.top() + r.height() * 0.10))
    p.drawLine(QPointF(r.left() + r.width() * 0.32, r.top() + r.height() * 0.10),
               QPointF(r.right() - r.width() * 0.32, r.top() + r.height() * 0.10))
    p.drawLine(QPointF(r.right() - r.width() * 0.32, r.top() + r.height() * 0.10),
               QPointF(r.right() - r.width() * 0.32, r.top() + r.height() * 0.22))
    body = QPainterPath()
    body.moveTo(r.left() + r.width() * 0.16, r.top() + r.height() * 0.22)
    body.lineTo(r.left() + r.width() * 0.24, r.bottom())
    body.lineTo(r.right() - r.width() * 0.24, r.bottom())
    body.lineTo(r.right() - r.width() * 0.16, r.top() + r.height() * 0.22)
    p.drawPath(body)
    p.drawLine(QPointF(r.center().x(), r.top() + r.height() * 0.32),
               QPointF(r.center().x(), r.bottom() - r.height() * 0.08))


def _draw_folder(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    path = QPainterPath()
    path.moveTo(r.left(), r.top() + r.height() * 0.26)
    path.lineTo(r.left() + r.width() * 0.38, r.top() + r.height() * 0.26)
    path.lineTo(r.left() + r.width() * 0.50, r.top() + r.height() * 0.40)
    path.lineTo(r.right(), r.top() + r.height() * 0.40)
    path.lineTo(r.right(), r.bottom())
    path.lineTo(r.left(), r.bottom())
    path.closeSubpath()
    p.drawPath(path)


def _draw_chart(p: QPainter, r: QRectF, c: QColor) -> None:
    p.setPen(_pen(c))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(QPointF(r.left(), r.bottom()), QPointF(r.right(), r.bottom()))
    p.drawLine(QPointF(r.left(), r.top()), QPointF(r.left(), r.bottom()))
    heights = (0.55, 0.30, 0.75, 0.45)
    step = r.width() / (len(heights) * 2)
    x = r.left() + step * 0.6
    for share in heights:
        top = r.bottom() - r.height() * share
        p.drawLine(QPointF(x, r.bottom()), QPointF(x, top))
        p.drawLine(QPointF(x, top), QPointF(x + step * 0.8, top))
        x += step * 2


_DRAWERS = {
    "play": _draw_play,
    "pause": _draw_pause,
    "stop": _draw_stop,
    "sync": _draw_sync,
    "refresh": _draw_refresh,
    "search": _draw_search,
    "save": _draw_save,
    "heart": _draw_heart,
    "home": _draw_home,
    "settings": _draw_settings,
    "camera": _draw_camera,
    "power": _draw_power,
    "bell": _draw_bell,
    "edit": _draw_edit,
    "delete": _draw_delete,
    "trash": _draw_delete,
    "folder": _draw_folder,
    "chart": _draw_chart,
    "add": _draw_plus,
    "plus": _draw_plus,
    "close": _draw_close,
    "check": _draw_check,
    "ok": _draw_check,
}


def iconNames() -> list[str]:
    """可用图标名（小写）。"""
    return sorted(_DRAWERS)


def icon(name: str, size: int = 20, color: str | QColor | None = None) -> QIcon:
    """按名字取矢量图标，颜色默认跟随主题文本色。"""
    key_name = str(name).strip().lower()
    drawer = _DRAWERS.get(key_name)
    if drawer is None:
        return QIcon()
    tint = _tint(color)
    cache_key = (key_name, int(size), tint.name())
    cached = _CACHE.get(cache_key)
    if cached is not None:
        return cached

    side = max(8, int(size))
    pixmap = QPixmap(side * 2, side * 2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.scale(2.0, 2.0)
    drawer(painter, QRectF(2.0, 2.0, side - 4.0, side - 4.0), tint)
    painter.end()
    pixmap.setDevicePixelRatio(2.0)

    result = QIcon(pixmap)
    _CACHE[cache_key] = result
    return result
