"""出 WaveScope 八种波形的浅色 / 深色对照图（docs/images/wave-widgets-*.png）。"""
import os
import sys

from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QLabel, QVBoxLayout, QWidget

from pulsewidgets import Theme, WaveScope, setTheme
from pulsewidgets.widgets.industrial.base import subTextColor, textColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WAVES = [
    ('正弦 SIN', 'sin', {'frequency': 3.0}),
    ('方波 SQR', 'square', {'frequency': 4.0, 'duty': 0.5}),
    ('三角 TRI', 'tri', {'frequency': 3.0}),
    ('锯齿 SAW', 'saw', {'frequency': 3.0}),
    ('脉冲 PUL', 'pulse', {'frequency': 2.0, 'duty': 0.12}),
    ('心电 ECG', 'ecg', {'frequency': 1.2}),
    ('扫频 CHR', 'chirp', {'frequency': 4.0}),
    ('噪声 NSE', 'noise', {'frequency': 4.0}),
]


def title(text, color, size=None, weight='600'):
    label = QLabel(text)
    style = f'font-weight: {weight}; color: {color};'
    if size:
        style += f' font-size: {size}px;'
    label.setStyleSheet(style)
    return label


def buildPage():
    page = QWidget()
    page.setFixedWidth(1000)
    outer = QVBoxLayout(page)
    outer.setContentsMargins(18, 16, 18, 16)
    outer.setSpacing(10)

    outer.addWidget(title('WaveScope：一屏八种波形，自己决定看哪一段', textColor().name()))

    grid = QGridLayout()
    grid.setHorizontalSpacing(12)
    grid.setVerticalSpacing(10)
    for index, (name, kind, kwargs) in enumerate(WAVES):
        cell = QWidget()
        layout = QVBoxLayout(cell)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(title(name, subTextColor().name(), 11))
        scope = WaveScope(kind=kind, **kwargs)
        scope.setFixedSize(228, 108)
        layout.addWidget(scope)
        grid.addWidget(cell, index // 4, index % 4)
    outer.addLayout(grid)

    return page


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    assert app is not None
    outputs = []
    for theme in (Theme.LIGHT, Theme.DARK):
        setTheme(theme)
        page = buildPage()
        bg = '#f3f3f3' if theme == Theme.LIGHT else '#202020'
        holder = QFrame()
        holder.setStyleSheet(f'QFrame {{ background: {bg}; }}')
        lay = QVBoxLayout(holder)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(page)
        holder.adjustSize()
        holder.resize(page.width(), page.sizeHint().height())
        pix = QPixmap(holder.size())
        holder.render(pix)
        name = 'wave-widgets-light.png' if theme == Theme.LIGHT else 'wave-widgets-dark.png'
        path = os.path.join(ROOT, 'docs', 'images', name)
        pix.save(path)
        outputs.append((path, pix.width(), pix.height()))

    for path, w, h in outputs:
        print(f'{path} {w} x {h}')


if __name__ == '__main__':
    main()
