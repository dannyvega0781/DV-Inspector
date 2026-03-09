# ui/settings_window.py  — v3
import tkinter as tk
from tkinter import ttk, messagebox
from ui import styles as S
from core.settings_manager import settings


class SettingsWindow(tk.Toplevel):
    def __init__(self, parent, on_theme_change=None):
        super().__init__(parent)
        self.title("⚙ Ajustes / Settings — DV Inspector v3")
        self.geometry("660x580"); self.resizable(True, True)
        self.configure(bg=S.BG_DARK()); self.grab_set()
        self.on_theme_change = on_theme_change
        self._vars = {}
        self._build(); self._load()

    def _build(self):
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=44)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="⚙  AJUSTES / SETTINGS", bg=S.BG_HEADER(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=14, pady=10)

        style = ttk.Style(); style.theme_use('clam')
        style.configure("S.TNotebook", background=S.BG_DARK(), borderwidth=0)
        style.configure("S.TNotebook.Tab", background=S.BG_INPUT(), foreground=S.TEXT_SECONDARY(),
                        font=S.FONT_BODY, padding=(10,5))
        style.map("S.TNotebook.Tab", background=[("selected",S.BG_PANEL())],
                  foreground=[("selected",S.ACCENT_BLUE)])

        self.nb = ttk.Notebook(self, style="S.TNotebook")
        self.nb.pack(fill=tk.BOTH, expand=True, padx=8, pady=(6,0))

        self._tab_general()
        self._tab_analysis()
        self._tab_risk()
        self._tab_keywords()
        self._tab_export()
        self._tab_advanced()

        bf = tk.Frame(self, bg=S.BG_DARK()); bf.pack(fill=tk.X, padx=10, pady=8)
        tk.Button(bf, text="💾 Guardar / Save", command=self._save,
                  bg=S.ACCENT_BLUE, fg=S.BG_DARK(), font=S.FONT_HEADER,
                  relief="flat", padx=14, pady=6, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(bf, text="↺ Reset", command=self._reset,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=6, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(bf, text="✕ Cancelar", command=self.destroy,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                  relief="flat", padx=10, pady=6, cursor="hand2").pack(side=tk.RIGHT, padx=4)

    def _tab(self, label):
        f = tk.Frame(self.nb, bg=S.BG_PANEL())
        self.nb.add(f, text=f"  {label}  ")
        return f

    def _section(self, parent, title):
        tk.Label(parent, text=title, bg=S.BG_PANEL(), fg=S.ACCENT_BLUE,
                 font=S.FONT_HEADER).pack(anchor=tk.W, padx=14, pady=(12,2))
        tk.Frame(parent, bg=S.BG_HOVER(), height=1).pack(fill=tk.X, padx=14, pady=(0,6))
        inner = tk.Frame(parent, bg=S.BG_PANEL()); inner.pack(fill=tk.X, padx=20)
        return inner

    def _row_check(self, parent, label, key, pady=3):
        row = tk.Frame(parent, bg=S.BG_PANEL()); row.pack(fill=tk.X, pady=pady)
        var = tk.BooleanVar()
        tk.Label(row, text=label, bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                 font=S.FONT_BODY, width=32, anchor=tk.W).pack(side=tk.LEFT)
        cb = tk.Checkbutton(row, variable=var, bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                            selectcolor=S.BG_INPUT(), activebackground=S.BG_PANEL(),
                            relief="flat", cursor="hand2")
        cb.pack(side=tk.LEFT, padx=6); cb._var = var
        self._vars[key] = cb; return cb

    def _row_spin(self, parent, label, key, from_=1, to=9999, width=8):
        row = tk.Frame(parent, bg=S.BG_PANEL()); row.pack(fill=tk.X, pady=3)
        tk.Label(row, text=label, bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                 font=S.FONT_BODY, width=32, anchor=tk.W).pack(side=tk.LEFT)
        sb = tk.Spinbox(row, from_=from_, to=to, width=width,
                        bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                        buttonbackground=S.BG_HOVER(), relief="flat", font=S.FONT_MONO)
        sb.pack(side=tk.LEFT, padx=6); self._vars[key] = sb; return sb

    def _row_combo(self, parent, label, key, values, width=14):
        row = tk.Frame(parent, bg=S.BG_PANEL()); row.pack(fill=tk.X, pady=3)
        tk.Label(row, text=label, bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                 font=S.FONT_BODY, width=32, anchor=tk.W).pack(side=tk.LEFT)
        cb = ttk.Combobox(row, values=values, width=width, state="readonly", font=S.FONT_MONO)
        cb.pack(side=tk.LEFT, padx=6); self._vars[key] = cb; return cb

    def _row_entry(self, parent, label, key, width=16):
        row = tk.Frame(parent, bg=S.BG_PANEL()); row.pack(fill=tk.X, pady=3)
        tk.Label(row, text=label, bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                 font=S.FONT_BODY, width=32, anchor=tk.W).pack(side=tk.LEFT)
        e = tk.Entry(row, bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                     insertbackground=S.TEXT_PRIMARY(), relief="flat",
                     font=S.FONT_MONO, width=width)
        e.pack(side=tk.LEFT, padx=6); self._vars[key] = e; return e

    def _tab_general(self):
        tab = self._tab("General 🌐")
        s1 = self._section(tab, "Apariencia / Appearance")
        self._row_combo(s1, "Tema / Theme", "theme", ["dark","light"])
        self._row_combo(s1, "Idioma / Language", "language", ["es","en"])
        s2 = self._section(tab, "Ventana / Window")
        self._row_spin(s2, "Ancho / Width", "window_width", 800, 2560, 8)
        self._row_spin(s2, "Alto / Height", "window_height", 500, 1600, 8)
        s3 = self._section(tab, "Comportamiento / Behavior")
        self._row_check(s3, "Auto-scan al abrir archivo", "auto_scan_on_open")
        self._row_check(s3, "Alerta visual en riesgo Alto", "alert_on_high_risk")
        self._row_check(s3, "Sonido en riesgo Alto", "alert_sound")

    def _tab_analysis(self):
        tab = self._tab("Análisis 🔍")
        s1 = self._section(tab, "Keyword Scan")
        self._row_check(s1, "Activar keyword scan", "enable_keyword_scan")
        self._row_spin(s1, "Ignorar si > (MB)", "keyword_scan_max_size_mb", 1, 500, 8)
        s2 = self._section(tab, "Carpetas / Folders")
        self._row_check(s2, "Scan recursivo de subcarpetas", "scan_recursive_folders")
        self._row_spin(s2, "Máx. archivos por scan", "max_folder_files", 10, 2000, 8)
        self._row_spin(s2, "Hilos batch scan", "batch_max_workers", 1, 16, 6)
        s3 = self._section(tab, "Mostrar hallazgos")
        self._row_check(s3, "Mostrar hallazgos INFO", "show_info_findings")
        self._row_check(s3, "Mostrar hallazgos WARNING", "show_warning_findings")
        self._row_check(s3, "Mostrar hallazgos CRITICAL", "show_critical_findings")

    def _tab_risk(self):
        tab = self._tab("Riesgo ⚠️")
        s1 = self._section(tab, "Umbrales de riesgo")
        tk.Label(s1, text="Rango de puntuación: 0 a 100",
                 bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL).pack(anchor=tk.W, pady=(0,6))
        r1 = self._row_spin(s1, "Riesgo Medio empieza en ≥", "risk_threshold_medium", 1, 99, 6)
        tk.Label(s1, text="(default: 21)", bg=S.BG_PANEL(),
                 fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL).pack(anchor=tk.W, padx=4)
        r2 = self._row_spin(s1, "Riesgo Alto empieza en ≥", "risk_threshold_high", 1, 100, 6)
        tk.Label(s1, text="(default: 56)", bg=S.BG_PANEL(),
                 fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL).pack(anchor=tk.W, padx=4)

    def _tab_keywords(self):
        tab = self._tab("Keywords 🔑")
        s1 = self._section(tab, "Palabras clave personalizadas")
        tk.Label(s1, text="Una por línea. Sin distinción de mayúsculas/minúsculas.",
                 bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL,
                 wraplength=480).pack(anchor=tk.W, pady=(0,6))
        self.kw_text = tk.Text(s1, bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(),
                               insertbackground=S.TEXT_PRIMARY(),
                               font=S.FONT_MONO, relief="flat", height=8, width=50, padx=6, pady=4)
        self.kw_text.pack(fill=tk.X, pady=4)
        s2 = self._section(tab, "Configuración stego")
        self._row_combo(s2, "Sensibilidad stego", "stego_sensitivity", ["low","medium","high"])
        self._row_spin(s2, "Long. mín. strings binarios", "strings_min_length", 3, 20, 6)

    def _tab_export(self):
        tab = self._tab("Exportar 📄")
        s1 = self._section(tab, "Reporte")
        self._row_combo(s1, "Formato por defecto", "default_export_format", ["pdf","txt","json"])
        self._row_check(s1, "Incluir estructura interna", "export_include_structure")
        self._row_check(s1, "Incluir texto extraído", "export_include_raw_text")
        s2 = self._section(tab, "Modo Limpieza / Clean Mode")
        self._row_entry(s2, "Sufijo archivo limpio", "clean_suffix", 14)
        self._row_check(s2, "Remover metadata por defecto", "clean_remove_metadata")
        self._row_check(s2, "Remover comentarios por defecto", "clean_remove_comments")

    def _tab_advanced(self):
        tab = self._tab("Avanzado ⚡")
        s1 = self._section(tab, "Hashes")
        self._row_check(s1, "Mostrar hash MD5", "show_hash_md5")
        s2 = self._section(tab, "Historial")
        self._row_check(s2, "Activar historial de scans", "enable_history")
        self._row_spin(s2, "Máx. entradas en historial", "max_history_entries", 10, 1000, 8)
        s3 = self._section(tab, "Visualización")
        self._row_check(s3, "Activar preview de archivo", "preview_enabled")
        self._row_check(s3, "Activar dashboard", "dashboard_enabled")
        s4 = self._section(tab, "Debug")
        self._row_check(s4, "Modo debug (salida verbose)", "debug_mode")

    def _load(self):
        bool_keys = ["auto_scan_on_open","scan_recursive_folders","enable_keyword_scan",
                     "show_info_findings","show_warning_findings","show_critical_findings",
                     "export_include_structure","export_include_raw_text",
                     "clean_remove_metadata","clean_remove_comments","show_hash_md5",
                     "enable_history","debug_mode","alert_on_high_risk","alert_sound",
                     "preview_enabled","dashboard_enabled"]
        for key in bool_keys:
            if key in self._vars:
                w = self._vars[key]
                if hasattr(w,'_var'): w._var.set(settings.get(key,False))
        spin_keys = ["window_width","window_height","risk_threshold_medium","risk_threshold_high",
                     "keyword_scan_max_size_mb","max_folder_files","max_history_entries",
                     "batch_max_workers","strings_min_length"]
        for key in spin_keys:
            if key in self._vars:
                w = self._vars[key]; w.delete(0,tk.END); w.insert(0,str(settings.get(key,0)))
        for key in ["clean_suffix"]:
            if key in self._vars:
                w = self._vars[key]; w.delete(0,tk.END); w.insert(0,settings.get(key,""))
        for key in ["theme","language","default_export_format","stego_sensitivity"]:
            if key in self._vars: self._vars[key].set(settings.get(key,""))
        custom = settings.get("custom_keywords",[])
        self.kw_text.delete(1.0,tk.END)
        if custom: self.kw_text.insert(tk.END,"\n".join(custom))

    def _save(self):
        bool_keys = ["auto_scan_on_open","scan_recursive_folders","enable_keyword_scan",
                     "show_info_findings","show_warning_findings","show_critical_findings",
                     "export_include_structure","export_include_raw_text",
                     "clean_remove_metadata","clean_remove_comments","show_hash_md5",
                     "enable_history","debug_mode","alert_on_high_risk","alert_sound",
                     "preview_enabled","dashboard_enabled"]
        for key in bool_keys:
            if key in self._vars:
                w = self._vars[key]
                if hasattr(w,'_var'): settings.set(key,w._var.get())
        spin_keys = ["window_width","window_height","risk_threshold_medium","risk_threshold_high",
                     "keyword_scan_max_size_mb","max_folder_files","max_history_entries",
                     "batch_max_workers","strings_min_length"]
        for key in spin_keys:
            if key in self._vars:
                try: settings.set(key,int(self._vars[key].get()))
                except: pass
        if "clean_suffix" in self._vars: settings.set("clean_suffix",self._vars["clean_suffix"].get().strip())
        for key in ["theme","language","default_export_format","stego_sensitivity"]:
            if key in self._vars: settings.set(key,self._vars[key].get())
        raw = self.kw_text.get(1.0,tk.END).strip()
        settings.set("custom_keywords",[l.strip() for l in raw.splitlines() if l.strip()])
        settings.save()
        if self.on_theme_change: self.on_theme_change()
        messagebox.showinfo("Ajustes","✅ Guardado. Reinicia la app para aplicar cambios de tema/idioma.")
        self.destroy()

    def _reset(self):
        if messagebox.askyesno("Reset","¿Resetear todos los ajustes a valores por defecto?"):
            settings.reset_to_defaults(); self._load()
            messagebox.showinfo("Reset","Ajustes reseteados.")
