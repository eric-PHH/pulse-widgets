"""Design tokens loaded from ``tokens.json``.

One file, one truth: palette, series, radius, spacing, type and motion are read
here and turned into the frozen dataclasses of :mod:`pulsewidgets.theme.tokens`.
Edit ``tokens.json`` — never the numbers in this module.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .tokens import FontSpec, Motion, Palette, Shape, ThemeTokens, Typography

DATA_PATH = Path(__file__).with_name("tokens.json")
DATA: dict = json.loads(DATA_PATH.read_text(encoding="utf-8"))


def _font(spec: dict) -> FontSpec:
    return FontSpec(size=int(spec["size"]), weight=int(spec["weight"]))


@lru_cache(maxsize=1)
def typography() -> Typography:
    spec = DATA["typography"]
    return Typography(
        family=tuple(spec["family"]),
        display=_font(spec["display"]),
        title=_font(spec["title"]),
        body=_font(spec["body"]),
        caption=_font(spec["caption"]),
        value=_font(spec["value"]),
    )


@lru_cache(maxsize=1)
def motion() -> Motion:
    return Motion(**DATA["motion"])


@lru_cache(maxsize=1)
def shape() -> Shape:
    return Shape(**DATA["shape"])


def series(name: str) -> tuple[str, ...]:
    return tuple(DATA["themes"][name]["series"])


def palette(name: str) -> Palette:
    values = DATA["themes"][name]["palette"]
    missing = set(Palette.__dataclass_fields__) - set(values)
    if missing:
        raise KeyError(f"tokens.json theme {name!r} misses palette entries: {sorted(missing)}")
    return Palette(**values)


def theme(name: str) -> ThemeTokens:
    if name not in DATA["themes"]:
        raise KeyError(f"unknown theme {name!r}; tokens.json has {sorted(DATA['themes'])}")
    return ThemeTokens(
        name=name,
        palette=palette(name),
        series=series(name),
        typography=typography(),
        motion=motion(),
        shape=shape(),
    )
