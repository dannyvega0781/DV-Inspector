# core/preview_engine.py — DV Inspector v4
# Generates text preview of files for the preview panel
import os, zipfile, re

def get_preview(filepath: str, max_chars: int = 3000) -> tuple:
    """Returns (preview_text, preview_type) where type is 'text','image','pdf','hex'"""
    if not filepath or not os.path.isfile(filepath):
        return "Sin archivo seleccionado.", "text"

    ext = os.path.splitext(filepath)[1].lower()

    # Images — return path for display
    if ext in ('.jpg','.jpeg','.png','.gif','.bmp','.webp'):
        return filepath, "image"

    # PDF
    if ext == '.pdf':
        return _preview_pdf(filepath, max_chars)

    # Office docs
    if ext in ('.docx','.odt'):
        return _preview_docx(filepath, max_chars)

    if ext == '.xlsx':
        return _preview_xlsx(filepath, max_chars)

    if ext == '.pptx':
        return _preview_pptx(filepath, max_chars)

    # Email
    if ext in ('.eml','.msg'):
        return _preview_email(filepath, max_chars)

    # Text/code files
    if ext in ('.txt','.html','.htm','.xml','.json','.csv','.py','.js','.css','.md'):
        return _preview_text(filepath, max_chars)

    # ZIP
    if ext in ('.zip','.jar'):
        return _preview_zip(filepath, max_chars)

    # Binary/EXE — hex preview
    return _preview_hex(filepath, 512)


def _preview_pdf(filepath, max_chars):
    try:
        import fitz
        doc = fitz.open(filepath)
        text = ""
        for i, page in enumerate(doc):
            if len(text) >= max_chars: break
            text += f"[Página {i+1}]\n{page.get_text()}\n\n"
        doc.close()
        return (text[:max_chars] + "\n... [truncado]") if len(text) > max_chars else text, "text"
    except:
        try:
            from pypdf import PdfReader
            reader = PdfReader(filepath)
            text = ""
            for i, page in enumerate(reader.pages[:5]):
                if len(text) >= max_chars: break
                text += f"[Página {i+1}]\n{page.extract_text() or ''}\n\n"
            return text[:max_chars], "text"
        except Exception as e:
            return f"No se pudo previsualizar PDF:\n{str(e)}", "text"


def _preview_docx(filepath, max_chars):
    try:
        from docx import Document
        doc = Document(filepath)
        lines = [p.text for p in doc.paragraphs if p.text.strip()]
        text = '\n'.join(lines)
        return (text[:max_chars] + "\n... [truncado]") if len(text) > max_chars else text, "text"
    except Exception as e:
        return f"No se pudo previsualizar DOCX:\n{str(e)}", "text"


def _preview_xlsx(filepath, max_chars):
    try:
        import openpyxl
        wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
        text = ""
        for sheet_name in wb.sheetnames[:3]:
            ws = wb[sheet_name]
            text += f"[Hoja: {sheet_name}]\n"
            for row in ws.iter_rows(max_row=30, values_only=True):
                vals = [str(v) if v is not None else "" for v in row]
                line = " | ".join(vals)
                if line.strip(" |"):
                    text += line + "\n"
                if len(text) >= max_chars: break
            text += "\n"
        wb.close()
        return text[:max_chars], "text"
    except Exception as e:
        return f"No se pudo previsualizar XLSX:\n{str(e)}", "text"


def _preview_pptx(filepath, max_chars):
    try:
        from pptx import Presentation
        prs = Presentation(filepath)
        text = ""
        for i, slide in enumerate(prs.slides[:10]):
            text += f"[Diapositiva {i+1}]\n"
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    text += shape.text + "\n"
            text += "\n"
            if len(text) >= max_chars: break
        return text[:max_chars], "text"
    except Exception as e:
        return f"No se pudo previsualizar PPTX:\n{str(e)}", "text"


def _preview_email(filepath, max_chars):
    try:
        import email as emaillib
        with open(filepath, 'rb') as f:
            msg = emaillib.message_from_binary_file(f)
        lines = [
            f"De      : {msg.get('From','')}",
            f"Para    : {msg.get('To','')}",
            f"Asunto  : {msg.get('Subject','')}",
            f"Fecha   : {msg.get('Date','')}",
            f"Reply-To: {msg.get('Reply-To','')}",
            "",
        ]
        body = ""
        for part in msg.walk():
            if part.get_content_type() == 'text/plain':
                try: body = part.get_content()[:max_chars]; break
                except: pass
        if not body:
            for part in msg.walk():
                if part.get_content_type() == 'text/html':
                    try:
                        raw = str(part.get_payload(decode=True) or b'', 'utf-8', errors='ignore')
                        body = re.sub(r'<[^>]+>', '', raw)[:max_chars]
                        break
                    except: pass
        return '\n'.join(lines) + body, "text"
    except Exception as e:
        return f"Error leyendo email:\n{str(e)}", "text"


def _preview_text(filepath, max_chars):
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read(max_chars)
        return text, "text"
    except Exception as e:
        return f"Error leyendo archivo:\n{str(e)}", "text"


def _preview_zip(filepath, max_chars):
    try:
        with zipfile.ZipFile(filepath) as z:
            names = z.namelist()
            text = f"ZIP — {len(names)} archivos:\n\n"
            for name in names[:80]:
                info = z.getinfo(name)
                text += f"  {name}  ({info.file_size:,} bytes)\n"
            if len(names) > 80:
                text += f"\n... y {len(names)-80} más."
        return text, "text"
    except Exception as e:
        return f"Error leyendo ZIP:\n{str(e)}", "text"


def _preview_hex(filepath, num_bytes):
    try:
        with open(filepath, 'rb') as f:
            data = f.read(num_bytes)
        lines = []
        for i in range(0, len(data), 16):
            chunk = data[i:i+16]
            hex_part  = ' '.join(f'{b:02x}' for b in chunk)
            ascii_part = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
            lines.append(f'{i:08x}  {hex_part:<48}  |{ascii_part}|')
        return '\n'.join(lines), "hex"
    except Exception as e:
        return f"Error: {str(e)}", "hex"
