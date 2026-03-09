# core/entropy_calculator.py — DV Inspector v4
import math
from collections import Counter

def calculate_entropy(data: bytes) -> float:
    if not data: return 0.0
    counts = Counter(data)
    total = len(data)
    return -sum((c/total)*math.log2(c/total) for c in counts.values() if c)

def entropy_label(ent: float) -> tuple:
    """Returns (label, color_key, description)"""
    if ent < 1.0:
        return "Muy Baja", "green", "Archivo de texto simple o casi vacío."
    elif ent < 4.0:
        return "Baja", "green", "Texto normal o código fuente sin comprimir."
    elif ent < 6.0:
        return "Normal", "blue", "Archivo binario típico o documento estructurado."
    elif ent < 7.0:
        return "Alta", "yellow", "Posible compresión parcial o secciones cifradas."
    elif ent < 7.5:
        return "Muy Alta", "orange", "Probable archivo comprimido, empaquetado o cifrado."
    else:
        return "Extrema", "red", "Casi certeza de cifrado, packing o malware ofuscado."

def analyze_sections(filepath: str, chunk_size: int = 4096) -> list:
    """Returns entropy per chunk for visualization"""
    results = []
    try:
        with open(filepath, 'rb') as f:
            offset = 0
            while True:
                chunk = f.read(chunk_size)
                if not chunk: break
                results.append((offset, calculate_entropy(chunk)))
                offset += len(chunk)
    except: pass
    return results
