from __future__ import annotations

import contextlib

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

from ..core.paint import font_for, paint_card
from ..core.scheduler import RepaintScheduler
from ..theme.manager import ThemeManager
from ..theme.tokens import FontSpec


class ChartWidget(QWidget):
    def __init__(self, parent=None, framed: bool = True) -> None:
        super().__init__(parent)
        self._framed = framed
        self._bg_cache: QPixmap | None = None
        self._bg_key: tuple | None = None
        self._hover_pos: QPointF | None = None
        self._theme_manager = ThemeManager.instance()
        self._theme_manager.themeChanged.connect(self._on_theme_changed)
        self.setMouseTracking(True)
        RepaintScheduler.instance().register(self)

    @property
    def tokens(self):
        return self._theme_manager.tokens

    def font(self, spec: FontSpec):
        return font_for(self.tokens, spec)

    def request_repaint(self) -> None:
        RepaintScheduler.instance().mark_dirty(self)

    def _on_theme_changed(self, tokens) -> None:
        self._bg_cache = None
        self._bg_key = None
        self.request_repaint()

    def card_rect(self) -> QRectF:
        if not self._framed:
            return QRectF(self.rect())
        return QRectF(self.rect()).adjusted(2, 2, -2, -8)

    def content_rect(self) -> QRectF:
        pad = 12.0 if self._framed else 4.0
        return self.card_rect().adjusted(pad, pad, -pad, -pad)

    def _background(self) -> QPixmap | None:
        if not self._framed or self.width() <= 0 or self.height() <= 0:
            return None
        ratio = self.devicePixelRatioF()
        key = (
            self.width(),
            self.height(),
            round(ratio, 3),
            self.tokens.name,
            self.tokens.palette.accent,
        )
        if self._bg_cache is not None and self._bg_key == key:
            return self._bg_cache
        pixmap = QPixmap(max(1, int(self.width() * ratio)), max(1, int(self.height() * ratio)))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        paint_card(painter, self.card_rect(), self.tokens)
        painter.end()
        self._bg_cache = pixmap
        self._bg_key = key
        return pixmap

    def paintEvent(self, event) -> None:  # noqa: N802
        if self.width() <= 0 or self.height() <= 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._framed:
            pixmap = self._background()
            if pixmap is not None:
                painter.drawPixmap(0, 0, pixmap)
            painter.setClipRect(self.card_rect())
        self.paint_content(painter, self.content_rect())
        self.paint_overlay(painter)

    def paint_content(self, painter: QPainter, rect: QRectF) -> None:
        raise NotImplementedError

    def paint_overlay(self, painter: QPainter) -> None:
        pass

    def render_to_image(self, width: int, height: int, dpr: float = 1.0) -> QImage:
        previous = self.size()
        self.resize(int(width), int(height))
        image = QImage(
            max(1, int(width * dpr)),
            max(1, int(height * dpr)),
            QImage.Format.Format_ARGB32_Premultiplied,
        )
        image.setDevicePixelRatio(dpr)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._framed:
            paint_card(painter, self.card_rect(), self.tokens)
            painter.setClipRect(self.card_rect())
        self.paint_content(painter, self.content_rect())
        self.paint_overlay(painter)
        painter.end()
        self.resize(previous)
        return image

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        self._hover_pos = event.position()
        self.request_repaint()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hover_pos = None
        self.request_repaint()
        super().leaveEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        with contextlib.suppress(RuntimeError, TypeError):
            self._theme_manager.themeChanged.disconnect(self._on_theme_changed)
        RepaintScheduler.instance().unregister(self)
        super().closeEvent(event)

    def __del__(self) -> None:
        with contextlib.suppress(Exception):
            RepaintScheduler.instance().unregister(self)
