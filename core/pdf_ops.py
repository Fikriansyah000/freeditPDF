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

from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError

from core.pdf_images import image_placements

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
    try:
        stream = Path(filepath).open("rb")
    except OSError as exc:
        raise ValueError("PDF tidak dapat dibaca. Pastikan file tersedia dan tidak rusak.") from exc
    with stream:
        if b"%PDF-" not in stream.read(1024):
            raise ValueError("File yang dipilih bukan dokumen PDF.")
        stream.seek(0)
        try:
            doc = PdfReader(stream)
            if doc.is_encrypted and not doc.decrypt(""):
                raise ValueError("PDF dilindungi kata sandi. Buka kuncinya terlebih dahulu, lalu pilih kembali.")
            page_count = len(doc.pages)
        except (PyPdfError, OSError) as exc:
            raise ValueError("PDF tidak dapat dibaca. Pastikan file tersedia dan tidak rusak.") from exc
        if not page_count:
            raise ValueError("PDF tidak memiliki halaman.")
        yield doc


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
    with open_pdf(pdf_filepath) as source:
        result = PdfWriter()
        indices = parse_pages(pages_str, len(source.pages))
        for i, index in enumerate(indices):
            result.add_page(source.pages[index])
            if progress_callback:
                progress_callback((i + 1) / len(indices))
        with _staged_output(target) as temporary:
            result.write(temporary)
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
            result = PdfWriter()
            for index in group:
                result.add_page(source.pages[index])
            result.write(staging / name)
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
        total = len(source.pages)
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
        total = len(source.pages)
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
        result = PdfWriter()
        for i, (item, source) in enumerate(zip(merge_sequence, sources)):
            doc = documents[str(Path(source).resolve())]
            index = item.get("page_idx")
            if not isinstance(index, int) or not 0 <= index < len(doc.pages):
                raise ValueError(f"Pilihan halaman pada '{Path(source).name}' tidak valid.")
            result.add_page(doc.pages[index])
            if progress_callback:
                progress_callback((i + 1) / len(merge_sequence))
        with _staged_output(target) as temporary:
            result.write(temporary)
    return str(target)


def get_compress_info(filepath):
    with open_pdf(filepath) as doc:
        images = {reference for page in doc.pages for _, reference, _, _ in image_placements(page)}
        return Path(filepath).stat().st_size, len(doc.pages), len(images)


def _compress_image(page, key, reference, width, height, quality, dpi):
    stream = reference.get_object()
    # Leave alpha, masks and custom decoding intact.
    if any(name in stream for name in ("/SMask", "/Mask", "/ImageMask", "/Decode")) or stream.get("/SMaskInData", 0):
        return
    color_space = stream.get("/ColorSpace")
    if color_space is None or color_space.get_object() not in ("/DeviceGray", "/DeviceRGB"):
        return
    image_file = page.images[key]
    image = image_file.image
    if image is None or image.mode not in ("RGB", "L") or "transparency" in image.info or min(image.size) < 100:
        return
    scale = min(1.0, max(width * dpi / 72 / image.width, height * dpi / 72 / image.height))
    size = (max(1, math.ceil(image.width * scale)), max(1, math.ceil(image.height * scale)))
    with image.resize(size, Image.Resampling.LANCZOS) as resized, io.BytesIO() as buffer:
        resized.save(buffer, format="JPEG", quality=quality, optimize=True)
        if image_file.data and buffer.tell() < len(image_file.data):
            image_file.replace(resized, quality=quality, optimize=True)


def do_compress_pdf(compress_filepath, filename, output_dir, level, target_dpi, progress_callback=None):
    if level not in COMPRESSION_LEVELS:
        raise ValueError("Level kompresi tidak valid.")
    if target_dpi not in (72, 100, 150):
        raise ValueError("Pilih resolusi 72, 100, atau 150 DPI.")
    target = output_path(filename, output_dir, [compress_filepath])
    original_size = Path(compress_filepath).stat().st_size
    with open_pdf(compress_filepath) as doc:
        writer = PdfWriter(clone_from=doc)
        # Use the largest placement of a shared image across the document.
        images = {}
        for page_number, page in enumerate(writer.pages):
            try:
                for key, reference, width, height in image_placements(page):
                    item = images.setdefault(reference, [page, key, 0, 0])
                    item[2] = max(item[2], width)
                    item[3] = max(item[3], height)
            except (PyPdfError, OSError, ValueError, TypeError, RecursionError):
                # A shared image may occur in content whose geometry could not be read.
                logging.getLogger(__name__).warning("Kompresi gambar dilewati karena posisi gambar tidak dapat dibaca.", exc_info=True)
                images.clear()
                break
            if progress_callback:
                progress_callback(0.3 * (page_number + 1) / len(writer.pages))
        for position, (reference, (page, key, width, height)) in enumerate(images.items()):
            try:
                _compress_image(page, key, reference, width, height, COMPRESSION_LEVELS[level], target_dpi)
            except (PyPdfError, RuntimeError, ValueError, TypeError, KeyError, OSError, Image.DecompressionBombError):
                logging.getLogger(__name__).warning("Gambar %s dipertahankan karena tidak dapat dikompresi.", reference.idnum, exc_info=True)
            if progress_callback:
                progress_callback(0.3 + 0.6 * (position + 1) / len(images))
        with _staged_output(target) as temporary:
            writer.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
            writer.write(temporary)
            if temporary.stat().st_size >= original_size:
                shutil.copyfile(compress_filepath, temporary)
    if progress_callback:
        progress_callback(1.0)
    new_size = target.stat().st_size
    reduction = (original_size - new_size) * 100 / original_size if original_size else 0
    return original_size, new_size, reduction, str(target)
