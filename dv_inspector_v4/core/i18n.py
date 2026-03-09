# core/i18n.py  — Internationalization (EN / ES)
from core.settings_manager import settings

TRANSLATIONS = {
    # App titles
    "app_title":            {"en": "DV Inspector v4  |  Digital File Inspector",
                             "es": "DV Inspector v4  |  Inspector Forense de Archivos"},
    "app_subtitle":         {"en": "Digital File Forensic Inspector",
                             "es": "Inspector Forense de Archivos Digitales"},
    # Header buttons
    "btn_open":             {"en": "📂 Open",       "es": "📂 Abrir"},
    "btn_folder":           {"en": "📁 Folder",     "es": "📁 Carpeta"},
    "btn_batch":            {"en": "🔄 Batch",      "es": "🔄 Batch"},
    "btn_clean":            {"en": "🧹 Clean",      "es": "🧹 Limpiar"},
    "btn_history":          {"en": "🕐 History",         "es": "🕐 Historial"},
    "btn_dashboard":        {"en": "📊 Dashboard",       "es": "📊 Dashboard"},
    "btn_settings":         {"en": "⚙ Settings",        "es": "⚙ Ajustes"},
    "btn_clear":            {"en": "🗑 Clear",           "es": "🗑 Clear"},
    # Left panel
    "file_info":            {"en": "FILE INFO",          "es": "INFO DEL ARCHIVO"},
    "risk_level":           {"en": "RISK LEVEL",         "es": "NIVEL DE RIESGO"},
    "quick_summary":        {"en": "QUICK SUMMARY",      "es": "RESUMEN RÁPIDO"},
    "export_report":        {"en": "EXPORT REPORT",      "es": "EXPORTAR REPORTE"},
    # Summary items
    "s_metadata":           {"en": "Metadata",           "es": "Metadatos"},
    "s_comments":           {"en": "Comments",           "es": "Comentarios"},
    "s_revisions":          {"en": "Revisions",          "es": "Revisiones"},
    "s_hidden":             {"en": "Hidden Text",        "es": "Texto Oculto"},
    "s_scripts":            {"en": "Scripts",            "es": "Scripts"},
    "s_links":              {"en": "Ext. Links",         "es": "Links Externos"},
    "s_images":             {"en": "Images",             "es": "Imágenes"},
    "s_keywords":           {"en": "Keywords",           "es": "Palabras Clave"},
    # Right panel
    "findings_title":       {"en": "FINDINGS & ANALYSIS","es": "HALLAZGOS Y ANÁLISIS"},
    "btn_structure":        {"en": "🗂 Struct",       "es": "🗂 Struct"},
    "btn_extract_imgs":     {"en": "🖼 Images",  "es": "🖼 Imgs"},
    "btn_strings":          {"en": "📝 Strings",         "es": "📝 Strings"},
    "btn_stego":            {"en": "🧬 Stego",     "es": "🧬 Stego"},
    "btn_compare":          {"en": "🔍 Compare",         "es": "🔍 Comparar"},
    "detail_title":         {"en": "DETAIL",             "es": "DETALLE"},
    # Risk levels
    "risk_low":             {"en": "Low",                "es": "Bajo"},
    "risk_medium":          {"en": "Medium",             "es": "Medio"},
    "risk_high":            {"en": "High",               "es": "Alto"},
    # Alerts
    "alert_high_risk":      {"en": "⚠ HIGH RISK FILE DETECTED",
                             "es": "⚠ ARCHIVO DE ALTO RIESGO DETECTADO"},
    "alert_high_body":      {"en": "This file has a HIGH risk level.\nReview all findings carefully.",
                             "es": "Este archivo tiene un nivel de riesgo ALTO.\nRevisa todos los hallazgos con cuidado."},
    # Status
    "status_ready":         {"en": "Ready. Open a file to begin inspection.",
                             "es": "Listo. Abre un archivo para comenzar la inspección."},
    "status_analyzing":     {"en": "Analyzing:",         "es": "Analizando:"},
    "status_complete":      {"en": "Analysis complete",  "es": "Análisis completo"},
    "status_findings":      {"en": "finding(s)",         "es": "hallazgo(s)"},
    "status_risk":          {"en": "Risk",               "es": "Riesgo"},
    # Export
    "export_txt":           {"en": "📄 TXT",             "es": "📄 TXT"},
    "export_json":          {"en": "📋 JSON",            "es": "📋 JSON"},
    "export_pdf":           {"en": "📑 PDF Report",      "es": "📑 Reporte PDF"},
    "clean_this":           {"en": "🧹 Clean",           "es": "🧹 Limpiar"},
    # Drop zone
    "drop_hint":            {"en": "Click Open File\nor drag & drop",
                             "es": "Click Abrir Archivo\no arrastra aquí"},
    # Misc
    "score":                {"en": "Score",              "es": "Puntaje"},
    "filter":               {"en": "Filter:",            "es": "Filtrar:"},
    "no_analysis":          {"en": "Analyze a file first.", "es": "Primero analiza un archivo."},
    "yes":                  {"en": "Yes",                "es": "Sí"},
    "no":                   {"en": "No",                 "es": "No"},
    "suspected":            {"en": "Suspected",          "es": "Sospechado"},
    "not_detected":         {"en": "Not Detected",       "es": "No Detectado"},
}


def t(key: str) -> str:
    """Translate a key to current language."""
    lang = settings.lang()
    entry = TRANSLATIONS.get(key, {})
    return entry.get(lang, entry.get("en", key))
