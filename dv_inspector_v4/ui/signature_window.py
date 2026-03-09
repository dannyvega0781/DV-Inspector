# ui/signature_window.py — DV Inspector v4
import tkinter as tk
from tkinter import ttk
import os
from ui import styles as S

class SignatureWindow(tk.Toplevel):
    def __init__(self, parent, filepath=""):
        super().__init__(parent)
        self.title("🔐 Firma Digital — DV Inspector v4")
        self.geometry("600x420")
        self.configure(bg=S.BG_DARK())
        self.grab_set()
        self._build()
        if filepath:
            self._check(filepath)

    def _build(self):
        hdr = tk.Frame(self, bg=S.BG_HEADER(), height=40)
        hdr.pack(fill=tk.X); hdr.pack_propagate(False)
        tk.Label(hdr, text="🔐  VERIFICAR FIRMA DIGITAL", bg=S.BG_HEADER(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(side=tk.LEFT, padx=12, pady=8)
        tk.Button(hdr, text="✕ Cerrar", command=self.destroy,
                  bg=S.BG_INPUT(), fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL,
                  relief="flat", padx=8, pady=3, cursor="hand2").pack(side=tk.RIGHT, padx=8)

        # Status banner
        self.banner = tk.Label(self, text="Verificando...",
                                bg=S.BG_PANEL(), fg=S.TEXT_PRIMARY(),
                                font=("Courier New", 18, "bold"), pady=20)
        self.banner.pack(fill=tk.X, padx=10, pady=(10,4))

        # Details table
        details = tk.Frame(self, bg=S.BG_PANEL())
        details.pack(fill=tk.X, padx=10, pady=4)
        self.rows = {}
        for field in ["Archivo","Firmado","Firma Válida","Firmante","Emisor","Timestamp","Método","Detalle"]:
            row = tk.Frame(details, bg=S.BG_PANEL())
            row.pack(fill=tk.X, padx=10, pady=2)
            tk.Label(row, text=f"{field}:", bg=S.BG_PANEL(),
                     fg=S.TEXT_SECONDARY(), font=S.FONT_SMALL, width=14, anchor=tk.W).pack(side=tk.LEFT)
            val = tk.Label(row, text="—", bg=S.BG_PANEL(),
                           fg=S.TEXT_PRIMARY(), font=S.FONT_MONO, anchor=tk.W, wraplength=420)
            val.pack(side=tk.LEFT, fill=tk.X, expand=True)
            self.rows[field] = val

        # Entropy section
        ent_frame = tk.Frame(self, bg=S.BG_PANEL())
        ent_frame.pack(fill=tk.X, padx=10, pady=4)
        tk.Label(ent_frame, text="ENTROPÍA DEL ARCHIVO", bg=S.BG_PANEL(),
                 fg=S.ACCENT_BLUE, font=S.FONT_HEADER).pack(anchor=tk.W, padx=10, pady=(6,2))
        tk.Frame(ent_frame, bg=S.BG_HOVER(), height=1).pack(fill=tk.X, padx=10)
        self.entropy_lbl = tk.Label(ent_frame, text="—", bg=S.BG_PANEL(),
                                     fg=S.TEXT_PRIMARY(), font=S.FONT_BODY)
        self.entropy_lbl.pack(anchor=tk.W, padx=10, pady=4)
        self.entropy_bar = ttk.Progressbar(ent_frame, orient=tk.HORIZONTAL,
                                            length=400, mode='determinate',
                                            style="Horizontal.TProgressbar")
        self.entropy_bar.pack(padx=10, pady=(0,8), fill=tk.X)

    def _check(self, filepath):
        self.rows["Archivo"].config(text=os.path.basename(filepath))
        from core.digital_signature import check_signature
        from core.entropy_calculator import calculate_entropy, entropy_label

        sig = check_signature(filepath)

        if sig['signed'] and sig['valid']:
            self.banner.config(text="✅ FIRMA VÁLIDA", bg="#1a4a2e", fg=S.ACCENT_GREEN)
        elif sig['signed'] and not sig['valid']:
            self.banner.config(text="⚠ FIRMA INVÁLIDA O EXPIRADA", bg="#4a3a1a", fg=S.ACCENT_YELLOW)
        else:
            self.banner.config(text="❌ SIN FIRMA DIGITAL", bg="#4a1a1a", fg=S.ACCENT_RED)

        self.rows["Firmado"].config(
            text="Sí ✅" if sig['signed'] else "No ❌",
            fg=S.ACCENT_GREEN if sig['signed'] else S.ACCENT_RED)
        self.rows["Firma Válida"].config(
            text="Sí ✅" if sig['valid'] else "No ❌",
            fg=S.ACCENT_GREEN if sig['valid'] else S.ACCENT_YELLOW)
        self.rows["Firmante"].config(text=sig.get('signer','—')[:80] or '—')
        self.rows["Emisor"].config(text=sig.get('issuer','—')[:80] or '—')
        self.rows["Timestamp"].config(text=sig.get('timestamp','—') or '—')
        self.rows["Método"].config(text=sig.get('method','—') or '—')
        self.rows["Detalle"].config(text=sig.get('detail','—')[:120] or '—')

        # Entropy
        try:
            with open(filepath,'rb') as f:
                data = f.read()
            ent = calculate_entropy(data)
            label, color_key, desc = entropy_label(ent)
            color = {
                "green":S.ACCENT_GREEN,"blue":S.ACCENT_BLUE,
                "yellow":S.ACCENT_YELLOW,"orange":"#E3B341","red":S.ACCENT_RED
            }.get(color_key, S.TEXT_PRIMARY())
            self.entropy_lbl.config(
                text=f"Entropía: {ent:.3f} / 8.0  —  {label}\n{desc}",
                fg=color)
            self.entropy_bar['value'] = (ent / 8.0) * 100
        except Exception as e:
            self.entropy_lbl.config(text=f"Error calculando entropía: {str(e)}")
