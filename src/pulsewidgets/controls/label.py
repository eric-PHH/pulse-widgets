"""Label 控件族：BodyLabel / CaptionLabel / StrongBodyLabel / SubtitleLabel / TitleLabel。

和 ``pulseui.widgets.basic.label`` 同名同用法（``BodyLabel(text, parent)``），换包名即可平替。
字号取主题 ``typography`` 的 role，主题切换时自动重设，不用手写 font。
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget
from shiboken6 import isValid

from ..core.paint import font_for
from ..theme.manager import ThemeManager


class _LabelBase(QLabel):
    """所有 Label 的共同行为：跟主题字体与文字色走。"""

    role = "body"
    secondary = False
    weight = 0                     # 0 = 用 role 自带字重

    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._apply_theme()
        ThemeManager.instance().themeChanged.connect(self._apply_theme)

    def _apply_theme(self, tokens=None) -> None:
        if not isValid(self):
            return
        tokens = tokens or ThemeManager.instance().tokens
        spec = getattr(tokens.typography, self.role, tokens.typography.body)
        weight = self.weight or spec.weight
        self.setFont(font_for(tokens, type(spec)(size=spec.size, weight=weight)))
        palette = self.palette()
        color = tokens.palette.text_secondary if self.secondary else tokens.palette.text
        palette.setColor(QPalette.ColorRole.WindowText, QColor(color))
        self.setPalette(palette)

    def setText(self, text: str) -> None:  # noqa: N802 - Qt 原生名，保留
        super().setText(text)


class BodyLabel(_LabelBase):
    """正文：14 px，主题主文字色。"""

    role = "body"


class StrongBodyLabel(_LabelBase):
    """加粗正文：14 px / 600。"""

    role = "body"
    weight = 600


class CaptionLabel(_LabelBase):
    """说明文字：12 px，次要文字色。"""

    role = "caption"
    secondary = True


class SubtitleLabel(_LabelBase):
    """小标题：16 px / 600。"""

    role = "body"
    weight = 600

    def _apply_theme(self, tokens=None) -> None:
        if not isValid(self):
            return
        tokens = tokens or ThemeManager.instance().tokens
        base = tokens.typography.body
        self.setFont(font_for(tokens, type(base)(size=16, weight=600)))
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.WindowText, QColor(tokens.palette.text))
        self.setPalette(palette)


class TitleLabel(_LabelBase):
    """标题：20 px / 600。"""

    role = "title"


class LargeTitleLabel(_LabelBase):
    """大标题：28 px / 600。"""

    role = "display"


def label_font(tokens, role: str = "body") -> QFont:
    """取某个 role 的主题字体（壳 / 蓝图内部用）。"""
    spec = getattr(tokens.typography, role, tokens.typography.body)
    return font_for(tokens, spec)
