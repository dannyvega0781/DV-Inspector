# ui/main_window.py — DV Inspector v4
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading, os

from ui import styles as S
from ui.settings_window import SettingsWindow
from ui.history_window import HistoryWindow
from ui.clean_window import CleanWindow
from ui.dashboard_window import DashboardWindow
from ui.batch_window import BatchScanWindow
from ui.forensic_windows import StegoWindow, StringsWindow, CompareWindow
from core.file_detector import detect_file_type, get_mime_type
from core.file_info import get_file_info
from core.risk_engine import calculate_risk
from core.history_manager import history
from core.settings_manager import settings
from core.i18n import t
from analyzers.pdf_analyzer import PDFAnalyzer
from analyzers.docx_analyzer import DOCXAnalyzer
from analyzers.xlsx_analyzer import XLSXAnalyzer
from analyzers.pptx_analyzer import PPTXAnalyzer
from analyzers.zip_analyzer import ZIPAnalyzer
from analyzers.html_analyzer import HTMLAnalyzer
from analyzers.image_analyzer import ImageAnalyzer
from analyzers.email_analyzer import EmailAnalyzer
from analyzers.exe_analyzer import EXEAnalyzer
from analyzers.xml_analyzer import XMLAnalyzer
from reports.txt_reporter import export_txt
from reports.json_reporter import export_json
from reports.pdf_reporter import export_pdf

ANALYZER_MAP = {
    'pdf':PDFAnalyzer,'docx':DOCXAnalyzer,'xlsx':XLSXAnalyzer,
    'pptx':PPTXAnalyzer,'zip':ZIPAnalyzer,'html':HTMLAnalyzer,
    'jpg':ImageAnalyzer,'png':ImageAnalyzer,'odt':DOCXAnalyzer,
    'eml':EmailAnalyzer,'msg':EmailAnalyzer,
    'exe':EXEAnalyzer,'dll':EXEAnalyzer,
    'xml':XMLAnalyzer,'json':XMLAnalyzer,
}
SUPPORTED_EXT = (
    ("Archivos soportados",
     "*.pdf *.docx *.xlsx *.pptx *.odt *.zip *.html *.htm "
     "*.jpg *.jpeg *.png *.eml *.msg *.exe *.dll *.xml *.json"),
    ("PDF","*.pdf"),("Word","*.docx *.odt"),("Excel","*.xlsx"),
    ("PowerPoint","*.pptx"),("ZIP","*.zip"),("HTML","*.html *.htm"),
    ("Imágenes","*.jpg *.jpeg *.png"),("Email","*.eml *.msg"),
    ("Ejecutables","*.exe *.dll"),("XML/JSON","*.xml *.json"),
    ("Todos","*.*"),
)


class DVInspectorApp:

    def __init__(self, root: tk.Tk):
        self.root = root
        w = settings.get("window_width", 1200)
        h = settings.get("window_height", 780)
        self.root.title("DV Inspector v4 | Digital File Inspector")
        self.root.geometry(f"{w}x{h}")
        self.root.minsize(900, 600)
        self.root.configure(bg=S.BG_DARK())
        self.current_file = None
        self.current_analysis = None
        self.current_file_info = None
        self.current_risk = None
        self._configure_styles()
        self._build_ui()
        self._setup_drag_drop()

    # ── DRAG & DROP ───────────────────────────────────────────────────────────
    def _setup_drag_drop(self):
        """Enable drag & drop using tkinterdnd2 if available, else bind click."""
        try:
            self.root.drop_target_register('DND_Files')
            self.root.dnd_bind('<<Drop>>', self._on_drop)
        except Exception:
            pass  # tkinterdnd2 not installed — click works fine

    def _on_drop(self, event):
        path = event.data.strip().strip('{}')
        if os.path.isfile(path):
            self._load_file(path)

    # ── STYLES ────────────────────────────────────────────────────────────────
    def _configure_styles(self):
        style = ttk.Style(); style.theme_use('clam')
        bg = S.BG_DARK(); panel = S.BG_PANEL(); header = S.BG_HEADER()
        inp = S.BG_INPUT(); hover = S.BG_HOVER()
        txt = S.TEXT_PRIMARY()

        style.configure("TFrame", background=bg)
        style.configure("TLabel", background=bg, foreground=txt, font=S.FONT_BODY)
        style.configure("TButton", background=inp, foreground=txt,
                        font=("Courier New",8), borderwidth=0, relief="flat", padding=(5,3))
        style.map("TButton", background=[('active',hover)], foreground=[('active',S.ACCENT_BLUE)])
        style.configure("Accent.TButton", background=S.ACCENT_BLUE,
                        foreground=S.BG_DARK(), font=("Courier New",8,"bold"), padding=(6,3))
        style.map("Accent.TButton", background=[('active',"#79c0ff")])
        style.configure("Treeview", background=panel, foreground=txt,
                        fieldbackground=panel, borderwidth=0, font=S.FONT_MONO, rowheight=22)
        style.configure("Treeview.Heading", background=header,
                        foreground=S.ACCENT_BLUE, font=S.FONT_HEADER, relief="flat")
        style.map("Treeview", background=[('selected',hover)], foreground=[('selected',S.ACCENT_BLUE)])
        style.configure("Horizontal.TProgressbar", background=S.ACCENT_BLUE, troughcolor=inp)

    # ── UI BUILD ──────────────────────────────────────────────────────────────
    def _build_ui(self):
        self._build_header()
        content = tk.Frame(self.root, bg=S.BG_DARK())
        content.pack(fill=tk.BOTH, expand=True)

        # Horizontal paned — left panel | right panel
        self.h_paned = tk.PanedWindow(content, orient=tk.HORIZONTAL,
                                      bg=S.BG_HOVER(), sashwidth=5,
                                      sashrelief="flat", opaqueresize=True)
        self.h_paned.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        # Left panel with scrollable canvas
        left_container = tk.Frame(self.h_paned, bg=S.BG_PANEL(), width=230)
        left_container.pack_propagate(False)
        self.h_paned.add(left_container, minsize=180, stretch="never")

        self._left_canvas = tk.Canvas(left_container, bg=S.BG_PANEL(),
                                       highlightthickness=0, width=228)
        _left_sb = ttk.Scrollbar(left_container, orient=tk.VERTICAL,
                                  command=self._left_canvas.yview)
        self._left_canvas.configure(yscrollcommand=_left_sb.set)
        _left_sb.pack(side=tk.RIGHT, fill=tk.Y)
        self._left_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.left_frame = tk.Frame(self._left_canvas, bg=S.BG_PANEL())
        self._left_win = self._left_canvas.create_window(
            (0, 0), window=self.left_frame, anchor=tk.NW)

        def _resize(e):
            self._left_canvas.configure(scrollregion=self._left_canvas.bbox("all"))
            self._left_canvas.itemconfig(self._left_win, width=self._left_canvas.winfo_width())
        self.left_frame.bind("<Configure>", _resize)

        def _mousewheel(e):
            self._left_canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        self._left_canvas.bind_all("<MouseWheel>", _mousewheel)

        # Right panel with vertical paned (findings | detail)
        right_container = tk.Frame(self.h_paned, bg=S.BG_DARK())
        self.h_paned.add(right_container, minsize=400, stretch="always")
        self.right_frame = right_container

        self._build_left_panel()
        self._build_right_panel()
        self._build_statusbar()

    def _build_header(self):
        hdr = tk.Frame(self.root, bg=S.BG_HEADER(), height=44)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="⚡ DV INSPECTOR", bg=S.BG_HEADER(),
                 fg=S.ACCENT_BLUE, font=("Courier New",12,"bold")).pack(side=tk.LEFT, padx=8, pady=8)
        tk.Label(hdr, text="v4", bg=S.BG_HEADER(),
                 fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL).pack(side=tk.LEFT, padx=2)
        bf = tk.Frame(hdr, bg=S.BG_HEADER()); bf.pack(side=tk.RIGHT, padx=4)
        btns = [
            (t("btn_open"),      self._open_file_dialog, "Accent.TButton"),
            (t("btn_folder"),    self._scan_folder_dialog, None),
            (t("btn_batch"),     self._open_batch, None),
            (t("btn_clean"),     lambda: self._open_clean(), None),
            (t("btn_history"),   self._open_history, None),
            (t("btn_dashboard"), self._open_dashboard, None),
            (t("btn_settings"),  self._open_settings, None),
            (t("btn_clear"),     self._clear_all, None),
        ]
        for text, cmd, sty in btns:
            s = sty or "TButton"
            ttk.Button(bf, text=text, style=s, command=cmd).pack(side=tk.LEFT, padx=1, pady=5)

    def _build_left_panel(self):
        # Drop zone
        self.drop_label = tk.Label(self.left_frame, text="📂 Abrir Archivo\no arrastra aquí",
            bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
            relief="flat", height=3, wraplength=200, cursor="hand2")
        self.drop_label.pack(fill=tk.X, padx=8, pady=(10,6))
        self.drop_label.bind("<Button-1>", lambda e: self._open_file_dialog())

        self._divider(self.left_frame)
        self._ptitle(self.left_frame, t("file_info"))
        self.info_text = tk.Text(self.left_frame, bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
            font=S.FONT_MONO, relief="flat", height=10, wrap=tk.WORD,
            state=tk.DISABLED, padx=6, pady=6)
        self.info_text.pack(fill=tk.X, padx=8, pady=(0,6))

        self._divider(self.left_frame)
        self._ptitle(self.left_frame, t("risk_level"))
        self.risk_label = tk.Label(self.left_frame, text="—",
            bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(), font=("Courier New",22,"bold"))
        self.risk_label.pack(padx=8, pady=2)
        self.risk_score_lbl = tk.Label(self.left_frame, text=f"{t('score')}: —",
            bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL)
        self.risk_score_lbl.pack()
        self.risk_bar = ttk.Progressbar(self.left_frame, orient=tk.HORIZONTAL,
            length=200, mode='determinate', style="Horizontal.TProgressbar")
        self.risk_bar.pack(padx=8, pady=4, fill=tk.X)

        self._divider(self.left_frame)
        self._ptitle(self.left_frame, t("quick_summary"))
        self.summary_frame = tk.Frame(self.left_frame, bg=S.BG_PANEL())
        self.summary_frame.pack(fill=tk.X, padx=8)
        self.summary_vars = {}
        items = [
            (t("s_metadata"),"has_metadata"),(t("s_comments"),"has_comments"),
            (t("s_revisions"),"has_revisions"),(t("s_hidden"),"has_hidden_text"),
            (t("s_scripts"),"has_scripts"),(t("s_links"),"has_external_links"),
            (t("s_images"),"embedded_images"),(t("s_keywords"),"sensitive_keywords"),
        ]
        for label, key in items:
            row = tk.Frame(self.summary_frame, bg=S.BG_PANEL()); row.pack(fill=tk.X, pady=1)
            tk.Label(row, text=f"{label}:", bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(),
                     font=S.FONT_SMALL, width=14, anchor=tk.W).pack(side=tk.LEFT)
            var = tk.StringVar(value="—")
            lbl = tk.Label(row, textvariable=var, bg=S.BG_PANEL(),
                           fg=S.TEXT_DIM(), font=S.FONT_SMALL)
            lbl.pack(side=tk.LEFT)
            self.summary_vars[key] = (var, lbl)

        self._divider(self.left_frame)
        self._ptitle(self.left_frame, t("export_report"))
        br = tk.Frame(self.left_frame, bg=S.BG_PANEL())
        br.pack(padx=8, fill=tk.X, pady=(0,4))
        ttk.Button(br, text=t("export_pdf"),  command=self._export_pdf).pack(side=tk.LEFT, padx=2)
        ttk.Button(br, text=t("export_txt"),  command=self._export_txt).pack(side=tk.LEFT, padx=2)
        ttk.Button(br, text=t("export_json"), command=self._export_json).pack(side=tk.LEFT, padx=2)

        br2 = tk.Frame(self.left_frame, bg=S.BG_PANEL())
        br2.pack(padx=8, fill=tk.X, pady=(0,8))
        ttk.Button(br2, text="🧹 " + t("clean_this"),
                   command=lambda: self._open_clean(self.current_file)).pack(side=tk.LEFT, padx=2)
        ttk.Button(br2, text="👁 Preview",
                   command=self._open_preview).pack(side=tk.LEFT, padx=2)

    def _ptitle(self, parent, text):
        tk.Label(parent, text=text, bg=S.BG_PANEL(), fg=S.ACCENT_BLUE,
                 font=S.FONT_HEADER).pack(anchor=tk.W, padx=8, pady=(6,2))

    def _divider(self, parent):
        tk.Frame(parent, bg=S.BG_HOVER(), height=1).pack(fill=tk.X, padx=8, pady=4)

    def _build_right_panel(self):
        # Right header with forensic buttons
        rhdr = tk.Frame(self.right_frame, bg=S.BG_HEADER(), height=34)
        rhdr.pack(fill=tk.X); rhdr.pack_propagate(False)
        tk.Label(rhdr, text=t("findings_title"), bg=S.BG_HEADER(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=12, pady=6)
        self.findings_count_lbl = tk.Label(rhdr, text="", bg=S.BG_HEADER(),
                                            fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL)
        self.findings_count_lbl.pack(side=tk.LEFT, padx=4)

        fbt = tk.Frame(rhdr, bg=S.BG_HEADER()); fbt.pack(side=tk.RIGHT, padx=4)
        for text, cmd in [
            (t("btn_structure"),    self._show_structure),
            (t("btn_extract_imgs"), self._extract_images),
            (t("btn_strings"),      self._open_strings),
            (t("btn_stego"),        self._open_stego),
            (t("btn_compare"),      self._open_compare),
            ("📋 VBA",              self._open_vba),
            ("🔐 Firma",            self._open_signature),
        ]:
            ttk.Button(fbt, text=text, command=cmd).pack(side=tk.LEFT, padx=1, pady=3)

        # Filter bar
        fbar = tk.Frame(self.right_frame, bg=S.BG_PANEL(), height=28)
        fbar.pack(fill=tk.X); fbar.pack_propagate(False)
        tk.Label(fbar, text=t("filter"), bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(),
                 font=S.FONT_SMALL).pack(side=tk.LEFT, padx=8, pady=4)
        self.filter_var = tk.StringVar(value="All")
        for cat in ["All","metadata","comments","embedded","scripts","suspicious","hidden","structure"]:
            tk.Radiobutton(fbar, text=cat, variable=self.filter_var, value=cat,
                bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(), selectcolor=S.BG_INPUT(),
                activebackground=S.BG_PANEL(), font=S.FONT_SMALL,
                command=self._apply_filter).pack(side=tk.LEFT, padx=2)

        # Vertical paned — findings tree | detail panel
        v_paned = tk.PanedWindow(self.right_frame, orient=tk.VERTICAL,
                                  bg=S.BG_HOVER(), sashwidth=5,
                                  sashrelief="flat", opaqueresize=True)
        v_paned.pack(fill=tk.BOTH, expand=True, pady=(4,0))

        # Tree frame
        tf = tk.Frame(v_paned, bg=S.BG_DARK())
        v_paned.add(tf, minsize=100, stretch="always")

        cols = ("severity","category","title","location")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", selectmode="browse")
        for col, text, w in [("severity","SEV",70),("category","CATEGORÍA",105),
                              ("title","HALLAZGO",400),("location","UBICACIÓN",185)]:
            self.tree.heading(col, text=text, anchor=tk.W)
            self.tree.column(col, width=w, minwidth=50, anchor=tk.W)
        self.tree.tag_configure("critical", foreground=S.ACCENT_RED)
        self.tree.tag_configure("warning",  foreground=S.ACCENT_YELLOW)
        self.tree.tag_configure("info",     foreground=S.TEXT_SECONDARY())
        sy = ttk.Scrollbar(tf, orient=tk.VERTICAL,   command=self.tree.yview)
        sx = ttk.Scrollbar(tf, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        sy.pack(side=tk.RIGHT, fill=tk.Y)
        sx.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # Detail frame
        det = tk.Frame(v_paned, bg=S.BG_PANEL())
        v_paned.add(det, minsize=80, stretch="never")
        tk.Label(det, text=t("detail_title"), bg=S.BG_PANEL(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, padx=10, pady=(4,0))
        self.detail_text = tk.Text(det, bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
            font=S.FONT_MONO, relief="flat", wrap=tk.WORD,
            padx=8, pady=6, state=tk.DISABLED)
        det_sy = ttk.Scrollbar(det, orient=tk.VERTICAL, command=self.detail_text.yview)
        self.detail_text.configure(yscrollcommand=det_sy.set)
        det_sy.pack(side=tk.RIGHT, fill=tk.Y)
        self.detail_text.pack(fill=tk.BOTH, expand=True, padx=(8,0), pady=(2,8))

    def _build_statusbar(self):
        self.status_var = tk.StringVar(value=t("status_ready"))
        tk.Label(self.root, textvariable=self.status_var,
                 bg=S.BG_HEADER(), fg=S.TEXT_SECONDARY(),
                 font=S.FONT_SMALL, anchor=tk.W, padx=12
                 ).pack(fill=tk.X, side=tk.BOTTOM, ipady=4)

    # ── FILE OPS ──────────────────────────────────────────────────────────────
    def _open_file_dialog(self):
        path = filedialog.askopenfilename(title="Seleccionar archivo", filetypes=SUPPORTED_EXT)
        if path: self._load_file(path)

    def _scan_folder_dialog(self):
        folder = filedialog.askdirectory(title="Seleccionar carpeta")
        if folder: self._scan_folder(folder)

    def _load_file(self, filepath):
        self._clear_all()
        self.current_file = filepath
        self.drop_label.config(text=f"📄 {os.path.basename(filepath)}", fg=S.ACCENT_BLUE)
        self.status_var.set(f"{t('status_analyzing')} {os.path.basename(filepath)} ...")
        self.root.update()
        threading.Thread(target=self._run_analysis, args=(filepath,), daemon=True).start()

    def _run_analysis(self, filepath):
        try:
            mime = get_mime_type(filepath)
            fi   = get_file_info(filepath, mime)
            self.current_file_info = fi
            ftype = detect_file_type(filepath)
            self.root.after(0, self._update_file_info, fi, ftype)

            acls = ANALYZER_MAP.get(ftype)
            if acls:
                result = acls(filepath).analyze()
            else:
                from analyzers.base_analyzer import AnalysisResult
                result = AnalysisResult(file_type=ftype, success=False,
                    error=f"Sin analizador para tipo: '{ftype}'")
            self.current_analysis = result

            risk = calculate_risk({
                "metadata_present":       result.has_metadata,
                "comments_found":         result.has_comments,
                "revisions_found":        result.has_revisions,
                "hidden_text_suspected":  result.has_hidden_text,
                "scripts_found":          result.has_scripts,
                "external_links":         result.has_external_links,
                "ole_macros":             result.has_ole_macros,
                "embedded_images":        result.embedded_images_count,
                "embedded_objects":       result.embedded_objects_count,
                "sensitive_keywords":     result.sensitive_keywords_count,
                "suspicious_extension":   result.suspicious_extensions_count > 0,
            }, settings.get("risk_threshold_medium",21), settings.get("risk_threshold_high",56))
            self.current_risk = risk

            if settings.get("enable_history",True):
                history.add_entry(filepath,ftype,risk.level,risk.score,
                                  len(result.findings),fi.size_human)
            self.root.after(0, self._update_results, result, risk)
        except Exception as e:
            self.root.after(0, self._show_error, str(e))

    def _update_file_info(self, fi, ftype):
        self.info_text.config(state=tk.NORMAL); self.info_text.delete(1.0,tk.END)
        show_md5 = settings.get("show_hash_md5",True)
        lines = [f"Name : {fi.name}", f"Type : {ftype.upper()}",
                 f"Size : {fi.size_human}", f"Ext  : {fi.extension}",
                 f"MIME : {fi.mime_type}", f"Mod  : {fi.modified}", "",
                 f"SHA256:", f"{fi.sha256[:32]}", f"{fi.sha256[32:]}"]
        if show_md5: lines += ["", f"MD5  : {fi.md5}"]
        self.info_text.insert(tk.END, "\n".join(lines))
        self.info_text.config(state=tk.DISABLED)

    def _update_results(self, result, risk):
        rc = S.RISK_COLORS.get(risk.level, S.TEXT_SECONDARY())
        self.risk_label.config(text=t(f"risk_{risk.level.lower()}"), fg=rc)
        self.risk_score_lbl.config(text=f"{t('score')}: {risk.score}/100", fg=rc)
        self.risk_bar['value'] = risk.score

        def ss(key, val):
            if key not in self.summary_vars: return
            var, lbl = self.summary_vars[key]
            if isinstance(val, bool):
                var.set(t("yes") if val else t("no"))
                lbl.config(fg=S.ACCENT_YELLOW if val else S.ACCENT_GREEN)
            else:
                var.set(str(val))
                lbl.config(fg=S.ACCENT_YELLOW if val>0 else S.TEXT_SECONDARY())

        ss("has_metadata",result.has_metadata); ss("has_comments",result.has_comments)
        ss("has_revisions",result.has_revisions); ss("has_hidden_text",result.has_hidden_text)
        ss("has_scripts",result.has_scripts); ss("has_external_links",result.has_external_links)
        ss("embedded_images",result.embedded_images_count)
        ss("sensitive_keywords",result.sensitive_keywords_count)

        self._populate_tree(result.findings)
        count = len(result.findings)
        self.findings_count_lbl.config(text=f"{count} {t('status_findings')}")
        self.status_var.set(
            f"{t('status_complete')} — {count} {t('status_findings')} | "
            f"{t('status_risk')}: {t(f'risk_{risk.level.lower()}')} ({risk.score}/100)")

        if risk.level == "High" and settings.get("alert_on_high_risk",True):
            self.root.after(200, self._show_high_risk_alert, risk)
        if result.error:
            self._write_detail(f"[Nota]\n{result.error}")

    def _show_high_risk_alert(self, risk):
        try:
            if settings.get("alert_sound",True): self.root.bell()
        except: pass
        win = tk.Toplevel(self.root)
        win.title("⚠ ALERTA DE RIESGO")
        win.geometry("400x200"); win.configure(bg=S.BG_DARK()); win.grab_set()
        tk.Label(win, text="🚨", bg=S.BG_DARK(), font=("Courier New",32)).pack(pady=(20,4))
        tk.Label(win, text=t("alert_high_risk"), bg=S.BG_DARK(),
                 fg=S.ACCENT_RED, font=S.FONT_HEADER).pack()
        tk.Label(win, text=t("alert_high_body"), bg=S.BG_DARK(),
                 fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL, justify=tk.CENTER).pack(pady=8)
        tk.Label(win, text=f"Score: {risk.score}/100", bg=S.BG_DARK(),
                 fg=S.ACCENT_RED, font=S.FONT_HEADER).pack()
        tk.Button(win, text="Entendido / OK", command=win.destroy,
                  bg=S.ACCENT_RED, fg=S.BG_DARK(), font=S.FONT_HEADER,
                  relief="flat", padx=20, pady=6, cursor="hand2").pack(pady=16)

    def _populate_tree(self, findings, filter_cat="All"):
        for item in self.tree.get_children(): self.tree.delete(item)
        show_info = settings.get("show_info_findings",True)
        show_warn = settings.get("show_warning_findings",True)
        show_crit = settings.get("show_critical_findings",True)
        for f in findings:
            if filter_cat != "All" and f.category != filter_cat: continue
            if f.severity=="info"     and not show_info: continue
            if f.severity=="warning"  and not show_warn: continue
            if f.severity=="critical" and not show_crit: continue
            icon = S.CATEGORY_ICONS.get(f.category, S.CATEGORY_ICONS["default"])
            self.tree.insert("", tk.END,
                values=(f.severity.upper(), f"{icon} {f.category}", f.title, f.location or ""),
                tags=(f.severity,))

    def _apply_filter(self):
        if self.current_analysis:
            self._populate_tree(self.current_analysis.findings, self.filter_var.get())

    def _on_select(self, event):
        sel = self.tree.selection()
        if not sel: return
        vals = self.tree.item(sel[0])['values']
        if not vals or not self.current_analysis: return
        title = vals[2]
        for f in self.current_analysis.findings:
            if f.title == title:
                self._write_detail(
                    f"[{f.severity.upper()}] {f.category.upper()}\n"
                    f"Título    : {f.title}\n"
                    f"Ubicación : {f.location}\n\n"
                    f"Detalle:\n{f.detail}"); break

    def _write_detail(self, text):
        self.detail_text.config(state=tk.NORMAL)
        self.detail_text.delete(1.0,tk.END)
        self.detail_text.insert(tk.END,text)
        self.detail_text.config(state=tk.DISABLED)

    # ── FORENSIC TOOLS ────────────────────────────────────────────────────────
    def _show_structure(self):
        if not self.current_analysis:
            messagebox.showinfo("Estructura", t("no_analysis")); return
        structure = self.current_analysis.internal_structure
        if not structure:
            messagebox.showinfo("Estructura","No hay datos de estructura para este tipo."); return
        win = tk.Toplevel(self.root)
        win.title(f"🗂 Estructura — {os.path.basename(self.current_file or '')}")
        win.geometry("600x500"); win.configure(bg=S.BG_DARK())
        tk.Label(win, text="🗂  ESTRUCTURA INTERNA", bg=S.BG_HEADER(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(fill=tk.X, ipady=8)
        tree = ttk.Treeview(win, show="tree")
        tree.tag_configure("folder", foreground=S.ACCENT_BLUE)
        tree.tag_configure("media",  foreground=S.ACCENT_GREEN)
        tree.tag_configure("sus",    foreground=S.ACCENT_RED)
        files = structure.get("files",[])
        SUSP = {'.exe','.dll','.bat','.ps1','.vbs','.js','.sh'}
        if files:
            folders = {}
            for fp in files:
                parts = fp.replace("\\","/").split("/")
                folder = "/".join(parts[:-1]) or "(root)"
                folders.setdefault(folder,[]).append(parts[-1])
            fnodes = {}
            for folder in sorted(folders.keys()):
                nid = tree.insert("","end",text=f"📁 {folder}",tags=("folder",),open=False)
                fnodes[folder] = nid
            for folder, fnames in sorted(folders.items()):
                parent = fnodes[folder]
                for fname in sorted(fnames):
                    ext = os.path.splitext(fname)[1].lower()
                    tag  = "sus" if ext in SUSP else ("media" if ext in {'.jpg','.png','.gif'} else "")
                    icon = "⚠ " if ext in SUSP else ("🖼 " if ext in {'.jpg','.png','.gif'} else "📄 ")
                    tree.insert(parent,"end",text=f"{icon}{fname}",tags=(tag,) if tag else ())
        else:
            for k,v in structure.items(): tree.insert("","end",text=f"{k}: {v}")
        sb = ttk.Scrollbar(win,orient=tk.VERTICAL,command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT,fill=tk.Y); tree.pack(fill=tk.BOTH,expand=True,padx=8,pady=8)
        tk.Label(win,text=f"Total: {len(files)} entradas",bg=S.BG_DARK(),
                 fg=S.TEXT_SECONDARY(),font=S.FONT_SMALL).pack(anchor=tk.W,padx=10,pady=(0,6))

    def _extract_images(self):
        if not self.current_file: messagebox.showinfo("Extraer","Abre un archivo primero."); return
        folder = filedialog.askdirectory(title="Carpeta destino")
        if not folder: return
        from core.image_extractor import extract_images
        success, extracted, log = extract_images(self.current_file, folder)
        msg = "\n".join(log[:20])
        if success and extracted:
            messagebox.showinfo("Extracción completa",
                f"✅ {len(extracted)} imagen(s) en:\n{folder}\n\n{msg}")
        else:
            messagebox.showinfo("Resultado", msg or "No se encontraron imágenes.")

    def _open_stego(self):
        StegoWindow(self.root, filepath=self.current_file or "")

    def _open_strings(self):
        StringsWindow(self.root, filepath=self.current_file or "")

    def _open_compare(self):
        CompareWindow(self.root, filepath1=self.current_file or "")

    def _open_vba(self):
        from ui.vba_window import VBAWindow
        VBAWindow(self.root, filepath=self.current_file or "")

    def _open_signature(self):
        from ui.signature_window import SignatureWindow
        SignatureWindow(self.root, filepath=self.current_file or "")

    def _open_preview(self):
        from ui.preview_panel import PreviewPanel
        PreviewPanel(self.root, filepath=self.current_file or "")

    # ── FOLDER SCAN ───────────────────────────────────────────────────────────
    def _scan_folder(self, folder_path):
        from utils.helpers import get_folder_files
        recursive = settings.get("scan_recursive_folders",False)
        files = get_folder_files(folder_path,recursive)[:settings.get("max_folder_files",200)]
        if not files: messagebox.showinfo("Scan Carpeta","No se encontraron archivos."); return
        results = [f"📁 {folder_path}", f"Archivos: {len(files)}", ""]
        stats = {"Alto":0,"Medio":0,"Bajo":0,"no_sop":0}
        for fp in files:
            ftype = detect_file_type(fp)
            acls  = ANALYZER_MAP.get(ftype)
            if not acls: stats["no_sop"]+=1; continue
            try:
                res = acls(fp).analyze()
                r = calculate_risk({"metadata_present":res.has_metadata,
                    "comments_found":res.has_comments,"scripts_found":res.has_scripts,
                    "sensitive_keywords":res.sensitive_keywords_count})
                lv = {"High":"Alto","Medium":"Medio","Low":"Bajo"}.get(r.level,"Bajo")
                stats[lv]=stats.get(lv,0)+1
                results.append(f"[{r.level:6}] ({r.score:3}/100)  {os.path.basename(fp)}")
            except Exception as e:
                results.append(f"[ERROR ] {os.path.basename(fp)}: {str(e)[:60]}")
        results += ["","─"*40,
            f"  Alto   : {stats.get('Alto',0)}",
            f"  Medio  : {stats.get('Medio',0)}",
            f"  Bajo   : {stats.get('Bajo',0)}",
            f"  No sop.: {stats['no_sop']}"]
        self._text_window("Resultado Scan Carpeta", "\n".join(results))

    def _text_window(self, title, text):
        win = tk.Toplevel(self.root); win.title(title)
        win.geometry("700x520"); win.configure(bg=S.BG_DARK())
        tk.Label(win,text=title.upper(),bg=S.BG_HEADER(),
                 fg=S.ACCENT_BLUE,font=S.FONT_HEADER).pack(fill=tk.X,ipady=8)
        txt = tk.Text(win,bg=S.BG_INPUT(),fg=S.TEXT_PRIMARY(),font=S.FONT_MONO,wrap=tk.NONE)
        sb=ttk.Scrollbar(win,orient=tk.VERTICAL,command=txt.yview)
        txt.configure(yscrollcommand=sb.set); sb.pack(side=tk.RIGHT,fill=tk.Y)
        txt.pack(fill=tk.BOTH,expand=True,padx=8,pady=8)
        txt.insert(tk.END,text); txt.config(state=tk.DISABLED)

    # ── WINDOWS ───────────────────────────────────────────────────────────────
    def _open_settings(self):   SettingsWindow(self.root, on_theme_change=None)
    def _open_history(self):    HistoryWindow(self.root, on_reopen_callback=self._load_file)
    def _open_dashboard(self):  DashboardWindow(self.root)
    def _open_batch(self):      BatchScanWindow(self.root)
    def _open_clean(self, file=None):
        CleanWindow(self.root, initial_file=file or self.current_file or "")

    # ── EXPORT ────────────────────────────────────────────────────────────────
    def _export_pdf(self):
        if not self._check(): return
        path = filedialog.asksaveasfilename(title="Guardar PDF",
            defaultextension=".pdf", filetypes=[("PDF","*.pdf"),("Todos","*.*")])
        if path:
            ok = export_pdf(path, self.current_file_info, self.current_analysis, self.current_risk)
            if ok: messagebox.showinfo("PDF","✅ Reporte PDF guardado:\n"+path)
            else:  messagebox.showerror("Error","Verifica que reportlab esté instalado.")

    def _export_txt(self):
        if not self._check(): return
        path = filedialog.asksaveasfilename(title="Guardar TXT",
            defaultextension=".txt", filetypes=[("TXT","*.txt"),("Todos","*.*")])
        if path:
            ok = export_txt(path, self.current_file_info, self.current_analysis, self.current_risk)
            if ok: messagebox.showinfo("TXT","✅ Reporte guardado:\n"+path)

    def _export_json(self):
        if not self._check(): return
        path = filedialog.asksaveasfilename(title="Guardar JSON",
            defaultextension=".json", filetypes=[("JSON","*.json"),("Todos","*.*")])
        if path:
            ok = export_json(path, self.current_file_info, self.current_analysis, self.current_risk)
            if ok: messagebox.showinfo("JSON","✅ Reporte guardado:\n"+path)

    def _check(self):
        if not self.current_analysis:
            messagebox.showwarning("Sin análisis", t("no_analysis")); return False
        return True

    # ── CLEAR ─────────────────────────────────────────────────────────────────
    def _clear_all(self):
        self.current_file=self.current_analysis=self.current_file_info=self.current_risk=None
        self.drop_label.config(text="📂 Abrir Archivo\no arrastra aquí", fg=S.TEXT_SECONDARY())
        self.risk_label.config(text="—", fg=S.TEXT_SECONDARY())
        self.risk_score_lbl.config(text=f"{t('score')}: —", fg=S.TEXT_SECONDARY())
        self.risk_bar['value']=0
        for var,lbl in self.summary_vars.values(): var.set("—"); lbl.config(fg=S.TEXT_DIM())
        self.info_text.config(state=tk.NORMAL); self.info_text.delete(1.0,tk.END)
        self.info_text.config(state=tk.DISABLED)
        for item in self.tree.get_children(): self.tree.delete(item)
        self._write_detail(""); self.findings_count_lbl.config(text="")
        self.status_var.set(t("status_ready"))

    def _show_error(self, error):
        self.status_var.set(f"Error: {error}")
        messagebox.showerror("Error de análisis", error)
