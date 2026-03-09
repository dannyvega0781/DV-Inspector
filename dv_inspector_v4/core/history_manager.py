# core/history_manager.py
import json, os
from datetime import datetime

HISTORY_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "history.json")

class HistoryManager:
    def __init__(self):
        self._entries = []; self.load()

    def load(self):
        if os.path.isfile(HISTORY_FILE):
            try:
                with open(HISTORY_FILE,"r",encoding="utf-8") as f: self._entries=json.load(f)
            except: self._entries=[]

    def save(self):
        try:
            with open(HISTORY_FILE,"w",encoding="utf-8") as f:
                json.dump(self._entries,f,indent=2,ensure_ascii=False)
        except: pass

    def add_entry(self, filepath, file_type, risk_level, risk_score, finding_count, file_size):
        from core.settings_manager import settings
        entry = {"timestamp":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                 "filepath":filepath,"filename":os.path.basename(filepath),
                 "file_type":file_type.upper(),"risk_level":risk_level,
                 "risk_score":risk_score,"finding_count":finding_count,"file_size":file_size}
        self._entries.insert(0,entry)
        self._entries = self._entries[:settings.get("max_history_entries",100)]
        self.save()

    def get_all(self): return list(self._entries)
    def clear(self): self._entries=[]; self.save()
    def remove_entry(self, idx):
        if 0<=idx<len(self._entries): self._entries.pop(idx); self.save()

    def get_stats(self):
        entries = self._entries
        total = len(entries)
        if total == 0: return {"total":0,"high":0,"medium":0,"low":0,"avg_score":0,"top_types":{}}
        high   = sum(1 for e in entries if e.get("risk_level")=="High")
        medium = sum(1 for e in entries if e.get("risk_level")=="Medium")
        low    = sum(1 for e in entries if e.get("risk_level")=="Low")
        avg    = sum(e.get("risk_score",0) for e in entries) / total
        types  = {}
        for e in entries:
            ft = e.get("file_type","?")
            types[ft] = types.get(ft,0)+1
        return {"total":total,"high":high,"medium":medium,"low":low,
                "avg_score":round(avg,1),"top_types":types}

history = HistoryManager()
