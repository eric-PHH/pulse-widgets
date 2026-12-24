"""Render the card / badge / pivot / slider sheet used by docs/widgets.md.

Run with the native Qt platform plugin (no QT_QPA_PLATFORM=offscreen), otherwise the
Chinese labels come out as empty boxes. Writes docs/images/cards-{light,dark}.png.
"""

from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path("src").resolve()))

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from pulsewidgets.controls import (
    Button,
    CardWidget,
    HeaderCardWidget,
    InfoBadge,
    Pivot,
    SegmentedWidget,
    SimpleCardWidget,
    Slider,
)
from pulsewidgets.theme.manager import ThemeManager

app = QApplication([])


def caption(text: str) -> QWidget:
    label = QWidget()
    return label


def build() -> QWidget:
    root = QWidget()
    root.setAttribute(Qt.WA_StyledBackground, True)
    column = QVBoxLayout(root)
    column.setContentsMargins(28, 24, 28, 24)
    column.setSpacing(18)

    cards = QHBoxLayout()
    cards.setSpacing(14)

    plain = CardWidget()
    plain.setFixedSize(210, 120)
    plain.add_widget(QLabel("CardWidget"))
    plain.add_widget(QLabel("阴影 + 边框 + 圆角"))
    cards.addWidget(plain)

    clickable = CardWidget()
    clickable.setClickEnabled(True)
    clickable.setFixedSize(210, 120)
    clickable.add_widget(QLabel("可点击卡片"))
    clickable.add_widget(QLabel("悬停浮起 · clicked 信号"))
    cards.addWidget(clickable)

    header = HeaderCardWidget("通道 2")
    header.setFixedSize(210, 120)
    header.add_widget(QLabel("标题行 + 分隔线"))
    cards.addWidget(header)

    simple = SimpleCardWidget()
    simple.setFixedSize(210, 120)
    simple.add_widget(QLabel("SimpleCardWidget"))
    simple.add_widget(QLabel("无阴影"))
    cards.addWidget(simple)
    cards.addStretch(1)
    column.addLayout(cards)

    badges = QHBoxLayout()
    badges.setSpacing(12)
    for text, level in (("3", "info"), ("12", "success"), ("!", "attension"), ("7", "error")):
        badge = InfoBadge(text, level=level)
        badge.setFixedHeight(20)
        badges.addWidget(badge)
    badges.addWidget(InfoBadge())
    host = Button("告警记录")
    badges.addWidget(host)
    InfoBadge.error(7, target=host)
    badges.addStretch(1)
    column.addLayout(badges)

    pivot = Pivot()
    for key, text in (("live", "实时监控"), ("hist", "历史批次"), ("cfg", "采集配置")):
        pivot.addItem(key, text)
    pivot.setCurrentItem("hist")
    pivot.setFixedWidth(340)
    QTest.qWait(260)
    column.addWidget(pivot)

    segment = SegmentedWidget()
    for key, text in (("d", "日"), ("w", "周"), ("m", "月"), ("y", "年")):
        segment.addItem(key, text)
    segment.setCurrentItem("w")
    segment.setFixedWidth(280)
    QTest.qWait(260)
    column.addWidget(segment)

    gain = Slider(maximum=60, value=24)
    gain.setFixedWidth(360)
    column.addWidget(gain)

    hold = Slider(maximum=100, value=68)
    hold.setFixedWidth(360)
    column.addWidget(hold)

    root.resize(760, 470)
    return root


OUT = pathlib.Path("docs/images")
OUT.mkdir(parents=True, exist_ok=True)
manager = ThemeManager.instance()
widget = build()
widget.show()
app.processEvents()

for theme in ("light", "dark"):
    manager.set_theme(theme)
    app.processEvents()
    palette = manager.tokens.palette
    widget.setAutoFillBackground(True)
    widget.setStyleSheet(f"background: {palette.bg};")
    app.setStyleSheet(f"QLabel {{ color: {palette.text}; background: transparent; }}")
    app.processEvents()
    pixmap = widget.grab()
    path = OUT / f"cards-{theme}.png"
    pixmap.save(str(path))
    print("saved", path, pixmap.size())
