# reports/txt_reporter.py
from datetime import datetime
from core.file_info import FileInfo, file_info_to_dict
from analyzers.base_analyzer import AnalysisResult
from core.risk_engine import RiskResult

def export_txt(output_path, file_info: FileInfo, analysis: AnalysisResult, risk: RiskResult) -> bool:
    try:
        sep = "=" * 70; thin = "-" * 70
        lines = [sep, "  DV INSPECTOR v2 — FILE ANALYSIS REPORT",
                 f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", sep, "",
                 "[FILE INFORMATION]", thin,
                 f"  Name        : {file_info.name}", f"  Path        : {file_info.path}",
                 f"  Extension   : {file_info.extension}", f"  Size        : {file_info.size_human} ({file_info.size_bytes} bytes)",
                 f"  MIME Type   : {file_info.mime_type}", f"  Created     : {file_info.created}",
                 f"  Modified    : {file_info.modified}", f"  SHA-256     : {file_info.sha256}",
                 f"  MD5         : {file_info.md5}", "",
                 "[RISK ASSESSMENT]", thin,
                 f"  Risk Level  : {risk.level}", f"  Risk Score  : {risk.score}/100",
                 f"  Summary     : {risk.summary}"]
        if risk.triggered_rules:
            lines.append("  Factors     :")
            for r in risk.triggered_rules: lines.append(f"    - {r}")
        lines += ["", "[ANALYSIS SUMMARY]", thin,
                  f"  File Type         : {analysis.file_type.upper()}",
                  f"  Metadata          : {'Yes' if analysis.has_metadata else 'No'}",
                  f"  Comments          : {'Yes' if analysis.has_comments else 'No'}",
                  f"  Revisions         : {'Yes' if analysis.has_revisions else 'No'}",
                  f"  Hidden Text       : {'Suspected' if analysis.has_hidden_text else 'Not Detected'}",
                  f"  Scripts           : {'Yes' if analysis.has_scripts else 'No'}",
                  f"  External Links    : {'Yes' if analysis.has_external_links else 'No'}",
                  f"  Embedded Images   : {analysis.embedded_images_count}",
                  f"  Embedded Objects  : {analysis.embedded_objects_count}",
                  f"  Sensitive Keywords: {analysis.sensitive_keywords_count}", ""]
        if analysis.metadata:
            lines += ["[METADATA EXTRACTED]", thin]
            for k, v in analysis.metadata.items(): lines.append(f"  {k:<32} : {str(v)[:200]}")
            lines.append("")
        if analysis.findings:
            lines += [f"[FINDINGS — {len(analysis.findings)} total]", thin]
            cats = {}
            for f in analysis.findings: cats.setdefault(f.category, []).append(f)
            for cat, fs in cats.items():
                lines.append(f"\n  [{cat.upper()}]")
                for f in fs:
                    lines.append(f"  ► [{f.severity.upper()}] {f.title}")
                    if f.detail: lines.append(f"    {f.detail[:300]}")
                    if f.location: lines.append(f"    Location: {f.location}")
        lines += ["", sep, "  END OF REPORT — DV Inspector v2", sep]
        with open(output_path, 'w', encoding='utf-8') as out: out.write('\n'.join(lines))
        return True
    except Exception as e:
        print(f"TXT export error: {e}"); return False
