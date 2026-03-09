# analyzers/exe_analyzer.py — DV Inspector v4
# Analyzes .exe and .dll binaries
import struct, os, re, math
from collections import Counter
from analyzers.base_analyzer import BaseAnalyzer, AnalysisResult, Finding

def _entropy(data: bytes) -> float:
    if not data: return 0.0
    counts = Counter(data)
    total = len(data)
    return -sum((c/total)*math.log2(c/total) for c in counts.values() if c)

URL_RE   = re.compile(rb'https?://[^\x00-\x1f\x7f-\xff ]{8,}')
STR_RE   = re.compile(rb'[ -~]{5,}')

SUSPICIOUS_IMPORTS = [
    b'VirtualAlloc', b'VirtualProtect', b'WriteProcessMemory', b'CreateRemoteThread',
    b'ShellExecute', b'WinExec', b'CreateProcess', b'RegSetValue', b'URLDownloadToFile',
    b'InternetOpen', b'HttpSendRequest', b'WSASocket', b'connect', b'LoadLibrary',
    b'GetProcAddress', b'IsDebuggerPresent', b'NtUnmapViewOfSection',
]

class EXEAnalyzer(BaseAnalyzer):
    def analyze(self) -> AnalysisResult:
        result = AnalysisResult(file_type='exe')
        try:
            with open(self.filepath, 'rb') as f:
                data = f.read()

            # PE header check
            is_pe = data[:2] == b'MZ'
            result.has_metadata = True

            # Entropy
            ent = _entropy(data)
            result.metadata = {'entropy': f'{ent:.2f}', 'size': len(data), 'is_pe': is_pe}

            if ent > 7.2:
                result.findings.append(Finding('critical','suspicious',
                    f'⚠ Entropía muy alta: {ent:.2f}/8.0 (posible empaquetado/cifrado)',
                    'Binary',
                    f'Entropía: {ent:.2f}\nArchivos normales: 4-7. >7.2 indica compresión, cifrado o packing.\nEsto se usa para evadir antivirus.'))
            elif ent > 6.5:
                result.findings.append(Finding('warning','suspicious',
                    f'Entropía elevada: {ent:.2f}/8.0',
                    'Binary', f'Entropía: {ent:.2f} — podría indicar secciones comprimidas.'))
            else:
                result.findings.append(Finding('info','metadata',
                    f'Entropía normal: {ent:.2f}/8.0', 'Binary', 'Sin señales de empaquetado.'))

            # Suspicious imports
            found_imp = [imp.decode('utf-8','ignore') for imp in SUSPICIOUS_IMPORTS if imp in data]
            if found_imp:
                result.has_scripts = True
                result.findings.append(Finding('critical','scripts',
                    f'⚠ {len(found_imp)} función(es) peligrosa(s) importadas',
                    'Imports',
                    'Funciones sospechosas:\n' + '\n'.join(found_imp) +
                    '\n\nEstas APIs se usan comúnmente en malware.'))

            # URLs embedded
            urls = [u.decode('utf-8','ignore') for u in URL_RE.findall(data)]
            if urls:
                result.has_external_links = True
                result.findings.append(Finding('warning','embedded',
                    f'{len(urls)} URL(s) embebidas en el binario',
                    'Binary Strings',
                    '\n'.join(urls[:20])))

            # Strings extraction summary
            strings = STR_RE.findall(data)
            result.findings.append(Finding('info','metadata',
                f'{len(strings)} strings legibles encontradas',
                'Binary',
                f'Archivo: {os.path.basename(self.filepath)}\nStrings extraíbles: {len(strings)}\nUsa la herramienta Strings para ver todas.'))

            # Anti-debug tricks
            antidebug = [b'IsDebuggerPresent', b'CheckRemoteDebuggerPresent',
                         b'NtQueryInformationProcess', b'OutputDebugString']
            found_ad = [x.decode() for x in antidebug if x in data]
            if found_ad:
                result.findings.append(Finding('warning','suspicious',
                    f'⚠ Técnicas anti-debug detectadas: {len(found_ad)}',
                    'Binary',
                    'Funciones anti-debug:\n' + '\n'.join(found_ad)))

            result.success = True
        except Exception as e:
            result.error = str(e)
        return result
