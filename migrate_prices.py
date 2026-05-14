"""
One-shot migration: replaces the hardcoded PRODUCT_PRICES dict in app.py
with a call to get_product_prices() from sheet_prices.py.

Run: python migrate_prices.py
Backs up app.py → app.py.bak before editing.
"""
import re
import shutil
import sys
from pathlib import Path

APP_PY = Path(__file__).parent / "app.py"
BACKUP = Path(__file__).parent / "app.py.bak"

IMPORT_LINE = "from sheet_prices import get_product_prices\n"
REPLACEMENT = (
    "# Per-carat price ranges loaded from Google Sheet (GemPrices tab).\n"
    "# Edit prices in the sheet — no code redeploy needed.\n"
    "PRODUCT_PRICES = get_product_prices()\n"
)


def find_product_prices_block(lines: list[str]) -> tuple[int, int]:
    """Return (start_idx, end_idx) inclusive for the PRODUCT_PRICES = {...} block."""
    start = None
    for i, line in enumerate(lines):
        if line.startswith("PRODUCT_PRICES") and "=" in line and "{" in line:
            start = i
            break
    if start is None:
        raise RuntimeError("PRODUCT_PRICES = { not found in app.py")

    depth = 0
    for i in range(start, len(lines)):
        depth += lines[i].count("{") - lines[i].count("}")
        if depth == 0 and i > start:
            return start, i
    raise RuntimeError("Could not find closing brace of PRODUCT_PRICES")


def add_import(lines: list[str]) -> list[str]:
    """Insert the sheet_prices import after the last existing import block."""
    # Find a good insertion point: after the last 'import' or 'from ... import' line
    # that appears before the first non-import, non-comment, non-blank line.
    last_import = 0
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("import ") or stripped.startswith("from "):
            last_import = i
        elif last_import > 0 and stripped and not stripped.startswith("#"):
            break  # past the import block

    # Don't add if already present
    if any("from sheet_prices import" in l for l in lines):
        print("  Import already present — skipping.")
        return lines

    new_lines = lines[: last_import + 1] + [IMPORT_LINE] + lines[last_import + 1 :]
    return new_lines


def main() -> None:
    print(f"Reading {APP_PY} …")
    text = APP_PY.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)

    print("Locating PRODUCT_PRICES block …")
    start, end = find_product_prices_block(lines)
    block_lines = end - start + 1
    print(f"  Found lines {start + 1}–{end + 1} ({block_lines} lines).")

    print("Creating backup …")
    shutil.copy(APP_PY, BACKUP)
    print(f"  Backup written to {BACKUP}")

    print("Inserting import …")
    lines = add_import(lines)

    # Re-find block after potential shift from import insertion
    start, end = find_product_prices_block(lines)

    print("Replacing PRODUCT_PRICES dict with get_product_prices() call …")
    lines = lines[:start] + [REPLACEMENT] + lines[end + 1 :]

    APP_PY.write_text("".join(lines), encoding="utf-8")
    print(f"Done. app.py updated ({block_lines} lines removed, 3 lines added).")
    print("Run 'python app.py' (or restart your server) to verify.")


if __name__ == "__main__":
    main()
