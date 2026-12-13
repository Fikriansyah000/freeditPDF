import tkinter as tk
import customtkinter as ctk
import fitz
from PIL import Image, ImageTk
import os

class DNDCanvasManager:
    def __init__(self, parent_frame, font_main, font_small):
        self.frame = parent_frame
        self.font_main = font_main
        self.font_small = font_small
        self.enabled = True
        
        self.dnd_canvas = tk.Canvas(self.frame, bg="#1e1e1e", highlightthickness=0)
        self.dnd_scrollbar = ctk.CTkScrollbar(self.frame, orientation="vertical", command=self._scroll)
        self.dnd_canvas.configure(yscrollcommand=self.dnd_scrollbar.set)
        
        self.dnd_canvas.pack(side="left", fill="both", expand=True)
        self.dnd_scrollbar.pack(side="right", fill="y")
        
        # DND vars
        self._drag_data = {"item": None, "x": 0, "y": 0, "index": -1}
        self.thumb_width = 120
        self.thumb_height = 160
        self.padding = 20
        
        self.dnd_canvas.bind("<ButtonPress-1>", self.on_dnd_press)
        self.dnd_canvas.bind("<B1-Motion>", self.on_dnd_motion)
        self.dnd_canvas.bind("<ButtonRelease-1>", self.on_dnd_release)
        self.dnd_canvas.bind("<Configure>", self.redraw_dnd_grid)
        self.dnd_canvas.bind("<MouseWheel>", self.on_mousewheel)
        self.dnd_canvas.bind("<Button-4>", self.on_mousewheel)
        self.dnd_canvas.bind("<Button-5>", self.on_mousewheel)
        
        self.thumbnail_cache = {}
        self.merge_sequence = []
        self.merge_sequence_customized = False

    def create_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
            x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r,
            x1, y1 + r, x1, y1
        ]
        return self.dnd_canvas.create_polygon(points, **kwargs, smooth=True)

    def set_sequence(self, sequence):
        self.merge_sequence = sequence
        self.merge_sequence_customized = False
        self.dnd_canvas.yview_moveto(0)
        self.redraw_dnd_grid()

    def get_sequence(self):
        return self.merge_sequence

    def get_cached_thumbnail(self, filepath, page_idx):
        try:
            cache_key = (filepath, os.stat(filepath).st_mtime_ns, page_idx)
        except OSError:
            return None
        if cache_key in self.thumbnail_cache:
            return self.thumbnail_cache[cache_key]
            
        try:
            with fitz.open(filepath) as doc:
                page = doc.load_page(page_idx)
                scale = min(self.thumb_width / page.rect.width, self.thumb_height / page.rect.height)
                pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), colorspace=fitz.csRGB, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            img.thumbnail((self.thumb_width, self.thumb_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            if len(self.thumbnail_cache) >= 128:
                self.thumbnail_cache.pop(next(iter(self.thumbnail_cache)))
            self.thumbnail_cache[cache_key] = photo
            return photo
        except Exception as e:
            print(f"Error rendering thumbnail: {e}")
            return None

    def redraw_dnd_grid(self, event=None):
        self.dnd_canvas.delete("all")
        if not self.merge_sequence:
            w = self.dnd_canvas.winfo_width()
            h = self.dnd_canvas.winfo_height()
            if w < 100: w = 500
            if h < 100: h = 600
            self.dnd_canvas.create_text(
                w / 2, h / 2,
                text="Tambahkan file PDF untuk mulai\nmenyusun halaman hasil.",
                fill="gray",
                font=self.font_main,
                justify="center"
            )
            self.dnd_canvas.configure(scrollregion=(0, 0, w, h))
            return
            
        canvas_width = self.dnd_canvas.winfo_width()
        if canvas_width < 100:
            canvas_width = 500
            
        col_width = self.thumb_width + self.padding
        cols = max(1, (canvas_width - self.padding) // col_width)
        
        row_height = self.thumb_height + self.padding + 30
        rows = (len(self.merge_sequence) + cols - 1) // cols
        self.dnd_canvas.configure(scrollregion=(0, 0, canvas_width, rows * row_height + self.padding))
        top = self.dnd_canvas.canvasy(0)
        first = max(0, int(top // row_height) - 1) * cols
        last = min(len(self.merge_sequence), (int((top + self.dnd_canvas.winfo_height()) // row_height) + 2) * cols)
        for i in range(first, last):
            item = self.merge_sequence[i]
            col_idx = i % cols
            row_idx = i // cols
            
            x1 = self.padding + col_idx * col_width
            y1 = self.padding + row_idx * (self.thumb_height + self.padding + 30)
            x2 = x1 + self.thumb_width
            y2 = y1 + self.thumb_height
            
            photo = self.get_cached_thumbnail(item["filepath"], item["page_idx"])
            
            bg_color = "#3a3a3a"
            border_color = "#F57C00" if item["file_idx"] == 1 else "#0277BD"
            
            rect_id = self.create_rounded_rect(
                x1 - 4, y1 - 4, x2 + 4, y2 + 24, 12,
                fill=bg_color, outline=border_color, width=2,
                tags=f"card_{i}"
            )
            
            image_id = None
            if photo:
                image_id = self.dnd_canvas.create_image(
                    x1 + self.thumb_width // 2,
                    y1 + self.thumb_height // 2,
                    image=photo,
                    tags=f"card_{i}"
                )
                
            label_text = f"F{item['file_idx']} - Hal {item['page_idx'] + 1}"
            text_id = self.dnd_canvas.create_text(
                x1 + self.thumb_width // 2,
                y2 + 10,
                text=label_text,
                fill="white",
                font=self.font_small,
                tags=f"card_{i}"
            )
            
            item["rect_id"] = rect_id
            item["image_id"] = image_id
            item["text_id"] = text_id
            

    def on_dnd_press(self, event):
        if not self.enabled:
            return
        cx = self.dnd_canvas.canvasx(event.x)
        cy = self.dnd_canvas.canvasy(event.y)
        
        clicked = self.dnd_canvas.find_withtag("current")
        if not clicked:
            return
            
        tags = self.dnd_canvas.gettags(clicked[0])
        card_tag = [t for t in tags if t.startswith("card_")]
        if not card_tag:
            return
            
        idx = int(card_tag[0].split("_")[1])
        
        self._drag_data["item"] = card_tag[0]
        self._drag_data["index"] = idx
        self._drag_data["x"] = cx
        self._drag_data["y"] = cy
        
        # Lift animation
        rect_id = self.merge_sequence[idx]["rect_id"]
        self.dnd_canvas.itemconfig(rect_id, outline="#FFD54F", width=4)
        self.dnd_canvas.tag_raise(card_tag[0])
        
    def on_dnd_motion(self, event):
        if not self._drag_data["item"]:
            return
            
        cx = self.dnd_canvas.canvasx(event.x)
        cy = self.dnd_canvas.canvasy(event.y)
        
        dx = cx - self._drag_data["x"]
        dy = cy - self._drag_data["y"]
        
        self.dnd_canvas.move(self._drag_data["item"], dx, dy)
        self._drag_data["x"] = cx
        self._drag_data["y"] = cy
        
        self.update_dnd_indicator(cx, cy)
        
    def on_dnd_release(self, event):
        if not self._drag_data["item"]:
            return
            
        cx = self.dnd_canvas.canvasx(event.x)
        cy = self.dnd_canvas.canvasy(event.y)
        
        target_idx = self.calculate_insert_index(cx, cy)
        src_idx = self._drag_data["index"]
        if target_idx is not None and target_idx != src_idx:
            if target_idx > src_idx:
                target_idx -= 1
            item = self.merge_sequence.pop(src_idx)
            self.merge_sequence.insert(target_idx, item)
            self.merge_sequence_customized = True
            
        self._drag_data["item"] = None
        self._drag_data["index"] = -1
        
        self.dnd_canvas.delete("drop_indicator")
        self.redraw_dnd_grid()

    def calculate_insert_index(self, cx, cy):
        if not self.merge_sequence:
            return 0
            
        canvas_width = self.dnd_canvas.winfo_width()
        if canvas_width < 100:
            canvas_width = 500
        col_width = self.thumb_width + self.padding
        cols = max(1, (canvas_width - self.padding) // col_width)
        
        closest_idx = -1
        min_dist = float('inf')
        
        for i in range(len(self.merge_sequence)):
            if i == self._drag_data["index"]:
                continue
                
            col_idx = i % cols
            row_idx = i // cols
            
            x_center = self.padding + col_idx * col_width + self.thumb_width / 2
            y_center = self.padding + row_idx * (self.thumb_height + self.padding + 30) + self.thumb_height / 2
            
            dist = (cx - x_center)**2 + (cy - y_center)**2
            if dist < min_dist:
                min_dist = dist
                closest_idx = i
                
        if closest_idx == -1:
            return 0
            
        col_idx = closest_idx % cols
        x_center = self.padding + col_idx * col_width + self.thumb_width / 2
        
        if cx < x_center:
            return closest_idx
        else:
            return closest_idx + 1

    def update_dnd_indicator(self, cx, cy):
        self.dnd_canvas.delete("drop_indicator")
        if not self.merge_sequence:
            return
            
        target_idx = self.calculate_insert_index(cx, cy)
        canvas_width = self.dnd_canvas.winfo_width()
        if canvas_width < 100:
            canvas_width = 500
        col_width = self.thumb_width + self.padding
        cols = max(1, (canvas_width - self.padding) // col_width)
        
        N = len(self.merge_sequence)
        
        if target_idx < N:
            col_idx = target_idx % cols
            row_idx = target_idx // cols
            x = self.padding + col_idx * col_width - self.padding / 2
            y1 = self.padding + row_idx * (self.thumb_height + self.padding + 30) - 5
            y2 = y1 + self.thumb_height + 30
        else:
            last_idx = N - 1
            col_idx = last_idx % cols
            row_idx = last_idx // cols
            x = self.padding + col_idx * col_width + self.thumb_width + self.padding / 2
            y1 = self.padding + row_idx * (self.thumb_height + self.padding + 30) - 5
            y2 = y1 + self.thumb_height + 30
            
        self.dnd_canvas.create_line(
            x, y1, x, y2,
            fill="#FFB300", width=4, dash=(4, 2), tags="drop_indicator"
        )

    def _scroll(self, *args):
        self.dnd_canvas.yview(*args)
        self.redraw_dnd_grid()

    def on_mousewheel(self, event):
        if self._drag_data["item"]:
            return "break"
        if event.num == 4:
            self.dnd_canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.dnd_canvas.yview_scroll(1, "units")
        else:
            self.dnd_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        self.redraw_dnd_grid()
        return "break"
