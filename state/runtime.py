from extensions import *
from extensions import _GSPREAD_AVAILABLE, _init_gsheet

# --- Google Sheets startup check ---
logger.info(f"📊 GSheet config: SHEET_ID={'set' if GOOGLE_SHEET_ID else 'MISSING'}, "
            f"CREDS_FILE={'set' if GOOGLE_CREDENTIALS_JSON else 'not set'}, "
            f"CREDS_CONTENT={'set' if GOOGLE_CREDENTIALS_JSON_CONTENT else 'not set'}, "
            f"gspread_available={_GSPREAD_AVAILABLE}")
if GOOGLE_SHEET_ID and _GSPREAD_AVAILABLE:
    _ws = _init_gsheet()
    if _ws is None:
        logger.error("❌ Google Sheets: failed to initialise at startup — leads will NOT be synced")
    else:
        logger.info("✅ Google Sheets: connected and ready")

# --- Runtime state ---
pending_messages = {}
last_msg_time = {}
pending_images = {}  # Store base64 images temporarily: {phone: image_base64}
merge_threads = {}
last_sent_time = {}
ping_threads = {}
qualified_leads = set()
user_responded_after_ping = set()
user_country_codes = {}
ping_scheduled = {}
user_business_hours_notified = set()  # Track who has been notified about business hours
disqualified_leads = {}  # Track disqualified leads for re-engagement
combine_window = 10  # 10 seconds
combine_max_msgs = 15
ping_schedule = [3*60, 8*60, 15*60]  # Short-term: 3min, 8min, 15min
reengagement_schedule = [2*3600, 6*3600, 12*3600, 24*3600, 48*3600]  # Long-term: 2h, 6h, 12h, 24h, 48h
cooldown_seconds = 120

# Threading locks to prevent race conditions
processing_lock = threading.Lock()  # Global lock for message processing
ping_schedule_lock = threading.RLock()  # Reentrant lock for ping cycle scheduling/cancellation

processed_message_ids = set()
processed_media_ids = {}  # Changed to dict: {phone: set(media_ids)}
pending_confirmations = {}  # Track pending gemstone confirmations: {phone: {"gemstone": str, "full_analysis": str}}

muted_chats = {}  # Track chats where bot should not respond (manual takeover)

# WhatsApp display names — {phone: {"wa_name": "...", "customer_name": "..."}}
# wa_name = WhatsApp profile name from webhook, customer_name = name given during chat
NAMES_FILE = "logs/whatsapp_names.json"


def _load_whatsapp_names() -> dict:
    try:
        with open(NAMES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save_whatsapp_names(names: dict) -> None:
    os.makedirs(os.path.dirname(NAMES_FILE), exist_ok=True)
    with open(NAMES_FILE, "w", encoding="utf-8") as f:
        json.dump(names, f, ensure_ascii=False, indent=2)


whatsapp_names: dict = _load_whatsapp_names()
_names_lock = threading.Lock()


def set_wa_name(phone: str, wa_name: str) -> None:
    """Store the WhatsApp profile name for a phone number."""
    phone_clean = phone.strip().lstrip('+')
    if not wa_name or not phone_clean:
        return
    with _names_lock:
        entry = whatsapp_names.get(phone_clean, {})
        if entry.get("wa_name") != wa_name:
            entry["wa_name"] = wa_name
            whatsapp_names[phone_clean] = entry
            _save_whatsapp_names(whatsapp_names)


def set_customer_name(phone: str, customer_name: str) -> None:
    """Store the real name the customer gave during conversation."""
    phone_clean = phone.strip().lstrip('+')
    if not customer_name or not phone_clean:
        return
    if customer_name.strip() in ("", "—", "Not provided", "Unknown", "N/A"):
        return
    with _names_lock:
        entry = whatsapp_names.get(phone_clean, {})
        entry["customer_name"] = customer_name.strip()
        whatsapp_names[phone_clean] = entry
        _save_whatsapp_names(whatsapp_names)


def get_display_name(phone: str) -> str:
    """Return best available name: customer_name > wa_name > empty."""
    phone_clean = phone.strip().lstrip('+')
    entry = whatsapp_names.get(phone_clean, {})
    return entry.get("customer_name") or entry.get("wa_name") or ""

processing_phones = {}  # Track phones actively being processed: {phone: True} - prevents race condition
# merge_active removed - using merge_threads[phone].is_alive() check instead (more reliable)

# Lock for merge thread operations to prevent race conditions
merge_thread_lock = threading.Lock()

# ============================================================================
# FILE-BASED MERGE QUEUE (for multi-worker Gunicorn support)
# ============================================================================
# WARNING: When running with multiple Gunicorn workers, in-memory dicts like
# pending_messages, merge_threads, ping_scheduled are NOT shared between workers!
# This file-based approach ensures proper cross-process coordination.

MERGE_QUEUE_DIR = "logs/merge_queue"
os.makedirs(MERGE_QUEUE_DIR, exist_ok=True)

# File-based mute flags — one file per muted phone so the check works across
# all Gunicorn workers without any inter-process communication.
MUTE_DIR = "logs/muted_chats"
os.makedirs(MUTE_DIR, exist_ok=True)


def _mute_flag_path(phone_clean: str) -> str:
    return os.path.join(MUTE_DIR, f"{phone_clean}.muted")


def _is_muted(phone_clean: str) -> bool:
    """Cross-worker mute check: file presence is the source of truth."""
    return os.path.exists(_mute_flag_path(phone_clean))


def _write_mute_flag(phone_clean: str, muted_at: str, reason: str) -> None:
    try:
        with open(_mute_flag_path(phone_clean), "w") as fh:
            fh.write(f"{muted_at}\n{reason}")
    except Exception as e:
        logger.error(f"Error writing mute flag for {phone_clean}: {e}")


def _delete_mute_flag(phone_clean: str) -> None:
    try:
        flag = _mute_flag_path(phone_clean)
        if os.path.exists(flag):
            os.remove(flag)
    except Exception as e:
        logger.error(f"Error deleting mute flag for {phone_clean}: {e}")

try:
    import fcntl
except ImportError:
    import msvcrt

    class _WindowsFcntl:
        """Minimal Windows-compatible flock replacement using byte-range locks."""

        LOCK_EX = 1
        LOCK_UN = 2
        LOCK_SH = 3
        _LOCK_LENGTH = 1

        @staticmethod
        def _ensure_lock_region(fd):
            """msvcrt locking is unreliable on empty files; ensure byte 0 exists."""
            current_pos = os.lseek(fd, 0, os.SEEK_CUR)
            file_size = os.fstat(fd).st_size
            if file_size == 0:
                os.write(fd, b"\0")
            os.lseek(fd, current_pos, os.SEEK_SET)

        @staticmethod
        def flock(fd, op):
            _WindowsFcntl._ensure_lock_region(fd)
            os.lseek(fd, 0, os.SEEK_SET)
            if op == _WindowsFcntl.LOCK_UN:
                msvcrt.locking(fd, msvcrt.LK_UNLCK, _WindowsFcntl._LOCK_LENGTH)
                return

            mode = msvcrt.LK_RLCK if op == _WindowsFcntl.LOCK_SH else msvcrt.LK_LOCK
            msvcrt.locking(fd, mode, _WindowsFcntl._LOCK_LENGTH)

    fcntl = _WindowsFcntl()
    logger.info("fcntl unavailable; using Windows-compatible file locking via msvcrt.")

def get_merge_file_path(phone):
    """Get the merge queue file path for a phone"""
    return os.path.join(MERGE_QUEUE_DIR, f"{phone}.json")


def add_to_merge_queue(phone, text):
    """Add a message to the file-based merge queue (process-safe)"""
    filepath = get_merge_file_path(phone)
    try:
        # Use file locking for process safety
        with open(filepath, 'a+') as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            f.seek(0)
            try:
                data = json.load(f)
            except:
                data = {"messages": [], "last_time": 0}
            
            data["messages"].append(text)
            data["last_time"] = time.time()
            
            f.seek(0)
            f.truncate()
            json.dump(data, f)
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        return True
    except Exception as e:
        logger.error(f"Error adding to merge queue: {e}")
        return False

def get_and_clear_merge_queue(phone):
    """Get all messages from merge queue and clear it (process-safe)"""
    filepath = get_merge_file_path(phone)
    try:
        if not os.path.exists(filepath):
            return [], 0
        
        with open(filepath, 'r+') as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            f.seek(0)
            try:
                data = json.load(f)
            except:
                data = {"messages": [], "last_time": 0}
            
            messages = data.get("messages", [])
            last_time = data.get("last_time", 0)
            
            # Clear the queue
            f.seek(0)
            f.truncate()
            json.dump({"messages": [], "last_time": 0}, f)
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        
        return messages, last_time
    except Exception as e:
        logger.error(f"Error getting merge queue: {e}")
        return [], 0

def check_merge_queue_ready(phone):
    """Check if enough time has passed since last message (process-safe)"""
    filepath = get_merge_file_path(phone)
    try:
        if not os.path.exists(filepath):
            return False, 0  # No queue exists
        
        with open(filepath, 'r') as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_SH)
            try:
                data = json.load(f)
            except:
                data = {"messages": [], "last_time": 0}
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        
        last_time = data.get("last_time", 0)
        msg_count = len(data.get("messages", []))
        
        if msg_count == 0:
            return False, 0
        
        time_since_last = time.time() - last_time
        return time_since_last >= combine_window, msg_count
    except Exception as e:
        logger.error(f"Error checking merge queue: {e}")
        return False, 0

def _peek_merge_queue_time(phone):
    """Read msg_count and last_time without clearing the queue."""
    filepath = get_merge_file_path(phone)
    try:
        if not os.path.exists(filepath):
            return 0, 0
        with open(filepath, 'r') as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_SH)
            try:
                data = json.load(f)
            except Exception:
                data = {"messages": [], "last_time": 0}
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        return len(data.get("messages", [])), data.get("last_time", 0)
    except Exception:
        return 0, 0


def process_orphaned_merge_queues():
    """Process any merge queue files left over from a previous server shutdown.

    During deploys / restarts the daemon merge-watcher thread can be killed
    before it finishes processing.  The queue file stays on disk.  This
    function picks them up on startup so no customer message is silently lost.
    """
    import glob as _glob

    pattern = os.path.join(MERGE_QUEUE_DIR, "*.json")
    orphan_files = _glob.glob(pattern)
    if not orphan_files:
        return

    logger.info(f"🔄 Found {len(orphan_files)} orphaned merge queue(s) from previous shutdown")
    for filepath in orphan_files:
        phone = os.path.basename(filepath).replace(".json", "")
        try:
            phone_clean = phone.strip().lstrip('+')
            if _is_muted(phone_clean):
                logger.info(f"🔇 Orphaned queue for {phone} is MUTED - clearing without processing")
                get_and_clear_merge_queue(phone)
                continue

            texts, _ = get_and_clear_merge_queue(phone)
            if texts:
                combined = " ".join(texts).replace("\n", " ").strip()
                logger.info(f"🔄 Re-processing orphaned message for {phone}: {combined[:100]}")
                # Import here to avoid circular imports at module level
                from bot_core import handle_combined_message
                threading.Thread(
                    target=handle_combined_message,
                    args=(phone, combined),
                    daemon=True,
                ).start()
            else:
                # Empty queue file — clean up
                try:
                    os.remove(filepath)
                except OSError:
                    pass
        except Exception as e:
            logger.error(f"❌ Failed to re-process orphaned queue for {phone}: {e}")


# File-based ping tracking (for multi-worker support)
PING_STATE_FILE = "logs/ping_state.json"

def load_ping_state():
    """Load ping state from file (process-safe)"""
    try:
        if not os.path.exists(PING_STATE_FILE):
            return {}
        with open(PING_STATE_FILE, 'r') as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_SH)
            data = json.load(f)
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        return data
    except:
        return {}

def save_ping_state(state):
    """Save ping state to file (process-safe)"""
    try:
        with open(PING_STATE_FILE, 'a+', encoding='utf-8') as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            f.seek(0)
            f.truncate()
            json.dump(state, f)
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    except Exception as e:
        logger.error(f"Error saving ping state: {e}")

def set_ping_scheduled_file(phone, session_id):
    """Mark ping as scheduled for a phone (process-safe)"""
    state = load_ping_state()
    state[phone] = {"session_id": session_id, "scheduled_at": time.time()}
    save_ping_state(state)

def get_ping_session_file(phone):
    """Get current ping session for a phone"""
    state = load_ping_state()
    return state.get(phone, {}).get("session_id")

def clear_ping_scheduled_file(phone):
    """Clear ping scheduled state for a phone"""
    state = load_ping_state()
    if phone in state:
        del state[phone]
        save_ping_state(state)

def is_ping_session_valid(phone, session_id):
    """Check if the given session is still the active one"""
    current_session = get_ping_session_file(phone)
    return current_session == session_id

# Thread pool for controlled concurrency (prevents thread explosion)
ping_executor = ThreadPoolExecutor(max_workers=50, thread_name_prefix="ping_worker")

