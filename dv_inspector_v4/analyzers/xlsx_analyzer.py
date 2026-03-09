# analyzers/xlsx_analyzer.py
import zipfile, os
from xml.etree import ElementTree as ET
from .base_analyzer import BaseAnalyzer, AnalysisResult
from utils.helpers import scan_sensitive_keywords
from core.settings_manager import settings

try: import openpyxl; OPENPYXL = True
except: OPENPYXL = False

class XLSXAnalyzer(BaseAnalyzer):
    FILE_TYPE = "xlsx"
    def analyze(self) -> AnalysisResult:
        try:
            self._zip_structure(); self._core_props(); self._app_props(); self._sheets()
        except Exception as e:
            self.result.success = False; self.result.error = str(e)
        return self.result

    def _zip_structure(self):
        with zipfile.ZipFile(self.filepath,'r') as z:
            names = z.namelist()
            self.result.internal_structure = {"files": names}
            for n in names:
                ext = os.path.splitext(n)[1].lower()
                if ext in ['.exe','.js','.vbs','.bat','.ps1']:
                    self.result.suspicious_extensions_count += 1
                    self.add_finding("suspicious", f"Suspicious: {n}", f"Extension {ext} inside spreadsheet.", n, "critical")

    def _core_props(self):
        try:
            with zipfile.ZipFile(self.filepath,'r') as z:
                if 'docProps/core.xml' not in z.namelist(): return
                with z.open('docProps/core.xml') as f: root = ET.parse(f).getroot()
                fields = {
                    'creator':'{http://purl.org/dc/elements/1.1/}creator',
                    'lastModifiedBy':'{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}lastModifiedBy',
                    'created':'{http://purl.org/dc/terms/}created',
                    'modified':'{http://purl.org/dc/terms/}modified',
                    'title':'{http://purl.org/dc/elements/1.1/}title',
                }
                for label, tag in fields.items():
                    el = root.find(tag)
                    if el is not None and el.text:
                        self.result.metadata[label] = el.text; self.result.has_metadata = True
                        self.add_finding("metadata", f"Metadata: {label}", f"{label} = {el.text}", "docProps/core.xml")
        except: pass

    def _app_props(self):
        try:
            with zipfile.ZipFile(self.filepath,'r') as z:
                if 'docProps/app.xml' not in z.namelist(): return
                with z.open('docProps/app.xml') as f: root = ET.parse(f).getroot()
                ns = 'http://schemas.openxmlformats.org/officeDocument/2006/extended-properties'
                for field in ['Application','AppVersion','Company']:
                    el = root.find(f'{{{ns}}}{field}')
                    if el is not None and el.text:
                        self.result.metadata[f'app:{field}'] = el.text; self.result.has_metadata = True
                        self.add_finding("metadata", f"App: {field}", f"{field} = {el.text}", "docProps/app.xml")
        except: pass

    def _sheets(self):
        if not OPENPYXL: return
        try:
            wb = openpyxl.load_workbook(self.filepath, data_only=True)
            self.result.metadata["sheets"] = wb.sheetnames
            self.add_finding("structure", f"Sheets: {len(wb.sheetnames)}", f"Names: {', '.join(wb.sheetnames)}")
            comment_count = 0; all_text = []
            for sn in wb.sheetnames:
                ws = wb[sn]
                if ws.comments:
                    for coord, comment in ws.comments.items():
                        comment_count += 1
                        self.add_finding("comments", f"Comment in '{sn}' at {coord}", f"Author: {comment.author} | {str(comment.text)[:200]}", f"{sn}!{coord}", "warning")
                for row in ws.iter_rows():
                    for cell in row:
                        if cell.value and isinstance(cell.value, str): all_text.append(cell.value)
            if comment_count: self.result.has_comments = True
            full_text = " ".join(all_text); self.result.raw_text = full_text
            if settings.get("enable_keyword_scan"):
                kw_count, kw_hits = scan_sensitive_keywords(full_text, settings.get("custom_keywords", []))
                if kw_count:
                    self.result.sensitive_keywords_count = kw_count
                    self.add_finding("suspicious", f"Keywords ({kw_count})", f"Found: {', '.join(kw_hits)}", severity="warning")
            media = [n for n in wb.path for n in []] # placeholder
            with zipfile.ZipFile(self.filepath,'r') as z:
                media = [n for n in z.namelist() if '/media/' in n]
                self.result.embedded_images_count = len(media)
                if media: self.add_finding("embedded", f"Media files: {len(media)}", f"Files: {', '.join(media[:10])}", "xl/media/")
        except Exception as e:
            self.add_finding("error", "Sheet analysis error", str(e))
