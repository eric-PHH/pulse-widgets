"""出 Pulse 母题控件的浅色 / 深色对照图（docs/images/pulse-widgets-*.png）。"""
import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from pulsewidgets import PulseBeacon, PulseMark, PulseRing, PulseTrain, Theme, setTheme
from pulsewidgets.widgets.industrial.base import textColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def section(title):
    label = QLabel(title)
    label.setStyleSheet(f'font-weight: 600; color: {textColor().name()};')
    return label


def buildPage():
    page = QWidget()
    page.setFixedWidth(1000)
    outer = QVBoxLayout(page)
    outer.setContentsMargins(18, 16, 18, 16)
    outer.setSpacing(12)

    outer.addWidget(section('Pulse 母题：脉动环 / 信标 / 触发脉冲串 / 品牌标记'))

    row = QHBoxLayout()
    row.setSpacing(26)

    ring = PulseRing(62, 0, 100, unit='%', text='采集进度')
    ring.setFixedSize(168, 168)
    row.addWidget(ring)

    busy = PulseRing(None, 0, 100, text='连接中')
    busy.setFixedSize(132, 132)
    row.addWidget(busy, 0, Qt.AlignVCenter)

    column = QVBoxLayout()
    column.setSpacing(14)
    beacon = PulseBeacon('采集站 01 在线', 'run', period=1500)
    beacon.setFixedSize(230, 44)
    column.addWidget(beacon)
    beacon2 = PulseBeacon('CH3 链路丢失', 'error', period=900)
    beacon2.setFixedSize(230, 44)
    column.addWidget(beacon2)
    mark = PulseMark('pulse', size=24, tagline='Pulse Widgets · 自绘 · 零依赖')
    mark.setFixedSize(300, 74)
    column.addWidget(mark)
    column.addStretch(1)
    row.addLayout(column, 1)
    outer.addLayout(row)

    outer.addWidget(section('触发脉冲串（周期 / 占空 / 触发打点，右侧永远是"现在"）'))
    train = PulseTrain(period=0.4, duty=0.35, cycles=5)
    train.setFixedSize(960, 104)
    train.trigger()
    outer.addWidget(train)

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
        name = 'pulse-widgets-light.png' if theme == Theme.LIGHT else 'pulse-widgets-dark.png'
        path = os.path.join(ROOT, 'docs', 'images', name)
        pix.save(path)
        outputs.append((path, pix.width(), pix.height()))

    for path, w, h in outputs:
        print(f'{path} {w} x {h}')


if __name__ == '__main__':
    main()

