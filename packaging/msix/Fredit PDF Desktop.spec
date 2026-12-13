# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo,
    VarStruct, VSVersionInfo,
)


packaging = Path(SPECPATH)
project = packaging.parents[1]
assets = project / "assets"
version = (packaging / "version.txt").read_text(encoding="ascii").strip()
version_parts = tuple(int(part) for part in version.split("."))
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=version_parts, prodvers=version_parts),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "Fredit PDF"),
            StringStruct("FileDescription", "Fredit PDF desktop app"),
            StringStruct("FileVersion", version),
            StringStruct("OriginalFilename", "Fredit PDF.exe"),
            StringStruct("ProductName", "Fredit PDF"),
            StringStruct("ProductVersion", version),
        ])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)

analysis = Analysis(
    [str(project / "main.py")],
    pathex=[str(project)],
    hookspath=[str(packaging.parent / "pyinstaller-hooks")],
    datas=[
        (str(assets / "pdf_tools_logo.png"), "assets"),
        (str(assets / "fredit_icon.ico"), "assets"),
        (str(project / "LICENSE"), "licenses/Freedit-PDF"),
    ] + collect_data_files("customtkinter"),
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    exclude_binaries=True,
    name="Fredit PDF",
    console=False,
    upx=False,
    icon=str(assets / "fredit_icon.ico"),
    version=version_info,
)
app = COLLECT(exe, analysis.binaries, analysis.datas, upx=False, name="Fredit PDF")
