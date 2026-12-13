# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

from runpy import run_path


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('assets/pdf_tools_logo.png', 'assets'), ('assets/fredit_icon.ico', 'assets'),
        (str(Path(SPECPATH) / 'LICENSE'), 'licenses/Freedit-PDF'),
    ],
    hiddenimports=[],
    hookspath=[str(Path(SPECPATH) / "packaging" / "pyinstaller-hooks")],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Fredit PDF',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    version=run_path(str(Path(SPECPATH) / 'packaging/msix/version_info.py'))['version_info'],
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets\\fredit_icon.ico'],
)
