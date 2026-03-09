# core/settings_manager.py  — v3
import json, os

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "settings.json")

DEFAULTS = {
    # General
    "theme": "dark",                      # dark / light
    "language": "es",                     # en / es
    "window_width": 1200,
    "window_height": 780,
    "auto_scan_on_open": True,
    # Analysis
    "scan_recursive_folders": False,
    "max_folder_files": 200,
    "enable_keyword_scan": True,
    "custom_keywords": [],
    "keyword_scan_max_size_mb": 50,
    # Risk
    "risk_threshold_medium": 21,
    "risk_threshold_high": 56,
    "alert_on_high_risk": True,           # NEW v3: popup/sound on High
    "alert_sound": True,                  # NEW v3
    # Findings display
    "show_info_findings": True,
    "show_warning_findings": True,
    "show_critical_findings": True,
    "default_filter": "All",
    # Export
    "export_include_raw_text": False,
    "export_include_structure": True,
    "default_export_format": "pdf",       # v3: pdf default
    "clean_suffix": "_clean",
    "clean_remove_metadata": True,
    "clean_remove_comments": True,
    "clean_remove_revisions": False,
    # History
    "enable_history": True,
    "max_history_entries": 100,
    # Advanced
    "show_hash_md5": True,
    "debug_mode": False,
    # v3 NEW
    "extract_images_folder": "",          # default extract folder
    "stego_sensitivity": "medium",        # low / medium / high
    "strings_min_length": 4,             # min string length for binary scan
    "preview_enabled": True,             # show file preview panel
    "dashboard_enabled": True,           # show history dashboard
    "batch_max_workers": 4,              # parallel batch scan threads
}


class SettingsManager:
    def __init__(self):
        self._data = dict(DEFAULTS)
        self.load()

    def load(self):
        if os.path.isfile(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                for k, v in saved.items():
                    if k in self._data:
                        self._data[k] = v
            except: pass

    def save(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
            return True
        except: return False

    def get(self, key, fallback=None):
        return self._data.get(key, fallback if fallback is not None else DEFAULTS.get(key))

    def set(self, key, value):
        self._data[key] = value

    def reset_to_defaults(self):
        self._data = dict(DEFAULTS); self.save()

    def get_all(self) -> dict:
        return dict(self._data)

    def get_all_keywords(self) -> list:
        from utils.helpers import SENSITIVE_KEYWORDS
        custom = self._data.get("custom_keywords", [])
        return list(SENSITIVE_KEYWORDS) + [k for k in custom if k not in SENSITIVE_KEYWORDS]

    def is_dark(self) -> bool:
        return self._data.get("theme", "dark") == "dark"

    def lang(self) -> str:
        return self._data.get("language", "es")


settings = SettingsManager()
