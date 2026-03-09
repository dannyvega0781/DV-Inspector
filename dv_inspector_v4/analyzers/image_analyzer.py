# analyzers/image_analyzer.py
from .base_analyzer import BaseAnalyzer, AnalysisResult

try:
    from PIL import Image
    from PIL.ExifTags import TAGS, GPSTAGS
    PIL = True
except: PIL = False

IMPORTANT_EXIF = {
    'Make':'Camera manufacturer','Model':'Camera model','Software':'Software used',
    'DateTime':'Date/time','DateTimeOriginal':'Original capture date',
    'Artist':'Photographer','Copyright':'Copyright','ImageDescription':'Description',
    'UserComment':'User comment','XPAuthor':'Author (Windows)',
    'XPTitle':'Title (Windows)','XPComment':'Comment (Windows)',
}

class ImageAnalyzer(BaseAnalyzer):
    FILE_TYPE = "image"
    def analyze(self) -> AnalysisResult:
        if not PIL:
            self.result.success = False; self.result.error = "Install Pillow: pip install Pillow"; return self.result
        try:
            img = Image.open(self.filepath)
            self.result.metadata.update({"format": img.format or "?", "mode": img.mode,
                "width": img.width, "height": img.height, "size": f"{img.width}x{img.height}"})
            self.add_finding("structure", f"Image: {img.format} {img.width}x{img.height} {img.mode}",
                f"Format={img.format}, Size={img.width}x{img.height}, Mode={img.mode}")
            if img.info.get('icc_profile'):
                self.add_finding("metadata", "ICC color profile present", "Embedded ICC color profile.")
            try:
                raw_exif = img._getexif()
                if raw_exif:
                    self.result.has_metadata = True
                    exif = {}
                    for tag_id, val in raw_exif.items():
                        tag = TAGS.get(tag_id, str(tag_id))
                        if isinstance(val, bytes) and len(val) > 100: val = f"<binary {len(val)} bytes>"
                        exif[tag] = str(val); self.result.metadata[f"exif:{tag}"] = str(val)
                    for field, desc in IMPORTANT_EXIF.items():
                        if field in exif:
                            self.add_finding("metadata", f"EXIF {field}: {exif[field]}", f"{desc}: {exif[field]}", "EXIF data")
                    # GPS — privacy critical
                    for tag_id, val in raw_exif.items():
                        if TAGS.get(tag_id) == 'GPSInfo':
                            gps = {GPSTAGS.get(k, str(k)): str(v) for k, v in val.items()}
                            self.result.metadata["gps_data"] = gps
                            self.add_finding("suspicious", "GPS location data in EXIF",
                                f"Image has GPS coordinates: {gps}. Reveals where photo was taken.",
                                "EXIF GPSInfo", "critical")
                    if 513 in raw_exif:
                        self.result.embedded_images_count = 1
                        self.add_finding("embedded", "Embedded EXIF thumbnail", "Thumbnail embedded in EXIF data.", "EXIF")
            except (AttributeError, Exception):
                if img.format == 'PNG': self._png_meta(img)
        except Exception as e:
            self.result.success = False; self.result.error = str(e)
        return self.result

    def _png_meta(self, img):
        text_keys = ['Author','Title','Description','Copyright','Software','Comment','Source','Creation Time','Parameters']
        for key in img.info:
            if key in text_keys or isinstance(img.info[key], str):
                val = str(img.info[key]); self.result.metadata[f"png:{key}"] = val
                self.result.has_metadata = True
                sev = "warning" if key == "Parameters" else "info"
                self.add_finding("metadata", f"PNG metadata: {key}", f"{key} = {val[:300]}", "PNG chunks", sev)
