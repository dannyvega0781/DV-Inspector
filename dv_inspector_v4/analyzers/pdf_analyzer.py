# analyzers/pdf_analyzer.py
from .base_analyzer import BaseAnalyzer, AnalysisResult
from utils.helpers import scan_sensitive_keywords
from core.settings_manager import settings

try: import fitz; PYMUPDF = True
except: PYMUPDF = False
try: from pypdf import PdfReader; PYPDF = True
except: PYPDF = False

class PDFAnalyzer(BaseAnalyzer):
    FILE_TYPE = "pdf"
    def analyze(self) -> AnalysisResult:
        if not PYMUPDF and not PYPDF:
            self.result.success = False; self.result.error = "Install PyMuPDF or pypdf"; return self.result
        try:
            if PYMUPDF: self._pymupdf()
            else: self._pypdf()
        except Exception as e:
            self.result.success = False; self.result.error = str(e)
        return self.result

    def _pymupdf(self):
        doc = fitz.open(self.filepath)
        meta = {k: v for k, v in doc.metadata.items() if v}
        if meta:
            self.result.metadata = meta; self.result.has_metadata = True
            for k, v in meta.items():
                self.add_finding("metadata", f"PDF Metadata: {k}", f"{k} = {v}", "Document metadata", "info", v)
        self.result.metadata["page_count"] = doc.page_count
        self.add_finding("structure", f"Pages: {doc.page_count}", f"Document has {doc.page_count} page(s).")
        ann_count = 0
        for i in range(doc.page_count):
            page = doc[i]
            for ann in page.annots():
                ann_count += 1
                content = ann.info.get("content", ""); author = ann.info.get("title", "Unknown")
                self.add_finding("comments", f"Annotation p.{i+1}", f"Author: {author} | {content[:200]}", f"Page {i+1}", "warning")
        if ann_count: self.result.has_comments = True
        img_count = sum(len(doc[i].get_images(full=True)) for i in range(doc.page_count))
        self.result.embedded_images_count = img_count
        if img_count: self.add_finding("embedded", f"Embedded images: {img_count}", f"{img_count} image(s) found across pages.", severity="info")
        embeds = doc.embfile_count()
        if embeds:
            self.result.embedded_objects_count = embeds
            for i in range(embeds):
                info = doc.embfile_info(i)
                self.add_finding("embedded", f"Attachment: {info.get('filename','?')}", str(info), "Embedded files", "warning")
        for js in doc.get_js():
            self.result.has_scripts = True
            self.add_finding("scripts", "JavaScript in PDF", str(js)[:300], "PDF JS", "critical")
        full_text = "".join(doc[i].get_text() for i in range(doc.page_count))
        self.result.raw_text = full_text
        if settings.get("enable_keyword_scan"):
            extra = settings.get("custom_keywords", [])
            kw_count, kw_hits = scan_sensitive_keywords(full_text, extra)
            if kw_count:
                self.result.sensitive_keywords_count = kw_count
                self.add_finding("suspicious", f"Sensitive keywords ({kw_count})", f"Found: {', '.join(kw_hits)}", severity="warning")
        doc.close()

    def _pypdf(self):
        reader = PdfReader(self.filepath)
        if reader.metadata:
            for k, v in reader.metadata.items():
                if v: self.result.metadata[k] = str(v); self.add_finding("metadata", f"PDF: {k}", f"{k} = {v}")
            self.result.has_metadata = bool(self.result.metadata)
        self.result.metadata["page_count"] = len(reader.pages)
        full_text = ""
        for p in reader.pages:
            try: full_text += p.extract_text() or ""
            except: pass
        self.result.raw_text = full_text
        if settings.get("enable_keyword_scan"):
            kw_count, kw_hits = scan_sensitive_keywords(full_text, settings.get("custom_keywords", []))
            if kw_count:
                self.result.sensitive_keywords_count = kw_count
                self.add_finding("suspicious", f"Keywords ({kw_count})", f"Found: {', '.join(kw_hits)}", severity="warning")
