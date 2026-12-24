"""Compare this package's public names with the PyQt5 sibling library ``pulseui``.

Two modes:

``python tools/api_parity.py --target compat/target_api.json``
    Check the promise we ship: every name and method listed in the target table
    must exist here. This is what ``tests/test_api_parity.py`` runs.

``python tools/api_parity.py --scan <path-to-pulseui>``
    Development aid: walk the PyQt5 package with ``ast`` and print how much of
    its public surface the target table covers, plus the names we do not have.
    Nothing is written into the repository; the report is printed only.
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pulsewidgets  # noqa: E402
import pulsewidgets.compat as compat  # noqa: E402


def load_target(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve(name: str):
    """Look a name up on the compat layer first, then the main package."""
    for module in (compat, pulsewidgets):
        if hasattr(module, name):
            return getattr(module, name)
    raise LookupError(name)


def check_target(target: dict) -> list[str]:
    problems: list[str] = []
    for name in target.get("functions", []):
        try:
            if not callable(resolve(name)):
                problems.append(f"{name}: not callable")
        except LookupError:
            problems.append(f"{name}: missing")

    for name, members in target.get("enums", {}).items():
        try:
            enum = resolve(name)
        except LookupError:
            problems.append(f"{name}: missing")
            continue
        for member in members:
            if not hasattr(enum, member):
                problems.append(f"{name}.{member}: missing")

    for name, methods in target.get("classes", {}).items():
        try:
            cls = resolve(name)
        except LookupError:
            problems.append(f"{name}: missing")
            continue
        for method in methods:
            if not callable(getattr(cls, method, None)):
                problems.append(f"{name}.{method}: missing")
    return problems


def scan(package: pathlib.Path) -> dict[str, set[str]]:
    """Public names per module of a PyQt5 package, by static analysis."""
    surface: dict[str, set[str]] = {}
    for path in sorted(package.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = surface.setdefault(path.relative_to(package).as_posix(), set())
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                names.add(node.name)
            elif isinstance(node, ast.FunctionDef):
                if not node.name.startswith("_"):
                    names.add(node.name)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and not target.id.startswith("_"):
                        names.add(target.id)
    return surface


def report_coverage(target: dict, surface: dict[str, set[str]]) -> None:
    theirs = set().union(*surface.values()) if surface else set()
    promised = (
        set(target.get("classes", {}))
        | set(target.get("functions", []))
        | set(target.get("enums", {}))
    )
    covered = promised & theirs
    missing = sorted(promised - theirs)
    print(f"pulseui public names: {len(theirs)}   promised here: {len(promised)}")
    print(f"promised names that exist in pulseui: {len(covered)}")
    if missing:
        print("promised but absent from pulseui (renamed on their side?):")
        for name in missing:
            print("  -", name)
    print(f"remaining pulseui-only names: {len(theirs - promised)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=str(ROOT / "compat" / "target_api.json"))
    parser.add_argument("--scan", help="path to a pulseui package to compare against")
    args = parser.parse_args()

    target = load_target(pathlib.Path(args.target))
    problems = check_target(target)
    if problems:
        print("MISSING from this package:")
        for problem in problems:
            print("  -", problem)
    else:
        print("target table: all names present")

    if args.scan:
        surface = scan(pathlib.Path(args.scan))
        report_coverage(target, surface)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
