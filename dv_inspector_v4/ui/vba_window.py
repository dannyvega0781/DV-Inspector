# ui/vba_window.py — DV Inspector v4
# VBA Macro viewer with syntax highlighting
import tkinter as tk
from tkinter import ttk
from ui import styles as S

KEYWORDS = ['Sub','End Sub','Function','End Function','Dim','Set','If','Then',
            'Else','End If','For','Next','Do','Loop','While','Wend','Select',
            'Case','With','End With','Call','Return','Exit','Public','Private',
            'As','String','Integer','Long','Boolean','Object','Variant','New']

DANGEROUS = ['Shell','CreateObject','WScript','PowerShell','URLDownloadToFile',
             'AutoOpen','Document_Open','Workbook_Open','Auto_Open',
             'FileSystemObject','RegWrite','Chr(','Base64','XMLHTTP']

class VBAWindow(tk.Toplevel):
    def __init__(self, parent, filepath=""):
        super().__init__(parent)
        self.title("📋 Visor VBA/Macros — DV Inspector v4")
        self.geometry("900x620")
        self.configure(bg=S.BG_DARK())
        self.filepath = filepath
        self._build()
        if filepath:
            self._load(filepath)

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=40)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="📋  VISOR VBA / MACROS", bg=S.BG_HEADER(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=12, pady=8)
        self.status_lbl = tk.Label(hdr, text="Cargando...", bg=S.BG_HEADER(),
                                    fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL)
        self.status_lbl.pack(side=tk.LEFT, padx=8)
        tk.Button(hdr, text="✕ Cerrar", command=self.destroy,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL,
                  relief="flat", padx=8, pady=3, cursor="hand2").pack(side=tk.RIGHT, padx=8)

        # Main paned
        paned = tk.PanedWindow(self, orient=tk.HORIZONTAL,
                               bg=S.BG_HOVER(), sashwidth=4, opaqueresize=True)
        paned.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        # Left: module list
        left = tk.Frame(paned, bg=S.BG_PANEL(), width=220)
        left.pack_propagate(False)
        paned.add(left, minsize=160, stretch="never")
        tk.Label(left, text="MÓDULOS", bg=S.BG_PANEL(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, padx=8, pady=(8,4))
        tk.Frame(left, bg=S.BG_HOVER(), height=1).pack(fill=tk.X, padx=8)
        self.module_list = tk.Listbox(left, bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                                       font=S.FONT_MONO, relief="flat", selectmode=tk.SINGLE,
                                       selectbackground=S.ACCENT_BLUE, selectforeground=S.BG_DARK())
        self.module_list.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.module_list.bind('<<ListboxSelect>>', self._on_module_select)

        # Right: code + suspicious
        right = tk.Frame(paned, bg=S.BG_DARK())
        paned.add(right, minsize=400, stretch="always")

        # Code area
        code_frame = tk.Frame(right, bg=S.BG_DARK())
        code_frame.pack(fill=tk.BOTH, expand=True)
        tk.Label(code_frame, text="CÓDIGO", bg=S.BG_DARK(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, padx=8, pady=(4,2))

        txt_container = tk.Frame(code_frame, bg=S.BG_INPUT())
        txt_container.pack(fill=tk.BOTH, expand=True, padx=6)
        sy = ttk.Scrollbar(txt_container, orient=tk.VERTICAL)
        sx = ttk.Scrollbar(txt_container, orient=tk.HORIZONTAL)
        self.code_text = tk.Text(txt_container, bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                                  font=("Courier New", 10), relief="flat", wrap=tk.NONE,
                                  yscrollcommand=sy.set, xscrollcommand=sx.set,
                                  padx=8, pady=6, state=tk.DISABLED)
        sy.config(command=self.code_text.yview)
        sx.config(command=self.code_text.xview)
        sy.pack(side=tk.RIGHT, fill=tk.Y)
        sx.pack(side=tk.BOTTOM, fill=tk.X)
        self.code_text.pack(fill=tk.BOTH, expand=True)

        # Configure text tags for highlighting
        self.code_text.tag_configure("keyword",  foreground="#79c0ff")
        self.code_text.tag_configure("dangerous", foreground=S.ACCENT_RED, font=("Courier New",10,"bold"))
        self.code_text.tag_configure("comment",  foreground=S.TEXT_SECONDARY())
        self.code_text.tag_configure("string",   foreground=S.ACCENT_GREEN)

        # Suspicious lines panel
        sus_frame = tk.Frame(right, bg=S.BG_PANEL(), height=130)
        sus_frame.pack(fill=tk.X, pady=(4,0)); sus_frame.pack_propagate(False)
        tk.Label(sus_frame, text="⚠ LÍNEAS SOSPECHOSAS", bg=S.BG_PANEL(),
                 fg=S.ACCENT_RED, font=S.FONT_HEADER).pack(anchor=tk.W, padx=8, pady=(6,2))
        cols = ("line","flag","code")
        self.sus_tree = ttk.Treeview(sus_frame, columns=cols, show="headings", height=4)
        for col, txt, w in [("line","Línea",60),("flag","Función",120),("code","Código",600)]:
            self.sus_tree.heading(col, text=txt, anchor=tk.W)
            self.sus_tree.column(col, width=w, minwidth=40, anchor=tk.W)
        self.sus_tree.tag_configure("danger", foreground=S.ACCENT_RED)
        sb = ttk.Scrollbar(sus_frame, orient=tk.VERTICAL, command=self.sus_tree.yview)
        self.sus_tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.sus_tree.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0,6))
        self.sus_tree.bind('<<TreeviewSelect>>', self._on_sus_select)

        self.modules_data = []

    def _load(self, filepath):
        import os
        self.title(f"📋 VBA — {os.path.basename(filepath)}")
        from core.vba_extractor import extract_vba
        result = extract_vba(filepath)
        if not result['success']:
            self.status_lbl.config(text=f"⚠ {result['error']}", fg=S.ACCENT_YELLOW)
            self._show_code(f"No se encontraron macros VBA.\n\n{result['error']}\n\n"
                           "Nota: Para archivos .xlsm, .docm necesitas instalar:\n"
                           "pip install oletools", [])
            return
        self.modules_data = result['modules']
        self.module_list.delete(0, tk.END)
        total_sus = sum(len(m['suspicious_lines']) for m in self.modules_data)
        self.status_lbl.config(
            text=f"{len(self.modules_data)} módulo(s) | {total_sus} línea(s) sospechosa(s)",
            fg=S.ACCENT_RED if total_sus > 0 else S.ACCENT_GREEN)
        for m in self.modules_data:
            risk_icon = "🔴" if m['risk']=='HIGH' else ("🟡" if m['risk']=='MEDIUM' else "🟢")
            self.module_list.insert(tk.END, f"{risk_icon} {m['name'][:30]}")
        if self.modules_data:
            self.module_list.selection_set(0)
            self._show_module(0)

    def _on_module_select(self, event):
        sel = self.module_list.curselection()
        if sel: self._show_module(sel[0])

    def _show_module(self, idx):
        if idx >= len(self.modules_data): return
        m = self.modules_data[idx]
        self._show_code(m['code'], m['suspicious_lines'])

    def _show_code(self, code, suspicious_lines):
        self.code_text.config(state=tk.NORMAL)
        self.code_text.delete(1.0, tk.END)
        self.code_text.insert(tk.END, code)
        # Highlight keywords
        for kw in KEYWORDS:
            self._highlight_word(kw, "keyword")
        for kw in DANGEROUS:
            self._highlight_word(kw, "dangerous")
        # Highlight comments
        for i, line in enumerate(code.split('\n'), 1):
            stripped = line.lstrip()
            if stripped.startswith("'") or stripped.startswith("Rem "):
                self.code_text.tag_add("comment", f"{i}.0", f"{i}.end")
        self.code_text.config(state=tk.DISABLED)

        # Fill suspicious tree
        for item in self.sus_tree.get_children(): self.sus_tree.delete(item)
        for s in suspicious_lines:
            self.sus_tree.insert("", tk.END,
                values=(s['line'], s['flag'], s['text'][:120]),
                tags=("danger",))

    def _highlight_word(self, word, tag):
        import re
        start = "1.0"
        pattern = re.compile(r'\b' + re.escape(word) + r'\b', re.IGNORECASE)
        content = self.code_text.get("1.0", tk.END)
        for m in pattern.finditer(content):
            line = content[:m.start()].count('\n') + 1
            col  = m.start() - content[:m.start()].rfind('\n') - 1
            end_col = col + len(word)
            self.code_text.tag_add(tag, f"{line}.{col}", f"{line}.{end_col}")

    def _on_sus_select(self, event):
        sel = self.sus_tree.selection()
        if not sel: return
        line_num = self.sus_tree.item(sel[0])['values'][0]
        try:
            self.code_text.see(f"{line_num}.0")
            self.code_text.tag_add("sel", f"{line_num}.0", f"{line_num}.end")
        except: pass
