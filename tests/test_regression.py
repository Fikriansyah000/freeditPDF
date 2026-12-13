"""Regression tests for local files and the worker/UI boundary."""
import queue
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.pdf_job import run_pdf_job
from core.pdf_ops import do_split_custom
from test_pdf_ops import make_pdf, texts


class LocalOutputTests(unittest.TestCase):
    def test_unicode_path_without_network(self):
        with tempfile.TemporaryDirectory() as tmp, patch(
            "socket.socket.connect", side_effect=AssertionError("Unexpected network connection")
        ) as connect:
            folder = Path(tmp) / "Berkas Édisi 一"
            folder.mkdir()
            source = make_pdf(folder / "Ringkasan ①.pdf")
            result = do_split_custom(source, "3, 1", "Salinan ②", folder)
            self.assertEqual(texts(result), ["Page C", "Page A"])
            connect.assert_not_called()

    def test_save_failure_reports_error_and_cleans_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = make_pdf(folder / "contoh.pdf")
            events = queue.Queue()
            with patch("core.pdf_ops.PdfWriter.write", side_effect=OSError("Disk penuh")), \
                    self.assertLogs("core.pdf_job", level="ERROR"):
                run_pdf_job(events, mode="custom", source=source, value="2", filename="hasil",
                            folder=folder, names=None, sequence=None, level=None, dpi=None)
            self.assertEqual(events.get_nowait(), ("progress", 1.0))
            self.assertEqual(events.get_nowait(), ("error", "Disk penuh"))
            self.assertTrue(events.empty())
            self.assertEqual(list(folder.iterdir()), [Path(source)])
            self.assertEqual(texts(source), ["Page A", "Page B", "Page C"])
