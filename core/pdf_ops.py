"""Validated PDF operations. All outputs are staged and never overwrite files."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import io
import logging
import math
import os
import re
import shutil
import tempfile

import fitz
from PIL import Image

COMPRESSION_LEVELS = {
    "Rendah (Kualitas Tinggi)": 85,
    "Sedang (Seimbang)": 60,
    "Tinggi (Ukuran Kecil)": 35,
}


def parse_page_ranges(pages_str, total_pages=None):
    """Parse comma-separated selections into separate zero-based ranges."""
    if not isinstance(pages_str, str) or not pages_str.strip():
        raise ValueError("Masukkan halaman, misalnya 1-3, 5.")
    ranges = []
    page_count = 0
    for part in pages_str.split(","):
        part = part.strip()
        match = re.fullmatch(r"([0-9]+)(?:\s*-\s*([0-9]+))?", part)
        if not match:
            raise ValueError(f"Format halaman tidak valid: '{part}'. Gunakan 1-3, 5.")
        start = int(match[1])
        end = int(match[2]) if match[2] else start
        if start < 1 or end < start:
            raise ValueError("Nomor halaman dimulai dari 1; rentang harus berurutan naik.")
        if total_pages is not None and end > total_pages:
            raise ValueError(f"Halaman {end} di luar batas. PDF memiliki {total_pages} halaman.")
        page_count += end - start + 1
        if page_count > 100_000:
            raise ValueError("Pilihan terlalu besar. Maksimal 100.000 halaman per proses.")
        ranges.append(range(start - 1, end))
    return ranges


def parse_pages(pages_str, total_pages=None):
    """Return selected page indices in input order, including repeats."""
    return [index for group in parse_page_ranges(pages_str, total_pages) for index in group]


def parse_chunk_size(value, total_pages):
    text = str(value).strip()
    if re.fullmatch(r"[0-9]+", text):
        try:
            size = int(text)
        except ValueError:
            pass
        else:
            if 1 <= size <= total_pages:
                return size
    raise ValueError(f"Masukkan jumlah halaman per file antara 1 dan {total_pages}.")


def validate_name(name):
    """Validate a single Windows-compatible filename or folder name."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Masukkan nama hasil terlebih dahulu.")
    name = name.strip()
    if name in (".", "..") or re.search(r'[<>:"/\\|?*\x00-\x1f]', name):
        raise ValueError("Nama tidak boleh berisi karakter khusus atau jalur folder.")
    if name.endswith(".") or len(name) > 160:
        raise ValueError("Nama maksimal 160 karakter dan tidak boleh diakhiri titik.")
    reserved = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
    if name.split(".")[0].upper() in reserved:
        raise ValueError("Nama ini digunakan oleh Windows. Pilih nama lain.")
    return name


def _output_directory(output_dir):
    if not output_dir:
        raise ValueError("Pilih folder penyimpanan terlebih dahulu.")
    directory = Path(output_dir).resolve()
    if not directory.is_dir():
        raise ValueError("Folder penyimpanan tidak ditemukan.")
    return directory


def output_path(filename, output_dir, sources=()):
    name = validate_name(filename)
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    target = _output_directory(output_dir) / name
    if any(target.resolve() == Path(source).resolve() for source in sources if source):
        raise ValueError("Nama hasil sama dengan file sumber. Gunakan nama lain agar sumber tetap aman.")
    if target.exists():
        raise FileExistsError(f"'{name}' sudah ada. Gunakan nama lain atau folder lain.")
    return target


@contextmanager
def open_pdf(filepath):
    doc = None
    try:
        try:
            doc = fitz.open(filepath)
        except (RuntimeError, OSError) as exc:
            raise ValueError("PDF tidak dapat dibaca. Pastikan file tersedia dan tidak rusak.") from exc
        if not doc.is_pdf:
            raise ValueError("File yang dipilih bukan dokumen PDF.")
        if doc.needs_pass:
            raise ValueError("PDF dilindungi kata sandi. Buka kuncinya terlebih dahulu, lalu pilih kembali.")
        if not len(doc):
            raise ValueError("PDF tidak memiliki halaman.")
        yield doc
    finally:
        if doc is not None:
            doc.close()


@contextmanager
def _staged_output(target):
    handle, temp_name = tempfile.mkstemp(prefix=".fredit-", suffix=".pdf", dir=target.parent)
    os.close(handle)
    temporary = Path(temp_name)
    try:
        yield temporary
        if os.name == "nt":
            os.rename(temporary, target)  # Windows refuses an existing destination.
        else:
            os.link(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def do_split_custom(pdf_filepath, pages_str, filename, output_dir, progress_callback=None):
    target = output_path(filename, output_dir, [pdf_filepath])
    with open_pdf(pdf_filepath) as source, fitz.open() as result:
        indices = parse_pages(pages_str, len(source))
        for i, index in enumerate(indices):
            result.insert_pdf(source, from_page=index, to_page=index)
            if progress_callback:
                progress_callback((i + 1) / len(indices))
        with _staged_output(target) as temporary:
            result.save(temporary, garbage=4, deflate=True)
    return str(target)


def _new_split_folder(folder_name, output_dir):
    target = _output_directory(output_dir) / validate_name(folder_name)
    if os.path.lexists(target):
        raise FileExistsError("Folder hasil sudah ada. Gunakan nama folder baru.")
    return target


def _write_split_groups(source, target, groups, filenames, progress_callback):
    staging = Path(tempfile.mkdtemp(prefix=".fredit-", dir=target.parent))
    try:
        for i, (group, name) in enumerate(zip(groups, filenames), start=1):
            with fitz.open() as result:
                result.insert_pdf(source, from_page=group.start, to_page=group.stop - 1)
                result.save(staging / name, garbage=4, deflate=True)
            if progress_callback:
                progress_callback(i / len(filenames))
        if os.path.lexists(target):
            raise FileExistsError("Folder hasil sudah ada. Gunakan nama folder baru.")
        staging.rename(target)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return str(target), len(filenames)


def do_split_all(pdf_filepath, folder_name, output_dir, names=None, progress_callback=None):
    target = _new_split_folder(folder_name, output_dir)
    with open_pdf(pdf_filepath) as source:
        total = len(source)
        if names is not None:
            if len(names) != total:
                raise ValueError(f"Jumlah nama ({len(names)}) harus sama dengan jumlah halaman ({total}).")
            filenames = [validate_name(name) for name in names]
            filenames = [name if name.lower().endswith(".pdf") else name + ".pdf" for name in filenames]
        else:
            base = Path(pdf_filepath).stem[:100]
            filenames = [f"{base}_Halaman_{i + 1}.pdf" for i in range(total)]
        if len({name.casefold() for name in filenames}) != total:
            raise ValueError("Ada nama hasil yang sama. Setiap halaman harus memiliki nama berbeda.")
        groups = (range(i, i + 1) for i in range(total))
        return _write_split_groups(source, target, groups, filenames, progress_callback)


def do_split_grouped(pdf_filepath, folder_name, output_dir, *, ranges=None, pages_per_file=None, progress_callback=None):
    if (ranges is None) == (pages_per_file is None):
        raise ValueError("Pilih pemisahan per rentang atau per jumlah halaman.")
    target = _new_split_folder(folder_name, output_dir)
    with open_pdf(pdf_filepath) as source:
        total = len(source)
        if ranges is not None:
            groups = parse_page_ranges(ranges, total)
        else:
            size = parse_chunk_size(pages_per_file, total)
            groups = [range(start, min(start + size, total)) for start in range(0, total, size)]
        base = Path(pdf_filepath).stem[:100]
        filenames = [f"{base}_Bagian_{i}.pdf" for i in range(1, len(groups) + 1)]
        return _write_split_groups(source, target, groups, filenames, progress_callback)


def do_merge_pdfs(merge_sequence, filename, output_dir, merge1_filepath=None, merge2_filepath=None, progress_callback=None):
    if not merge_sequence:
        raise ValueError("Pilih setidaknya satu halaman untuk digabungkan.")
    legacy_sources = {1: merge1_filepath, 2: merge2_filepath}
    sources = [item.get("filepath") or legacy_sources.get(item.get("file_idx")) for item in merge_sequence]
    if not all(sources):
        raise ValueError("File sumber untuk salah satu halaman tidak ditemukan.")
    target = output_path(filename, output_dir, sources)
    with ExitStack() as stack:
        documents = {}
        for source in sources:
            key = str(Path(source).resolve())
            if key not in documents:
                documents[key] = stack.enter_context(open_pdf(source))
        result = stack.enter_context(fitz.open())
        for i, (item, source) in enumerate(zip(merge_sequence, sources)):
            doc = documents[str(Path(source).resolve())]
            index = item.get("page_idx")
            if not isinstance(index, int) or not 0 <= index < len(doc):
                raise ValueError(f"Pilihan halaman pada '{Path(source).name}' tidak valid.")
            result.insert_pdf(doc, from_page=index, to_page=index)
            if progress_callback:
                progress_callback((i + 1) / len(merge_sequence))
        with _staged_output(target) as temporary:
            result.save(temporary, garbage=4, deflate=True)
    return str(target)


def get_compress_info(filepath):
    with open_pdf(filepath) as doc:
        images = {image[0] for page in doc for image in page.get_images(full=True)}
        return Path(filepath).stat().st_size, len(doc), len(images)


def do_compress_pdf(compress_filepath, filename, output_dir, level, target_dpi, progress_callback=None):
    if level not in COMPRESSION_LEVELS:
        raise ValueError("Level kompresi tidak valid.")
    if target_dpi not in (72, 100, 150):
        raise ValueError("Pilih resolusi 72, 100, atau 150 DPI.")
    target = output_path(filename, output_dir, [compress_filepath])
    original_size = Path(compress_filepath).stat().st_size
    with open_pdf(compress_filepath) as doc:
        # Collect all occurrences: replacing one xref affects every page.
        images = {}
        for page_number, page in enumerate(doc):
            for info in page.get_images(full=True):
                xref, mask = info[:2]
                item = images.setdefault(xref, {"page": page_number, "mask": mask, "width": 0, "height": 0})
                for rect in page.get_image_rects(xref):
                    if not rect.is_empty and not rect.is_infinite:
                        item["width"] = max(item["width"], rect.width)
                        item["height"] = max(item["height"], rect.height)
            if progress_callback:
                progress_callback(0.3 * (page_number + 1) / len(doc))
        for position, (xref, item) in enumerate(images.items()):
            try:
                is_mask = doc.xref_get_key(xref, "ImageMask")[1] == "true"
                has_mask = doc.xref_get_key(xref, "Mask")[0] != "null"
                if not item["mask"] and not is_mask and not has_mask and item["width"] and item["height"]:
                    pix = fitz.Pixmap(doc, xref)
                    if pix.colorspace and not pix.alpha and min(pix.width, pix.height) >= 100:
                        if pix.colorspace.n != 3:
                            pix = fitz.Pixmap(fitz.csRGB, pix)
                        with Image.frombytes("RGB", (pix.width, pix.height), pix.samples) as image:
                            # PDF uses 72 points per inch; never enlarge an image.
                            scale = min(1.0, max(item["width"] * target_dpi / 72 / image.width,
                                                 item["height"] * target_dpi / 72 / image.height))
                            if scale < 1:
                                resized = image.resize((max(1, math.ceil(image.width * scale)), max(1, math.ceil(image.height * scale))), Image.Resampling.LANCZOS)
                            else:
                                resized = image.copy()
                            with resized, io.BytesIO() as buffer:
                                resized.save(buffer, format="JPEG", quality=COMPRESSION_LEVELS[level], optimize=True)
                                data = buffer.getvalue()
                            if len(data) < len(doc.xref_stream_raw(xref)):
                                doc[item["page"]].replace_image(xref, stream=data)
            except (RuntimeError, ValueError, OSError):
                logging.getLogger(__name__).warning("Gambar xref %s dipertahankan karena tidak dapat dikompresi.", xref, exc_info=True)
            if progress_callback:
                progress_callback(0.3 + 0.6 * (position + 1) / max(1, len(images)))
        with _staged_output(target) as temporary:
            doc.save(temporary, garbage=4, deflate=True)
            if temporary.stat().st_size >= original_size:
                shutil.copyfile(compress_filepath, temporary)
    if progress_callback:
        progress_callback(1.0)
    new_size = target.stat().st_size
    reduction = (original_size - new_size) * 100 / original_size if original_size else 0
    return original_size, new_size, reduction, str(target)
