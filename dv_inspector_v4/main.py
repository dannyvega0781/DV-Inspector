# main.py — DV Inspector v4
"""
  python main.py                   → GUI
  python main.py scan <file>       → CLI
  python main.py scan <file> --pdf
  python main.py scan <file> --json
  python main.py scan <file> --txt output.txt
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run_gui():
    import tkinter as tk
    from ui.main_window import DVInspectorApp
    from core.settings_manager import settings

    root = tk.Tk()
    app = DVInspectorApp(root)
    root.update_idletasks()
    w, h = root.winfo_width(), root.winfo_height()
    ws, hs = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"+{(ws-w)//2}+{(hs-h)//2}")
    root.mainloop()


def run_cli(args):
    from core.file_detector import detect_file_type, get_mime_type
    from core.file_info import get_file_info
    from core.risk_engine import calculate_risk
    from analyzers.pdf_analyzer import PDFAnalyzer
    from analyzers.docx_analyzer import DOCXAnalyzer
    from analyzers.xlsx_analyzer import XLSXAnalyzer
    from analyzers.pptx_analyzer import PPTXAnalyzer
    from analyzers.zip_analyzer import ZIPAnalyzer
    from analyzers.html_analyzer import HTMLAnalyzer
    from analyzers.image_analyzer import ImageAnalyzer
    from reports.txt_reporter import export_txt
    from reports.json_reporter import export_json
    from reports.pdf_reporter import export_pdf

    AMAP = {'pdf':PDFAnalyzer,'docx':DOCXAnalyzer,'xlsx':XLSXAnalyzer,
            'pptx':PPTXAnalyzer,'zip':ZIPAnalyzer,'html':HTMLAnalyzer,
            'jpg':ImageAnalyzer,'png':ImageAnalyzer,'odt':DOCXAnalyzer}

    if len(args) < 2: print("Uso: python main.py scan <archivo> [--pdf] [--json] [--txt salida.txt]"); sys.exit(1)
    filepath = args[1]
    if not os.path.isfile(filepath): print(f"[ERROR] No encontrado: {filepath}"); sys.exit(1)

    print(f"\n{'='*60}\n  DV Inspector v4 — CLI\n{'='*60}")
    print(f"  Archivo: {filepath}")
    mime = get_mime_type(filepath)
    fi = get_file_info(filepath, mime)
    ftype = detect_file_type(filepath)
    print(f"  Tipo  : {ftype.upper()}  |  Tamaño: {fi.size_human}")
    print(f"  SHA256: {fi.sha256}\n{'='*60}\n")

    acls = AMAP.get(ftype)
    if not acls: print(f"Sin analizador para: {ftype}"); sys.exit(0)
    result = acls(filepath).analyze()
    if not result.success: print(f"[ERROR] {result.error}"); sys.exit(1)

    risk = calculate_risk({
        "metadata_present": result.has_metadata, "comments_found": result.has_comments,
        "scripts_found": result.has_scripts, "embedded_images": result.embedded_images_count,
        "sensitive_keywords": result.sensitive_keywords_count,
    })

    print(f"RIESGO  : {risk.level}  (score: {risk.score}/100)")
    print(f"HALLAZGOS: {len(result.findings)}\n")
    for f in result.findings:
        print(f"  [{f.severity.upper():8}] [{f.category:12}] {f.title}")
        if f.location: print(f"               Ubicación: {f.location}")

    base = os.path.splitext(filepath)[0]
    if '--pdf' in args:
        out = base+"_dv_report.pdf"
        export_pdf(out,fi,result,risk); print(f"\n[OK] PDF: {out}")
    if '--json' in args:
        out = base+"_dv_report.json"
        export_json(out,fi,result,risk); print(f"[OK] JSON: {out}")
    if '--txt' in args:
        idx = args.index('--txt')
        out = args[idx+1] if idx+1<len(args) else base+"_dv_report.txt"
        export_txt(out,fi,result,risk); print(f"[OK] TXT: {out}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "scan":
        run_cli(sys.argv[1:])
    else:
        run_gui()
