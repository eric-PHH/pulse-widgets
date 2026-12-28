import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True, scope="session")
def _pulse_qapp(request):
    """Guarantee a QApplication before any test runs.

    Constructing a QWidget without one aborts the whole process under PySide6
    (tests that never ask for ``qtbot`` would crash when run in isolation).
    """
    try:
        return request.getfixturevalue("qapp")
    except Exception:  # pytest-qt not installed: nothing to borrow
        return None
