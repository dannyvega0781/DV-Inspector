# reports/json_reporter.py
import json
from datetime import datetime
from core.file_info import FileInfo, file_info_to_dict
from analyzers.base_analyzer import AnalysisResult
from core.risk_engine import RiskResult, risk_to_dict

def export_json(output_path, file_info: FileInfo, analysis: AnalysisResult, risk: RiskResult) -> bool:
    try:
        report = {
            "report_info": {"tool": "DV Inspector", "version": "2.0.0",
                            "generated_at": datetime.now().isoformat()},
            "file_info": file_info_to_dict(file_info),
            "risk": risk_to_dict(risk),
            "analysis": {
                "file_type": analysis.file_type, "success": analysis.success, "error": analysis.error,
                "summary": {
                    "has_metadata": analysis.has_metadata, "has_comments": analysis.has_comments,
                    "has_revisions": analysis.has_revisions, "has_hidden_text": analysis.has_hidden_text,
                    "has_scripts": analysis.has_scripts, "has_external_links": analysis.has_external_links,
                    "has_ole_macros": analysis.has_ole_macros,
                    "embedded_images": analysis.embedded_images_count,
                    "embedded_objects": analysis.embedded_objects_count,
                    "sensitive_keywords": analysis.sensitive_keywords_count,
                },
                "metadata": analysis.metadata,
                "findings": [{"category": f.category, "title": f.title, "detail": f.detail,
                               "location": f.location, "severity": f.severity}
                             for f in analysis.findings],
                "internal_structure": analysis.internal_structure,
            }
        }
        with open(output_path, 'w', encoding='utf-8') as out:
            json.dump(report, out, indent=2, ensure_ascii=False, default=str)
        return True
    except Exception as e:
        print(f"JSON export error: {e}"); return False
