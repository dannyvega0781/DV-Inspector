# core/file_info.py
import os, hashlib, datetime
from dataclasses import dataclass

@dataclass
class FileInfo:
    name:str=""; path:str=""; extension:str=""; size_bytes:int=0
    size_human:str=""; created:str=""; modified:str=""
    mime_type:str=""; sha256:str=""; md5:str=""

def human_size(b):
    for u in ['B','KB','MB','GB','TB']:
        if b<1024: return f"{b:.2f} {u}"
        b/=1024
    return f"{b:.2f} PB"

def fmt_ts(ts):
    try: return datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
    except: return "Unknown"

def compute_hashes(filepath):
    s,m = hashlib.sha256(), hashlib.md5()
    try:
        with open(filepath,'rb') as f:
            while chunk:=f.read(8192): s.update(chunk); m.update(chunk)
        return s.hexdigest(), m.hexdigest()
    except: return "error","error"

def get_file_info(filepath, mime_type=""):
    info = FileInfo()
    info.path=os.path.abspath(filepath); info.name=os.path.basename(filepath)
    info.extension=os.path.splitext(filepath)[1].lower(); info.mime_type=mime_type
    try:
        stat=os.stat(filepath); info.size_bytes=stat.st_size
        info.size_human=human_size(stat.st_size); info.modified=fmt_ts(stat.st_mtime)
        info.created=fmt_ts(getattr(stat,'st_birthtime',stat.st_ctime))
    except: info.size_human=info.modified=info.created="Unknown"
    info.sha256, info.md5 = compute_hashes(filepath)
    return info

def file_info_to_dict(info):
    return {"name":info.name,"path":info.path,"extension":info.extension,
            "size_bytes":info.size_bytes,"size_human":info.size_human,
            "created":info.created,"modified":info.modified,
            "mime_type":info.mime_type,"sha256":info.sha256,"md5":info.md5}
