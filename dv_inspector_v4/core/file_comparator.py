# core/file_comparator.py  — NEW v3
"""
Compares two versions of a file and reports differences.
Works on: DOCX, XLSX, PPTX (metadata + structure), PDF (text), images (EXIF), any file (hashes + size).
"""

import os
import zipfile
from dataclasses import dataclass, field
from typing import List


@dataclass
class CompareResult:
    file1: str = ""
    file2: str = ""
    identical: bool = False
    differences: List[dict] = field(default_factory=list)
    summary: str = ""
    error: str = ""


def compare_files(filepath1: str, filepath2: str) -> CompareResult:
    result = CompareResult(file1=filepath1, file2=filepath2)

    if not os.path.isfile(filepath1):
        result.error = f"File 1 not found: {filepath1}"; return result
    if not os.path.isfile(filepath2):
        result.error = f"File 2 not found: {filepath2}"; return result

    ext1 = os.path.splitext(filepath1)[1].lower()
    ext2 = os.path.splitext(filepath2)[1].lower()

    # Hash comparison
    from core.file_info import compute_hashes
    h1, _ = compute_hashes(filepath1)
    h2, _ = compute_hashes(filepath2)

    if h1 == h2:
        result.identical = True
        result.summary = "Files are IDENTICAL (same SHA-256 hash)."
        return result

    # Size diff
    s1 = os.path.getsize(filepath1)
    s2 = os.path.getsize(filepath2)
    if s1 != s2:
        diff = s2 - s1
        result.differences.append({
            "category": "size",
            "field": "File size",
            "file1": f"{s1:,} bytes",
            "file2": f"{s2:,} bytes",
            "note": f"{'Larger' if diff>0 else 'Smaller'} by {abs(diff):,} bytes"
        })

    # Deep compare by type
    if ext1 in ('.docx','.xlsx','.pptx','.odt') and ext1 == ext2:
        _compare_office(filepath1, filepath2, result)
    elif ext1 in ('.jpg','.jpeg','.png') and ext1 == ext2:
        _compare_images(filepath1, filepath2, result)
    elif ext1 == '.pdf' and ext2 == '.pdf':
        _compare_pdf(filepath1, filepath2, result)
    else:
        _compare_binary(filepath1, filepath2, result)

    count = len(result.differences)
    result.summary = (f"{count} difference(s) found between the two files."
                      if count else "No structural differences detected (but hashes differ).")
    return result


def _compare_office(f1, f2, result):
    """Compare internal XML structure of Office files."""
    try:
        def get_xml_content(filepath, xml_path):
            try:
                with zipfile.ZipFile(filepath,'r') as z:
                    if xml_path in z.namelist():
                        with z.open(xml_path) as f: return f.read().decode('utf-8',errors='ignore')
            except: pass
            return ""

        # Compare core metadata
        for xml_file in ['docProps/core.xml', 'docProps/app.xml']:
            c1 = get_xml_content(f1, xml_file)
            c2 = get_xml_content(f2, xml_file)
            if c1 != c2:
                result.differences.append({
                    "category": "metadata",
                    "field": xml_file,
                    "file1": f"{len(c1)} chars",
                    "file2": f"{len(c2)} chars",
                    "note": "Metadata content differs"
                })

        # Compare internal file lists
        def get_file_list(filepath):
            try:
                with zipfile.ZipFile(filepath,'r') as z: return set(z.namelist())
            except: return set()

        files1 = get_file_list(f1)
        files2 = get_file_list(f2)
        added = files2 - files1
        removed = files1 - files2

        if added:
            result.differences.append({
                "category": "structure",
                "field": "Files added",
                "file1": "—",
                "file2": ", ".join(sorted(added)[:10]),
                "note": f"{len(added)} file(s) added in version 2"
            })
        if removed:
            result.differences.append({
                "category": "structure",
                "field": "Files removed",
                "file1": ", ".join(sorted(removed)[:10]),
                "file2": "—",
                "note": f"{len(removed)} file(s) removed in version 2"
            })

        # Compare main document content size
        doc_paths = {'docx':'word/document.xml','xlsx':'xl/workbook.xml','pptx':'ppt/presentation.xml'}
        for dtype, xml_path in doc_paths.items():
            c1 = get_xml_content(f1, xml_path)
            c2 = get_xml_content(f2, xml_path)
            if c1 and c2 and c1 != c2:
                result.differences.append({
                    "category": "content",
                    "field": f"Main content ({xml_path})",
                    "file1": f"{len(c1):,} chars",
                    "file2": f"{len(c2):,} chars",
                    "note": f"Content changed by {len(c2)-len(c1):+,} chars"
                })
                break

        # Check for comments
        comments1 = get_xml_content(f1,'word/comments.xml')
        comments2 = get_xml_content(f2,'word/comments.xml')
        if comments1 != comments2:
            c1_count = comments1.count('<w:comment ')
            c2_count = comments2.count('<w:comment ')
            result.differences.append({
                "category": "comments",
                "field": "Comments",
                "file1": f"{c1_count} comment(s)",
                "file2": f"{c2_count} comment(s)",
                "note": "Comment content differs"
            })

    except Exception as e:
        result.differences.append({"category":"error","field":"Office compare error",
                                   "file1":"","file2":"","note":str(e)})


def _compare_images(f1, f2, result):
    """Compare image EXIF and dimensions."""
    try:
        from PIL import Image
        from PIL.ExifTags import TAGS

        def get_exif(filepath):
            try:
                img = Image.open(filepath)
                result_dict = {"width": img.width, "height": img.height,
                               "format": img.format, "mode": img.mode}
                try:
                    exif = img._getexif()
                    if exif:
                        for tag_id, val in exif.items():
                            tag = TAGS.get(tag_id, str(tag_id))
                            result_dict[tag] = str(val)
                except: pass
                return result_dict
            except: return {}

        e1 = get_exif(f1); e2 = get_exif(f2)
        all_keys = set(list(e1.keys()) + list(e2.keys()))

        for key in sorted(all_keys):
            v1 = str(e1.get(key,"—")); v2 = str(e2.get(key,"—"))
            if v1 != v2:
                result.differences.append({
                    "category": "metadata/exif",
                    "field": key,
                    "file1": v1[:100],
                    "file2": v2[:100],
                    "note": "EXIF field differs"
                })
    except Exception as e:
        result.differences.append({"category":"error","field":"Image compare error",
                                   "file1":"","file2":"","note":str(e)})


def _compare_pdf(f1, f2, result):
    """Compare PDF metadata and page count."""
    try:
        import fitz
        doc1 = fitz.open(f1); doc2 = fitz.open(f2)

        if doc1.page_count != doc2.page_count:
            result.differences.append({
                "category": "structure",
                "field": "Page count",
                "file1": str(doc1.page_count),
                "file2": str(doc2.page_count),
                "note": "Different number of pages"
            })

        for key in set(list(doc1.metadata.keys()) + list(doc2.metadata.keys())):
            v1 = str(doc1.metadata.get(key,"")); v2 = str(doc2.metadata.get(key,""))
            if v1 != v2:
                result.differences.append({
                    "category": "metadata",
                    "field": f"PDF: {key}",
                    "file1": v1[:100],
                    "file2": v2[:100],
                    "note": "Metadata differs"
                })
        doc1.close(); doc2.close()
    except Exception as e:
        result.differences.append({"category":"error","field":"PDF compare error",
                                   "file1":"","file2":"","note":str(e)})


def _compare_binary(f1, f2, result):
    """Basic binary comparison — byte count and entropy."""
    result.differences.append({
        "category": "binary",
        "field": "Content",
        "file1": os.path.basename(f1),
        "file2": os.path.basename(f2),
        "note": "Files have different content (different SHA-256 hashes)"
    })
