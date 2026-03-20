import os
from datetime import datetime

SUPPORTED_IMAGE_EXTENSIONS = {".gif", ".jpeg", ".jpg", ".png", ".webp"}


def _format_size(size_bytes):
    units = ["B", "KB", "MB", "GB"]
    size = float(size_bytes)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} {unit}"
        size /= 1024


def list_saved_images(images_dir):
    if not os.path.isdir(images_dir):
        return []

    images = []
    for filename in sorted(os.listdir(images_dir)):
        path = os.path.join(images_dir, filename)
        if not os.path.isfile(path):
            continue
        if os.path.splitext(filename)[1].lower() not in SUPPORTED_IMAGE_EXTENSIONS:
            continue

        stat = os.stat(path)
        images.append({
            "filename": filename,
            "url": f"/images/{filename}",
            "modified_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "size": _format_size(stat.st_size),
        })

    images.sort(key=lambda image: image["modified_at"], reverse=True)
    return images
