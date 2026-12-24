import sys

import pytest

from pulsewidgets.window import macos


class FakeEffectView:
    def __init__(self):
        self.calls = {}
        self.removed = False

    @classmethod
    def new(cls):
        return cls()

    def setFrame_(self, frame):
        self.calls["frame"] = frame

    def setAutoresizingMask_(self, mask):
        self.calls["mask"] = mask

    def setMaterial_(self, material):
        self.calls["material"] = material

    def setBlendingMode_(self, mode):
        self.calls["blending"] = mode

    def setState_(self, state):
        self.calls["state"] = state

    def removeFromSuperview(self):
        self.removed = True


class FakeAppearance:
    @staticmethod
    def appearanceNamed_(name):
        return f"appearance:{name}"


class FakeAppKit:
    NSVisualEffectView = FakeEffectView
    NSAppearance = FakeAppearance


class FakeContentView:
    def __init__(self):
        self.subviews = []

    def bounds(self):
        return "bounds"

    def addSubview_positioned_relativeTo_(self, view, order, other):
        self.subviews.append((view, order, other))


class FakeNSWindow:
    def __init__(self):
        self.content = FakeContentView()
        self.appearance = None

    def contentView(self):
        return self.content

    def setAppearance_(self, appearance):
        self.appearance = appearance


class FakeNSView:
    def __init__(self):
        self.ns_window = FakeNSWindow()

    def window(self):
        return self.ns_window


class FakeWindow:
    def winId(self):
        return 0xDEADBEEF


@pytest.fixture
def mac(monkeypatch):
    """Pretend to be macOS with pyobjc installed."""
    ns_view = FakeNSView()
    monkeypatch.setattr(macos, "_appkit", lambda: FakeAppKit)
    monkeypatch.setattr(macos, "_ns_view", lambda window: ns_view)
    return ns_view


def test_material_table_is_stable():
    assert macos.material_for("mica") == 21
    assert macos.material_for("mica_alt") == 7
    assert macos.material_for("acrylic") == 6


def test_unknown_backdrop_is_rejected():
    with pytest.raises(ValueError):
        macos.material_for("vibrancy")
    with pytest.raises(ValueError):
        macos.set_backdrop(FakeWindow(), "vibrancy")


def test_unavailable_without_pyobjc():
    # On any machine without pyobjc the helpers must report failure, not raise.
    if sys.platform == "darwin":
        pytest.skip("pyobjc may be installed on macOS CI")
    assert macos.available() is False
    window = FakeWindow()
    assert macos.set_backdrop(window, "mica") is False
    assert macos.set_appearance(window, True) is False
    macos.clear(window)  # no-op, no exception


def test_set_backdrop_creates_and_configures_the_effect_view(mac):
    window = FakeWindow()

    assert macos.set_backdrop(window, "mica", dark=True) is True

    effect = window._pulse_mac_effect
    assert effect.calls["material"] == 21
    assert effect.calls["blending"] == macos.NS_VISUAL_EFFECT_BLENDING_MODE_BEHIND_WINDOW
    assert effect.calls["state"] == macos.NS_VISUAL_EFFECT_STATE_ACTIVE
    assert effect.calls["mask"] == macos.NS_VIEW_WIDTH_SIZABLE | macos.NS_VIEW_HEIGHT_SIZABLE
    assert effect.calls["frame"] == "bounds"

    view, order, relative_to = mac.ns_window.content.subviews[0]
    assert view is effect
    assert order == macos.NS_WINDOW_BELOW  # inserted *under* the Qt content
    assert relative_to is mac
    assert mac.ns_window.appearance == "appearance:NSAppearanceNameDarkAqua"


def test_light_theme_uses_aqua_appearance(mac):
    window = FakeWindow()
    macos.set_backdrop(window, "acrylic", dark=False)
    assert mac.ns_window.appearance == "appearance:NSAppearanceNameAqua"


def test_effect_view_is_reused_on_subsequent_calls(mac):
    window = FakeWindow()
    macos.set_backdrop(window, "mica")
    effect = window._pulse_mac_effect

    macos.set_backdrop(window, "mica_alt")

    assert window._pulse_mac_effect is effect
    assert effect.calls["material"] == 7
    # Inserted once, then only reconfigured.
    assert len(mac.ns_window.content.subviews) == 1


def test_clear_removes_the_view_and_forgets_it(mac):
    window = FakeWindow()
    macos.set_backdrop(window, "mica")
    effect = window._pulse_mac_effect

    macos.clear(window)

    assert effect.removed is True
    assert not hasattr(window, "_pulse_mac_effect")
    macos.clear(window)  # idempotent


def test_survives_a_missing_ns_window(monkeypatch):
    monkeypatch.setattr(macos, "_appkit", lambda: FakeAppKit)

    class Headless:
        def window(self):
            return None

    monkeypatch.setattr(macos, "_ns_view", lambda window: Headless())
    assert macos.set_backdrop(FakeWindow(), "mica") is False


def test_frameless_window_falls_back_to_solid_without_a_backend(qtbot, monkeypatch):
    from pulsewidgets.window import frameless

    monkeypatch.setattr(frameless.effects, "IS_WINDOWS", False)
    monkeypatch.setattr(frameless.macos, "available", lambda: False)

    window = frameless.FramelessWindow(backdrop="mica")
    qtbot.addWidget(window)
    window._apply_native()

    assert window.backdrop == "solid"


def test_frameless_window_uses_the_mac_backdrop(qtbot, monkeypatch, mac):
    from pulsewidgets.window import frameless

    monkeypatch.setattr(frameless.effects, "IS_WINDOWS", False)
    monkeypatch.setattr(frameless.macos, "available", lambda: True)

    window = frameless.FramelessWindow(backdrop="acrylic")
    qtbot.addWidget(window)
    window._apply_native()

    assert window.backdrop == "acrylic"
    assert hasattr(window, "_pulse_mac_effect")
