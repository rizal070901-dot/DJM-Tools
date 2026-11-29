# PyInstaller spec for DJM-Tools desktop
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

kivy_datas = collect_data_files("kivy")
kivy_binaries = collect_dynamic_libs("kivy")
kivy_hiddenimports = [
    "kivy.app", "kivy.clock", "kivy.metrics", "kivy.utils",
    "kivy.core.window", "kivy.core.text", "kivy.core.image",
    "kivy.uix.boxlayout", "kivy.uix.gridlayout", "kivy.uix.label",
    "kivy.uix.textinput", "kivy.uix.button", "kivy.uix.scrollview",
    "kivy.uix.popup", "djm", "djm.app", "djm.scanner",
    "djm.scope", "djm.database",
]

a = Analysis(
    ["run_desktop.py"],
    pathex=["."],
    binaries=kivy_binaries,
    datas=kivy_datas,
    hiddenimports=kivy_hiddenimports,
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
