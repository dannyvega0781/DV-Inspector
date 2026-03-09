# core/image_extractor.py  — NEW v3
"""
Extracts embedded images from DOCX, XLSX, PPTX, PDF, and ZIP files.
Saves them to a user-specified output folder.
"""

import os, zipfile, shutil

try: import fitz; PYMUPDF=True
except: PYMUPDF=False


def extract_images(filepath: str, output_folder: str) -> tuple:
    """
    Returns (success, extracted_files_list, log_messages)
    """
    os.makedirs(output_folder, exist_ok=True)
    ext = os.path.splitext(filepath)[1].lower()
    log = []; extracted = []

    if ext in ('.docx','.xlsx','.pptx','.odt','.zip'):
        extracted, log = _extract_from_zip_based(filepath, output_folder)
    elif ext == '.pdf':
        extracted, log = _extract_from_pdf(filepath, output_folder)
    else:
        return False, [], ["Unsupported format for image extraction."]

    return True, extracted, log


def _extract_from_zip_based(filepath: str, output_folder: str):
    """Extract images from Office/ZIP media folders."""
    extracted = []; log = []
    IMAGE_EXTS = {'.png','.jpg','.jpeg','.gif','.bmp','.tiff','.wmf','.emf','.svg'}
    try:
        with zipfile.ZipFile(filepath,'r') as z:
            media_files = [n for n in z.namelist()
                           if '/media/' in n and os.path.splitext(n)[1].lower() in IMAGE_EXTS]
            if not media_files:
                log.append("No embedded images found in media folder.")
                return [], log

            for i, name in enumerate(media_files):
                basename = os.path.basename(name)
                # Ensure unique names
                dest = os.path.join(output_folder, basename)
                if os.path.exists(dest):
                    base, ext2 = os.path.splitext(basename)
                    dest = os.path.join(output_folder, f"{base}_{i}{ext2}")

                with z.open(name) as src, open(dest,'wb') as dst:
                    shutil.copyfileobj(src, dst)
                extracted.append(dest)
                log.append(f"Extracted: {basename} → {dest}")

            log.append(f"\nTotal extracted: {len(extracted)} image(s)")
    except Exception as e:
        log.append(f"Error: {str(e)}")
    return extracted, log


def _extract_from_pdf(filepath: str, output_folder: str):
    """Extract images from PDF using PyMuPDF."""
    extracted = []; log = []
    if not PYMUPDF:
        log.append("PyMuPDF not available. Install: pip install PyMuPDF")
        return [], log
    try:
        doc = fitz.open(filepath)
        img_count = 0
        for page_num in range(doc.page_count):
            page = doc[page_num]
            images = page.get_images(full=True)
            for img_index, img in enumerate(images):
                xref = img[0]
                try:
                    base_image = doc.extract_image(xref)
                    img_bytes = base_image["image"]
                    img_ext = base_image["ext"]
                    filename = f"pdf_p{page_num+1}_img{img_index+1}.{img_ext}"
                    dest = os.path.join(output_folder, filename)
                    with open(dest,'wb') as f: f.write(img_bytes)
                    extracted.append(dest)
                    log.append(f"Extracted: {filename}")
                    img_count += 1
                except Exception as e:
                    log.append(f"Skip image xref={xref}: {e}")
        doc.close()
        if img_count == 0: log.append("No extractable images found in PDF.")
        else: log.append(f"\nTotal extracted: {img_count} image(s)")
    except Exception as e:
        log.append(f"Error: {str(e)}")
    return extracted, log
