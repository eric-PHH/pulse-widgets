from pulsewidgets.theme.dark import DARK
from pulsewidgets.theme.light import LIGHT
from pulsewidgets.theme.manager import ThemeManager


def _rgb(value: str) -> tuple[float, float, float]:
    hex_value = value.lstrip("#")
    if len(hex_value) == 8:
        hex_value = hex_value[2:]
    return tuple(int(hex_value[i : i + 2], 16) / 255 for i in (0, 2, 4))


def _luminance(value: str) -> float:
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = _rgb(value)
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_light_dark_are_distinct():
    assert LIGHT.name == "light" and DARK.name == "dark"
    assert LIGHT.palette.text != DARK.palette.text
    assert len(LIGHT.series) == 8 and len(DARK.series) == 8


def test_text_contrast_meets_wcag_aa():
    for tokens in (LIGHT, DARK):
        assert contrast(tokens.palette.text, tokens.palette.card) >= 4.5
        assert contrast(tokens.palette.text_secondary, tokens.palette.card) >= 4.5


def test_manager_toggle_and_accent():
    manager = ThemeManager.instance()
    manager.set_theme("light")
    assert manager.tokens.name == "light"
    manager.toggle()
    assert manager.tokens.name == "dark"
    manager.set_accent("#FF6600")
    assert manager.tokens.palette.accent == "#ff6600"
    manager.set_accent(None)
    assert manager.tokens.palette.accent == DARK.palette.accent
    manager.set_theme("light")
