# analyzers/pptx_analyzer.py
import zipfile, os
from xml.etree import ElementTree as ET
from .base_analyzer import BaseAnalyzer, AnalysisResult
from utils.helpers import scan_sensitive_keywords
from core.settings_manager import settings

try: from pptx import Presentation; PPTX = True
except: PPTX = False

class PPTXAnalyzer(BaseAnalyzer):
    FILE_TYPE = "pptx"
    def analyze(self) -> AnalysisResult:
        try:
            self._zip_structure(); self._core_props(); self._app_props(); self._slides()
        except Exception as e:
            self.result.success = False; self.result.error = str(e)
        return self.result

    def _zip_structure(self):
        with zipfile.ZipFile(self.filepath,'r') as z:
            names = z.namelist()
            self.result.internal_structure = {"files": names}
            slides = len([n for n in names if n.startswith('ppt/slides/slide') and n.endswith('.xml')])
            self.result.metadata["slide_count"] = slides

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
                for field in ['Application','AppVersion','Company','Slides']:
                    el = root.find(f'{{{ns}}}{field}')
                    if el is not None and el.text:
                        self.result.metadata[f'app:{field}'] = el.text; self.result.has_metadata = True
                        self.add_finding("metadata", f"App: {field}", f"{field} = {el.text}", "docProps/app.xml")
        except: pass

    def _slides(self):
        if not PPTX: return
        try:
            prs = Presentation(self.filepath); all_text = []
            for i, slide in enumerate(prs.slides, 1):
                if slide.has_notes_slide:
                    notes = slide.notes_slide.notes_text_frame.text
                    if notes.strip():
                        self.add_finding("hidden", f"Speaker notes slide {i}", f"Notes: {notes[:300]}", f"Slide {i} notes", "warning")
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        for para in shape.text_frame.paragraphs:
                            if para.text.strip(): all_text.append(para.text.strip())
            full_text = " ".join(all_text); self.result.raw_text = full_text
            if settings.get("enable_keyword_scan"):
                kw_count, kw_hits = scan_sensitive_keywords(full_text, settings.get("custom_keywords", []))
                if kw_count:
                    self.result.sensitive_keywords_count = kw_count
                    self.add_finding("suspicious", f"Keywords ({kw_count})", f"Found: {', '.join(kw_hits)}", severity="warning")
            with zipfile.ZipFile(self.filepath,'r') as z:
                media = [n for n in z.namelist() if n.startswith('ppt/media/')]
                self.result.embedded_images_count = len(media)
                if media: self.add_finding("embedded", f"Media: {len(media)}", f"Files: {', '.join(media[:15])}", "ppt/media/")
        except Exception as e:
            self.add_finding("error", "Slide analysis error", str(e))
