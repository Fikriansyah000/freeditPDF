"""Shared Windows version resource for the MSIX payload and local build."""
from pathlib import Path
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo,
    VarStruct, VSVersionInfo,
)


version = Path(__file__).with_name("version.txt").read_text(encoding="ascii").strip()
version_parts = tuple(int(part) for part in version.split("."))
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=version_parts, prodvers=version_parts),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "Freedit PDF"),
            StringStruct("FileDescription", "Freedit PDF desktop app"),
            StringStruct("FileVersion", version),
            StringStruct("OriginalFilename", "Fredit PDF.exe"),
            StringStruct("ProductName", "Freedit PDF"),
            StringStruct("ProductVersion", version),
        ])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)
