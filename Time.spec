# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Time (single-file, windowless Windows executable).

Build:  pyinstaller Time.spec --noconfirm
Output: dist/Time.exe
"""

a = Analysis(
    ["src/time_app/main.py"],
    pathex=["src"],
    binaries=[],
    datas=[("assets/icon.ico", "assets"),
            ("assets/icon.png", "assets")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Trim the bundle: never ship toolkits the app does not use.
        "tkinter",
        "PyQt5",
        "PyQt6",
        "matplotlib",
        "numpy",
        "pandas",
        "PIL",
        "pytest",
        "test",
        "unittest",
        "pydoc",
        "difflib",
        "sqlite3",
        "curses",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Time",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    # console=False -> no console window; the app lives in the system tray.
    console=False,
    icon="assets/icon.ico",
    uac_admin=False,
)
