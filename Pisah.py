"""Optional command-line batch splitter; importing this module does no work."""
import argparse
from pathlib import Path

from core.pdf_ops import do_split_all


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pisahkan PDF menjadi satu file per halaman.")
    parser.add_argument("pdf", type=Path, help="File PDF sumber")
    parser.add_argument("--names", type=Path, help="File UTF-8 berisi satu nama hasil per baris")
    parser.add_argument("--output", type=Path, default=Path.cwd(), help="Folder induk penyimpanan")
    parser.add_argument("--folder", default="hasil_pisah", help="Nama folder hasil baru")
    args = parser.parse_args(argv)
    try:
        names = args.names.read_text(encoding="utf-8-sig").strip().splitlines() if args.names else None
        target, total = do_split_all(args.pdf, args.folder, args.output, names=names)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Gagal: {exc}\n")
    print(f"Berhasil membuat {total} file PDF di {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
