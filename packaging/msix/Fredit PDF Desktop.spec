from pathlib import Path
from runpy import run_path

packaging = Path(SPECPATH)
project = packaging.parents[1]
assets = project / "assets"
version_info = run_path(str(packaging / "version_info.py"))["version_info"]

analysis = Analysis(
    [str(project / "main.py")],
    pathex=[str(project)],
    hookspath=[str(packaging.parent / "pyinstaller-hooks")],
    datas=[
        (str(assets / "pdf_tools_logo.png"), "assets"),
        (str(assets / "fredit_icon.ico"), "assets"),
        (str(project / "LICENSE"), "licenses/Freedit-PDF"),
    ],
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
