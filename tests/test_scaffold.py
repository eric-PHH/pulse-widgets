import re
from pathlib import Path

import pulsewidgets

ROOT = Path(__file__).resolve().parents[1]


def test_version():
    # ``__version__`` and the newest released CHANGELOG heading must agree, so a release
    # cannot ship with a stale version string. "Unreleased" is skipped by the pattern.
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    newest = re.search(r"^## \[(\d+\.\d+\.\d+)\]", changelog, re.MULTILINE)
    assert newest, "CHANGELOG.md has no released version heading yet"
    assert pulsewidgets.__version__ == newest.group(1)
