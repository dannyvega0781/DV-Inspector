# analyzers/base_analyzer.py
from dataclasses import dataclass, field
from typing import List, Dict, Any

@dataclass
class Finding:
    category:str; title:str; detail:str
    location:str=""; severity:str="info"; value:Any=None

@dataclass
class AnalysisResult:
    file_type:str=""; success:bool=True; error:str=""
    metadata:Dict[str,Any]=field(default_factory=dict)
    findings:List[Finding]=field(default_factory=list)
    has_metadata:bool=False; has_comments:bool=False; has_revisions:bool=False
    has_hidden_text:bool=False; has_scripts:bool=False; has_external_links:bool=False
    has_ole_macros:bool=False; embedded_images_count:int=0; embedded_objects_count:int=0
    sensitive_keywords_count:int=0; suspicious_extensions_count:int=0
    internal_structure:Dict[str,Any]=field(default_factory=dict); raw_text:str=""

class BaseAnalyzer:
    FILE_TYPE="unknown"
    def __init__(self, filepath):
        self.filepath=filepath; self.result=AnalysisResult(file_type=self.FILE_TYPE)
    def analyze(self): raise NotImplementedError
    def add_finding(self,cat,title,detail,loc="",sev="info",val=None):
        self.result.findings.append(Finding(cat,title,detail,loc,sev,val))
