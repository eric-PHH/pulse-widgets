# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the gallery demo.

Onedir only: the executable lands in ``dist/PulseWidgetsGallery/PulseWidgetsGallery.exe``
next to its ``_internal`` folder, so DLLs stay replaceable and start-up stays fast.
The icon must be declared here — when a spec file is used, ``--icon`` on the
command line is ignored.
"""

from pathlib import Path

HERE = Path(SPECPATH).resolve()
ROOT = HERE.parents[1]
SRC = ROOT / "src"
ICON = HERE / "gallery.ico"

APP = "PulseWidgetsGallery"

a = Analysis(
    [str(HERE / "app.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=[],
    hiddenimports=[
        "pulsewidgets.gallery",
        "pulsewidgets.gallery.app",
        "pulsewidgets.gallery.window",
        "pulsewidgets.gallery.pages",
        "pulsewidgets.gallery.dashboard",
        "pulsewidgets.gallery.style",
        "pulsewidgets.gallery.simulator",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter"],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON) if ICON.exists() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=APP,
)