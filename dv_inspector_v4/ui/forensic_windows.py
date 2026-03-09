# ui/forensic_windows.py  — NEW v3
"""
Three forensic analysis windows:
  - StegoWindow: steganography detection
  - StringsWindow: binary strings extractor
  - CompareWindow: file comparison
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading, os
from ui import styles as S
from core.settings_manager import settings


# ══════════════════════════════════════════════════════════════════════════════
#  STEGO DETECTOR WINDOW
# ══════════════════════════════════════════════════════════════════════════════

class StegoWindow(tk.Toplevel):
    def __init__(self, parent, filepath=""):
        super().__init__(parent)
        self.title("🧬 Stego Check — DV Inspector v3")
        self.geometry("680x520"); self.configure(bg=S.BG_DARK()); self.grab_set()
        self.filepath = filepath
        self._build()
        if filepath: self._set_file(filepath)

    def _build(self):
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=44)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="🧬  STEGANOGRAPHY DETECTOR",
                 bg=S.BG_HEADER(), fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=14, pady=10)
        tk.Label(hdr, text="Detecta datos ocultos en imágenes",
                 bg=S.BG_HEADER(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL).pack(side=tk.LEFT)

        # File row
        fr = tk.Frame(self, bg=S.BG_PANEL()); fr.pack(fill=tk.X, padx=10, pady=(8,4))
        tk.Label(fr, text="Imagen:", bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                 font=S.FONT_BODY).pack(side=tk.LEFT, padx=10, pady=8)
        self.file_label = tk.Label(fr, text="Sin seleccionar", bg=S.BG_INPUT(),
                                    fg=S.TEXT_SECONDARY(), font=S.FONT_MONO, padx=8, width=45)
        self.file_label.pack(side=tk.LEFT)
        tk.Button(fr, text="Browse", command=self._browse,
                  bg=S.BG_HOVER(), fg=S.TEXT_PRIMARY(), font=S.FONT_SMALL,
                  relief="flat", padx=8, pady=4, cursor="hand2").pack(side=tk.LEFT, padx=6)

        # Sensitivity
        sr = tk.Frame(self, bg=S.BG_PANEL()); sr.pack(fill=tk.X, padx=10, pady=0)
        tk.Label(sr, text="Sensibilidad:", bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                 font=S.FONT_BODY).pack(side=tk.LEFT, padx=10, pady=6)
        self.sens_var = tk.StringVar(value=settings.get("stego_sensitivity","medium"))
        for val in ["low","medium","high"]:
            tk.Radiobutton(sr, text=val.capitalize(), variable=self.sens_var, value=val,
                           bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(),
                           selectcolor=S.BG_INPUT(), activebackground=S.BG_PANEL(),
                           font=S.FONT_SMALL).pack(side=tk.LEFT, padx=6)

        # Results
        res_frame = tk.Frame(self, bg=S.BG_PANEL()); res_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)
        tk.Label(res_frame, text="RESULTADOS", bg=S.BG_PANEL(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, padx=10, pady=(8,2))
        tk.Frame(res_frame, bg=S.BG_HOVER(), height=1).pack(fill=tk.X, padx=10)

        self.verdict_label = tk.Label(res_frame, text="—", bg=S.BG_PANEL(),
                                       fg=S.TEXT_SECONDARY(), font=("Courier New",16,"bold"))
        self.verdict_label.pack(pady=8)

        self.results_text = tk.Text(res_frame, bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                                     font=S.FONT_MONO, relief="flat", wrap=tk.WORD,
                                     padx=8, pady=6)
        self.results_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0,8))

        # Buttons
        bf = tk.Frame(self, bg=S.BG_DARK()); bf.pack(fill=tk.X, padx=10, pady=(0,8))
        self.run_btn = tk.Button(bf, text="🧬 Ejecutar Análisis", command=self._run,
                  bg=S.ACCENT_BLUE, fg=S.BG_DARK(), font=S.FONT_HEADER,
                  relief="flat", padx=14, pady=6, cursor="hand2", state=tk.DISABLED)
        self.run_btn.pack(side=tk.LEFT, padx=4)
        tk.Button(bf, text="✕ Cerrar", command=self.destroy,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=6, cursor="hand2").pack(side=tk.RIGHT, padx=4)

    def _browse(self):
        path = filedialog.askopenfilename(title="Seleccionar imagen",
            filetypes=[("Imágenes","*.jpg *.jpeg *.png *.bmp *.gif"),("Todos","*.*")])
        if path: self._set_file(path)

    def _set_file(self, path):
        self.filepath = path
        self.file_label.config(text=os.path.basename(path), fg=S.ACCENT_BLUE)
        ext = os.path.splitext(path)[1].lower()
        if ext in ('.jpg','.jpeg','.png','.bmp','.gif'):
            self.run_btn.config(state=tk.NORMAL)
        else:
            self.run_btn.config(state=tk.DISABLED)
            self._write("⚠ Formato no soportado para stego. Usa JPG, PNG, BMP o GIF.")

    def _run(self):
        self._write("⏳ Analizando...\n")
        self.run_btn.config(state=tk.DISABLED)
        threading.Thread(target=self._do_run, daemon=True).start()

    def _do_run(self):
        from core.stego_detector import detect_steganography
        result = detect_steganography(self.filepath, self.sens_var.get())
        self.after(0, self._show_result, result)

    def _show_result(self, result):
        self.run_btn.config(state=tk.NORMAL)
        if result["error"]:
            self._write(f"❌ Error: {result['error']}"); return

        suspicious = result["suspicious"]
        conf = result["confidence"]
        score = result["score"]

        if suspicious:
            self.verdict_label.config(
                text=f"⚠ SOSPECHOSO  —  Confianza: {conf.upper()}  —  Score: {score}/100",
                fg=S.ACCENT_YELLOW if conf=="medium" else S.ACCENT_RED)
        else:
            self.verdict_label.config(
                text=f"✅ SIN SEÑALES DE ESTEGANOGRAFÍA  —  Score: {score}/100",
                fg=S.ACCENT_GREEN)

        lines = [f"Archivo: {os.path.basename(self.filepath)}",
                 f"Sensibilidad: {self.sens_var.get().upper()}",
                 f"Score: {score}/100\n{'='*50}\n"]
        for f in result["findings"]:
            sev_icon = {"info":"ℹ","warning":"⚠","critical":"🚨"}.get(f["severity"],"•")
            lines.append(f"{sev_icon} [{f['severity'].upper()}] {f['check']}")
            lines.append(f"   {f['detail']}\n")
        self._write("\n".join(lines))

    def _write(self, text):
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(tk.END, text)
        self.results_text.config(state=tk.DISABLED)


# ══════════════════════════════════════════════════════════════════════════════
#  STRINGS EXTRACTOR WINDOW
# ══════════════════════════════════════════════════════════════════════════════

class StringsWindow(tk.Toplevel):
    def __init__(self, parent, filepath=""):
        super().__init__(parent)
        self.title("📝 Binary Strings — DV Inspector v3")
        self.geometry("900x620"); self.configure(bg=S.BG_DARK()); self.grab_set()
        self.filepath = filepath
        self._build()
        if filepath: self._set_file(filepath)

    def _build(self):
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=44)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="📝  BINARY STRINGS EXTRACTOR",
                 bg=S.BG_HEADER(), fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=14, pady=10)

        # File + options row
        fr = tk.Frame(self, bg=S.BG_PANEL()); fr.pack(fill=tk.X, padx=10, pady=(8,4))
        tk.Label(fr, text="Archivo:", bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                 font=S.FONT_BODY).pack(side=tk.LEFT, padx=10, pady=8)
        self.file_label = tk.Label(fr, text="Sin seleccionar", bg=S.BG_INPUT(),
                                    fg=S.TEXT_SECONDARY(), font=S.FONT_MONO, padx=8, width=40)
        self.file_label.pack(side=tk.LEFT)
        tk.Button(fr, text="Browse", command=self._browse,
                  bg=S.BG_HOVER(), fg=S.TEXT_PRIMARY(), font=S.FONT_SMALL,
                  relief="flat", padx=8, cursor="hand2").pack(side=tk.LEFT, padx=6)
        tk.Label(fr, text="Mín. long:", bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(),
                 font=S.FONT_SMALL).pack(side=tk.LEFT, padx=(10,2))
        self.min_len = tk.Spinbox(fr, from_=3, to=20, width=4,
                                   bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                                   relief="flat", font=S.FONT_MONO)
        self.min_len.delete(0,tk.END)
        self.min_len.insert(0, str(settings.get("strings_min_length",4)))
        self.min_len.pack(side=tk.LEFT, padx=4)

        # Category tabs
        nb_frame = tk.Frame(self, bg=S.BG_DARK()); nb_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)
        self.nb = ttk.Notebook(nb_frame)
        self.nb.pack(fill=tk.BOTH, expand=True)
        self.tabs = {}
        for tab_name in ["🔑 Keywords","🌐 URLs","📧 Emails","🔌 IPs","📂 Paths","📋 All Strings"]:
            f = tk.Frame(self.nb, bg=S.BG_PANEL())
            self.nb.add(f, text=f"  {tab_name}  ")
            txt = tk.Text(f, bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                          font=S.FONT_MONO, relief="flat", wrap=tk.NONE,
                          padx=6, pady=4)
            sy = ttk.Scrollbar(f, orient=tk.VERTICAL, command=txt.yview)
            sx = ttk.Scrollbar(f, orient=tk.HORIZONTAL, command=txt.xview)
            txt.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
            sy.pack(side=tk.RIGHT, fill=tk.Y); sx.pack(side=tk.BOTTOM, fill=tk.X)
            txt.pack(fill=tk.BOTH, expand=True)
            self.tabs[tab_name] = txt

        # Buttons
        bf = tk.Frame(self, bg=S.BG_DARK()); bf.pack(fill=tk.X, padx=10, pady=(0,8))
        self.run_btn = tk.Button(bf, text="📝 Extraer Strings", command=self._run,
                  bg=S.ACCENT_BLUE, fg=S.BG_DARK(), font=S.FONT_HEADER,
                  relief="flat", padx=14, pady=6, cursor="hand2", state=tk.DISABLED)
        self.run_btn.pack(side=tk.LEFT, padx=4)
        self.info_label = tk.Label(bf, text="", bg=S.BG_DARK(),
                                    fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL)
        self.info_label.pack(side=tk.LEFT, padx=10)
        tk.Button(bf, text="✕ Cerrar", command=self.destroy,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=6, cursor="hand2").pack(side=tk.RIGHT, padx=4)

    def _browse(self):
        path = filedialog.askopenfilename(title="Seleccionar archivo",
            filetypes=[("Todos","*.*")])
        if path: self._set_file(path)

    def _set_file(self, path):
        self.filepath = path
        self.file_label.config(text=os.path.basename(path), fg=S.ACCENT_BLUE)
        self.run_btn.config(state=tk.NORMAL)

    def _run(self):
        self.run_btn.config(state=tk.DISABLED)
        self.info_label.config(text="⏳ Extrayendo...")
        threading.Thread(target=self._do_run, daemon=True).start()

    def _do_run(self):
        from core.strings_extractor import extract_strings
        try: min_len = int(self.min_len.get())
        except: min_len = 4
        result = extract_strings(self.filepath, min_len)
        self.after(0, self._show_result, result)

    def _show_result(self, result):
        self.run_btn.config(state=tk.NORMAL)
        if result["error"]:
            self.info_label.config(text=f"❌ {result['error']}"); return

        self.info_label.config(text=f"Total strings: {result['total']:,}")

        def write_tab(key, content):
            t = self.tabs.get(key)
            if not t: return
            t.config(state=tk.NORMAL); t.delete(1.0,tk.END)
            t.insert(tk.END, content); t.config(state=tk.DISABLED)

        # Keywords
        kw_lines = []
        for kw_hit in result["keywords"]:
            kw_lines.append(f"🔑 KEYWORD: {kw_hit['keyword']}")
            kw_lines.append(f"   Context: ...{kw_hit['context']}...")
            kw_lines.append("")
        write_tab("🔑 Keywords", "\n".join(kw_lines) if kw_lines else "No se encontraron keywords sospechosas.")

        write_tab("🌐 URLs", "\n".join(result["urls"]) or "No se encontraron URLs.")
        write_tab("📧 Emails", "\n".join(result["emails"]) or "No se encontraron emails.")
        write_tab("🔌 IPs", "\n".join(result["ips"]) or "No se encontraron IPs.")

        path_lines = result["paths"] + result.get("registry",[])
        write_tab("📂 Paths", "\n".join(path_lines) or "No se encontraron paths.")

        # All strings (limited display)
        all_str = result["all_strings"]
        preview = "\n".join(all_str[:2000])
        if len(all_str) > 2000:
            preview += f"\n\n... y {len(all_str)-2000:,} strings más (truncado para visualización)"
        write_tab("📋 All Strings", preview)


# ══════════════════════════════════════════════════════════════════════════════
#  FILE COMPARATOR WINDOW
# ══════════════════════════════════════════════════════════════════════════════

class CompareWindow(tk.Toplevel):
    def __init__(self, parent, filepath1=""):
        super().__init__(parent)
        self.title("🔍 Comparar Archivos — DV Inspector v3")
        self.geometry("860x560"); self.configure(bg=S.BG_DARK()); self.grab_set()
        self.f1 = filepath1; self.f2 = ""
        self._build()
        if filepath1: self.f1_label.config(text=os.path.basename(filepath1), fg=S.ACCENT_BLUE)

    def _build(self):
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=44)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="🔍  COMPARADOR DE ARCHIVOS",
                 bg=S.BG_HEADER(), fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=14, pady=10)

        # File selectors
        sel = tk.Frame(self, bg=S.BG_PANEL()); sel.pack(fill=tk.X, padx=10, pady=(8,4))
        for i, (attr, label) in enumerate([("f1_label","Archivo 1:"),("f2_label","Archivo 2:")]):
            row = tk.Frame(sel, bg=S.BG_PANEL()); row.pack(fill=tk.X, padx=10, pady=4)
            tk.Label(row, text=label, bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                     font=S.FONT_BODY, width=10, anchor=tk.W).pack(side=tk.LEFT)
            lbl = tk.Label(row, text="Sin seleccionar", bg=S.BG_INPUT(),
                           fg=S.TEXT_SECONDARY(), font=S.FONT_MONO, padx=8, width=50)
            lbl.pack(side=tk.LEFT)
            setattr(self, attr, lbl)
            idx = i
            tk.Button(row, text="Browse",
                      command=lambda n=idx: self._browse(n),
                      bg=S.BG_HOVER(), fg=S.TEXT_PRIMARY(), font=S.FONT_SMALL,
                      relief="flat", padx=8, cursor="hand2").pack(side=tk.LEFT, padx=6)

        # Results tree
        tree_frame = tk.Frame(self, bg=S.BG_DARK())
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)
        tk.Label(tree_frame, text="DIFERENCIAS ENCONTRADAS",
                 bg=S.BG_DARK(), fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, pady=(4,2))

        self.verdict = tk.Label(tree_frame, text="", bg=S.BG_DARK(),
                                 fg=S.TEXT_SECONDARY(), font=S.FONT_BODY)
        self.verdict.pack(anchor=tk.W, pady=(0,4))

        cols = ("category","field","file1","file2","note")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", selectmode="browse")
        for col, text, w in [("category","Categoría",90),("field","Campo",140),
                              ("file1","Archivo 1",160),("file2","Archivo 2",160),("note","Nota",160)]:
            self.tree.heading(col, text=text, anchor=tk.W)
            self.tree.column(col, width=w, anchor=tk.W)
        self.tree.tag_configure("metadata",   foreground=S.ACCENT_BLUE)
        self.tree.tag_configure("content",    foreground=S.ACCENT_YELLOW)
        self.tree.tag_configure("structure",  foreground=S.ACCENT_ORANGE)
        self.tree.tag_configure("suspicious", foreground=S.ACCENT_RED)
        self.tree.tag_configure("size",       foreground=S.TEXT_SECONDARY())
        sb = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y); self.tree.pack(fill=tk.BOTH, expand=True)

        # Buttons
        bf = tk.Frame(self, bg=S.BG_DARK()); bf.pack(fill=tk.X, padx=10, pady=(0,8))
        self.cmp_btn = tk.Button(bf, text="🔍 Comparar", command=self._run,
                  bg=S.ACCENT_BLUE, fg=S.BG_DARK(), font=S.FONT_HEADER,
                  relief="flat", padx=14, pady=6, cursor="hand2")
        self.cmp_btn.pack(side=tk.LEFT, padx=4)
        tk.Button(bf, text="✕ Cerrar", command=self.destroy,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=6, cursor="hand2").pack(side=tk.RIGHT, padx=4)

    def _browse(self, idx):
        path = filedialog.askopenfilename(title="Seleccionar archivo",
            filetypes=[("Todos","*.*")])
        if not path: return
        if idx == 0:
            self.f1 = path; self.f1_label.config(text=os.path.basename(path), fg=S.ACCENT_BLUE)
        else:
            self.f2 = path; self.f2_label.config(text=os.path.basename(path), fg=S.ACCENT_BLUE)

    def _run(self):
        if not self.f1 or not self.f2:
            messagebox.showwarning("Comparar","Selecciona los dos archivos primero."); return
        self.cmp_btn.config(state=tk.DISABLED)
        threading.Thread(target=self._do_run, daemon=True).start()

    def _do_run(self):
        from core.file_comparator import compare_files
        result = compare_files(self.f1, self.f2)
        self.after(0, self._show_result, result)

    def _show_result(self, result):
        self.cmp_btn.config(state=tk.NORMAL)
        for item in self.tree.get_children(): self.tree.delete(item)

        if result.error:
            self.verdict.config(text=f"❌ {result.error}", fg=S.ACCENT_RED); return

        if result.identical:
            self.verdict.config(text="✅ Los archivos son IDÉNTICOS (mismo SHA-256)", fg=S.ACCENT_GREEN)
            return

        count = len(result.differences)
        self.verdict.config(
            text=f"{'⚠' if count>0 else '✅'} {result.summary}",
            fg=S.ACCENT_YELLOW if count>0 else S.ACCENT_GREEN)

        for diff in result.differences:
            cat = diff.get("category","")
            self.tree.insert("", tk.END, values=(
                cat, diff.get("field","")[:35],
                str(diff.get("file1",""))[:50],
                str(diff.get("file2",""))[:50],
                diff.get("note","")[:60]
            ), tags=(cat,))
