"""Fredit PDF desktop workspace. Tk widgets are only touched on the UI thread."""
from pathlib import Path
import logging
import os
import queue
import subprocess
import sys
import threading
from tkinter import StringVar, filedialog, messagebox

import customtkinter as ctk
import fitz
from PIL import Image

from core.pdf_ops import (
    COMPRESSION_LEVELS, do_compress_pdf, do_merge_pdfs, do_split_all, do_split_custom,
    do_split_grouped, open_pdf, output_path, parse_chunk_size, parse_page_ranges,
    parse_pages, validate_name,
)
from core.utils import format_file_size, resource_path, truncate_path
from ui.dnd_canvas import DNDCanvasManager

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

BG = ("#f1f5f9", "#101722")
CARD = ("#ffffff", "#1a2332")
INK = ("#17253a", "#edf2fa")
MUTED = ("#596b82", "#a6b5c9")
ACCENT = "#2563eb"
MODES = {
    "custom": ("Ambil halaman terpilih", "Simpan halaman pilihan dalam satu PDF baru.", "Simpan halaman terpilih"),
    "all": ("Pisah tiap halaman", "Simpan setiap halaman sebagai PDF tersendiri.", "Pisahkan semua halaman"),
    "ranges": ("Pisah per rentang", "Simpan setiap rentang sebagai PDF tersendiri.", "Pisahkan per rentang"),
    "chunks": ("Pisah per jumlah halaman", "Bagi dokumen menjadi beberapa PDF secara berurutan.", "Pisahkan per jumlah halaman"),
    "merge": ("Gabung PDF", "Pilih beberapa dokumen, lalu tentukan urutan halamannya.", "Gabungkan PDF"),
    "compress": ("Kompres PDF", "Perkecil gambar di dalam PDF dengan kualitas yang Anda pilih.", "Kompres dan simpan"),
}
SPLIT_MODES = ("custom", "all", "ranges", "chunks")
SPLIT_CHOICES = {MODES[mode][0]: mode for mode in SPLIT_MODES}
BATCH_SPLIT_MODES = ("all", "ranges", "chunks")


class PDFSplitterApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Fredit PDF")
        self.geometry("1220x820")
        self.minsize(1080, 720)
        self.configure(fg_color=BG)
        try:
            self.iconbitmap(resource_path("assets/fredit_icon.ico"))
        except Exception:
            logging.getLogger(__name__).debug("Ikon jendela tidak tersedia.", exc_info=True)
        self.font_main = ctk.CTkFont(family="Segoe UI", size=14)
        self.font_small = ctk.CTkFont(family="Segoe UI", size=12)
        self.font_title = ctk.CTkFont(family="Segoe UI", size=16, weight="bold")
        self.font_header = ctk.CTkFont(family="Segoe UI", size=28, weight="bold")
        self.mode = "custom"
        self.split_mode = self.mode
        self.pdf_filepath = None
        self.source_pages = 0
        self.merge_files = []
        self.merge_signature = None
        self.doc = None
        self.current_page = 0
        self.preview_after = None
        self.events = queue.Queue()
        self.busy = False
        self.last_output = None
        self.output_dir = None
        self.output_names = {
            "custom": "halaman_terpilih", "all": "hasil_pisah", "ranges": "hasil_rentang",
            "chunks": "hasil_bagian", "merge": "gabungan", "compress": "hasil_kompres",
        }
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.close_app)
        self.bind("<Control-o>", lambda event: self.choose_source() if not self.busy else None)
        self.after(80, self._drain_events)
        self.switch_mode("custom")

    def label(self, parent, text, **kwargs):
        kwargs.setdefault("font", self.font_main)
        kwargs.setdefault("text_color", INK)
        return ctk.CTkLabel(parent, text=text, **kwargs)

    def button(self, parent, text, command, secondary=False, **kwargs):
        kwargs.setdefault("height", 38)
        kwargs.setdefault("corner_radius", 8)
        kwargs.setdefault("font", self.font_main)
        if secondary:
            kwargs.update(fg_color=("#e8eef8", "#293950"), hover_color=("#d7e3f6", "#364c6b"), text_color=INK)
        else:
            kwargs.update(fg_color=ACCENT, hover_color="#1d4ed8")
        return ctk.CTkButton(parent, text=text, command=command, **kwargs)

    def _build_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        sidebar = ctk.CTkFrame(self, width=190, corner_radius=0, fg_color=("#e5ecf5", "#131d2d"))
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(7, weight=1)
        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, padx=18, pady=(30, 4), sticky="ew")
        try:
            with Image.open(resource_path("assets/pdf_tools_logo.png")) as logo:
                self.logo = ctk.CTkImage(logo.copy(), size=(38, 38))
            self.label(brand, "", image=self.logo).pack(side="left", padx=(0, 8))
        except OSError:
            pass
        self.label(brand, "Fredit PDF", font=self.font_title).pack(side="left")
        self.label(sidebar, "Ruang kerja dokumen Anda", font=self.font_small, text_color=MUTED).grid(row=1, column=0, padx=18, pady=(0, 28), sticky="w")
        self.nav = {}
        sections = (("split", "Pisah PDF"), ("merge", MODES["merge"][0]), ("compress", MODES["compress"][0]))
        for row, (key, title) in enumerate(sections, start=2):
            command = lambda section=key: self.switch_mode(self.split_mode if section == "split" else section)
            self.nav[key] = self.button(sidebar, title, command, secondary=True, anchor="w", height=44)
            self.nav[key].grid(row=row, column=0, padx=14, pady=4, sticky="ew")
        self.label(sidebar, "LOKAL & OFFLINE", font=self.font_small, text_color=MUTED).grid(row=8, column=0, padx=18, pady=(12, 2), sticky="w")
        self.label(sidebar, "PDF diproses di perangkat\nAnda, tanpa unggah file.", justify="left", font=self.font_small, text_color=MUTED).grid(row=9, column=0, padx=18, pady=(0, 16), sticky="w")
        self.theme = ctk.CTkOptionMenu(sidebar, values=["Sistem", "Terang", "Gelap"], command=self.change_theme, font=self.font_main, width=150, height=34)
        self.theme.grid(row=10, column=0, padx=18, pady=(0, 22), sticky="ew")
        self.theme.set("Sistem")

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, padx=24, pady=24, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(2, weight=1)
        self.heading = self.label(main, "", font=self.font_header, anchor="w")
        self.heading.grid(row=0, column=0, sticky="ew")
        self.description = self.label(main, "", text_color=MUTED, anchor="w")
        self.description.grid(row=1, column=0, pady=(2, 20), sticky="ew")
        workspace = ctk.CTkFrame(main, fg_color="transparent")
        workspace.grid(row=2, column=0, sticky="nsew")
        workspace.grid_columnconfigure(0, weight=0, minsize=370)
        workspace.grid_columnconfigure(1, weight=1)
        workspace.grid_rowconfigure(0, weight=1)
        controls = ctk.CTkFrame(workspace, width=370, fg_color=CARD, corner_radius=14)
        controls.grid(row=0, column=0, padx=(0, 16), sticky="nsew")
        controls.grid_columnconfigure(0, weight=1)
        controls.grid_rowconfigure(1, weight=1)
        self.source_card = ctk.CTkFrame(controls, fg_color="transparent")
        self.source_card.grid(row=0, column=0, padx=20, pady=(18, 8), sticky="ew")
        self.source_card.grid_columnconfigure(0, weight=1)
        self.label(self.source_card, "Dokumen sumber", font=self.font_title).grid(row=0, column=0, sticky="w")
        self.pick_button = self.button(self.source_card, "Pilih file PDF", self.choose_source, secondary=True)
        self.pick_button.grid(row=1, column=0, pady=(10, 8), sticky="ew")
        self.source_name = self.label(self.source_card, "Belum ada file dipilih", wraplength=310, anchor="w", justify="left")
        self.source_name.grid(row=2, column=0, sticky="ew")
        self.source_info = self.label(self.source_card, "Pilih PDF untuk mulai bekerja.", text_color=MUTED, font=self.font_small)
        self.source_info.grid(row=3, column=0, pady=(0, 2), sticky="w")
        self.split_controls = ctk.CTkFrame(self.source_card, fg_color="transparent")
        self.split_controls.grid(row=4, column=0, pady=(10, 0), sticky="ew")
        self.split_controls.grid_columnconfigure(0, weight=1)
        self.label(self.split_controls, "Mode pemisahan", font=self.font_small, text_color=MUTED).grid(row=0, column=0, sticky="w")
        self.split_choice = ctk.CTkOptionMenu(
            self.split_controls, values=list(SPLIT_CHOICES), font=self.font_main, height=36,
            command=lambda title: self.switch_mode(SPLIT_CHOICES[title]),
        )
        self.split_choice.grid(row=1, column=0, pady=(4, 0), sticky="ew")

        self.forms = {}
        for mode in MODES:
            form = ctk.CTkScrollableFrame(controls, fg_color="transparent", corner_radius=0)
            form.grid_columnconfigure(0, weight=1)
            self.forms[mode] = form
        self._build_forms()
        output = ctk.CTkFrame(controls, fg_color=("#f8fafc", "#172031"), corner_radius=10)
        output.grid(row=2, column=0, padx=14, pady=(4, 14), sticky="ew")
        output.grid_columnconfigure(0, weight=1)
        self.output_label = self.label(output, "Nama file hasil", font=self.font_main)
        self.output_label.grid(row=0, column=0, padx=14, pady=(12, 4), sticky="w")
        self.filename = ctk.CTkEntry(output, font=self.font_main, height=36)
        self.filename.grid(row=1, column=0, padx=14, sticky="ew")
        self.folder_label = self.label(output, "Belum ada folder tujuan", text_color=MUTED, font=self.font_small, anchor="w")
        self.folder_label.grid(row=2, column=0, padx=14, pady=(10, 4), sticky="ew")
        self.folder_button = self.button(output, "Pilih folder penyimpanan", self.choose_folder, secondary=True, height=32)
        self.folder_button.grid(row=3, column=0, padx=14, pady=(0, 12), sticky="ew")
        self.run_button = self.button(output, "", self.run_operation, height=44)
        self.run_button.grid(row=4, column=0, padx=14, pady=(0, 14), sticky="ew")

        self.preview = ctk.CTkFrame(workspace, fg_color=CARD, corner_radius=14)
        self.preview.grid(row=0, column=1, sticky="nsew")
        self.preview.grid_columnconfigure(0, weight=1)
        self.preview.grid_rowconfigure(2, weight=1)
        self.preview_title = self.label(self.preview, "Pratinjau dokumen", font=self.font_title, anchor="w")
        self.preview_title.grid(row=0, column=0, padx=20, pady=(18, 4), sticky="ew")
        self.preview_hint = self.label(self.preview, "Periksa halaman sebelum menyimpan.", font=self.font_small, text_color=MUTED, anchor="w")
        self.preview_hint.grid(row=1, column=0, padx=20, pady=(0, 12), sticky="ew")
        self.preview_area = ctk.CTkFrame(self.preview, fg_color=("#e7edf5", "#111a28"), corner_radius=8)
        self.preview_area.grid(row=2, column=0, padx=14, sticky="nsew")
        self.preview_area.grid_columnconfigure(0, weight=1)
        self.preview_area.grid_rowconfigure(0, weight=1)
        self.preview_image = self.label(self.preview_area, "PDF Anda, lebih teratur.\n\nPilih dokumen untuk melihat\npratinjau halaman di sini.", justify="center", text_color=MUTED)
        self.preview_image.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.preview_area.bind("<Configure>", self._schedule_preview)
        self.dnd_frame = ctk.CTkFrame(self.preview_area, fg_color="transparent")
        self.dnd_manager = DNDCanvasManager(self.dnd_frame, ("Segoe UI", 13), ("Segoe UI", 11))
        self.pager = ctk.CTkFrame(self.preview, fg_color="transparent")
        self.pager.grid(row=3, column=0, padx=18, pady=14, sticky="ew")
        self.pager.grid_columnconfigure(1, weight=1)
        self.prev_button = self.button(self.pager, "Sebelumnya", lambda: self.change_page(-1), secondary=True, width=100, height=32)
        self.prev_button.grid(row=0, column=0)
        self.page_label = self.label(self.pager, "0 / 0", font=self.font_small)
        self.page_label.grid(row=0, column=1, padx=4)
        self.next_button = self.button(self.pager, "Berikutnya", lambda: self.change_page(1), secondary=True, width=100, height=32)
        self.next_button.grid(row=0, column=2)

        footer = ctk.CTkFrame(main, fg_color="transparent")
        footer.grid(row=3, column=0, pady=(16, 0), sticky="ew")
        footer.grid_columnconfigure(0, weight=1)
        self.status = self.label(footer, "Siap. Pilih dokumen untuk memulai.", anchor="w", wraplength=680, justify="left", text_color=MUTED)
        self.status.grid(row=0, column=0, sticky="ew")
        self.open_button = self.button(footer, "Buka folder hasil", self.open_output, secondary=True, width=145, height=32, state="disabled")
        self.open_button.grid(row=0, column=1, padx=(12, 0))
        self.progress = ctk.CTkProgressBar(footer, height=5)
        self.progress.grid(row=1, column=0, columnspan=2, pady=(10, 0), sticky="ew")
        self.progress.set(0)

    def _build_forms(self):
        self._build_split_forms()
        form = self.forms["merge"]
        self.label(form, "Dokumen yang digabung", font=self.font_title).grid(row=0, column=0, padx=6, pady=(8, 4), sticky="w")
        self.label(form, "Kosongkan kolom halaman untuk mengambil\nseluruh halaman dari dokumen tersebut.", text_color=MUTED, font=self.font_small, justify="left").grid(row=1, column=0, padx=6, pady=(0, 8), sticky="w")
        self.add_merge_button = self.button(form, "Tambah file PDF", self.choose_merge_files, secondary=True)
        self.add_merge_button.grid(row=2, column=0, padx=6, pady=4, sticky="ew")
        self.merge_list = ctk.CTkFrame(form, fg_color="transparent")
        self.merge_list.grid(row=3, column=0, padx=6, sticky="ew")
        self.merge_list.grid_columnconfigure(0, weight=1)
        self.arrange_button = self.button(form, "Susun halaman dengan drag & drop", self.show_arrangement)
        self.arrange_button.grid(row=4, column=0, padx=6, pady=(12, 6), sticky="ew")
        self.reset_merge_button = self.button(form, "Kembalikan urutan dokumen", self.reset_arrangement, secondary=True, height=32)
        self.reset_merge_button.grid(row=5, column=0, padx=6, pady=(0, 8), sticky="ew")
        form = self.forms["compress"]
        self.label(form, "Kualitas kompresi", font=self.font_title).grid(row=0, column=0, padx=6, pady=(8, 6), sticky="w")
        self.level = ctk.CTkOptionMenu(form, values=list(COMPRESSION_LEVELS), font=self.font_main, height=38)
        self.level.grid(row=1, column=0, padx=6, sticky="ew")
        self.level.set("Sedang (Seimbang)")
        self.label(form, "Resolusi gambar", font=self.font_main).grid(row=2, column=0, padx=6, pady=(16, 6), sticky="w")
        self.dpi = ctk.CTkOptionMenu(form, values=["150 DPI", "100 DPI", "72 DPI"], font=self.font_main, height=38)
        self.dpi.grid(row=3, column=0, padx=6, sticky="ew")
        self.dpi.set("100 DPI")
        self.label(form, "DPI lebih rendah menghasilkan gambar\nyang lebih kecil dan kurang tajam.\n\nTeks tetap dapat dipilih. Gambar transparan\ndipertahankan. PDF yang sudah optimal\nmungkin tidak berkurang ukurannya.", text_color=MUTED, font=self.font_small, justify="left").grid(row=4, column=0, padx=6, pady=12, sticky="w")

    def _build_split_forms(self):
        self.split_entries = {}
        self.split_summaries = {}
        fields = {
            "custom": ("Halaman yang diambil", "Misalnya 3, 1-2. Urutan penulisan menentukan urutan halaman dalam hasil."),
            "ranges": ("Rentang per file", "Misalnya 1-3, 4-6, 9 untuk membuat tiga file PDF. Pisahkan rentang dengan koma."),
            "chunks": ("Jumlah halaman per file", "Misalnya 5. Sisa halaman masuk ke file terakhir."),
        }
        for mode, (title, hint) in fields.items():
            form = self.forms[mode]
            self.label(form, title, font=self.font_title).grid(row=0, column=0, padx=6, pady=(8, 6), sticky="w")
            value = StringVar(master=self)
            entry = ctk.CTkEntry(form, textvariable=value, font=self.font_main, height=38)
            entry.grid(row=1, column=0, padx=6, sticky="ew")
            self.split_entries[mode] = entry
            self.label(form, hint, text_color=MUTED, font=self.font_small, wraplength=300, justify="left").grid(row=2, column=0, padx=6, pady=8, sticky="w")
            summary = self.label(form, "", font=self.font_small, wraplength=300, justify="left")
            summary.grid(row=3, column=0, padx=6, sticky="w")
            self.split_summaries[mode] = summary
            value.trace_add("write", self._selection_changed)

        form = self.forms["all"]
        summary = self.label(form, "", font=self.font_title, wraplength=300, justify="left")
        summary.grid(row=0, column=0, padx=6, pady=(8, 4), sticky="w")
        self.split_summaries["all"] = summary
        self.custom_names = ctk.CTkCheckBox(form, text="Gunakan nama per halaman", font=self.font_main, command=self._toggle_names)
        self.custom_names.grid(row=1, column=0, padx=6, pady=6, sticky="w")
        self.names_hint = self.label(form, "Satu nama per baris, sesuai urutan halaman.", text_color=MUTED, font=self.font_small, wraplength=300, justify="left")
        self.names_hint.grid(row=2, column=0, padx=6, pady=(0, 4), sticky="w")
        self.names_box = ctk.CTkTextbox(form, height=108, font=self.font_main, border_width=1)
        self.names_box.grid(row=3, column=0, padx=6, pady=(0, 8), sticky="ew")
        self._toggle_names()

    def switch_mode(self, mode):
        if self.busy:
            return
        previous = self.mode
        if self.filename.get():
            self.output_names[self.mode] = self.filename.get()
        self.mode = mode
        is_split = mode in SPLIT_MODES
        active_section = "split" if is_split else mode
        if is_split:
            self.split_mode = mode
            self.split_choice.set(MODES[mode][0])
            self.split_controls.grid()
        else:
            self.split_controls.grid_remove()
        for key, button in self.nav.items():
            button.configure(fg_color=ACCENT if key == active_section else ("#e5ecf5", "#131d2d"), text_color="white" if key == active_section else INK)
        title, description, action = MODES[mode]
        self.heading.configure(text="Pisah PDF" if is_split else title)
        self.description.configure(text=description)
        for form in self.forms.values():
            form.grid_forget()
        self.forms[mode].grid(row=1, column=0, padx=12, pady=2, sticky="nsew")
        if mode == "merge":
            self.source_card.grid_remove()
        else:
            self.source_card.grid()
        self.output_label.configure(text="Nama folder hasil" if mode in BATCH_SPLIT_MODES else "Nama file hasil (.pdf)")
        self.filename.delete(0, "end")
        self.filename.insert(0, self.output_names[mode])
        self.run_button.configure(text=action)
        if mode == "merge":
            self._show_grid()
        elif is_split and previous in SPLIT_MODES and self.doc:
            self._schedule_preview()
        elif self.pdf_filepath:
            self.load_preview(self.pdf_filepath)
        else:
            self.clear_preview()
        self._selection_changed()
        self._update_ready()

    def change_theme(self, value):
        ctk.set_appearance_mode({"Sistem": "System", "Terang": "Light", "Gelap": "Dark"}[value])

    def _update_ready(self):
        ready = bool(self.merge_files) if self.mode == "merge" else bool(self.pdf_filepath)
        self.run_button.configure(state="normal" if ready and not self.busy else "disabled")
        self.prev_button.configure(state="normal" if self.doc and self.current_page > 0 else "disabled")
        self.next_button.configure(state="normal" if self.doc and self.current_page < len(self.doc) - 1 else "disabled")

    def choose_source(self):
        if self.busy:
            return
        if self.mode == "merge":
            return self.choose_merge_files()
        filepath = filedialog.askopenfilename(parent=self, title="Pilih dokumen PDF", filetypes=[("Dokumen PDF", "*.pdf")])
        if filepath:
            self.set_source(filepath)

    def set_source(self, filepath):
        try:
            with open_pdf(filepath) as doc:
                total = len(doc)
            self.load_preview(filepath)
            self.pdf_filepath = str(filepath)
            self.source_pages = total
            self.source_name.configure(text=Path(filepath).name)
            self.source_info.configure(text=f"{total} halaman  |  {format_file_size(Path(filepath).stat().st_size)}")
            if not self.output_dir:
                self.set_output_dir(str(Path(filepath).resolve().parent))
            self._selection_changed()
            self.status.configure(text="Dokumen siap. Atur hasil, lalu simpan.", text_color=MUTED)
            self._update_ready()
            return True
        except Exception as exc:
            self.show_error(exc)
            return False

    def choose_folder(self):
        if self.busy:
            return
        folder = filedialog.askdirectory(parent=self, title="Pilih folder penyimpanan", initialdir=self.output_dir or str(Path.home()))
        if folder:
            self.set_output_dir(folder)

    def set_output_dir(self, folder):
        self.output_dir = folder
        self.folder_label.configure(text=truncate_path(folder, 45))

    def _toggle_names(self):
        enabled = self.custom_names.get()
        self.names_box.configure(state="normal" if enabled and not self.busy else "disabled")
        for widget in (self.names_hint, self.names_box):
            if enabled:
                widget.grid()
            else:
                widget.grid_remove()

    def _selection_changed(self, *_):
        mode = self.mode
        if mode not in SPLIT_MODES:
            return
        summary = self.split_summaries[mode]
        total = self.source_pages
        value = self.split_entries[mode].get().strip() if mode in self.split_entries else ""
        text = ""
        color = ("#1d4ed8", "#93c5fd")
        try:
            if total and mode == "all":
                text = f"{total} file PDF akan dibuat"
            elif total and value:
                if mode == "chunks":
                    size = parse_chunk_size(value, total)
                    text = f"{(total + size - 1) // size} file PDF akan dibuat"
                else:
                    ranges = parse_page_ranges(value, total)
                    if mode == "ranges":
                        text = f"{len(ranges)} file PDF akan dibuat"
                    else:
                        text = f"{sum(map(len, ranges))} halaman akan disimpan dalam 1 PDF"
        except ValueError as exc:
            text = str(exc)
            color = ("#b45309", "#fbbf24")
        summary.configure(text=text, text_color=color)

    def choose_merge_files(self):
        if self.busy:
            return
        paths = filedialog.askopenfilenames(parent=self, title="Pilih PDF untuk digabung", filetypes=[("Dokumen PDF", "*.pdf")])
        for path in paths:
            self.add_merge_file(path)
        if paths:
            self._show_grid()

    def add_merge_file(self, filepath):
        try:
            with open_pdf(filepath) as doc:
                total = len(doc)
            key = max((item["file_idx"] for item in self.merge_files), default=0) + 1
            card = ctk.CTkFrame(self.merge_list, fg_color=("#f1f5f9", "#243247"), corner_radius=8)
            card.pack(fill="x", pady=5)
            card.grid_columnconfigure(0, weight=1)
            self.label(card, f"F{key}  {Path(filepath).name}", font=self.font_main, anchor="w", wraplength=240, justify="left").grid(row=0, column=0, padx=10, pady=(8, 0), sticky="ew")
            self.label(card, f"{total} halaman", text_color=MUTED, font=self.font_small).grid(row=1, column=0, padx=10, sticky="w")
            entry = ctk.CTkEntry(card, placeholder_text="Semua halaman / contoh: 1-3, 5", font=self.font_small, height=32)
            entry.grid(row=2, column=0, columnspan=2, padx=10, pady=(5, 8), sticky="ew")
            entry.bind("<KeyRelease>", self._merge_changed)
            item = {"file_idx": key, "filepath": str(filepath), "total": total, "entry": entry, "card": card}
            self.button(card, "Hapus", lambda: self.remove_merge_file(item), secondary=True, width=58, height=26).grid(row=0, column=1, padx=(0, 8), pady=(8, 0))
            self.button(card, "Tinjau", lambda: self.load_preview(filepath), secondary=True, width=58, height=26).grid(row=1, column=1, padx=(0, 8), pady=3)
            self.merge_files.append(item)
            self.merge_signature = None
            if not self.output_dir:
                self.set_output_dir(str(Path(filepath).resolve().parent))
            self._update_ready()
            return True
        except Exception as exc:
            self.show_error(exc)
            return False

    def remove_merge_file(self, item):
        if self.busy:
            return
        self.merge_files.remove(item)
        item["card"].destroy()
        self.merge_signature = None
        self.dnd_manager.thumbnail_cache.clear()
        self._show_grid()
        self._update_ready()

    def _merge_changed(self, event=None):
        # Keep the previous arrangement until the selection is validated again.
        self.status.configure(text="Pilihan diubah. Klik Susun halaman atau Gabungkan untuk menerapkannya.", text_color=MUTED)

    def build_merge_sequence(self, force=False):
        signature = tuple((item["file_idx"], item["filepath"], item["entry"].get().strip()) for item in self.merge_files)
        if not force and signature == self.merge_signature:
            return self.dnd_manager.get_sequence()
        sequence = []
        for item in self.merge_files:
            value = item["entry"].get().strip()
            with open_pdf(item["filepath"]) as doc:
                total = len(doc)
            try:
                indices = parse_pages(value, total) if value else range(total)
            except ValueError as exc:
                raise ValueError(f"{Path(item['filepath']).name}: {exc}") from exc
            sequence.extend({"file_idx": item["file_idx"], "filepath": item["filepath"], "page_idx": index} for index in indices)
        self.dnd_manager.set_sequence(sequence)
        self.merge_signature = signature
        return sequence

    def _show_grid(self):
        self.preview_image.grid_remove()
        self.dnd_frame.grid(row=0, column=0, sticky="nsew")
        self.pager.grid_remove()
        self.preview_title.configure(text="Urutan halaman hasil")
        self.preview_hint.configure(text="Seret kartu untuk mengubah urutan. Label F menunjukkan file sumber.")
        self.preview_hint.configure(wraplength=420, justify="left")
        # Do not silently use a stale valid sequence after invalid input.
        try:
            sequence = self.build_merge_sequence()
            self.status.configure(text=f"{len(self.merge_files)} dokumen, {len(sequence)} halaman siap digabung.", text_color=MUTED)
        except ValueError as exc:
            self.dnd_manager.set_sequence([])
            self.merge_signature = None
            self.status.configure(text=str(exc), text_color=("#b45309", "#fbbf24"))

    def show_arrangement(self):
        if self.busy:
            return
        try:
            self.build_merge_sequence()
            self._show_grid()
        except Exception as exc:
            self.show_error(exc)

    def reset_arrangement(self):
        if self.busy:
            return
        try:
            self.build_merge_sequence(force=True)
            self._show_grid()
        except Exception as exc:
            self.show_error(exc)

    def load_preview(self, filepath):
        # Validate before replacing the previous, still-usable preview.
        with open_pdf(filepath):
            pass
        document = fitz.open(filepath)
        if self.doc:
            self.doc.close()
        self.doc = document
        self.current_page = 0
        self.dnd_frame.grid_remove()
        self.preview_image.grid()
        self.pager.grid()
        self.preview_title.configure(text="Pratinjau dokumen")
        self.preview_hint.configure(text=Path(filepath).name, wraplength=420)
        self.render_preview()

    def clear_preview(self):
        if self.doc:
            self.doc.close()
        self.doc = None
        self.dnd_frame.grid_remove()
        self.preview_image.grid()
        self.preview_image.configure(image=None, text="PDF Anda, lebih teratur.\n\nPilih dokumen untuk melihat\npratinjau halaman di sini.")
        self.pager.grid()
        self.page_label.configure(text="0 / 0")
        self.preview_title.configure(text="Pratinjau dokumen")
        self.preview_hint.configure(text="Periksa halaman sebelum menyimpan.")

    def _schedule_preview(self, event=None):
        if self.preview_after:
            self.after_cancel(self.preview_after)
        self.preview_after = self.after(150, self.render_preview)

    def render_preview(self):
        self.preview_after = None
        if not self.doc or not self.preview_image.winfo_ismapped():
            return
        try:
            page = self.doc[self.current_page]
            width = max(180, self.preview_area.winfo_width() - 30)
            height = max(180, self.preview_area.winfo_height() - 30)
            scale = min(width / page.rect.width, height / page.rect.height, 2)
            pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), colorspace=fitz.csRGB, alpha=False)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            self.preview_photo = ctk.CTkImage(light_image=image, dark_image=image, size=(pix.width, pix.height))
            self.preview_image.configure(image=self.preview_photo, text="")
            self.page_label.configure(text=f"{self.current_page + 1} / {len(self.doc)}")
            self._update_ready()
        except Exception as exc:
            self.status.configure(text=f"Pratinjau tidak tersedia: {exc}", text_color=("#b45309", "#fbbf24"))

    def change_page(self, delta):
        if self.doc and 0 <= self.current_page + delta < len(self.doc):
            self.current_page += delta
            self.render_preview()

    def run_operation(self):
        if self.busy:
            return
        try:
            mode = self.mode
            filename = validate_name(self.filename.get())
            folder = self.output_dir
            if not folder or not Path(folder).is_dir():
                raise ValueError("Pilih folder penyimpanan yang tersedia.")
            source = self.pdf_filepath
            if mode != "merge" and not source:
                raise ValueError("Pilih dokumen PDF terlebih dahulu.")
            names = None
            sequence = None
            value = self.split_entries[mode].get().strip() if mode in self.split_entries else ""
            if mode in BATCH_SPLIT_MODES:
                if (Path(folder) / filename).exists():
                    raise FileExistsError("Folder hasil sudah ada. Gunakan nama folder baru.")
            if mode in ("custom", "ranges"):
                parse_page_ranges(value, self.source_pages)
            elif mode == "chunks":
                parse_chunk_size(value, self.source_pages)
            elif mode == "all":
                if self.custom_names.get():
                    names = self.names_box.get("1.0", "end-1c").strip().splitlines()
                    if len(names) != self.source_pages:
                        raise ValueError(f"Masukkan {self.source_pages} nama, satu nama per baris.")
                    names = [validate_name(name) for name in names]
            elif mode == "merge":
                sequence = [{key: item[key] for key in ("file_idx", "filepath", "page_idx")} for item in self.build_merge_sequence()]
                if not sequence:
                    raise ValueError("Tambahkan file PDF untuk digabungkan.")
            if mode not in BATCH_SPLIT_MODES:
                output_path(filename, folder, [item["filepath"] for item in sequence] if sequence else [source])
            level = self.level.get()
            dpi = int(self.dpi.get().split()[0])
        except Exception as exc:
            self.show_error(exc)
            return

        self.busy = True
        self._set_busy(True)
        self.progress.set(0)
        self.status.configure(text="Sedang memproses PDF. Mohon tunggu...", text_color=MUTED)

        def worker():
            def progress(value):
                self.events.put(("progress", value))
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
                    message += f"Berkurang {reduction:.1f}%." if reduction > 0 else "PDF sudah optimal; ukuran dipertahankan."
                self.events.put(("done", (result, message)))
            except Exception as exc:
                logging.getLogger(__name__).exception("Proses PDF gagal")
                self.events.put(("error", str(exc)))

        # Non-daemon: closing Windows during processing must not truncate results.
        threading.Thread(target=worker, name="fredit-pdf-worker", daemon=False).start()

    def _set_busy(self, busy):
        state = "disabled" if busy else "normal"
        for widget in [*self.nav.values(), self.pick_button, self.add_merge_button, self.folder_button,
                       self.arrange_button, self.reset_merge_button, self.filename, self.split_choice,
                       *self.split_entries.values(), self.custom_names, self.level, self.dpi]:
            widget.configure(state=state)
        self._toggle_names()
        for item in self.merge_files:
            item["entry"].configure(state=state)
        self.dnd_manager.enabled = not busy
        self.run_button.configure(text="Sedang memproses..." if busy else MODES[self.mode][2])
        self._update_ready()

    def _drain_events(self):
        progress = None
        try:
            while True:
                event, data = self.events.get_nowait()
                if event == "progress":
                    progress = data
                elif event == "done":
                    self.busy = False
                    self._set_busy(False)
                    self.last_output, message = data
                    self.status.configure(text=message, text_color=("#047857", "#6ee7b7"))
                    self.open_button.configure(state="normal")
                    progress = 1
                elif event == "error":
                    self.busy = False
                    self._set_busy(False)
                    progress = 0
                    self.show_error(data)
        except queue.Empty:
            pass
        if progress is not None:
            self.progress.set(progress)
        self.after(80, self._drain_events)

    def show_error(self, error):
        self.status.configure(text=str(error), text_color=("#b91c1c", "#fca5a5"))
        messagebox.showerror("PDF belum dapat diproses", str(error), parent=self)

    def open_output(self):
        if not self.last_output:
            return
        target = Path(self.last_output)
        folder = target if target.is_dir() else target.parent
        try:
            if sys.platform == "win32":
                os.startfile(str(folder))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except OSError as exc:
            self.show_error(exc)

    def close_app(self):
        if self.busy:
            messagebox.showinfo("Proses masih berjalan", "Tunggu sampai proses PDF selesai sebelum menutup aplikasi.", parent=self)
            return
        if self.preview_after:
            self.after_cancel(self.preview_after)
        if self.doc:
            self.doc.close()
        self.destroy()
