# analyzers/xml_analyzer.py — DV Inspector v4
import re, os
from analyzers.base_analyzer import BaseAnalyzer, AnalysisResult, Finding

URL_RE   = re.compile(r'https?://[^\s<>"\']+', re.I)
EMAIL_RE = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')
IP_RE    = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
SENSITIVE_PATTERNS = [
    (r'password\s*[=:]\s*["\']?(\S+)', 'password'),
    (r'api[_-]?key\s*[=:]\s*["\']?(\S+)', 'api_key'),
    (r'secret\s*[=:]\s*["\']?(\S+)', 'secret'),
    (r'token\s*[=:]\s*["\']?(\S+)', 'token'),
    (r'-----BEGIN [A-Z ]+KEY-----', 'private_key'),
    (r'eyJ[a-zA-Z0-9_-]{10,}\.eyJ', 'JWT_token'),
    (r'(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14})', 'credit_card'),
    (r'\b\d{3}-\d{2}-\d{4}\b', 'SSN'),
]

class XMLAnalyzer(BaseAnalyzer):
    def analyze(self) -> AnalysisResult:
        result = AnalysisResult(file_type='xml')
        try:
            with open(self.filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            result.has_metadata = True
            result.metadata = {'size': len(content), 'lines': content.count('\n')}
            result.findings.append(Finding('info','metadata',
                f'Archivo XML/JSON — {len(content):,} bytes',
                os.path.basename(self.filepath),
                f'Líneas: {content.count(chr(10))}\nTamaño: {len(content):,} bytes'))

            # Sensitive data patterns
            for pattern, label in SENSITIVE_PATTERNS:
                matches = re.findall(pattern, content, re.I)
                if matches:
                    result.sensitive_keywords_count += 1
                    result.findings.append(Finding('critical','suspicious',
                        f'⚠ Dato sensible detectado: {label}',
                        'Contenido',
                        f'Patrón: {label}\nCoincidencias: {len(matches)}\nEjemplo: {str(matches[0])[:80]}'))

            # URLs
            urls = list(set(URL_RE.findall(content)))
            if urls:
                result.has_external_links = True
                result.findings.append(Finding('warning','embedded',
                    f'{len(urls)} URL(s) encontradas', 'Contenido',
                    '\n'.join(urls[:20])))

            # IPs
            ips = list(set(IP_RE.findall(content)))
            if ips:
                result.findings.append(Finding('info','metadata',
                    f'{len(ips)} dirección(es) IP encontradas', 'Contenido',
                    '\n'.join(ips[:20])))

            # Emails
            emails = list(set(EMAIL_RE.findall(content)))
            if emails:
                result.findings.append(Finding('info','metadata',
                    f'{len(emails)} email(s) encontrados', 'Contenido',
                    '\n'.join(emails[:20])))

            # Comments
            comments = re.findall(r'<!--.*?-->', content, re.DOTALL)
            if comments:
                result.has_comments = True
                result.findings.append(Finding('warning','comments',
                    f'{len(comments)} comentario(s) XML encontrados', 'Comentarios',
                    '\n'.join(c[:100] for c in comments[:5])))

            result.success = True
        except Exception as e:
            result.error = str(e)
        return result
