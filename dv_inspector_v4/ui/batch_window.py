# ui/batch_window.py  — NEW v3
"""
Batch Scan window — scan multiple files simultaneously with a progress bar.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading, os, queue
from ui import styles as S
from core.settings_manager import settings
from core.file_detector import detect_file_type, get_mime_type
from core.file_info import get_file_info
from core.risk_engine import calculate_risk
from core.history_manager import history


ANALYZER_MAP = {}

def _load_analyzers():
    global ANALYZER_MAP
    from analyzers.pdf_analyzer import PDFAnalyzer
    from analyzers.docx_analyzer import DOCXAnalyzer
    from analyzers.xlsx_analyzer import XLSXAnalyzer
    from analyzers.pptx_analyzer import PPTXAnalyzer
    from analyzers.zip_analyzer import ZIPAnalyzer
    from analyzers.html_analyzer import HTMLAnalyzer
    from analyzers.image_analyzer import ImageAnalyzer
    ANALYZER_MAP = {
        'pdf':PDFAnalyzer,'docx':DOCXAnalyzer,'xlsx':XLSXAnalyzer,
        'pptx':PPTXAnalyzer,'zip':ZIPAnalyzer,'html':HTMLAnalyzer,
        'jpg':ImageAnalyzer,'png':ImageAnalyzer,'odt':DOCXAnalyzer
    }


class BatchScanWindow(tk.Toplevel):

    def __init__(self, parent):
        super().__init__(parent)
        self.title("🔄 Batch Scan — DV Inspector v3")
        self.geometry("900x620"); self.configure(bg=S.BG_DARK()); self.grab_set()
        self._files = []; self._running = False; self._queue = queue.Queue()
        _load_analyzers()
        self._build()

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=44)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="🔄  BATCH SCAN  —  Múltiples Archivos",
                 bg=S.BG_HEADER(), fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=14, pady=10)

        # File list controls
        ctrl = tk.Frame(self, bg=S.BG_PANEL())
        ctrl.pack(fill=tk.X, padx=10, pady=(8,4))
        tk.Label(ctrl, text="ARCHIVOS A ESCANEAR", bg=S.BG_PANEL(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=10, pady=8)
        tk.Button(ctrl, text="➕ Agregar Archivos", command=self._add_files,
                  bg=S.ACCENT_BLUE, fg=S.BG_DARK(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=4, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text="📁 Agregar Carpeta", command=self._add_folder,
                  bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=4, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text="🗑 Limpiar lista", command=self._clear_list,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=4, cursor="hand2").pack(side=tk.LEFT, padx=4)
        self.count_label = tk.Label(ctrl, text="0 archivos", bg=S.BG_PANEL(),
                                    fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL)
        self.count_label.pack(side=tk.RIGHT, padx=10)

        # File list
        list_frame = tk.Frame(self, bg=S.BG_DARK())
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0,4))
        cols = ("status","filename","type","risk","score","findings")
        self.tree = ttk.Treeview(list_frame, columns=cols, show="headings", selectmode="extended")
        for col, text, w in [("status","Estado",80),("filename","Archivo",320),
                              ("type","Tipo",60),("risk","Riesgo",70),
                              ("score","Score",60),("findings","Hallazgos",80)]:
            self.tree.heading(col, text=text, anchor=tk.W)
            self.tree.column(col, width=w, anchor=tk.W)
        self.tree.tag_configure("High",    foreground=S.ACCENT_RED)
        self.tree.tag_configure("Medium",  foreground=S.ACCENT_YELLOW)
        self.tree.tag_configure("Low",     foreground=S.ACCENT_GREEN)
        self.tree.tag_configure("pending", foreground=S.TEXT_SECONDARY())
        self.tree.tag_configure("error",   foreground=S.ACCENT_RED)
        sb = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y); self.tree.pack(fill=tk.BOTH, expand=True)

        # Progress
        prog_frame = tk.Frame(self, bg=S.BG_DARK())
        prog_frame.pack(fill=tk.X, padx=10, pady=4)
        self.progress = ttk.Progressbar(prog_frame, orient=tk.HORIZONTAL,
                                         mode='determinate', style="Horizontal.TProgressbar")
        self.progress.pack(fill=tk.X, pady=(0,4))
        self.status_var = tk.StringVar(value="Agrega archivos y presiona Iniciar Scan")
        tk.Label(prog_frame, textvariable=self.status_var,
                 bg=S.BG_DARK(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL).pack(anchor=tk.W)

        # Summary
        sum_frame = tk.Frame(self, bg=S.BG_PANEL())
        sum_frame.pack(fill=tk.X, padx=10, pady=4)
        self.sum_labels = {}
        for key, label, color in [
            ("total","Total",S.ACCENT_BLUE),("high","Alto",S.ACCENT_RED),
            ("medium","Medio",S.ACCENT_YELLOW),("low","Bajo",S.ACCENT_GREEN),("errors","Errores",S.ACCENT_ORANGE)
        ]:
            col = tk.Frame(sum_frame, bg=S.BG_PANEL())
            col.pack(side=tk.LEFT, padx=16, pady=6)
            tk.Label(col, text=label, bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL).pack()
            var = tk.StringVar(value="0")
            tk.Label(col, textvariable=var, bg=S.BG_PANEL(), fg=color,
                     font=("Courier New",16,"bold")).pack()
            self.sum_labels[key] = var

        # Buttons
        btn_frame = tk.Frame(self, bg=S.BG_DARK())
        btn_frame.pack(fill=tk.X, padx=10, pady=(0,8))
        self.start_btn = tk.Button(btn_frame, text="▶  Iniciar Scan",
                  command=self._start_scan,
                  bg=S.ACCENT_GREEN, fg=S.BG_DARK(), font=S.FONT_HEADER,
                  relief="flat", padx=14, pady=6, cursor="hand2")
        self.start_btn.pack(side=tk.LEFT, padx=4)
        self.stop_btn = tk.Button(btn_frame, text="⏹ Detener",
                  command=self._stop_scan,
                  bg=S.ACCENT_RED, fg=S.BG_DARK(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=6, cursor="hand2", state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="💾 Exportar Resumen TXT",
                  command=self._export_summary,
                  bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=6, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="✕ Cerrar", command=self.destroy,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=6, cursor="hand2").pack(side=tk.RIGHT, padx=4)

    def _add_files(self):
        paths = filedialog.askopenfilenames(
            title="Seleccionar archivos",
            filetypes=[("Archivos soportados","*.pdf *.docx *.xlsx *.pptx *.zip *.html *.jpg *.png *.odt"),
                       ("Todos","*.*")]
        )
        for p in paths:
            if p not in self._files:
                self._files.append(p)
                self.tree.insert("", tk.END, iid=p,
                    values=("⏳ Pendiente", os.path.basename(p), "—","—","—","—"),
                    tags=("pending",))
        self.count_label.config(text=f"{len(self._files)} archivo(s)")

    def _add_folder(self):
        folder = filedialog.askdirectory(title="Seleccionar carpeta")
        if not folder: return
        from utils.helpers import get_folder_files
        recursive = settings.get("scan_recursive_folders", False)
        files = get_folder_files(folder, recursive)
        added = 0
        for p in files:
            if p not in self._files:
                self._files.append(p)
                self.tree.insert("", tk.END, iid=p,
                    values=("⏳ Pendiente", os.path.basename(p), "—","—","—","—"),
                    tags=("pending",))
                added += 1
        self.count_label.config(text=f"{len(self._files)} archivo(s)")
        self.status_var.set(f"Agregados {added} archivos de {folder}")

    def _clear_list(self):
        if self._running: return
        self._files = []
        for item in self.tree.get_children(): self.tree.delete(item)
        self.count_label.config(text="0 archivos")
        for var in self.sum_labels.values(): var.set("0")

    def _start_scan(self):
        if not self._files:
            messagebox.showinfo("Batch Scan", "Agrega archivos primero."); return
        if self._running: return
        self._running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self._stats = {"total":0,"high":0,"medium":0,"low":0,"errors":0}
        threading.Thread(target=self._run_batch, daemon=True).start()
        self._poll_queue()

    def _stop_scan(self):
        self._running = False
        self.status_var.set("⏹ Detenido por el usuario.")
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)

    def _run_batch(self):
        total = len(self._files)
        for i, filepath in enumerate(self._files):
            if not self._running: break
            self._queue.put(("progress", i, total, filepath))
            try:
                ftype = detect_file_type(filepath)
                acls = ANALYZER_MAP.get(ftype)
                if not acls:
                    self._queue.put(("result", filepath, "⚠ No soportado", ftype, "—", "—", "—", "unsupported"))
                    continue
                result = acls(filepath).analyze()
                t_med = settings.get("risk_threshold_medium",21)
                t_high = settings.get("risk_threshold_high",56)
                risk = calculate_risk({
                    "metadata_present": result.has_metadata,
                    "comments_found": result.has_comments,
                    "scripts_found": result.has_scripts,
                    "embedded_images": result.embedded_images_count,
                    "sensitive_keywords": result.sensitive_keywords_count,
                }, t_med, t_high)
                fi = get_file_info(filepath, get_mime_type(filepath))
                if settings.get("enable_history",True):
                    history.add_entry(filepath,ftype,risk.level,risk.score,len(result.findings),fi.size_human)
                self._queue.put(("result", filepath, "✅ Listo", ftype,
                                  risk.level, f"{risk.score}/100", str(len(result.findings)), risk.level))
            except Exception as e:
                self._queue.put(("result", filepath, f"❌ Error", "—","—","—",str(e)[:40],"error"))

        self._queue.put(("done", None))

    def _poll_queue(self):
        try:
            while True:
                msg = self._queue.get_nowait()
                if msg[0] == "progress":
                    _, i, total, fp = msg
                    self.progress['value'] = (i/total)*100
                    self.status_var.set(f"Escaneando {i+1}/{total}: {os.path.basename(fp)}")
                elif msg[0] == "result":
                    _, fp, status, ftype, risk_level, score, findings, tag = msg
                    try:
                        self.tree.item(fp, values=(status, os.path.basename(fp), ftype, risk_level, score, findings),
                                       tags=(tag,))
                    except: pass
                    self._stats["total"] += 1
                    level_key = risk_level.lower() if risk_level in ("High","Medium","Low") else "errors"
                    if tag == "error": level_key = "errors"
                    self._stats[level_key] = self._stats.get(level_key,0)+1
                    for k, var in self.sum_labels.items(): var.set(str(self._stats.get(k,0)))
                elif msg[0] == "done":
                    self._running = False
                    self.progress['value'] = 100
                    self.status_var.set(f"✅ Scan completo — {self._stats['total']} archivos procesados")
                    self.start_btn.config(state=tk.NORMAL)
                    self.stop_btn.config(state=tk.DISABLED)
                    return
        except: pass
        if self._running: self.after(150, self._poll_queue)

    def _export_summary(self):
        from tkinter import filedialog as fd
        path = fd.asksaveasfilename(title="Guardar resumen",
            defaultextension=".txt", filetypes=[("TXT","*.txt")])
        if not path: return
        lines = ["DV Inspector v3 — Resumen Batch Scan",
                 "="*60, ""]
        for item in self.tree.get_children():
            vals = self.tree.item(item)['values']
            lines.append(f"[{str(vals[3]):6}] ({str(vals[4]):6}) {vals[1]}  — {vals[5]} hallazgos")
        lines += ["", "-"*40,
                  f"Total   : {self._stats.get('total',0)}",
                  f"Alto    : {self._stats.get('high',0)}",
                  f"Medio   : {self._stats.get('medium',0)}",
                  f"Bajo    : {self._stats.get('low',0)}",
                  f"Errores : {self._stats.get('errors',0)}"]
        try:
            with open(path,'w',encoding='utf-8') as f: f.write('\n'.join(lines))
            messagebox.showinfo("Exportado", f"Resumen guardado:\n{path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))
