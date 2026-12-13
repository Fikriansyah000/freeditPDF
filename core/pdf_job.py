"""Background PDF operations. Only immutable inputs or UI-owned snapshots cross threads."""
import logging

from core.pdf_ops import do_compress_pdf, do_merge_pdfs, do_split_all, do_split_custom, do_split_grouped
from core.utils import format_file_size


def run_pdf_job(events, *, mode, source, value, filename, folder, names, sequence, level, dpi):
    def progress(value):
        events.put(("progress", value))

    try:
        if mode == "custom":
            result = do_split_custom(source, value, filename, folder, progress_callback=progress)
            message = "Halaman terpilih berhasil disimpan."
        elif mode == "all":
            result, total = do_split_all(source, filename, folder, names=names, progress_callback=progress)
            message = f"{total} file PDF berhasil disimpan dalam folder baru."
        elif mode in ("ranges", "chunks"):
            options = {"ranges": value} if mode == "ranges" else {"pages_per_file": value}
            result, total = do_split_grouped(source, filename, folder, progress_callback=progress, **options)
            message = f"{total} file PDF berhasil disimpan dalam folder baru."
        elif mode == "merge":
            result = do_merge_pdfs(sequence, filename, folder, progress_callback=progress)
            message = f"{len(sequence)} halaman berhasil digabungkan."
        else:
            original, size, reduction, result = do_compress_pdf(source, filename, folder, level, dpi, progress)
            message = f"{format_file_size(original)} menjadi {format_file_size(size)}. "
            message += f"Berkurang {reduction:.1f}%." if reduction > 0 else "PDF sudah optimal. Ukuran dipertahankan."
        events.put(("done", (result, message)))
    except Exception as exc:
        logging.getLogger(__name__).exception("Proses PDF gagal")
        events.put(("error", str(exc)))
