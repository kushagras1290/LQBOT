import os
from datetime import datetime

TEXT_FILE_EXTENSIONS = {".csv", ".json", ".jsonl", ".log", ".muted", ".txt"}
SKIPPED_DIRECTORIES = {"images", "__pycache__"}


def _format_size(size_bytes):
    units = ["B", "KB", "MB", "GB"]
    size = float(size_bytes)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} {unit}"
        size /= 1024


def _tail_text_file(path, max_lines=200, max_chars=50000):
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        lines = handle.readlines()

    total_lines = len(lines)
    preview_lines = [line.rstrip("\n") for line in lines[-max_lines:]]
    preview = "\n".join(preview_lines)
    if len(preview) > max_chars:
        preview = preview[-max_chars:]
    return preview, total_lines, len(preview_lines)


def collect_log_sections(logs_dir="logs", max_lines=200):
    """Collect readable log-file previews for the /logs page."""
    if not os.path.isdir(logs_dir):
        return []

    sections = []
    for root, dirnames, filenames in os.walk(logs_dir):
        dirnames[:] = [dirname for dirname in sorted(dirnames) if dirname not in SKIPPED_DIRECTORIES]
        for filename in sorted(filenames):
            path = os.path.join(root, filename)
            rel_path = os.path.relpath(path, logs_dir).replace("\\", "/")
            suffix = os.path.splitext(filename)[1].lower()
            stat = os.stat(path)

            section = {
                "name": filename,
                "relative_path": rel_path,
                "modified_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "size": _format_size(stat.st_size),
                "is_text": suffix in TEXT_FILE_EXTENSIONS or filename == "app.log",
                "preview": "",
                "total_lines": 0,
                "shown_lines": 0,
            }

            if section["is_text"]:
                section["preview"], section["total_lines"], section["shown_lines"] = _tail_text_file(path, max_lines=max_lines)

            sections.append(section)

    def sort_key(section):
        priority = 0 if section["relative_path"] == "app.log" else 1
        return (priority, section["relative_path"])

    return sorted(sections, key=sort_key)
