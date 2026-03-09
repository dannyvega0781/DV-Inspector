# core/cleaner.py
import os, shutil, zipfile, tempfile, re
from xml.etree import ElementTree as ET

def _clean_path(filepath, suffix="_clean"):
    base,ext = os.path.splitext(filepath)
    return base+suffix+ext

def clean_docx(filepath, suffix="_clean", remove_metadata=True, remove_comments=True, remove_revisions=False):
    out = _clean_path(filepath,suffix); log = []
    try:
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(filepath,'r') as z: z.extractall(tmp)
            if remove_metadata:
                for xmlf,fn in [('docProps/core.xml',_blank_core),('docProps/app.xml',_blank_app)]:
                    p = os.path.join(tmp,xmlf)
                    if os.path.isfile(p): fn(p); log.append(f"Cleared {xmlf}")
            if remove_comments:
                for cf in ['word/comments.xml','word/commentsExtended.xml']:
                    p = os.path.join(tmp,cf)
                    if os.path.isfile(p): _blank_comments(p); log.append(f"Cleared {cf}")
            if remove_revisions:
                p = os.path.join(tmp,'word/document.xml')
                if os.path.isfile(p) and _strip_revisions(p): log.append("Removed tracked changes")
            with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as zout:
                for root,dirs,files in os.walk(tmp):
                    for file in files:
                        full=os.path.join(root,file); zout.write(full,os.path.relpath(full,tmp))
        log.append(f"Saved: {out}"); return True,out,log
    except Exception as e: return False,"",[f"Error: {e}"]

def clean_xlsx(filepath, suffix="_clean", remove_metadata=True):
    out = _clean_path(filepath,suffix); log=[]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(filepath,'r') as z: z.extractall(tmp)
            if remove_metadata:
                for xmlf,fn in [('docProps/core.xml',_blank_core),('docProps/app.xml',_blank_app)]:
                    p=os.path.join(tmp,xmlf)
                    if os.path.isfile(p): fn(p); log.append(f"Cleared {xmlf}")
            with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as zout:
                for root,dirs,files in os.walk(tmp):
                    for file in files:
                        full=os.path.join(root,file); zout.write(full,os.path.relpath(full,tmp))
        log.append(f"Saved: {out}"); return True,out,log
    except Exception as e: return False,"",[f"Error: {e}"]

def clean_pptx(filepath, suffix="_clean", remove_metadata=True):
    return clean_xlsx(filepath,suffix,remove_metadata)

def clean_image_exif(filepath, suffix="_clean"):
    out = _clean_path(filepath,suffix); log=[]
    try:
        from PIL import Image
        img = Image.open(filepath)
        clean = Image.new(img.mode, img.size)
        clean.putdata(list(img.getdata()))
        clean.save(out)
        log.append("EXIF removed"); log.append(f"Saved: {out}")
        return True,out,log
    except Exception as e: return False,"",[f"Error: {e}"]

def _blank_core(path):
    FIELDS=['{http://purl.org/dc/elements/1.1/}creator',
            '{http://purl.org/dc/elements/1.1/}description',
            '{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}lastModifiedBy',
            '{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}keywords']
    try:
        tree=ET.parse(path); root=tree.getroot()
        for tag in FIELDS:
            el=root.find(tag)
            if el is not None: el.text=""
        tree.write(path,xml_declaration=True,encoding='UTF-8')
    except: pass

def _blank_app(path):
    NS='http://schemas.openxmlformats.org/officeDocument/2006/extended-properties'
    try:
        tree=ET.parse(path); root=tree.getroot()
        for f in ['Company','Manager']:
            el=root.find(f'{{{NS}}}{f}')
            if el is not None: el.text=""
        tree.write(path,xml_declaration=True,encoding='UTF-8')
    except: pass

def _blank_comments(path):
    try:
        tree=ET.parse(path); root=tree.getroot()
        for child in list(root): root.remove(child)
        tree.write(path,xml_declaration=True,encoding='UTF-8')
    except: pass

def _strip_revisions(path):
    try:
        with open(path,'r',encoding='utf-8',errors='ignore') as f: content=f.read()
        content=re.sub(r'<w:ins\b[^>]*>.*?</w:ins>','',content,flags=re.DOTALL)
        content=re.sub(r'<w:del\b[^>]*>.*?</w:del>','',content,flags=re.DOTALL)
        with open(path,'w',encoding='utf-8') as f: f.write(content)
        return True
    except: return False
