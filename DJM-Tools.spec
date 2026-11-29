# PyInstaller spec for DJM-Tools desktop
from PyInstaller.utils.hooks import collect_all

kivy_datas, kivy_binaries, kivy_hiddenimports = collect_all("kivy")

a = Analysis(
    ["run_desktop.py"],
    pathex=["."],
    binaries=kivy_binaries,
    datas=kivy_datas,
    hiddenimports=kivy_hiddenimports + ["djm", "djm.app", "djm.scanner", "djm.scope", "djm.database"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tests", "buildozer"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DJM-Tools",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    name="DJM-Tools",
)
