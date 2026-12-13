"""Render previews on the Tk thread with PDFium."""
from contextlib import closing

from pypdfium2 import PdfDocument

from core.pdf_ops import open_pdf


def open_preview(filepath):
    """Validate a replacement before the caller closes a working preview."""
    with open_pdf(filepath):
        return PdfDocument(filepath)


def render_page(document, index, max_width, max_height):
    with closing(document[index]) as page:
        width, height = page.get_size()
        if width <= 0 or height <= 0:
            raise ValueError("Ukuran halaman tidak valid.")
        scale = min(max_width / width, max_height / height, 2)
        with closing(page.render(scale=scale)) as bitmap:
            return bitmap.to_pil().copy()
