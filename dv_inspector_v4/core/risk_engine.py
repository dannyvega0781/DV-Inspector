# core/risk_engine.py
from dataclasses import dataclass, field
from typing import List

WEIGHTS = {
    "metadata_present":5,"comments_found":10,"revisions_found":8,
    "hidden_text_suspected":15,"scripts_found":20,"external_links":5,
    "ole_macros":30,"embedded_images":2,"embedded_objects":8,
    "suspicious_extension":15,"double_extension":20,"nested_archive":15,
    "sensitive_keywords":12,"executable_inside_zip":25,"html_comments":8,"iframes_found":12,
}

@dataclass
class RiskResult:
    score:int=0; level:str="Low"
    triggered_rules:List[str]=field(default_factory=list); summary:str=""

def calculate_risk(findings, threshold_medium=21, threshold_high=56):
    r = RiskResult(); score = 0
    for key, weight in WEIGHTS.items():
        val = findings.get(key, False)
        if val is True: score+=weight; r.triggered_rules.append(key)
        elif isinstance(val,int) and val>0:
            score += min(val*weight,40) if key in ("embedded_images","sensitive_keywords") else weight
            r.triggered_rules.append(f"{key} ({val})")
    r.score = min(score,100)
    r.level = "High" if r.score>=threshold_high else ("Medium" if r.score>=threshold_medium else "Low")
    r.summary = f"{len(r.triggered_rules)} factor(es) de riesgo." if r.triggered_rules else "Sin factores de riesgo significativos."
    return r

def risk_to_dict(r):
    return {"score":r.score,"level":r.level,"triggered_rules":r.triggered_rules,"summary":r.summary}
