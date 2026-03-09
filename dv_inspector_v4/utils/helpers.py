# utils/helpers.py
import os, re
from typing import Tuple, List

SENSITIVE_KEYWORDS = [
    'password','passwd','contraseña','clave','token','api_key','apikey',
    'api key','secret','secreto','private_key','access_key','auth_token',
    'bearer','confidential','confidencial','internal use only','uso interno',
    'top secret','clasificado','ssn','social security','credit card',
    'tarjeta','cuenta bancaria','bank account','username','usuario',
    'admin','root','sudo','database_url','db_password','connection_string',
]

def scan_sensitive_keywords(text, extra=None):
    if not text: return 0, []
    tl = text.lower(); kws = SENSITIVE_KEYWORDS+(extra or [])
    found, seen = [], set()
    for kw in kws:
        if kw.lower() in tl and kw not in seen: found.append(kw); seen.add(kw)
    return len(found), found

def get_folder_files(folder_path, recursive=False):
    files = []
    if recursive:
        for root, dirs, fnames in os.walk(folder_path):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for f in fnames:
                if not f.startswith('.'): files.append(os.path.join(root,f))
    else:
        for f in os.listdir(folder_path):
            full = os.path.join(folder_path,f)
            if os.path.isfile(full) and not f.startswith('.'): files.append(full)
    return sorted(files)

def truncate(text, n=200):
    if not text: return ""
    return text[:n]+("..." if len(text)>n else "")
