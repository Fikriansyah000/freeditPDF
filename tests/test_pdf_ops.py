"""Integration tests use actual PDFs, page text and rendered image content."""
from pathlib import Path
import hashlib
import io
import tempfile
import unittest

import fitz
from PIL import Image

from core.pdf_ops import (
    do_compress_pdf, do_merge_pdfs, do_split_all, do_split_custom, do_split_grouped,
    get_compress_info, open_pdf, parse_pages, validate_name,
)
from core.utils import resource_path


def make_pdf(path, labels=("Page A", "Page B", "Page C")):
    with fitz.open() as doc:
        for i, label in enumerate(labels):
            page = doc.new_page(width=360, height=480)
            page.draw_rect(fitz.Rect(28, 28, 332, 100), color=None, fill=(0.1, 0.3 + i * 0.1, 0.7))
            page.insert_text((42, 70), label, fontsize=22, color=(1, 1, 1))
            page.insert_text((42, 140), "Fredit PDF test document", fontsize=12)
        doc.save(path)
    return str(path)


def texts(path):
    with fitz.open(path) as doc:
        return [page.get_text().strip().splitlines()[0] for page in doc]


class PDFOperationsTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.source = make_pdf(self.folder / "source.pdf")

    def test_selection_order_duplicates_and_spaces(self):
        self.assertEqual(parse_pages("3, 1 - 2, 1", 3), [2, 0, 1, 0])

    def test_invalid_selection_rejected(self):
        for value in ("", " ", "0", "-1", "3-1", "1,", "1,,2", "a", "1-2-3", "1.5", "1;2", "1000000000"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_pages(value, 3)

    def test_unbounded_expansion_rejected(self):
        with self.assertRaises(ValueError):
            parse_pages("1-999999999")

    def test_unsafe_names_rejected(self):
        for value in ("../escape", "C:\\escape", "..", "CON", "nul.pdf", "COM1.txt", "file.", "a?b", ""):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_name(value)
        self.assertEqual(validate_name("Laporan Desember 2026"), "Laporan Desember 2026")

    def test_extract_order_and_source_preservation(self):
        before = Path(self.source).read_bytes()
        output = do_split_custom(self.source, "3, 1-2, 1", "selected", self.folder)
        self.assertEqual(texts(output), ["Page C", "Page A", "Page B", "Page A"])
        self.assertEqual(Path(self.source).read_bytes(), before)

    def test_source_overwrite_rejected(self):
        before = Path(self.source).read_bytes()
        with self.assertRaises(ValueError):
            do_split_custom(self.source, "1", "source", self.folder)
        self.assertEqual(Path(self.source).read_bytes(), before)

    def test_existing_output_rejected(self):
        target = self.folder / "existing.pdf"
        target.write_bytes(b"existing content")
        with self.assertRaises(FileExistsError):
            do_split_custom(self.source, "1", "existing", self.folder)
        self.assertEqual(target.read_bytes(), b"existing content")

    def test_no_partial_result_on_validation_error(self):
        with self.assertRaises(ValueError):
            do_split_custom(self.source, "1, 4", "bad", self.folder)
        self.assertFalse((self.folder / "bad.pdf").exists())
        self.assertFalse(list(self.folder.glob(".fredit-*")))

    def test_split_all_files_and_names(self):
        result, total = do_split_all(self.source, "named", self.folder, names=["Amanda", "Budi.pdf", "Citra"])
        self.assertEqual(total, 3)
        self.assertEqual(texts(Path(result) / "Amanda.pdf"), ["Page A"])
        self.assertEqual(texts(Path(result) / "Budi.pdf"), ["Page B"])
        self.assertEqual(texts(Path(result) / "Citra.pdf"), ["Page C"])

    def test_split_default_names(self):
        result, _ = do_split_all(self.source, "pages", self.folder)
        self.assertEqual(len(list(Path(result).glob("*.pdf"))), 3)
        self.assertEqual(texts(Path(result) / "source_Halaman_3.pdf"), ["Page C"])

    def test_split_ranges_follow_input_order_and_allow_overlaps(self):
        original = Path(self.source).read_bytes()
        progress = []
        result, total = do_split_grouped(
            self.source, "ranges", self.folder, ranges="3, 1-2, 2-3", progress_callback=progress.append,
        )
        self.assertEqual(total, 3)
        self.assertEqual(texts(Path(result) / "source_Bagian_1.pdf"), ["Page C"])
        self.assertEqual(texts(Path(result) / "source_Bagian_2.pdf"), ["Page A", "Page B"])
        self.assertEqual(texts(Path(result) / "source_Bagian_3.pdf"), ["Page B", "Page C"])
        self.assertEqual(progress, [1 / 3, 2 / 3, 1.0])
        self.assertEqual(Path(self.source).read_bytes(), original)

    def test_split_by_count_saves_the_remaining_pages(self):
        for size, expected in ((2, [["Page A", "Page B"], ["Page C"]]), (3, [["Page A", "Page B", "Page C"]])):
            with self.subTest(size=size):
                result, total = do_split_grouped(self.source, f"chunks-{size}", self.folder, pages_per_file=size)
                files = sorted(Path(result).glob("*.pdf"))
                self.assertEqual(total, len(expected))
                self.assertEqual([texts(path) for path in files], expected)

    def test_invalid_grouped_split_leaves_no_output(self):
        for options in ({"ranges": "1, 4"}, {"pages_per_file": "0"}, {"pages_per_file": "4"}, {"pages_per_file": "1.5"}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                do_split_grouped(self.source, "invalid", self.folder, **options)
        self.assertFalse((self.folder / "invalid").exists())
        self.assertFalse(list(self.folder.glob(".fredit-*")))

    def test_split_duplicate_or_wrong_number_names(self):
        for names in (["one"], ["same", "SAME.pdf", "other"], ["one", "../two", "three"]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                do_split_all(self.source, "bad_names", self.folder, names=names)
        self.assertFalse((self.folder / "bad_names").exists())

    def test_batch_rollback_on_processing_failure(self):
        def fail(value):
            if value > 0.5:
                raise RuntimeError("Simulated write failure")
        with self.assertRaises(RuntimeError):
            do_split_all(self.source, "unfinished", self.folder, progress_callback=fail)
        self.assertFalse((self.folder / "unfinished").exists())
        self.assertFalse(list(self.folder.glob(".fredit-*")))

    def test_existing_batch_folder_unchanged(self):
        target = self.folder / "existing"
        target.mkdir()
        (target / "keep.txt").write_text("keep")
        with self.assertRaises(FileExistsError):
            do_split_all(self.source, "existing", self.folder)
        self.assertEqual((target / "keep.txt").read_text(), "keep")

    def test_merge_multiple_sources_and_custom_order(self):
        second = make_pdf(self.folder / "second.pdf", ("Second A", "Second B"))
        third = make_pdf(self.folder / "third.pdf", ("Third A",))
        sequence = [{"filepath": third, "page_idx": 0}, {"filepath": self.source, "page_idx": 2},
                    {"filepath": second, "page_idx": 1}, {"filepath": self.source, "page_idx": 0}]
        output = do_merge_pdfs(sequence, "merged", self.folder)
        self.assertEqual(texts(output), ["Third A", "Page C", "Second B", "Page A"])

    def test_legacy_merge_signature_supported(self):
        output = do_merge_pdfs([{"file_idx": 1, "page_idx": 1}], "legacy", self.folder, self.source)
        self.assertEqual(texts(output), ["Page B"])

    def test_empty_or_invalid_merge_no_output(self):
        for sequence in ([], [{"filepath": self.source, "page_idx": 9}], [{"file_idx": 9, "page_idx": 0}]):
            with self.subTest(sequence=sequence), self.assertRaises(ValueError):
                do_merge_pdfs(sequence, "invalid", self.folder)
        self.assertFalse((self.folder / "invalid.pdf").exists())

    def test_encrypted_and_corrupt_pdf_errors(self):
        locked = self.folder / "locked.pdf"
        with fitz.open(self.source) as doc:
            doc.save(locked, encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="test", owner_pw="owner")
        bad = self.folder / "bad.pdf"
        bad.write_text("not a PDF")
        for source in (locked, bad):
            with self.subTest(source=source), self.assertRaises(ValueError):
                with open_pdf(source):
                    pass

    def test_compress_text_preserved_and_never_larger(self):
        original, size, reduction, output = do_compress_pdf(self.source, "compressed", self.folder, "Sedang (Seimbang)", 100)
        self.assertLessEqual(size, original)
        self.assertGreaterEqual(reduction, 0)
        self.assertEqual(texts(output), texts(self.source))

    def make_image_pdf(self, mode="RGB", transparent=False):
        source = self.folder / f"image_{mode}.pdf"
        image = Image.effect_noise((1200, 1600), 70).convert(mode)
        if transparent:
            image = image.convert("RGBA")
            image.putalpha(100)
        with io.BytesIO() as buffer:
            image.save(buffer, format="PNG")
            data = buffer.getvalue()
        image.close()
        with fitz.open() as doc:
            page = doc.new_page(width=360, height=480)
            xref = page.insert_image(fitz.Rect(36, 36, 324, 420), stream=data)
            page.insert_text((36, 450), "Image document")
            page = doc.new_page(width=360, height=480)
            page.insert_image(fitz.Rect(72, 72, 216, 264), xref=xref)
            page.insert_text((36, 450), "Shared image")
            doc.save(source)
        return source

    def test_grayscale_and_shared_images_compressed_once_at_actual_dpi(self):
        source = self.make_image_pdf(mode="L")
        progress = []
        original, size, _, output = do_compress_pdf(source, "gray", self.folder, "Sedang (Seimbang)", 100, progress.append)
        self.assertLess(size, original)
        self.assertEqual(texts(output), ["Image document", "Shared image"])
        with fitz.open(output) as doc:
            info = doc[0].get_images()[0]
            self.assertLessEqual(abs(info[2] - 400), 1)
            self.assertLessEqual(abs(info[3] - 533), 1)
            self.assertEqual(doc[1].get_images()[0][0], info[0])
        self.assertEqual(progress[-1], 1)
        self.assertEqual(progress, sorted(progress))

    def test_transparency_render_preserved(self):
        source = self.make_image_pdf(transparent=True)
        _, _, _, output = do_compress_pdf(source, "transparent", self.folder, "Tinggi (Ukuran Kecil)", 72)
        with fitz.open(source) as before, fitz.open(output) as after:
            for i in range(len(before)):
                self.assertEqual(hashlib.sha256(before[i].get_pixmap().samples).hexdigest(),
                                 hashlib.sha256(after[i].get_pixmap().samples).hexdigest())

    def test_compression_info_and_invalid_parameters(self):
        _, pages, images = get_compress_info(self.source)
        self.assertEqual((pages, images), (3, 0))
        with self.assertRaises(ValueError):
            do_compress_pdf(self.source, "bad", self.folder, "invalid", 100)
        with self.assertRaises(ValueError):
            do_compress_pdf(self.source, "bad", self.folder, "Sedang (Seimbang)", 0)

    def test_assets_resolve_from_another_working_directory(self):
        import os
        old = os.getcwd()
        try:
            os.chdir(self.folder)
            self.assertTrue(Path(resource_path("assets/fredit_icon.ico")).is_file())
        finally:
            os.chdir(old)


if __name__ == "__main__":
    unittest.main()
