import datetime
import json
import logging
import os
import random
import re
import string
import subprocess
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime as dt
from threading import Timer

import pandas as pd
import requests
from bs4 import BeautifulSoup
from flask import Flask, Response, jsonify, redirect, request, send_file
from openai import OpenAI
from pytz import timezone as pytz_timezone, utc
from supabase import Client as SupabaseClient
from supabase import create_client

from config import *

try:
    import gspread
    from google.oauth2.service_account import Credentials as GServiceCredentials

    _GSPREAD_AVAILABLE = True
except ImportError:
    _GSPREAD_AVAILABLE = False

app = Flask(__name__)
_test_chat_local = threading.local()

supabase: SupabaseClient = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        logging.info("Supabase client initialized successfully")
    except Exception as e:
        logging.error(f"Failed to initialize Supabase client: {e}")
        supabase = None
else:
    logging.warning("SUPABASE_URL or SUPABASE_KEY not set - Supabase disabled")

_gsheet_client = None
_gsheet_doc = None


def _init_gsheet():
    """Lazy-initialise the gspread client. Returns the worksheet or None."""
    global _gsheet_client, _gsheet_doc
    if not _GSPREAD_AVAILABLE:
        logging.warning("Google Sheets: gspread/google-auth not installed")
        return None
    if not GOOGLE_SHEET_ID:
        logging.warning("Google Sheets: GOOGLE_SHEET_ID not set")
        return None
    if _gsheet_doc is not None:
        return _gsheet_doc
    try:
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        if GOOGLE_CREDENTIALS_JSON_CONTENT:
            info = json.loads(GOOGLE_CREDENTIALS_JSON_CONTENT)
            creds = GServiceCredentials.from_service_account_info(info, scopes=scopes)
        elif GOOGLE_CREDENTIALS_JSON and os.path.exists(GOOGLE_CREDENTIALS_JSON):
            creds = GServiceCredentials.from_service_account_file(GOOGLE_CREDENTIALS_JSON, scopes=scopes)
        else:
            logging.warning(
                "Google Sheets: no credentials found - set GOOGLE_CREDENTIALS_JSON_CONTENT "
                "(Render) or GOOGLE_CREDENTIALS_JSON (local)"
            )
            return None

        _gsheet_client = gspread.authorize(creds)
        sheet = _gsheet_client.open_by_key(GOOGLE_SHEET_ID)
        try:
            _gsheet_doc = sheet.worksheet("Leads")
        except Exception:
            _gsheet_doc = sheet.get_worksheet(0)
        logging.info("Google Sheets client initialised")
        return _gsheet_doc
    except Exception as e:
        logging.error(f"Google Sheets init failed: {e}\n{traceback.format_exc()}")
        return None


_GSHEET_HEADERS = [
    "Timestamp",
    "Phone",
    "Lead Type",
    "Ticket ID",
    "Gemstone",
    "Carat",
    "Budget",
    "Qualification Decision",
    "Disqualification Reason",
    "Customer Name",
    "Country",
    "Currency",
    "Timezone",
]


def _ensure_gsheet_headers(ws):
    """Write header row if the sheet is empty."""
    try:
        first = ws.row_values(1)
        if not first:
            ws.append_row(_GSHEET_HEADERS, value_input_option="RAW")
    except Exception as e:
        logging.warning(f"Could not verify Google Sheet headers: {e}")


def append_lead_to_gsheet(phone: str, data: dict, lead_type: str):
    """Append one lead row to the Google Sheet. Silently skips on any error."""
    try:
        ws = _init_gsheet()
        if ws is None:
            return
        _ensure_gsheet_headers(ws)
        now_ist = datetime.datetime.now(pytz_timezone("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S IST")
        row = [
            now_ist,
            str(phone),
            lead_type,
            data.get("Unique Ticket ID", ""),
            data.get("Gemstone", data.get("gemstone", data.get("Gemstone and Carat Weight Range Combinations", ""))),
            str(data.get("Carat Weight", data.get("carat", ""))),
            str(data.get("Budget", data.get("budget", ""))),
            data.get("Qualification Decision", ""),
            data.get("Disqualification Reason", data.get("Review Reason", "")),
            data.get("Customer Name", data.get("name", "")),
            data.get("User Phone Country", data.get("country", "")),
            data.get("User Currency", ""),
            data.get("User Timezone", ""),
        ]
        ws.append_row(row, value_input_option="USER_ENTERED")
        logging.info(f"Lead appended to Google Sheet for {phone} ({lead_type})")
    except Exception as e:
        logging.error(f"Google Sheets append error for {phone}: {e}")


if not OPENAI_API_KEY:
    logging.warning("OPENAI_API_KEY not set - using placeholder key; API calls will fail until configured")

client = OpenAI(
    api_key=OPENAI_API_KEY or "test-key",
    timeout=60.0,
    max_retries=2,
)

os.makedirs("logs", exist_ok=True)

logger = logging.getLogger()
logger.setLevel(logging.INFO)

if logger.handlers:
    logger.handlers.clear()

formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

file_handler = logging.FileHandler("logs/app.log", encoding="utf-8")
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

stream_handler = logging.StreamHandler()
stream_handler.setFormatter(formatter)
logger.addHandler(stream_handler)

gunicorn_logger = logging.getLogger("gunicorn.error")
if gunicorn_logger.handlers:
    for handler in gunicorn_logger.handlers:
        handler.setFormatter(formatter)

def _log_public_ip():
    """Log public IP in background — never block startup."""
    try:
        resp = requests.get("https://api.ipify.org?format=json", timeout=5)
        logger.info(f"Service Public IP: {resp.json().get('ip', 'Unknown')}")
    except Exception as err:
        logger.warning(f"Could not determine public IP: {err}")

threading.Thread(target=_log_public_ip, daemon=True).start()

LEAD_LOG = "logs/leads.jsonl"
DISQUALIFIED_LEAD_LOG = "logs/disqualified_leads.jsonl"
IMAGES_DIR = "logs/images"
os.makedirs(IMAGES_DIR, exist_ok=True)
