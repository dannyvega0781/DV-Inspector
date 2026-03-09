# analyzers/docx_analyzer.py
import zipfile, os
from xml.etree import ElementTree as ET
from .base_analyzer import BaseAnalyzer, AnalysisResult
from utils.helpers import scan_sensitive_keywords
from core.settings_manager import settings

try: from docx import Document; DOCX = True
except: DOCX = False

class DOCXAnalyzer(BaseAnalyzer):
    FILE_TYPE = "docx"
    def analyze(self) -> AnalysisResult:
        try:
            self._zip_structure(); self._core_props(); self._app_props()
            self._comments(); self._revisions(); self._images(); self._text()
        except Exception as e:
            self.result.success = False; self.result.error = str(e)
        return self.result

    def _zip_structure(self):
        with zipfile.ZipFile(self.filepath, 'r') as z:
            names = z.namelist()
            self.result.internal_structure = {"files": names}
            bad = ['.exe','.dll','.bat','.cmd','.ps1','.vbs','.js','.sh']
            for n in names:
                ext = os.path.splitext(n)[1].lower()
                if ext in bad:
                    self.result.suspicious_extensions_count += 1
                    self.add_finding("suspicious", f"Suspicious file: {n}", f"Extension {ext} inside document.", n, "critical")
            media = [n for n in names if n.startswith('word/media/')]
            if media: self.add_finding("structure", f"Media folder: {len(media)} file(s)", f"Files: {', '.join(media[:10])}", "word/media/")

    def _core_props(self):
        try:
            with zipfile.ZipFile(self.filepath,'r') as z:
                if 'docProps/core.xml' not in z.namelist(): return
                with z.open('docProps/core.xml') as f:
                    root = ET.parse(f).getroot()
                fields = {
                    'creator':'{http://purl.org/dc/elements/1.1/}creator',
                    'title':'{http://purl.org/dc/elements/1.1/}title',
                    'subject':'{http://purl.org/dc/elements/1.1/}subject',
                    'description':'{http://purl.org/dc/elements/1.1/}description',
                    'lastModifiedBy':'{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}lastModifiedBy',
                    'revision':'{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}revision',
                    'keywords':'{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}keywords',
                    'created':'{http://purl.org/dc/terms/}created',
                    'modified':'{http://purl.org/dc/terms/}modified',
                }
                for label, tag in fields.items():
                    el = root.find(tag)
                    if el is not None and el.text:
                        self.result.metadata[label] = el.text; self.result.has_metadata = True
                        self.add_finding("metadata", f"Core: {label}", f"{label} = {el.text}", "docProps/core.xml", "info", el.text)
        except: pass

    def _app_props(self):
        try:
            with zipfile.ZipFile(self.filepath,'r') as z:
                if 'docProps/app.xml' not in z.namelist(): return
                with z.open('docProps/app.xml') as f:
                    root = ET.parse(f).getroot()
                ns = 'http://schemas.openxmlformats.org/officeDocument/2006/extended-properties'
                for field in ['Application','AppVersion','Company','TotalTime','Pages','Words']:
                    el = root.find(f'{{{ns}}}{field}')
                    if el is not None and el.text:
                        self.result.metadata[f'app:{field}'] = el.text; self.result.has_metadata = True
                        self.add_finding("metadata", f"App: {field}", f"{field} = {el.text}", "docProps/app.xml")
        except: pass

    def _comments(self):
        try:
            with zipfile.ZipFile(self.filepath,'r') as z:
                for cf in ['word/comments.xml','word/commentsExtended.xml']:
                    if cf in z.namelist():
                        with z.open(cf) as f: content = f.read().decode('utf-8', errors='ignore')
                        count = content.count('<w:comment ')
                        if count > 0:
                            self.result.has_comments = True
                            self.add_finding("comments", f"Comments: {count}", f"{count} comment(s) in {cf}", cf, "warning")
                        else:
                            self.add_finding("comments", "Comments file present (empty)", f"{cf} exists but empty.", cf)
        except: pass

    def _revisions(self):
        try:
            with zipfile.ZipFile(self.filepath,'r') as z:
                if 'word/document.xml' not in z.namelist(): return
                with z.open('word/document.xml') as f: content = f.read().decode('utf-8', errors='ignore')
                for tag in ['<w:ins ','<w:del ','<w:rPrChange','<w:pPrChange']:
                    if tag in content:
                        self.result.has_revisions = True
                        self.add_finding("revisions", f"Tracked change: {tag.strip()}", f"Revision marker found in document.xml", "word/document.xml", "warning")
        except: pass

    def _images(self):
        try:
            with zipfile.ZipFile(self.filepath,'r') as z:
                imgs = [n for n in z.namelist() if n.startswith('word/media/')]
                self.result.embedded_images_count = len(imgs)
                if imgs: self.add_finding("embedded", f"Embedded images: {len(imgs)}", f"Files: {', '.join(imgs[:15])}", "word/media/")
        except: pass

    def _text(self):
        if not DOCX: return
        try:
            doc = Document(self.filepath)
            full_text = "\n".join(p.text for p in doc.paragraphs)
            self.result.raw_text = full_text
            if settings.get("enable_keyword_scan"):
                kw_count, kw_hits = scan_sensitive_keywords(full_text, settings.get("custom_keywords", []))
                if kw_count:
                    self.result.sensitive_keywords_count = kw_count
                    self.add_finding("suspicious", f"Sensitive keywords ({kw_count})", f"Found: {', '.join(kw_hits)}", severity="warning")
        except: pass
