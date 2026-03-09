# ui/preview_panel.py — DV Inspector v4
# File preview panel with image and text support
import tkinter as tk
from tkinter import ttk
from ui import styles as S

class PreviewPanel(tk.Toplevel):
    def __init__(self, parent, filepath=""):
        super().__init__(parent)
        self.title("👁 Preview — DV Inspector v4")
        self.geometry("760x560")
        self.configure(bg=S.BG_DARK())
        self.filepath = filepath
        self._build()
        if filepath:
            self.load(filepath)

    def _build(self):
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=40)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="👁  PREVIEW DE ARCHIVO", bg=S.BG_HEADER(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=12, pady=8)
        self.title_lbl = tk.Label(hdr, text="", bg=S.BG_HEADER(),
                                   fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL)
        self.title_lbl.pack(side=tk.LEFT, padx=4)
        tk.Button(hdr, text="✕ Cerrar", command=self.destroy,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL,
                  relief="flat", padx=8, pady=3, cursor="hand2").pack(side=tk.RIGHT, padx=8)

        # Tab control for text/hex/image
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        # Text tab
        text_frame = tk.Frame(self.nb, bg=S.BG_INPUT())
        self.nb.add(text_frame, text="📄 Texto")
        txt_scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL)
        self.text_box = tk.Text(text_frame, bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                                 font=S.FONT_MONO, relief="flat", wrap=tk.NONE,
                                 yscrollcommand=txt_scroll.set, padx=8, pady=6,
                                 state=tk.DISABLED)
        sx = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=self.text_box.xview)
        self.text_box.configure(xscrollcommand=sx.set)
        txt_scroll.config(command=self.text_box.yview)
        txt_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        sx.pack(side=tk.BOTTOM, fill=tk.X)
        self.text_box.pack(fill=tk.BOTH, expand=True)

        # Image tab
        img_frame = tk.Frame(self.nb, bg=S.BG_DARK())
        self.nb.add(img_frame, text="🖼 Imagen")
        self.img_label = tk.Label(img_frame, bg=S.BG_DARK(),
                                   fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                                   text="Sin imagen")
        self.img_label.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def load(self, filepath):
        import os
        self.filepath = filepath
        self.title_lbl.config(text=os.path.basename(filepath))
        self.title(f"👁 Preview — {os.path.basename(filepath)}")

        from core.preview_engine import get_preview
        content, ptype = get_preview(filepath)

        if ptype == "image":
            self._show_image(filepath)
            self.nb.select(1)
        else:
            self._show_text(content)
            self.nb.select(0)

    def _show_text(self, text):
        self.text_box.config(state=tk.NORMAL)
        self.text_box.delete(1.0, tk.END)
        self.text_box.insert(tk.END, text)
        self.text_box.config(state=tk.DISABLED)

    def _show_image(self, filepath):
        try:
            from PIL import Image, ImageTk
            img = Image.open(filepath)
            # Fit to window
            img.thumbnail((720, 500))
            photo = ImageTk.PhotoImage(img)
            self.img_label.config(image=photo, text="")
            self.img_label.image = photo
        except Exception as e:
            self.img_label.config(text=f"No se pudo mostrar imagen:\n{str(e)}")
