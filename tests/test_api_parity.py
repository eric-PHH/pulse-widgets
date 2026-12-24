"""The compat surface promised in ``compat/target_api.json`` must stay available."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parents[1]


def target() -> dict:
    return json.loads((ROOT / "compat" / "target_api.json").read_text(encoding="utf-8"))


def resolve(name: str):
    import pulsewidgets
    import pulsewidgets.compat as compat

    for module in (compat, pulsewidgets):
        if hasattr(module, name):
            return getattr(module, name)
    raise LookupError(name)


def test_every_promised_name_exists():
    problems = []
    table = target()
    for name in table.get("functions", []):
        try:
            assert callable(resolve(name))
        except (LookupError, AssertionError):
            problems.append(name)
    for name in table.get("classes", {}):
        try:
            resolve(name)
        except LookupError:
            problems.append(name)
    assert problems == []


def test_every_promised_method_exists():
    problems = []
    table = target()
    for name, methods in table.get("classes", {}).items():
        cls = resolve(name)
        for method in methods:
            if not callable(getattr(cls, method, None)):
                problems.append(f"{name}.{method}")
    assert problems == []


def test_theme_enum_members():
    table = target()
    for name, members in table.get("enums", {}).items():
        enum = resolve(name)
        for member in members:
            assert hasattr(enum, member), f"{name}.{member}"


def test_cli_reports_no_gap():
    import sys

    sys.path.insert(0, str(ROOT))
    from tools.api_parity import check_target

    assert check_target(target()) == []
