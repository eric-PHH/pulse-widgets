"""QSS helpers for the gallery shell.

Widgets paint themselves with QPainter, so QSS is only used for the plain Qt
chrome around them: sidebar, list, buttons, checkboxes and sliders.
"""

from __future__ import annotations

from PySide6.QtGui import QColor

from ..theme.tokens import ThemeTokens


def rgba(color: str, alpha: int) -> str:
    """``#RRGGBB`` plus an opacity byte as a QSS ``rgba()`` literal."""
    value = QColor(color)
    return f"rgba({value.red()}, {value.green()}, {value.blue()}, {alpha})"


def shell_qss(tokens: ThemeTokens) -> str:
    p = tokens.palette
    radius = int(tokens.shape.radius_control)
    card_radius = int(tokens.shape.radius_card)
    return f"""
    QWidget#shell {{ background: {p.bg}; }}
    QFrame#sidebar {{
        background: {p.surface};
        border-right: 1px solid {p.border};
    }}
    QLabel#brand {{ color: {p.text}; font-size: 16px; font-weight: 600; }}
    QLabel#brandMeta {{ color: {p.text_secondary}; font-size: 11px; }}
    QLabel#pageTitle {{ color: {p.text}; font-size: 22px; font-weight: 600; }}
    QLabel#pageSubtitle {{ color: {p.text_secondary}; font-size: 12px; }}
    QLabel#sectionTitle {{ color: {p.text}; font-size: 13px; font-weight: 600; }}
    QLabel#hint {{ color: {p.text_secondary}; font-size: 11px; }}
    QLabel#metric {{ color: {p.text}; font-size: 13px; }}

    QListWidget#nav {{
        background: transparent;
        border: none;
        outline: none;
        color: {p.text};
        font-size: 13px;
    }}
    QListWidget#nav::item {{
        padding: 9px 12px;
        border-radius: {radius + 2}px;
        margin: 1px 8px;
        color: {p.text};
    }}
    QListWidget#nav::item:hover {{ background: {rgba(p.card, 160)}; }}
    QListWidget#nav::item:selected {{
        background: {rgba(p.accent, 34)};
        color: {p.accent};
        font-weight: 600;
    }}

    QPushButton {{
        background: {p.surface};
        color: {p.text};
        border: 1px solid {p.border};
        border-radius: {radius + 2}px;
        padding: 5px 14px;
        font-size: 12px;
    }}
    QPushButton:hover {{ border-color: {p.accent}; color: {p.accent}; }}
    QPushButton:pressed {{ background: {rgba(p.accent, 24)}; }}
    QPushButton:checked {{
        background: {rgba(p.accent, 30)};
        border-color: {p.accent};
        color: {p.accent};
        font-weight: 600;
    }}
    QPushButton#accentSwatch {{
        border-radius: 9px;
        padding: 0px;
        min-width: 18px; max-width: 18px;
        min-height: 18px; max-height: 18px;
    }}

    QCheckBox {{ color: {p.text_secondary}; font-size: 12px; spacing: 7px; }}
    QCheckBox::indicator {{
        width: 15px; height: 15px;
        border: 1px solid {p.text_disabled};
        border-radius: 4px;
        background: {p.card};
    }}
    QCheckBox::indicator:checked {{
        background: {p.accent};
        border-color: {p.accent};
    }}

    QComboBox {{
        background: {p.surface};
        color: {p.text};
        border: 1px solid {p.border};
        border-radius: {radius + 2}px;
        padding: 4px 10px;
        font-size: 12px;
        min-width: 74px;
    }}
    QComboBox:hover {{ border-color: {p.accent}; }}
    QComboBox QAbstractItemView {{
        background: {p.card};
        color: {p.text};
        border: 1px solid {p.border};
        selection-background-color: {rgba(p.accent, 40)};
        selection-color: {p.text};
        outline: none;
    }}

    QSlider::groove:horizontal {{
        height: 4px;
        background: {rgba(p.text_disabled, 70)};
        border-radius: 2px;
    }}
    QSlider::sub-page:horizontal {{
        height: 4px;
        background: {p.accent};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        width: 14px; height: 14px;
        margin: -6px 0;
        border-radius: 7px;
        background: {p.card};
        border: 2px solid {p.accent};
    }}

    QPlainTextEdit#snippet {{
        background: {rgba(p.surface, 200)};
        color: {p.text};
        border: 1px solid {p.border};
        border-radius: {card_radius}px;
        padding: 10px 12px;
        font-family: "Cascadia Mono", "Consolas", monospace;
        font-size: 11px;
        selection-background-color: {rgba(p.accent, 60)};
    }}
    QScrollArea {{ background: transparent; border: none; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{
        background: transparent; width: 10px; margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {rgba(p.text_disabled, 90)};
        border-radius: 5px; min-height: 28px;
    }}
    QScrollBar::handle:vertical:hover {{ background: {rgba(p.text_secondary, 140)}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
    """


def code_qss(tokens: ThemeTokens) -> str:
    """Monospace QSS for the snippet panes."""
    p = tokens.palette
    return f"""
    QPlainTextEdit {{
        background: {rgba(p.surface, 210)};
        color: {p.text};
        border: 1px solid {p.border};
        border-radius: {int(tokens.shape.radius_card)}px;
        padding: 10px 12px;
        font-family: "Cascadia Mono", "Consolas", monospace;
        font-size: 11px;
    }}
    """