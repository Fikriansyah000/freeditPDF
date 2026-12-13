"""Launch the local Freedit PDF workspace."""
import logging

from ui.app_window import PDFSplitterApp

if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    app = PDFSplitterApp()
    app.mainloop()
