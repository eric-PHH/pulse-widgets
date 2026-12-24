import inspect

from PySide6.QtGui import QColor

from pulsewidgets.theme import system as system_module
from pulsewidgets.theme.manager import ThemeManager
from pulsewidgets.theme.system import (
    _abgr_to_color,
    _argb_to_color,
    system_accent,
    system_accent_hex,
)


def test_abgr_dword_decodes_to_explorer_blue():
    # The value Settings writes for the stock Windows blue accent, #0078D4.
    assert _abgr_to_color(0xC4D47800).name() == "#0078d4"


def test_argb_word_decodes_to_same_blue():
    assert _argb_to_color(0xC40078D4).name() == "#0078d4"


def test_accent_is_always_opaque():
    # Registry alpha is a blend leftover; accents are used as opaque tints.
    assert _abgr_to_color(0x00FF0000).alpha() == 255
    assert _abgr_to_color(0x80FF0000).name() == "#0000ff"


def test_non_windows_returns_none(monkeypatch):
    monkeypatch.setattr(system_module, "IS_WINDOWS", False)
    assert system_accent() is None
    assert system_accent_hex() is None


def test_system_accent_is_none_or_valid_color():
    color = system_accent()
    assert color is None or isinstance(color, QColor)
    if color is not None:
        assert color.isValid()


def test_accent_hex_matches_accent():
    color = system_accent()
    assert system_accent_hex() == (color.name() if color is not None else None)


def test_follow_system_accent_applies_the_os_color(monkeypatch):
    monkeypatch.setattr(system_module, "system_accent", lambda: QColor("#0F7B0F"))
    manager = ThemeManager.instance()
    manager.set_accent(None)

    assert manager.follow_system_accent() is True
    assert manager.tokens.palette.accent == "#0f7b0f"

    manager.set_accent(None)
    manager.set_theme("light")


def test_follow_system_accent_keeps_current_accent_when_unavailable(monkeypatch):
    monkeypatch.setattr(system_module, "system_accent", lambda: None)
    manager = ThemeManager.instance()
    manager.set_theme("light")
    manager.set_accent("#FF6600")

    assert manager.follow_system_accent() is False
    assert manager.tokens.palette.accent == "#ff6600"

    manager.set_accent(None)


def test_follow_system_accent_disabled_is_a_no_op(monkeypatch):
    monkeypatch.setattr(system_module, "system_accent", lambda: QColor("#0F7B0F"))
    manager = ThemeManager.instance()
    manager.set_accent(None)

    assert manager.follow_system_accent(False) is False
    assert manager.tokens.palette.accent != "#0f7b0f"


def test_missing_registry_key_is_not_an_error():
    # A vanished key must degrade to None instead of raising OSError.
    from pulsewidgets.theme.system import _read_registry_accent

    assert _read_registry_accent(r"Software\NoSuchVendor\NoSuchKey", "Nothing") is None


def test_winreg_is_imported_lazily():
    # The module must stay importable on platforms that ship no winreg, so the
    # import has to sit inside a function, never at module level.
    importer_lines = [
        line
        for line in inspect.getsource(system_module).splitlines()
        if line.strip() == "import winreg"
    ]
    assert importer_lines, "winreg should be imported somewhere"
    assert all(line.startswith((" ", "\t")) for line in importer_lines)
