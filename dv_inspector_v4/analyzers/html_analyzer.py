# analyzers/html_analyzer.py
import re
from .base_analyzer import BaseAnalyzer, AnalysisResult
from utils.helpers import scan_sensitive_keywords
from core.settings_manager import settings

try: from bs4 import BeautifulSoup, Comment; BS4 = True
except: BS4 = False

class HTMLAnalyzer(BaseAnalyzer):
    FILE_TYPE = "html"
    def analyze(self) -> AnalysisResult:
        try:
            with open(self.filepath,'r',encoding='utf-8',errors='ignore') as f: content = f.read()
            if BS4: self._bs4(content)
            else: self._regex(content)
        except Exception as e:
            self.result.success = False; self.result.error = str(e)
        return self.result

    def _bs4(self, content):
        soup = BeautifulSoup(content, 'lxml')
        comments = soup.find_all(string=lambda t: isinstance(t, Comment))
        if comments:
            self.result.has_comments = True
            for i, c in enumerate(comments[:20]):
                self.add_finding("comments", f"HTML comment #{i+1}", str(c).strip()[:300], "HTML source", "warning")
            if len(comments) > 20:
                self.add_finding("comments", f"More comments: {len(comments)-20}", f"Total: {len(comments)}", severity="warning")
        metas = soup.find_all('meta')
        for m in metas:
            name = m.attrs.get('name', m.attrs.get('property', m.attrs.get('http-equiv', '')))
            val = m.attrs.get('content', '')
            if name and val:
                self.result.has_metadata = True; self.result.metadata[f'meta:{name}'] = val
                self.add_finding("metadata", f"Meta: {name}", f"content='{val[:200]}'", "<head>")
        scripts = soup.find_all('script')
        for i, sc in enumerate(scripts):
            src = sc.get('src', '')
            if src:
                self.result.has_scripts = True; self.result.has_external_links = True
                self.add_finding("scripts", f"External script: {src}", f"JS loaded from: {src}", f"<script src>", "warning")
            elif sc.string and sc.string.strip():
                self.result.has_scripts = True
                self.add_finding("scripts", f"Inline script #{i+1}", sc.string.strip()[:300], "Inline <script>", "warning")
        for iframe in soup.find_all('iframe'):
            src = iframe.get('src','no src')
            self.add_finding("suspicious", f"iframe: {src}", f"iframe element found. Src: {src}", "<iframe>", "critical")
        hidden = soup.find_all(style=re.compile(r'display\s*:\s*none|visibility\s*:\s*hidden', re.I))
        for el in hidden:
            txt = el.get_text(strip=True)
            if txt:
                self.result.has_hidden_text = True
                self.add_finding("hidden", f"Hidden element with text", f"<{el.name}> hidden but has text: {txt[:200]}", f"<{el.name}>", "warning")
        ext_links = [a['href'] for a in soup.find_all('a', href=True) if a['href'].startswith('http')]
        if ext_links:
            self.result.has_external_links = True
            self.add_finding("structure", f"External links: {len(ext_links)}", f"First: {', '.join(ext_links[:5])}", "<a> tags")
        text_content = soup.get_text()
        self.result.raw_text = text_content
        if settings.get("enable_keyword_scan"):
            kw_count, kw_hits = scan_sensitive_keywords(text_content + content, settings.get("custom_keywords", []))
            if kw_count:
                self.result.sensitive_keywords_count = kw_count
                self.add_finding("suspicious", f"Keywords ({kw_count})", f"Found: {', '.join(kw_hits)}", severity="warning")
        self.result.internal_structure = {
            "meta_tags": len(metas), "scripts": len(scripts),
            "iframes": len(soup.find_all('iframe')), "comments": len(comments),
            "external_links": len(ext_links), "hidden_elements": len(hidden),
        }

    def _regex(self, content):
        comments = re.findall(r'<!--(.*?)-->', content, re.DOTALL)
        if comments:
            self.result.has_comments = True
            self.add_finding("comments", f"HTML comments: {len(comments)}", comments[0].strip()[:200], severity="warning")
        scripts = re.findall(r'<script[^>]*>(.*?)</script>', content, re.DOTALL | re.I)
        if scripts:
            self.result.has_scripts = True
            self.add_finding("scripts", f"Scripts: {len(scripts)}", "Inline scripts detected.", severity="warning")
        metas = re.findall(r'<meta[^>]+>', content, re.I)
        if metas:
            self.result.has_metadata = True
            self.add_finding("metadata", f"Meta tags: {len(metas)}", ' | '.join(metas[:3]))
        if settings.get("enable_keyword_scan"):
            kw_count, kw_hits = scan_sensitive_keywords(content, settings.get("custom_keywords", []))
            if kw_count:
                self.result.sensitive_keywords_count = kw_count
                self.add_finding("suspicious", f"Keywords ({kw_count})", f"Found: {', '.join(kw_hits)}", severity="warning")
