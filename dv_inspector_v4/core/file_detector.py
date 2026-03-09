# core/file_detector.py
import os, mimetypes

MAGIC = {
    b'\x25\x50\x44\x46': 'pdf', b'\x50\x4B\x03\x04': 'zip_based',
    b'\xD0\xCF\x11\xE0': 'ole', b'\xFF\xD8\xFF': 'jpg',
    b'\x89\x50\x4E\x47\x0D\x0A\x1A\x0A': 'png', b'\x47\x49\x46\x38': 'gif',
    b'\x3C\x68\x74\x6D': 'html', b'\x3C\x48\x54\x4D': 'html',
    b'\x3C\x21\x44\x4F': 'html', b'\x3C\x3F\x78\x6D': 'xml',
}
ZIP_EXT = {'.docx':'docx','.xlsx':'xlsx','.pptx':'pptx','.odt':'odt',
           '.ods':'ods','.odp':'odp','.zip':'zip','.jar':'zip','.apk':'zip'}

def detect_file_type(filepath):
    if not os.path.isfile(filepath): return 'unknown'
    ext = os.path.splitext(filepath)[1].lower()
    try:
        with open(filepath,'rb') as f: header = f.read(16)
    except: return 'unknown'
    for magic, ftype in MAGIC.items():
        if header.startswith(magic):
            return ZIP_EXT.get(ext,'zip') if ftype=='zip_based' else ftype
    ext_map = {'.pdf':'pdf','.html':'html','.htm':'html','.jpg':'jpg','.jpeg':'jpg',
               '.png':'png','.docx':'docx','.xlsx':'xlsx','.pptx':'pptx',
               '.odt':'odt','.zip':'zip','.txt':'txt','.xml':'xml'}
    if ext in ext_map: return ext_map[ext]
    mime,_ = mimetypes.guess_type(filepath)
    if mime:
        for k,v in [('pdf','pdf'),('html','html'),('jpeg','jpg'),('png','png'),('zip','zip')]:
            if k in mime: return v
    return 'unknown'

def get_mime_type(filepath):
    mime,_ = mimetypes.guess_type(filepath)
    return mime or 'unknown'

# v4 additions — appended
_V4_EXT_MAP = {
    '.eml': 'eml', '.msg': 'msg',
    '.exe': 'exe', '.dll': 'dll',
    '.xml': 'xml', '.json': 'json',
    '.xlsm': 'xlsx', '.docm': 'docx', '.pptm': 'pptx',
}

_original_detect = detect_file_type

def detect_file_type(filepath: str) -> str:
    import os
    ext = os.path.splitext(filepath)[1].lower()
    if ext in _V4_EXT_MAP:
        return _V4_EXT_MAP[ext]
    return _original_detect(filepath)
