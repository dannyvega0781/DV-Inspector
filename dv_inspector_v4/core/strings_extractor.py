# core/strings_extractor.py  — NEW v3
"""
Extracts printable strings from binary files.
Similar to the Unix 'strings' command.
Also flags interesting strings (URLs, IPs, emails, paths, keywords).
"""

import re, os


URL_PATTERN     = re.compile(r'https?://[^\s\x00-\x1f"\'<>]{5,}', re.I)
EMAIL_PATTERN   = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
IP_PATTERN      = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
PATH_WIN_PATTERN= re.compile(r'[A-Za-z]:\\[^\x00-\x1f"<>|?*]{4,}')
PATH_UNX_PATTERN= re.compile(r'/(?:home|usr|etc|var|tmp|root)/[^\x00-\x1f"<>|?*\s]{3,}')
REGISTRY_PATTERN= re.compile(r'(?:HKEY_|HKLM|HKCU|HKCR)\\[^\x00-\x1f"]{5,}', re.I)

INTERESTING_KEYWORDS = [
    'password','passwd','secret','token','api_key','apikey','authorization',
    'bearer','private','credential','database','connection','username',
    'admin','root','sudo','cmd.exe','powershell','eval(','base64',
    'CreateProcess','ShellExecute','WinExec','LoadLibrary',
]


def extract_strings(filepath: str, min_length: int = 4, max_strings: int = 5000) -> dict:
    """
    Returns dict with:
      - all_strings: list of all printable strings found
      - urls, emails, ips, paths, registry: categorized interesting strings
      - keywords: flagged suspicious keyword matches
      - total: total count
    """
    result = {
        "all_strings": [], "urls": [], "emails": [],
        "ips": [], "paths": [], "registry": [],
        "keywords": [], "total": 0, "error": ""
    }

    try:
        file_size = os.path.getsize(filepath)
        # Cap at 100MB to avoid hanging on huge files
        if file_size > 100 * 1024 * 1024:
            result["error"] = "File too large for strings scan (>100MB)"
            return result

        with open(filepath, 'rb') as f:
            data = f.read()

        # Extract printable ASCII strings
        strings = []
        current = []
        for byte in data:
            if 0x20 <= byte <= 0x7E:
                current.append(chr(byte))
            else:
                if len(current) >= min_length:
                    s = ''.join(current)
                    strings.append(s)
                    if len(strings) >= max_strings:
                        break
                current = []
        if len(current) >= min_length:
            strings.append(''.join(current))

        result["all_strings"] = strings
        result["total"] = len(strings)

        # Categorize
        full_text = '\n'.join(strings)
        result["urls"]     = list(set(URL_PATTERN.findall(full_text)))[:100]
        result["emails"]   = list(set(EMAIL_PATTERN.findall(full_text)))[:50]
        result["ips"]      = list(set(IP_PATTERN.findall(full_text)))[:50]
        result["paths"]    = list(set(PATH_WIN_PATTERN.findall(full_text) +
                                      PATH_UNX_PATTERN.findall(full_text)))[:50]
        result["registry"] = list(set(REGISTRY_PATTERN.findall(full_text)))[:50]

        # Keyword scan
        text_lower = full_text.lower()
        found_kw = []
        for kw in INTERESTING_KEYWORDS:
            if kw.lower() in text_lower:
                # Find context (surrounding chars)
                idx = text_lower.find(kw.lower())
                context = full_text[max(0,idx-20):idx+len(kw)+40].strip()
                found_kw.append({"keyword": kw, "context": context})
        result["keywords"] = found_kw

    except Exception as e:
        result["error"] = str(e)

    return result
