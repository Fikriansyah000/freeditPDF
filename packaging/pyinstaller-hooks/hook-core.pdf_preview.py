"""Ship the PDFium runtime and the license files from the installed wheels."""
from importlib.metadata import distribution
from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs


binaries = collect_dynamic_libs("pypdfium2_raw")
datas = collect_data_files("pypdfium2", includes=["version.json"])
datas += collect_data_files("pypdfium2_raw", includes=["version.json"])
for package in ("pypdf", "pypdfium2", "Pillow", "customtkinter", "darkdetect", "packaging",
                "cryptography", "cffi", "pycparser"):
    metadata = distribution(package)
    for entry in metadata.files:
        if not entry.parts[0].endswith(".dist-info"):
            continue
        if "licenses" in entry.parts or entry.name.upper().startswith(("LICENSE", "COPYING", "NOTICE")):
            datas.append((str(metadata.locate_file(entry)), str(Path("licenses") / package / Path(*entry.parts[1:-1]))))

python_license = Path(sys.base_prefix) / "LICENSE.txt"
if python_license.is_file():
    datas.append((str(python_license), "licenses/Python"))
