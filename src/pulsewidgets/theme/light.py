from .series import SERIES_LIGHT
from .tokens import Palette, ThemeTokens

LIGHT = ThemeTokens(
    name="light",
    palette=Palette(
        bg="#F3F3F3",
        surface="#FAFAFA",
        card="#FFFFFF",
        border="#14000000",
        text="#1A1A1A",
        text_secondary="#5C5C5C",
        text_disabled="#9E9E9E",
        accent="#0078D4",
        accent_hover="#106EBE",
        accent_pressed="#005A9E",
        success="#0F7B0F",
        warning="#9D5D00",
        error="#C42B1C",
        grid="#E5E5E5",
        axis="#C7C7C7",
        overlay="#F2FFFFFF",
        shadow="#26000000",
    ),
    series=SERIES_LIGHT,
)
