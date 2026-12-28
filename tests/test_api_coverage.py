"""Coverage against ``pulseui`` must not regress, and every promised name must
be importable from the *package root* — that is what "swap the package name"
actually means for a downstream project."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import pulsewidgets

ROOT = Path(__file__).parents[1]


def load(name: str) -> dict:
    return json.loads((ROOT / "compat" / name).read_text(encoding="utf-8"))


def test_every_promised_name_imports_from_the_root():
    table = load("target_api.json")
    promised = [*table.get("functions", []), *table.get("classes", {}), *table.get("enums", {})]
    missing = [name for name in promised if not hasattr(pulsewidgets, name)]
    assert missing == [], f"not on the package root: {missing}"


def test_coverage_does_not_regress():
    import sys

    sys.path.insert(0, str(ROOT))
    from tools.api_coverage import flatten, measure  # noqa: E402

    result = flatten(measure(load("pulseui_surface.json")))
    baseline = load("coverage_baseline.json")
    for key in (
        "root_names_covered",
        "root_classes_covered",
        "root_functions_covered",
        "methods_covered",
    ):
        assert result[key] >= baseline[key], f"{key}: {result[key]} < {baseline[key]}"


def test_surface_copy_matches_the_sibling_snapshot():
    sibling = ROOT.parent / "docs" / "api_snapshot.json"
    if not sibling.exists():
        pytest.skip("pulseui api snapshot not next to this repository")
    assert json.loads(sibling.read_text(encoding="utf-8")) == load("pulseui_surface.json"), (
        "compat/pulseui_surface.json is stale — run: python tools/api_coverage.py "
        "--sync ../docs/api_snapshot.json"
    )
