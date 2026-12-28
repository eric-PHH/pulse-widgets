"""``tokens.json`` is the single source of truth for colour, radius, spacing,
type and motion — and the semantic colours must stay on pulseui's values."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from pulsewidgets.theme import DARK, LIGHT, spec

DATA = json.loads(
    (Path(__file__).parents[1] / "src" / "pulsewidgets" / "theme" / "tokens.json").read_text(
        encoding="utf-8"
    )
)


def test_palette_matches_the_json():
    for name, tokens in (("light", LIGHT), ("dark", DARK)):
        assert asdict(tokens.palette) == DATA["themes"][name]["palette"], name


def test_series_matches_the_json():
    assert list(LIGHT.series) == DATA["themes"]["light"]["series"]
    assert list(DARK.series) == DATA["themes"]["dark"]["series"]


def test_shape_typography_and_motion_match_the_json():
    assert asdict(spec.shape()) == DATA["shape"]
    assert list(spec.typography().family) == DATA["typography"]["family"]
    for role in ("display", "title", "body", "caption", "value"):
        assert getattr(spec.typography(), role).size == DATA["typography"][role]["size"]
        assert getattr(spec.typography(), role).weight == DATA["typography"][role]["weight"]
    assert asdict(spec.motion()) == DATA["motion"]


def test_semantic_colours_agree_with_pulseui():
    # pulseui/theme/color.py :: PulseSystemColor — (light, dark)
    for key in ("success", "warning", "error"):
        light, dark = DATA["cross_lib"][key]
        assert getattr(LIGHT.palette, key).lower() == light.lower(), key
        assert getattr(DARK.palette, key).lower() == dark.lower(), key


def test_themes_are_built_from_the_file_not_from_hardcoded_numbers():
    assert spec.theme("light").palette == LIGHT.palette
    assert spec.theme("light").series == LIGHT.series
    assert spec.theme("dark").palette == DARK.palette
