import os

from dotenv import load_dotenv

load_dotenv()

GREEN_API_ID_INSTANCE = os.getenv("GREEN_API_ID_INSTANCE")
GREEN_API_TOKEN_INSTANCE = os.getenv("GREEN_API_TOKEN_INSTANCE")
GREEN_API_BASE = f"https://api.green-api.com/waInstance{GREEN_API_ID_INSTANCE}"

VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN")
WA_TOKEN = os.getenv("WHATSAPP_PERMANENT_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
GRAPH_BASE = "https://graph.facebook.com/v21.0"

WHATSAPP_API_MODE = os.getenv("WHATSAPP_API_MODE", "green")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
PORT = int(os.getenv("PORT", 8000))

SUPABASE_URL = os.getenv("SUPABASE_URL", "https://rvagurhdqcdeoezlkell.supabase.co")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
GOOGLE_CREDENTIALS_JSON = os.getenv("GOOGLE_CREDENTIALS_JSON", "")
GOOGLE_CREDENTIALS_JSON_CONTENT = os.getenv("GOOGLE_CREDENTIALS_JSON_CONTENT", "")

BUSINESS_TIMEZONE = "Asia/Kolkata"
BUSINESS_START_HOUR = 9
BUSINESS_END_HOUR = 21
BUSINESS_DAYS = [0, 1, 2, 3, 4, 5, 6]
