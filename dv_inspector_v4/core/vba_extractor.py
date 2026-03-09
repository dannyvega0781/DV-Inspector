# core/vba_extractor.py — DV Inspector v4
# Extracts and displays VBA macro code from Office files
import zipfile, re, os

SUSPICIOUS_FUNCTIONS = [
    'Shell','CreateObject','WScript','PowerShell','cmd.exe','AutoOpen',
    'Document_Open','Workbook_Open','Auto_Open','URLDownloadToFile',
    'InternetExplorer','XMLHTTP','WinHttp','FileSystemObject',
    'RegWrite','CreateKey','environ','GetTempPath','Chr(',
    'Base64','FromBase64','Hex(','ChrW(','CallByName',
]

def extract_vba(filepath: str) -> dict:
    """
    Returns: {success, modules: [{name, code, suspicious_lines}], error}
    """
    result = {'success': False, 'modules': [], 'error': ''}
    ext = os.path.splitext(filepath)[1].lower()

    if ext not in ('.xlsm','.docm','.pptm','.xlsb','.xls','.doc','.ppt','.xlam'):
        # Try anyway for .xlsx/.docx that might have macros
        pass

    try:
        # Try olevba first (oletools)
        import subprocess
        out = subprocess.check_output(
            ['olevba', '--decode', filepath],
            timeout=30, stderr=subprocess.DEVNULL
        ).decode('utf-8', errors='ignore')

        modules = []
        current_module = None
        current_code = []

        for line in out.split('\n'):
            if line.startswith('VBA ') and 'Module' in line:
                if current_module and current_code:
                    modules.append(_process_module(current_module, '\n'.join(current_code)))
                current_module = line.strip()
                current_code = []
            elif current_module is not None:
                current_code.append(line)

        if current_module and current_code:
            modules.append(_process_module(current_module, '\n'.join(current_code)))

        result['modules'] = modules
        result['success'] = bool(modules)
        if not modules:
            result['error'] = 'No se encontraron módulos VBA con olevba.'

    except FileNotFoundError:
        # olevba not installed — try raw extraction from ZIP
        result = _raw_vba_extract(filepath)
    except Exception as e:
        result['error'] = str(e)
        result = _raw_vba_extract(filepath)

    return result


def _process_module(name: str, code: str) -> dict:
    lines = code.split('\n')
    suspicious = []
    for i, line in enumerate(lines, 1):
        for fn in SUSPICIOUS_FUNCTIONS:
            if fn.lower() in line.lower():
                suspicious.append({'line': i, 'text': line.strip(), 'flag': fn})
                break
    return {
        'name': name,
        'code': code,
        'line_count': len(lines),
        'suspicious_lines': suspicious,
        'risk': 'HIGH' if len(suspicious) > 3 else ('MEDIUM' if suspicious else 'LOW')
    }


def _raw_vba_extract(filepath: str) -> dict:
    """Fallback: look for VBA signatures in ZIP content"""
    result = {'success': False, 'modules': [], 'error': ''}
    try:
        with zipfile.ZipFile(filepath, 'r') as z:
            for name in z.namelist():
                if 'vba' in name.lower() or name.endswith('.bin'):
                    try:
                        data = z.read(name)
                        # Look for readable VBA strings
                        strings = re.findall(rb'[ -~]{10,}', data)
                        readable = [s.decode('utf-8','ignore') for s in strings
                                    if any(kw.lower() in s.decode('utf-8','ignore').lower()
                                           for kw in ['Sub ','Function ','Dim ','End Sub','MsgBox'])]
                        if readable:
                            code = '\n'.join(readable[:200])
                            result['modules'].append(_process_module(f'VBA Binary: {name}', code))
                            result['success'] = True
                    except: pass
        if not result['success']:
            result['error'] = 'No se pudo extraer VBA. Instala oletools: pip install oletools'
    except Exception as e:
        result['error'] = str(e)
    return result
