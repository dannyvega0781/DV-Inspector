# ui/history_window.py  — v3 fixed
import tkinter as tk
from tkinter import ttk, messagebox
import os
from ui import styles as S
from core.history_manager import history


class HistoryWindow(tk.Toplevel):

    def __init__(self, parent, on_reopen_callback=None):
        super().__init__(parent)
        self.title("🕐 Historial de Scans — DV Inspector v3")
        self.geometry("860x500")
        self.configure(bg=S.BG_DARK())
        self.grab_set()
        self.on_reopen = on_reopen_callback
        self._build()
        self._load()

    def _build(self):
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=44)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="🕐  HISTORIAL DE SCANS", bg=S.BG_HEADER(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=14, pady=10)
        self.count_label = tk.Label(hdr, text="", bg=S.BG_HEADER(),
                                    fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL)
        self.count_label.pack(side=tk.LEFT, padx=4)
        tk.Button(hdr, text="🗑 Borrar Todo", command=self._clear_all,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL,
                  relief="flat", padx=8, pady=4, cursor="hand2").pack(side=tk.RIGHT, padx=12)

        columns = ("timestamp","filename","type","risk","score","findings","size")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")
        for col,text,width in [("timestamp","FECHA / HORA",135),("filename","ARCHIVO",220),
                   ("type","TIPO",60),("risk","RIESGO",75),("score","SCORE",60),
                   ("findings","HALLAZGOS",80),("size","TAMAÑO",80)]:
            self.tree.heading(col, text=text, anchor=tk.W)
            self.tree.column(col, width=width, minwidth=40, anchor=tk.W)

        self.tree.tag_configure("High",   foreground=S.ACCENT_RED)
        self.tree.tag_configure("Medium", foreground=S.ACCENT_YELLOW)
        self.tree.tag_configure("Low",    foreground=S.ACCENT_GREEN)
        sb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        btn_frame = tk.Frame(self, bg=S.BG_DARK())
        btn_frame.pack(fill=tk.X, padx=8, pady=(0,8))
        tk.Button(btn_frame, text="📂 Reabrir archivo", command=self._reopen,
                  bg=S.ACCENT_BLUE, fg=S.BG_DARK(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=5, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="🗑 Eliminar entrada", command=self._remove_entry,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=5, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="✕ Cerrar", command=self.destroy,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=5, cursor="hand2").pack(side=tk.RIGHT, padx=4)

    def _load(self):
        for item in self.tree.get_children(): self.tree.delete(item)
        entries = history.get_all()
        self.count_label.config(text=f"{len(entries)} scan(s) registrado(s)")
        for entry in entries:
            self.tree.insert("", tk.END, values=(
                entry.get("timestamp",""), entry.get("filename","")[:35],
                entry.get("file_type",""), entry.get("risk_level",""),
                f"{entry.get('risk_score',0)}/100",
                entry.get("finding_count",0), entry.get("file_size",""),
            ), tags=(entry.get("risk_level","Low"),))

    def _reopen(self):
        sel = self.tree.selection()
        if not sel: messagebox.showinfo("Historial","Selecciona una entrada primero."); return
        idx = self.tree.index(sel[0]); entries = history.get_all()
        if idx < len(entries):
            filepath = entries[idx].get("filepath","")
            if not os.path.isfile(filepath):
                messagebox.showwarning("No encontrado",f"El archivo ya no existe:\n{filepath}"); return
            if self.on_reopen: self.on_reopen(filepath)
            self.destroy()

    def _remove_entry(self):
        sel = self.tree.selection()
        if not sel: return
        history.remove_entry(self.tree.index(sel[0])); self._load()

    def _clear_all(self):
        if messagebox.askyesno("Borrar","¿Eliminar todo el historial?"):
            history.clear(); self._load()
