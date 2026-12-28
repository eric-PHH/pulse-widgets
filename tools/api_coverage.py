"""Measure how much of ``pulseui``'s public surface this package serves *under
the same names*.

``pulseui`` (PyQt5 / GPL-3.0-or-later) owns the naming; this package mirrors it.
``compat/pulseui_surface.json`` is a frozen copy of ``pulseui``'s
``docs/api_snapshot.json``, so no PyQt5 import is needed here.

Usage::

    python tools/api_coverage.py                 # human report
    python tools/api_coverage.py --json          # machine-readable
    python tools/api_coverage.py --missing       # list uncovered names
    python tools/api_coverage.py --baseline compat/coverage_baseline.json
                                                 # exit 1 when coverage regresses

Refresh the snapshot from the sibling repository (both live side by side)::

    python tools/api_coverage.py --sync ../docs/api_snapshot.json
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pulsewidgets  # noqa: E402

SURFACE = ROOT / "compat" / "pulseui_surface.json"
BASELINE = ROOT / "compat" / "coverage_baseline.json"

# `theme` is a *submodule* on both sides (the AST snapshot also sees a same-named
# function inside pulseui.core), and `resource` is the Qt resource blob there.
SKIP = {"theme", "resource"}


def load(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def public_members(obj) -> set[str]:
    try:
        names = dir(obj)
    except Exception:
        return set()
    return {name for name in names if not name.startswith("_")}


def measure(surface: dict) -> dict:
    root_classes = [n for n in surface["root_classes"] if n not in SKIP]
    root_functions = [n for n in surface["root_functions"] if n not in SKIP]
    others = [
        n
        for n in surface["root_names"]
        if n not in SKIP and n not in root_classes and n not in root_functions
    ]

    covered_classes = [n for n in root_classes if hasattr(pulsewidgets, n)]
    covered_functions = [n for n in root_functions if hasattr(pulsewidgets, n)]
    covered_others = [n for n in others if hasattr(pulsewidgets, n)]

    method_total = method_hit = 0
    gaps: dict[str, list[str]] = {}
    for name in covered_classes:
        info = surface["classes"].get(name)
        if not info:
            continue
        want = set(info["methods"])
        have = public_members(getattr(pulsewidgets, name))
        missing = sorted(want - have)
        method_total += len(want)
        method_hit += len(want) - len(missing)
        if missing:
            gaps[name] = missing

    def pct(hit: int, total: int) -> float:
        return round(100.0 * hit / total, 1) if total else 100.0

    missing_names = sorted(
        n for n in surface["root_names"] if n not in SKIP and not hasattr(pulsewidgets, n)
    )

    return {
        "pulseui_version": surface.get("version"),
        "pulseui_modules": surface.get("modules"),
        "root_names": {
            "total": len(root_classes) + len(root_functions) + len(others),
            "covered": len(covered_classes) + len(covered_functions) + len(covered_others),
            "percent": pct(
                len(covered_classes) + len(covered_functions) + len(covered_others),
                len(root_classes) + len(root_functions) + len(others),
            ),
        },
        "classes": {
            "total": len(root_classes),
            "covered": len(covered_classes),
            "percent": pct(len(covered_classes), len(root_classes)),
        },
        "functions": {
            "total": len(root_functions),
            "covered": len(covered_functions),
            "percent": pct(len(covered_functions), len(root_functions)),
        },
        "methods": {
            "total": method_total,
            "covered": method_hit,
            "percent": pct(method_hit, method_total),
        },
        "class_gaps": gaps,
        "missing_root_names": missing_names,
    }


def flatten(result: dict) -> dict:
    """The numbers written to the baseline file / compared against it."""
    return {
        "pulseui_version": result["pulseui_version"],
        "root_names_covered": result["root_names"]["covered"],
        "root_classes_covered": result["classes"]["covered"],
        "root_functions_covered": result["functions"]["covered"],
        "methods_covered": result["methods"]["covered"],
    }


def _other_names_row(result: dict) -> dict:
    """Root names that are neither classes nor module-level functions."""
    root = result["root_names"]
    classes = result["classes"]
    functions = result["functions"]
    return {
        "covered": root["covered"] - classes["covered"] - functions["covered"],
        "total": root["total"] - classes["total"] - functions["total"],
        "percent": None,
    }


def report(result: dict, show_missing: bool) -> None:
    print(f"naming baseline: pulseui {result['pulseui_version']} "
          f"({result['pulseui_modules']} modules)")
    rows = [
        ("class names", result["classes"]),
        ("functions", result["functions"]),
        ("other root names", _other_names_row(result)),
        ("all root names", result["root_names"]),
        ("methods on shared classes", result["methods"]),
    ]
    for label, row in rows:
        total = row["total"]
        covered = row["covered"]
        percent = row["percent"] if row["percent"] is not None else (
            round(100.0 * covered / total, 1) if total else 100.0)
        print(f"  {label:<26} {covered:>4} / {total:<4}  {percent:>5.1f}%")

    if result["class_gaps"]:
        def gap_size(item: tuple[str, list[str]]) -> int:
            return -len(item[1])

        worst = sorted(result["class_gaps"].items(), key=gap_size)[:5]
        print("  thinnest classes:", ", ".join(f"{name}({len(gap)})" for name, gap in worst))
    if show_missing and result["missing_root_names"]:
        print("\nroot names pulseui has and this package does not:")
        for name in result["missing_root_names"]:
            print("  -", name)


def check_baseline(result: dict, path: pathlib.Path) -> int:
    if not path.exists():
        print(f"no baseline at {path}; writing one")
        path.write_text(
            json.dumps(flatten(result), indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        return 0
    base = load(path)
    now = flatten(result)
    regressions = [
        f"{key}: {now[key]} < {base[key]}"
        for key in (
            "root_names_covered",
            "root_classes_covered",
            "root_functions_covered",
            "methods_covered",
        )
        if now[key] < base[key]
    ]
    if regressions:
        print("COVERAGE REGRESSED")
        for line in regressions:
            print("  -", line)
        return 1
    if now != base:
        print(f"coverage improved; baseline updated ({base} -> {now})")
        path.write_text(json.dumps(now, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--surface", default=str(SURFACE))
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--missing", action="store_true", help="list pulseui root names we lack")
    parser.add_argument(
        "--baseline",
        nargs="?",
        const=str(BASELINE),
        help="compare (and update) a baseline file",
    )
    parser.add_argument("--sync", help="copy a fresh pulseui api_snapshot.json into compat/")
    args = parser.parse_args()

    if args.sync:
        source = pathlib.Path(args.sync)
        data = load(source)
        target = pathlib.Path(args.surface)
        target.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8", newline="\n")
        print(f"synced {target} from {source} (pulseui {data.get('version')})")
        return 0

    result = measure(load(pathlib.Path(args.surface)))
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        report(result, args.missing)

    if args.baseline:
        return check_baseline(result, pathlib.Path(args.baseline))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
