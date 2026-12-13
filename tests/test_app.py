"""Optional real-Tk integration test: set FREDIT_GUI_TESTS=1 to run."""
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from test_pdf_ops import make_pdf, texts


@unittest.skipUnless(os.environ.get("FREDIT_GUI_TESTS") == "1", "Set FREDIT_GUI_TESTS=1 for desktop integration")
class DesktopIntegrationTest(unittest.TestCase):
    def test_complete_desktop_workflows(self):
        from ui.app_window import PDFSplitterApp
        with tempfile.TemporaryDirectory() as temporary, patch("ui.app_window.messagebox.showerror") as errors:
            folder = Path(temporary)
            source = make_pdf(folder / "source.pdf")
            second = make_pdf(folder / "second.pdf", ("Second A", "Second B"))
            app = PDFSplitterApp()
            try:
                app.update()
                self.assertEqual(app.title(), "Freedit PDF")
                self.assertEqual(app.filename.get(), "halaman_terpilih")
                self.assertEqual(app.heading.cget("text"), "Pisah PDF")
                self.assertEqual(app.run_button.cget("state"), "disabled")
                self.assertTrue(app.set_source(source))
                app.update()
                app.render_preview()
                self.assertIsNotNone(app.preview_photo)
                app.change_page(1)
                self.assertEqual(app.current_page, 1)
                app.split_entries["custom"].insert(0, "3, 1")
                self.assertIn("2 halaman", app.split_summaries["custom"].cget("text"))
                app.run_operation()
                with patch("ui.app_window.messagebox.showinfo") as notice:
                    app.close_app()
                    notice.assert_called_once()
                    self.assertTrue(app.winfo_exists())
                self.wait_for_job(app)
                self.assertEqual(texts(folder / "halaman_terpilih.pdf"), ["Page C", "Page A"])

                app.switch_mode("all")
                self.assertEqual(app.current_page, 1)
                self.assertEqual(app.split_choice.get(), "Pisah tiap halaman")
                app.custom_names.select()
                app._toggle_names()
                app.names_box.insert("1.0", "Alpha\nBeta\nGamma")
                app.run_operation()
                self.wait_for_job(app)
                self.assertEqual(texts(folder / "hasil_pisah" / "Beta.pdf"), ["Page B"])

                app.switch_mode("ranges")
                app.split_entries["ranges"].insert(0, "2-3, 1")
                self.assertEqual(app.split_summaries["ranges"].cget("text"), "2 file PDF akan dibuat")
                app.run_operation()
                self.wait_for_job(app)
                self.assertEqual(texts(folder / "hasil_rentang" / "source_Bagian_1.pdf"), ["Page B", "Page C"])
                self.assertEqual(texts(folder / "hasil_rentang" / "source_Bagian_2.pdf"), ["Page A"])

                app.switch_mode("chunks")
                app.split_entries["chunks"].insert(0, "2")
                self.assertEqual(app.split_summaries["chunks"].cget("text"), "2 file PDF akan dibuat")
                app.run_operation()
                self.wait_for_job(app)
                self.assertEqual(texts(folder / "hasil_bagian" / "source_Bagian_1.pdf"), ["Page A", "Page B"])
                self.assertEqual(texts(folder / "hasil_bagian" / "source_Bagian_2.pdf"), ["Page C"])

                app.switch_mode("merge")
                self.assertTrue(app.add_merge_file(source))
                self.assertTrue(app.add_merge_file(second))
                app.merge_files[0]["entry"].insert(0, "3")
                app.show_arrangement()
                app.update()
                self.assertEqual(len(app.dnd_manager.get_sequence()), 3)
                app.dnd_manager.merge_sequence.reverse()
                app.dnd_manager.merge_sequence_customized = True
                app.switch_mode("compress")
                app.switch_mode("merge")
                self.assertEqual(app.dnd_manager.get_sequence()[0]["page_idx"], 1)
                app.run_operation()
                self.wait_for_job(app)
                self.assertEqual(texts(folder / "gabungan.pdf"), ["Second B", "Second A", "Page C"])

                # Changing a range must rebuild the sequence rather than reuse stale pages.
                app.merge_files[0]["entry"].delete(0, "end")
                app.merge_files[0]["entry"].insert(0, "1")
                app.filename.delete(0, "end")
                app.filename.insert(0, "gabungan_baru")
                app.run_operation()
                self.wait_for_job(app)
                self.assertEqual(texts(folder / "gabungan_baru.pdf"), ["Page A", "Second A", "Second B"])

                app.switch_mode("compress")
                app.run_operation()
                self.wait_for_job(app)
                self.assertEqual(texts(folder / "hasil_kompres.pdf"), ["Page A", "Page B", "Page C"])
                self.assertLessEqual((folder / "hasil_kompres.pdf").stat().st_size, Path(source).stat().st_size)
                self.assertEqual(app.open_button.cget("state"), "normal")
                self.assertFalse(errors.called, errors.call_args_list)

                app.switch_mode("merge")
                app.merge_files[0]["entry"].delete(0, "end")
                app.merge_files[0]["entry"].insert(0, "999")
                app.filename.delete(0, "end")
                app.filename.insert(0, "invalid_merge")
                app.run_operation()
                self.assertFalse(app.busy)
                self.assertTrue(errors.called)
                self.assertFalse((folder / "invalid_merge.pdf").exists())
            finally:
                app.close_app()

    def wait_for_job(self, app):
        self.assertTrue(app.busy)
        deadline = time.monotonic() + 15
        while app.busy and time.monotonic() < deadline:
            app.update()
            time.sleep(0.01)
        app.update()
        self.assertFalse(app.busy, "Background PDF operation did not finish")


if __name__ == "__main__":
    unittest.main()
