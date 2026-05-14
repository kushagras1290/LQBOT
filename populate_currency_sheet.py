"""
Reads COUNTRY_CURRENCY_MAP from app.py (via AST) and writes it to the
CountryCurrency Google Sheet.

Run once: python populate_currency_sheet.py
"""
import ast
import os

import gspread
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
CREDS_FILE = os.path.join(os.path.dirname(__file__), "gen-lang-client-0139523867-33be1ab667bd.json")
SHEET_ID = "1L9B_Y0CG_o-cCzgvwgIijg_EQ0Cq0sP8uFhJbRAQH6w"
APP_PY = os.path.join(os.path.dirname(__file__), "app.py")

HEADERS = ["country", "calling_code", "currency_code", "currency", "timezone"]


def extract_country_currency_map(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        source = f.read()

    lines = source.splitlines()
    start_idx = None
    for i, line in enumerate(lines):
        if line.startswith("COUNTRY_CURRENCY_MAP") and "=" in line and "{" in line:
            start_idx = i
            break
    if start_idx is None:
        raise RuntimeError("COUNTRY_CURRENCY_MAP not found in app.py")

    depth = 0
    end_idx = None
    for i in range(start_idx, len(lines)):
        depth += lines[i].count("{") - lines[i].count("}")
        if depth == 0 and i > start_idx:
            end_idx = i
            break
    if end_idx is None:
        raise RuntimeError("Could not find closing brace of COUNTRY_CURRENCY_MAP")

    block = "\n".join(lines[start_idx: end_idx + 1])
    _, _, rhs = block.partition("=")
    return ast.literal_eval(rhs.strip())


def main() -> None:
    print("Extracting COUNTRY_CURRENCY_MAP from app.py …")
    data = extract_country_currency_map(APP_PY)
    print(f"  Found {len(data)} countries.")

    print("Authenticating with Google Sheets …")
    creds = Credentials.from_service_account_file(CREDS_FILE, scopes=SCOPES)
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(SHEET_ID)
    ws = sh.sheet1
    ws.update_title("CountryCurrency")

    rows = [HEADERS]
    for country, info in data.items():
        calling_code = info.get("calling_code", "")
        # Prefix with apostrophe so Sheets treats "+91" as text, not a number
        if calling_code and not calling_code.startswith("'"):
            calling_code = "'" + calling_code
        rows.append([
            country,
            calling_code,
            info.get("currency_code", ""),
            info.get("currency", ""),
            info.get("timezone", ""),
        ])

    print(f"Writing {len(rows) - 1} rows to sheet …")
    ws.clear()
    ws.update("A1", rows, value_input_option="USER_ENTERED")
    print("Done. Sheet populated successfully.")


if __name__ == "__main__":
    main()
