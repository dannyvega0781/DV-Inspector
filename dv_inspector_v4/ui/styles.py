# ui/styles.py  — v3 with dark/light theme
from core.settings_manager import settings

# ── Dark theme ──────────────────────────────────────────────────────────────
DARK = {
    "BG_DARK":       "#0d1117",
    "BG_PANEL":      "#161b22",
    "BG_HEADER":     "#1c2128",
    "BG_INPUT":      "#21262d",
    "BG_HOVER":      "#30363d",
    "TEXT_PRIMARY":  "#e6edf3",
    "TEXT_SECONDARY":"#7d8590",
    "TEXT_DIM":      "#484f58",
}

# ── Light theme ─────────────────────────────────────────────────────────────
LIGHT = {
    "BG_DARK":       "#f6f8fa",
    "BG_PANEL":      "#ffffff",
    "BG_HEADER":     "#eaeef2",
    "BG_INPUT":      "#f6f8fa",
    "BG_HOVER":      "#d0d7de",
    "TEXT_PRIMARY":  "#1f2328",
    "TEXT_SECONDARY":"#57606a",
    "TEXT_DIM":      "#8c959f",
}

# ── Accent colors (same for both themes) ────────────────────────────────────
ACCENT_BLUE   = "#58a6ff"
ACCENT_GREEN  = "#3fb950"
ACCENT_YELLOW = "#d29922"
ACCENT_RED    = "#f85149"
ACCENT_ORANGE = "#e3b341"

SEVERITY_COLORS = {"info": "#7d8590", "warning": "#d29922", "critical": "#f85149"}
RISK_COLORS     = {"Low": ACCENT_GREEN, "Medium": ACCENT_YELLOW, "High": ACCENT_RED}
CATEGORY_ICONS  = {
    "metadata":"🔖","comments":"💬","revisions":"📝","embedded":"📎",
    "scripts":"⚡","suspicious":"⚠️","hidden":"👁","structure":"🗂",
    "error":"❌","default":"•"
}

FONT_TITLE  = ("Courier New", 13, "bold")
FONT_HEADER = ("Courier New", 11, "bold")
FONT_BODY   = ("Courier New", 10)
FONT_SMALL  = ("Courier New", 9)
FONT_MONO   = ("Courier New", 9)


def _theme():
    return DARK if settings.is_dark() else LIGHT

# Dynamic accessors — always read current theme
def BG_DARK():       return _theme()["BG_DARK"]
def BG_PANEL():      return _theme()["BG_PANEL"]
def BG_HEADER():     return _theme()["BG_HEADER"]
def BG_INPUT():      return _theme()["BG_INPUT"]
def BG_HOVER():      return _theme()["BG_HOVER"]
def TEXT_PRIMARY():  return _theme()["TEXT_PRIMARY"]
def TEXT_SECONDARY():return _theme()["TEXT_SECONDARY"]
def TEXT_DIM():      return _theme()["TEXT_DIM"]
