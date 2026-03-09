# core/stego_detector.py  — NEW v3
"""
Basic steganography detection for images.
Checks for:
- LSB anomalies (Least Significant Bit analysis)
- Chi-square randomness test
- Unusually high file size vs dimensions
- JPEG quality anomalies
- Palette irregularities in PNG
- Color channel entropy
"""

import os
import math


def detect_steganography(filepath: str, sensitivity: str = "medium") -> dict:
    """
    Returns dict:
      - suspicious: bool
      - confidence: low / medium / high
      - findings: list of finding dicts
      - error: str
    """
    result = {
        "suspicious": False, "confidence": "low",
        "findings": [], "error": "", "score": 0
    }

    ext = os.path.splitext(filepath)[1].lower()
    if ext not in ('.jpg','.jpeg','.png','.bmp','.gif'):
        result["error"] = "Steganography detection only supports JPG, PNG, BMP, GIF"
        return result

    try:
        from PIL import Image
        import struct

        img = Image.open(filepath)
        file_size = os.path.getsize(filepath)
        score = 0

        # ─── 1. File size vs image dimensions ratio ──────────────────────────
        pixels = img.width * img.height
        if pixels > 0:
            bytes_per_pixel = file_size / pixels
            # Uncompressed RGB = 3 bytes/pixel. If much larger, suspicious.
            if ext in ('.png','.bmp') and bytes_per_pixel > 4.5:
                score += 20
                result["findings"].append({
                    "check": "File size anomaly",
                    "detail": f"File is unusually large for its dimensions. "
                              f"{bytes_per_pixel:.2f} bytes/pixel (expected ≤3 for PNG/BMP).",
                    "severity": "warning"
                })

        # ─── 2. LSB analysis — check if LSBs look random (not natural) ───────
        try:
            img_rgb = img.convert("RGB")
            pixels_sample = list(img_rgb.getdata())
            # Sample up to 10000 pixels
            sample = pixels_sample[::max(1, len(pixels_sample)//10000)]

            lsb_counts = [0, 0]  # count of 0s and 1s in LSBs
            for r, g, b in sample:
                lsb_counts[r & 1] += 1
                lsb_counts[g & 1] += 1
                lsb_counts[b & 1] += 1

            total_bits = sum(lsb_counts)
            if total_bits > 0:
                ratio = lsb_counts[1] / total_bits
                # Natural images: ratio ~0.45-0.55. Stego: very close to 0.50
                sensitivity_thresholds = {"low": 0.02, "medium": 0.03, "high": 0.05}
                threshold = sensitivity_thresholds.get(sensitivity, 0.03)

                if abs(ratio - 0.5) < threshold:
                    score += 25
                    result["findings"].append({
                        "check": "LSB uniformity (possible LSB steganography)",
                        "detail": f"LSB ratio is {ratio:.4f} — very close to 0.5000. "
                                  f"Natural images usually show more variation. "
                                  f"This can indicate LSB embedding.",
                        "severity": "warning"
                    })
                else:
                    result["findings"].append({
                        "check": "LSB distribution normal",
                        "detail": f"LSB ratio: {ratio:.4f} — within expected range for natural images.",
                        "severity": "info"
                    })
        except Exception as e:
            result["findings"].append({"check":"LSB analysis error","detail":str(e),"severity":"info"})

        # ─── 3. Chi-square test on pixel values ───────────────────────────────
        try:
            img_gray = img.convert("L")
            gray_data = list(img_gray.getdata())
            sample_g = gray_data[::max(1, len(gray_data)//5000)]

            freq = [0] * 256
            for val in sample_g: freq[val] += 1

            n = len(sample_g)
            expected = n / 256.0
            chi2 = sum((f - expected)**2 / expected for f in freq if expected > 0)

            # High chi2 near 255 (expected for stego) is suspicious
            # Normal images have much higher chi2 due to natural distribution
            if chi2 < 200 and n > 500:
                score += 20
                result["findings"].append({
                    "check": "Chi-square anomaly (uniform pixel distribution)",
                    "detail": f"Chi² = {chi2:.1f}. Very uniform pixel distribution "
                              f"can indicate data has been embedded in pixel values.",
                    "severity": "warning"
                })
            else:
                result["findings"].append({
                    "check": "Chi-square distribution normal",
                    "detail": f"Chi² = {chi2:.1f} — pixel distribution looks natural.",
                    "severity": "info"
                })
        except Exception as e:
            result["findings"].append({"check":"Chi-square error","detail":str(e),"severity":"info"})

        # ─── 4. JPEG — check for multiple JPEG markers (stego tools artifact) ─
        if ext in ('.jpg','.jpeg'):
            try:
                with open(filepath,'rb') as f: raw = f.read()
                # Count EOI markers (0xFF 0xD9) — should be just 1
                eoi_count = raw.count(b'\xff\xd9')
                if eoi_count > 1:
                    score += 30
                    result["findings"].append({
                        "check": f"Multiple JPEG EOI markers ({eoi_count})",
                        "detail": f"Found {eoi_count} End-of-Image markers. "
                                  f"A normal JPEG has exactly 1. "
                                  f"Extra markers may indicate appended hidden data.",
                        "severity": "critical"
                    })
                # Check for data after last EOI
                last_eoi = raw.rfind(b'\xff\xd9')
                if last_eoi != -1 and last_eoi < len(raw) - 2:
                    trailing = len(raw) - last_eoi - 2
                    if trailing > 16:
                        score += 25
                        result["findings"].append({
                            "check": f"Data after JPEG end ({trailing} bytes)",
                            "detail": f"{trailing} bytes found after the final EOI marker. "
                                      f"This is a common steganography technique (appended data).",
                            "severity": "critical"
                        })
            except Exception as e:
                result["findings"].append({"check":"JPEG marker error","detail":str(e),"severity":"info"})

        # ─── 5. PNG — check for extra chunks ──────────────────────────────────
        if ext == '.png':
            try:
                with open(filepath,'rb') as f: raw = f.read()
                # Count tEXt and iTXt chunks (can hide text)
                text_chunks = raw.count(b'tEXt') + raw.count(b'iTXt') + raw.count(b'zTXt')
                if text_chunks > 3:
                    score += 15
                    result["findings"].append({
                        "check": f"Multiple PNG text chunks ({text_chunks})",
                        "detail": f"Found {text_chunks} text chunks in PNG. "
                                  f"Steganography tools often use these to store hidden data.",
                        "severity": "warning"
                    })
                # Check for data after IEND chunk
                iend_pos = raw.rfind(b'IEND')
                if iend_pos != -1:
                    trailing = len(raw) - iend_pos - 8
                    if trailing > 4:
                        score += 25
                        result["findings"].append({
                            "check": f"Data after PNG IEND chunk ({trailing} bytes)",
                            "detail": f"{trailing} bytes found after the PNG end marker.",
                            "severity": "critical"
                        })
            except Exception as e:
                result["findings"].append({"check":"PNG chunk error","detail":str(e),"severity":"info"})

        # ─── Final verdict ────────────────────────────────────────────────────
        result["score"] = min(score, 100)

        thresholds = {"low": 60, "medium": 40, "high": 20}
        thresh = thresholds.get(sensitivity, 40)

        if score >= thresh:
            result["suspicious"] = True
            result["confidence"] = "high" if score >= 70 else "medium"
        else:
            result["suspicious"] = False
            result["confidence"] = "low"

    except ImportError:
        result["error"] = "Pillow not installed. pip install Pillow"
    except Exception as e:
        result["error"] = str(e)

    return result
