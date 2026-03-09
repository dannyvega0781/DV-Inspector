# ui/dashboard_window.py  — NEW v3
"""
Dashboard window showing scan history statistics with visual charts using tkinter canvas.
"""

import tkinter as tk
from tkinter import ttk
from ui import styles as S
from core.history_manager import history


class DashboardWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("📊 Dashboard — DV Inspector v3")
        self.geometry("820x600"); self.configure(bg=S.BG_DARK()); self.grab_set()
        self._build()

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=44)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="📊  DASHBOARD  —  Estadísticas de Scans",
                 bg=S.BG_HEADER(), fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=14, pady=10)
        tk.Button(hdr, text="🔄 Refresh", command=self._refresh,
                  bg=S.BG_INPUT(), fg=S.TEXT_PRIMARY(), font=S.FONT_SMALL,
                  relief="flat", padx=8, pady=4, cursor="hand2").pack(side=tk.RIGHT, padx=12)

        # Main content - two columns
        content = tk.Frame(self, bg=S.BG_DARK())
        content.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left column - stats cards
        left = tk.Frame(content, bg=S.BG_DARK(), width=280)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0,6))
        left.pack_propagate(False)
        self.left_frame = left

        # Right column - charts
        right = tk.Frame(content, bg=S.BG_DARK())
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.right_frame = right

        self._refresh()

    def _refresh(self):
        # Clear frames
        for w in self.left_frame.winfo_children(): w.destroy()
        for w in self.right_frame.winfo_children(): w.destroy()

        stats = history.get_stats()
        entries = history.get_all()

        # ── Stat cards ────────────────────────────────────────────────────
        self._stat_card(self.left_frame, "Total Scans", str(stats["total"]), S.ACCENT_BLUE)
        self._stat_card(self.left_frame, "Alto Riesgo / High", str(stats["high"]), S.ACCENT_RED)
        self._stat_card(self.left_frame, "Medio Riesgo / Medium", str(stats["medium"]), S.ACCENT_YELLOW)
        self._stat_card(self.left_frame, "Bajo Riesgo / Low", str(stats["low"]), S.ACCENT_GREEN)
        self._stat_card(self.left_frame, "Promedio Score", f"{stats['avg_score']}/100", S.ACCENT_BLUE)

        # Top file types
        if stats["top_types"]:
            tk.Label(self.left_frame, text="TIPOS DE ARCHIVO", bg=S.BG_DARK(),
                     fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, pady=(12,4))
            tk.Frame(self.left_frame, bg=S.BG_HOVER(), height=1).pack(fill=tk.X, pady=(0,6))
            for ftype, count in sorted(stats["top_types"].items(), key=lambda x: -x[1]):
                row = tk.Frame(self.left_frame, bg=S.BG_PANEL())
                row.pack(fill=tk.X, pady=2)
                tk.Label(row, text=ftype, bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                         font=S.FONT_MONO, width=8, anchor=tk.W).pack(side=tk.LEFT, padx=8)
                # Mini bar
                bar_frame = tk.Frame(row, bg=S.BG_INPUT(), height=16)
                bar_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0,4), pady=4)
                max_count = max(stats["top_types"].values()) if stats["top_types"] else 1
                bar_w = int((count / max_count) * 120)
                tk.Frame(bar_frame, bg=S.ACCENT_BLUE, height=16, width=max(4,bar_w)).pack(side=tk.LEFT)
                tk.Label(row, text=str(count), bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(),
                         font=S.FONT_SMALL).pack(side=tk.LEFT, padx=4)

        # ── Charts area ───────────────────────────────────────────────────
        if stats["total"] == 0:
            tk.Label(self.right_frame,
                     text="No hay scans en el historial.\nAnaliza archivos para ver estadísticas.",
                     bg=S.BG_DARK(), fg=S.TEXT_SECONDARY(), font=S.FONT_BODY,
                     justify=tk.CENTER).pack(expand=True)
            return

        # Risk distribution pie chart (canvas)
        tk.Label(self.right_frame, text="DISTRIBUCIÓN DE RIESGO",
                 bg=S.BG_DARK(), fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, pady=(0,4))
        self._draw_pie_chart(self.right_frame, stats)

        # Score timeline
        tk.Label(self.right_frame, text="HISTORIAL DE PUNTUACIÓN (últimos 20)",
                 bg=S.BG_DARK(), fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, pady=(12,4))
        self._draw_score_timeline(self.right_frame, entries[:20])

        # Recent scans table
        tk.Label(self.right_frame, text="SCANS RECIENTES",
                 bg=S.BG_DARK(), fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, pady=(12,4))
        self._draw_recent_table(self.right_frame, entries[:8])

    def _stat_card(self, parent, label, value, color):
        card = tk.Frame(parent, bg=S.BG_PANEL(), relief="flat")
        card.pack(fill=tk.X, pady=3)
        tk.Label(card, text=label, bg=S.BG_PANEL(), fg=S.TEXT_SECONDARY(),
                 font=S.FONT_SMALL).pack(anchor=tk.W, padx=10, pady=(6,0))
        tk.Label(card, text=value, bg=S.BG_PANEL(), fg=color,
                 font=("Courier New", 18, "bold")).pack(anchor=tk.W, padx=10, pady=(0,6))

    def _draw_pie_chart(self, parent, stats):
        canvas = tk.Canvas(parent, bg=S.BG_PANEL(), height=160,
                           highlightthickness=0, relief="flat")
        canvas.pack(fill=tk.X, padx=0, pady=2)

        total = stats["total"]
        if total == 0: return

        cx, cy, r = 80, 75, 60
        data = [
            (stats["high"],   S.ACCENT_RED,    "Alto / High"),
            (stats["medium"], S.ACCENT_YELLOW, "Medio / Medium"),
            (stats["low"],    S.ACCENT_GREEN,  "Bajo / Low"),
        ]

        import math
        start = -90  # start from top
        for count, color, label in data:
            if count == 0: continue
            extent = (count / total) * 360
            canvas.create_arc(cx-r, cy-r, cx+r, cy+r,
                              start=start, extent=extent,
                              fill=color, outline=S.BG_PANEL(), width=2)
            start += extent

        # Center label
        canvas.create_oval(cx-30, cy-30, cx+30, cy+30, fill=S.BG_PANEL(), outline=S.BG_PANEL())
        canvas.create_text(cx, cy, text=str(total), fill=S.TEXT_PRIMARY(),
                           font=("Courier New", 14, "bold"))
        canvas.create_text(cx, cy+16, text="total", fill=S.TEXT_SECONDARY(),
                           font=("Courier New", 8))

        # Legend
        lx = cx + r + 20
        for i, (count, color, label) in enumerate(data):
            y = 30 + i * 36
            canvas.create_rectangle(lx, y, lx+16, y+14, fill=color, outline="")
            canvas.create_text(lx+22, y+7, text=f"{label}: {count}", anchor=tk.W,
                               fill=S.TEXT_PRIMARY(), font=("Courier New", 9))

    def _draw_score_timeline(self, parent, entries):
        if not entries: return
        canvas = tk.Canvas(parent, bg=S.BG_PANEL(), height=100,
                           highlightthickness=0, relief="flat")
        canvas.pack(fill=tk.X, padx=0, pady=2)

        entries_rev = list(reversed(entries))
        scores = [e.get("risk_score", 0) for e in entries_rev]
        n = len(scores)
        if n < 2: return

        W = 520; H = 80; pad_l = 30; pad_b = 15

        # Draw grid lines
        for y_val in [0, 25, 50, 75, 100]:
            y = pad_b + (H - pad_b) - (y_val / 100) * (H - pad_b)
            canvas.create_line(pad_l, y, W, y, fill=S.BG_HOVER(), width=1)
            canvas.create_text(pad_l-4, y, text=str(y_val), anchor=tk.E,
                               fill=S.TEXT_DIM(), font=("Courier New", 7))

        # Draw line chart
        points = []
        for i, score in enumerate(scores):
            x = pad_l + (i / max(n-1, 1)) * (W - pad_l)
            y = pad_b + (H - pad_b) - (score / 100) * (H - pad_b)
            points.extend([x, y])

        if len(points) >= 4:
            canvas.create_line(points, fill=S.ACCENT_BLUE, width=2, smooth=True)

        # Dots colored by risk
        for i, (score, entry) in enumerate(zip(scores, entries_rev)):
            x = pad_l + (i / max(n-1, 1)) * (W - pad_l)
            y = pad_b + (H - pad_b) - (score / 100) * (H - pad_b)
            color = (S.ACCENT_RED if entry.get("risk_level")=="High"
                     else S.ACCENT_YELLOW if entry.get("risk_level")=="Medium"
                     else S.ACCENT_GREEN)
            canvas.create_oval(x-4, y-4, x+4, y+4, fill=color, outline=S.BG_PANEL())

    def _draw_recent_table(self, parent, entries):
        cols = ("timestamp","filename","type","risk","score")
        tree = ttk.Treeview(parent, columns=cols, show="headings", height=5)
        for col, text, w in [("timestamp","Fecha",120),("filename","Archivo",220),
                              ("type","Tipo",60),("risk","Riesgo",70),("score","Score",60)]:
            tree.heading(col, text=text, anchor=tk.W)
            tree.column(col, width=w, anchor=tk.W)
        tree.tag_configure("High",   foreground=S.ACCENT_RED)
        tree.tag_configure("Medium", foreground=S.ACCENT_YELLOW)
        tree.tag_configure("Low",    foreground=S.ACCENT_GREEN)
        for e in entries:
            tree.insert("", tk.END, values=(
                e.get("timestamp",""), e.get("filename","")[:35],
                e.get("file_type",""), e.get("risk_level",""),
                f"{e.get('risk_score',0)}/100"
            ), tags=(e.get("risk_level","Low"),))
        tree.pack(fill=tk.X, padx=0)
