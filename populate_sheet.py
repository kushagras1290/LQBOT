"""
Reads PRODUCT_PRICES from app.py (via AST, no Flask import needed)
and writes every gem as a row into the Google Sheet.

Run once: python populate_sheet.py
After the sheet is populated you can delete this script.
"""
import ast
import json
import os
import sys

import gspread
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
CREDS_FILE = os.path.join(os.path.dirname(__file__), "gen-lang-client-0139523867-33be1ab667bd.json")
SHEET_ID = "1vjoaRxgMmIykVHCl6EvsZXOAashiKpRmaHL_RlQn-d8"
APP_PY = os.path.join(os.path.dirname(__file__), "app.py")

HEADERS = [
    "gem_key",
    "min_price_per_carat",
    "max_price_per_carat",
    "notes",
    "luxury_only",
    "basic_range",
    "basic_label",
    "good_range",
    "good_label",
    "premium_range",
    "premium_label",
    "extra_tiers_json",
]


def extract_product_prices(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        source = f.read()

    lines = source.splitlines()
    start_idx = None
    for i, line in enumerate(lines):
        if line.startswith("PRODUCT_PRICES") and "=" in line and "{" in line:
            start_idx = i
            break
    if start_idx is None:
        raise RuntimeError("PRODUCT_PRICES not found in app.py")

    depth = 0
    end_idx = None
    for i in range(start_idx, len(lines)):
        depth += lines[i].count("{") - lines[i].count("}")
        if depth == 0 and i > start_idx:
            end_idx = i
            break
    if end_idx is None:
        raise RuntimeError("Could not find closing brace of PRODUCT_PRICES")

    block = "\n".join(lines[start_idx : end_idx + 1])
    _, _, rhs = block.partition("=")
    return ast.literal_eval(rhs.strip())


def gem_to_row(key: str, data: dict) -> list:
    qt = data.get("quality_tiers", {})
    cwt = data.get("carat_weight_tiers", {})
    gct = data.get("grade_carat_tiers", {})

    basic = qt.get("basic", {})
    good = qt.get("good", {})
    premium = qt.get("premium", {})
    luxury_tier = qt.get("Luxury", {})

    extra: dict = {}
    if cwt:
        extra["carat_weight_tiers"] = cwt
    if gct:
        extra["grade_carat_tiers"] = gct
    if luxury_tier:
        extra["Luxury"] = luxury_tier

    return [
        key,
        data.get("min_price_per_carat", ""),
        str(data.get("max_price_per_carat", "")),
        data.get("notes", ""),
        "TRUE" if data.get("luxury_only") else "FALSE",
        basic.get("range", ""),
        basic.get("label", ""),
        good.get("range", ""),
        good.get("label", ""),
        premium.get("range", ""),
        premium.get("label", ""),
        json.dumps(extra, ensure_ascii=False) if extra else "",
    ]


def main() -> None:
    print("Extracting PRODUCT_PRICES from app.py …")
    prices = extract_product_prices(APP_PY)
    print(f"  Found {len(prices)} gem entries.")

    print("Authenticating with Google Sheets …")
    creds = Credentials.from_service_account_file(CREDS_FILE, scopes=SCOPES)
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(SHEET_ID)
    ws = sh.sheet1
    ws.update_title("GemPrices")

    rows = [HEADERS] + [gem_to_row(k, v) for k, v in prices.items()]

    print(f"Writing {len(rows) - 1} rows to sheet …")
    ws.clear()
    # Write in batches of 100 to avoid payload limits
    batch = 100
    for i in range(0, len(rows), batch):
        chunk = rows[i : i + batch]
        start_row = i + 1
        ws.update(f"A{start_row}", chunk, value_input_option="RAW")
    print("Done. Sheet populated successfully.")


if __name__ == "__main__":
    main()
