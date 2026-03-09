# analyzers/zip_analyzer.py
import zipfile, os
from .base_analyzer import BaseAnalyzer, AnalysisResult

SUSPICIOUS = {'.exe','.dll','.bat','.cmd','.ps1','.vbs','.js','.jar','.com','.scr','.pif','.reg','.msi','.sh','.php'}
ARCHIVES = {'.zip','.rar','.7z','.tar','.gz','.bz2','.xz'}

class ZIPAnalyzer(BaseAnalyzer):
    FILE_TYPE = "zip"
    def analyze(self) -> AnalysisResult:
        try:
            with zipfile.ZipFile(self.filepath,'r') as z:
                infos = z.infolist(); names = [i.filename for i in infos]
                self.result.internal_structure = {"files": names}
                self.add_finding("structure", f"Total files: {len(names)}", f"Archive contains {len(names)} file(s).")
                for info in infos:
                    name = info.filename; basename = os.path.basename(name); ext = os.path.splitext(name)[1].lower()
                    if ext in SUSPICIOUS:
                        self.result.suspicious_extensions_count += 1
                        self.add_finding("suspicious", f"Suspicious: {name}", f"Extension '{ext}' inside archive.", name, "critical")
                    if ext in ARCHIVES:
                        self.add_finding("suspicious", f"Nested archive: {name}", "Archive-within-archive detected.", name, "warning")
                    if basename.startswith('.') and basename not in ('.','..'):
                        self.add_finding("suspicious", f"Hidden file: {name}", "File name starts with dot (hidden on Unix).", name, "warning")
                    parts = basename.split('.')
                    if len(parts) >= 3 and f'.{parts[-2].lower()}' in {'.pdf','.doc','.xls','.jpg','.png','.txt'}:
                        self.add_finding("suspicious", f"Double extension: {name}", "Possible malware camouflage technique.", name, "critical")
        except zipfile.BadZipFile:
            self.result.success = False; self.result.error = "Invalid or corrupted ZIP file."
        except Exception as e:
            self.result.success = False; self.result.error = str(e)
        return self.result
