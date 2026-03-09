# ui/clean_window.py  — v3 fixed
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
from ui import styles as S
from core.settings_manager import settings
from core import cleaner

SUPPORTED_CLEAN = {
    '.docx':'docx','.odt':'docx','.xlsx':'xlsx',
    '.pptx':'pptx','.jpg':'image','.jpeg':'image','.png':'image',
}

class CleanWindow(tk.Toplevel):

    def __init__(self, parent, initial_file=""):
        super().__init__(parent)
        self.title("🧹 Limpiar Archivo — DV Inspector v3")
        self.geometry("640x520")
        self.configure(bg=S.BG_DARK())
        self.grab_set()
        self.current_file = initial_file
        self._build()
        if initial_file: self._set_file(initial_file)

    def _build(self):
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=44)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="🧹  MODO LIMPIEZA — CLEAN FILE", bg=S.BG_HEADER(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=14, pady=10)
        tk.Label(hdr, text="Elimina metadata, comentarios y revisiones",
                 bg=S.BG_HEADER(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL).pack(side=tk.LEFT)

        # File selection
        s1 = tk.Frame(self, bg=S.BG_PANEL()); s1.pack(fill=tk.X, padx=10, pady=(10,4))
        tk.Label(s1, text="ARCHIVO A LIMPIAR", bg=S.BG_PANEL(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, padx=10, pady=(8,2))
        tk.Frame(s1, bg=S.BG_HOVER(), height=1).pack(fill=tk.X, padx=10)
        file_row = tk.Frame(s1, bg=S.BG_PANEL()); file_row.pack(fill=tk.X, padx=10, pady=6)
        self.file_label = tk.Label(file_row, text="Sin archivo seleccionado",
                                   bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(),
                                   font=S.FONT_MONO, anchor=tk.W, padx=8, width=50, relief="flat")
        self.file_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(file_row, text="Browse", command=self._browse,
                  bg=S.BG_HOVER(), fg=S.TEXT_PRIMARY(), font=S.FONT_SMALL,
                  relief="flat", padx=8, pady=4, cursor="hand2").pack(side=tk.LEFT, padx=(6,0))

        # Options
        s2 = tk.Frame(self, bg=S.BG_PANEL()); s2.pack(fill=tk.X, padx=10, pady=4)
        tk.Label(s2, text="OPCIONES DE LIMPIEZA", bg=S.BG_PANEL(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, padx=10, pady=(8,2))
        tk.Frame(s2, bg=S.BG_HOVER(), height=1).pack(fill=tk.X, padx=10)

        opts = tk.Frame(s2, bg=S.BG_PANEL()); opts.pack(fill=tk.X, padx=20, pady=8)
        self.var_metadata  = tk.BooleanVar(value=settings.get("clean_remove_metadata", True))
        self.var_comments  = tk.BooleanVar(value=settings.get("clean_remove_comments", True))
        self.var_revisions = tk.BooleanVar(value=settings.get("clean_remove_revisions", False))

        for var, label, note in [
            (self.var_metadata,  "Eliminar metadata",
             "Borra author, company, title y campos personales de docProps"),
            (self.var_comments,  "Eliminar comentarios",
             "Vacía comments.xml (DOCX/XLSX/PPTX)"),
            (self.var_revisions, "Eliminar cambios rastreados",
             "Quita tags w:ins y w:del (DOCX solamente, experimental)"),
        ]:
            row = tk.Frame(opts, bg=S.BG_PANEL()); row.pack(fill=tk.X, pady=4)
            tk.Checkbutton(row, variable=var, bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                           selectcolor=S.BG_INPUT(), activebackground=S.BG_PANEL(),
                           cursor="hand2", relief="flat").pack(side=tk.LEFT)
            col = tk.Frame(row, bg=S.BG_PANEL()); col.pack(side=tk.LEFT, padx=4)
            tk.Label(col, text=label, bg=S.BG_PANEL(),
                     fg=S.TEXT_PRIMARY(), font=S.FONT_BODY).pack(anchor=tk.W)
            tk.Label(col, text=note, bg=S.BG_PANEL(),
                     fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL).pack(anchor=tk.W)

        # Suffix
        suf_row = tk.Frame(s2, bg=S.BG_PANEL()); suf_row.pack(fill=tk.X, padx=20, pady=4)
        tk.Label(suf_row, text="Sufijo archivo limpio:", bg=S.BG_PANEL(),
                 fg=S.TEXT_PRIMARY(), font=S.FONT_BODY, width=22, anchor=tk.W).pack(side=tk.LEFT)
        self.suffix_var = tk.StringVar(value=settings.get("clean_suffix", "_clean"))
        tk.Entry(suf_row, textvariable=self.suffix_var,
                 bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                 insertbackground=S.TEXT_PRIMARY(), font=S.FONT_MONO,
                 relief="flat", width=14).pack(side=tk.LEFT, padx=6)
        tk.Label(suf_row, text="(se agrega antes de la extensión)",
                 bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL).pack(side=tk.LEFT)

        # Log
        s3 = tk.Frame(self, bg=S.BG_PANEL()); s3.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)
        tk.Label(s3, text="LOG", bg=S.BG_PANEL(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, padx=10, pady=(8,2))
        tk.Frame(s3, bg=S.BG_HOVER(), height=1).pack(fill=tk.X, padx=10)
        self.log_text = tk.Text(s3, bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                                font=S.FONT_MONO, relief="flat", height=5,
                                padx=8, pady=4, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)

        # Buttons
        btn_frame = tk.Frame(self, bg=S.BG_DARK()); btn_frame.pack(fill=tk.X, padx=10, pady=(0,10))
        self.clean_btn = tk.Button(btn_frame, text="🧹  Ejecutar Limpieza",
                  command=self._run_clean,
                  bg=S.ACCENT_GREEN, fg=S.BG_DARK(), font=S.FONT_HEADER,
                  relief="flat", padx=14, pady=6, cursor="hand2", state=tk.DISABLED)
        self.clean_btn.pack(side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="✕ Cerrar", command=self.destroy,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=6, cursor="hand2").pack(side=tk.RIGHT, padx=4)

    def _browse(self):
        path = filedialog.askopenfilename(
            title="Seleccionar archivo a limpiar",
            filetypes=[("Archivos soportados","*.docx *.xlsx *.pptx *.odt *.jpg *.jpeg *.png"),("Todos","*.*")]
        )
        if path: self._set_file(path)

    def _set_file(self, path):
        self.current_file = path
        ext = os.path.splitext(path)[1].lower()
        self.file_label.config(text=os.path.basename(path), fg=S.ACCENT_BLUE)
        if ext in SUPPORTED_CLEAN:
            self.clean_btn.config(state=tk.NORMAL)
        else:
            self.clean_btn.config(state=tk.DISABLED)
            self._log(f"⚠ Tipo '{ext}' no soportado para limpieza.")

    def _log(self, text):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, text+"\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _run_clean(self):
        if not self.current_file: messagebox.showwarning("Limpiar","Sin archivo."); return
        ext = os.path.splitext(self.current_file)[1].lower()
        ftype = SUPPORTED_CLEAN.get(ext)
        if not ftype: messagebox.showwarning("Limpiar",f"Tipo no soportado: {ext}"); return
        suffix = self.suffix_var.get().strip() or "_clean"
        remove_meta = self.var_metadata.get()
        remove_comments = self.var_comments.get()
        remove_revisions = self.var_revisions.get()
        self._log(f"\n▶ Limpiando: {os.path.basename(self.current_file)}")
        self._log(f"  Opciones: metadata={remove_meta}, comentarios={remove_comments}, revisiones={remove_revisions}")
        self.update()
        try:
            if ftype == 'docx':
                success, out_path, log = cleaner.clean_docx(self.current_file, suffix, remove_meta, remove_comments, remove_revisions)
            elif ftype == 'xlsx':
                success, out_path, log = cleaner.clean_xlsx(self.current_file, suffix, remove_meta)
            elif ftype == 'pptx':
                success, out_path, log = cleaner.clean_pptx(self.current_file, suffix, remove_meta)
            elif ftype == 'image':
                success, out_path, log = cleaner.clean_image_exif(self.current_file, suffix)
            else:
                success, out_path, log = False, "", ["Tipo no soportado"]
            for line in log: self._log(f"  {line}")
            if success:
                self._log(f"\n✅ Listo! Guardado como:\n   {out_path}")
                messagebox.showinfo("Limpieza Completa",f"✅ Archivo limpio guardado:\n{out_path}")
            else:
                self._log("\n❌ Limpieza fallida.")
        except Exception as e:
            self._log(f"\n❌ Error: {str(e)}")
            messagebox.showerror("Error", str(e))
