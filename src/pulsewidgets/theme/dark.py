from .series import SERIES_DARK
from .tokens import Palette, ThemeTokens

DARK = ThemeTokens(
    name="dark",
    palette=Palette(
        bg="#202020",
        surface="#242424",
        card="#2B2B2B",
        border="#14FFFFFF",
        text="#FFFFFF",
        text_secondary="#A6A6A6",
        text_disabled="#6E6E6E",
        accent="#60CDFF",
        accent_hover="#7EDBFF",
        accent_pressed="#40B7E8",
        success="#6CCB5F",
        warning="#FCE100",
        error="#FF99A4",
        grid="#3A3A3A",
        axis="#4A4A4A",
        overlay="#F22B2B2B",
        shadow="#66000000",
    ),
    series=SERIES_DARK,
)
