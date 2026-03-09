# core/digital_signature.py — DV Inspector v4
# Verifies digital signatures on files (Windows PE, PDF, Office)
import os, subprocess, re

def check_signature(filepath: str) -> dict:
    """
    Returns dict with: signed, valid, signer, issuer, timestamp, method, detail
    """
    ext = os.path.splitext(filepath)[1].lower()
    result = {
        'signed': False, 'valid': False,
        'signer': '', 'issuer': '', 'timestamp': '',
        'method': '', 'detail': ''
    }

    # Try sigcheck via PowerShell (Windows)
    try:
        ps_cmd = (
            f'$sig = Get-AuthenticodeSignature "{filepath}"; '
            f'Write-Output "$($sig.Status)|$($sig.SignerCertificate.Subject)|'
            f'$($sig.SignerCertificate.Issuer)|$($sig.SignerCertificate.NotAfter)"'
        )
        out = subprocess.check_output(
            ['powershell', '-Command', ps_cmd],
            timeout=10, stderr=subprocess.DEVNULL
        ).decode('utf-8', errors='ignore').strip()

        parts = out.split('|')
        if len(parts) >= 1:
            status = parts[0].strip()
            result['signed']    = status not in ['NotSigned', '']
            result['valid']     = status == 'Valid'
            result['signer']    = parts[1].strip() if len(parts) > 1 else ''
            result['issuer']    = parts[2].strip() if len(parts) > 2 else ''
            result['timestamp'] = parts[3].strip() if len(parts) > 3 else ''
            result['method']    = 'Authenticode (Windows)'
            result['detail']    = f'Estado PowerShell: {status}'
            return result
    except Exception as e:
        result['detail'] = f'PowerShell no disponible: {str(e)}'

    # Fallback: check PDF signature markers
    if ext == '.pdf':
        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            if b'/ByteRange' in content and b'/Sig' in content:
                result['signed'] = True
                result['method'] = 'PDF Signature'
                result['detail'] = 'Firma digital PDF detectada (ByteRange + /Sig).'
                # Try to extract signer from /Name field
                m = re.search(rb'/Name\s*\(([^)]+)\)', content)
                if m:
                    result['signer'] = m.group(1).decode('utf-8','ignore')
                m2 = re.search(rb'/M\s*\(D:([^)]+)\)', content)
                if m2:
                    result['timestamp'] = m2.group(1).decode('utf-8','ignore')
            else:
                result['detail'] = 'Sin firma digital PDF detectada.'
        except Exception as e:
            result['detail'] = str(e)

    # Fallback: check Office signature markers
    elif ext in ('.docx','.xlsx','.pptx'):
        try:
            import zipfile
            with zipfile.ZipFile(filepath) as z:
                names = z.namelist()
                sig_files = [n for n in names if '_xmlsignatures' in n or 'sig' in n.lower()]
                if sig_files:
                    result['signed'] = True
                    result['method'] = 'Office XML Signature'
                    result['detail'] = f'Archivos de firma: {", ".join(sig_files)}'
                else:
                    result['detail'] = 'Sin firma digital Office detectada.'
        except Exception as e:
            result['detail'] = str(e)

    else:
        result['detail'] = f'Verificación de firma no soportada para tipo {ext}.'

    return result
