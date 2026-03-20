import os
import re
from datetime import datetime

SUPPORTED_IMAGE_EXTENSIONS = {".gif", ".jpeg", ".jpg", ".png", ".webp"}
PHONE_PATTERN = re.compile(r"(?<!\d)(\d{10,15})(?!\d)")


def _format_size(size_bytes):
    units = ["B", "KB", "MB", "GB"]
    size = float(size_bytes)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} {unit}"
        size /= 1024


def _extract_phone_from_filename(filename):
    stem = os.path.splitext(filename)[0]
    matches = PHONE_PATTERN.findall(stem)
    if not matches:
        return ""
    return max(matches, key=len)


def list_saved_images(images_dir, phone_query=""):
    if not os.path.isdir(images_dir):
        return []

    normalized_query = "".join(ch for ch in str(phone_query or "") if ch.isdigit())
    images = []
    for filename in sorted(os.listdir(images_dir)):
        path = os.path.join(images_dir, filename)
        if not os.path.isfile(path):
            continue
        if os.path.splitext(filename)[1].lower() not in SUPPORTED_IMAGE_EXTENSIONS:
            continue

        stat = os.stat(path)
        phone = _extract_phone_from_filename(filename)
        if normalized_query and normalized_query not in phone:
            continue

        images.append({
            "filename": filename,
            "url": f"/images/{filename}",
            "phone": phone,
            "phone_display": phone or "Unknown",
            "modified_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "size": _format_size(stat.st_size),
            "modified_at_sort": stat.st_mtime,
        })

    images.sort(key=lambda image: image["modified_at_sort"], reverse=True)
    return images
