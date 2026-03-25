import threading
import time

from config import (
    BUSINESS_TIMEZONE,
    GREEN_API_ID_INSTANCE,
    OPENAI_MODEL,
    PHONE_NUMBER_ID,
    PORT,
    WHATSAPP_API_MODE,
)
from extensions import app, logger

import bot_core
import dashboard.routes  # noqa: F401
import routes.health  # noqa: F401
import routes.test_chat  # noqa: F401
import routes.webhooks  # noqa: F401
from state.runtime import process_orphaned_merge_queues

FOLLOW_UP_CHECK_INTERVAL_SECONDS = 3600


def run_follow_up_loop():
    """Run follow-up checks forever on a fixed interval."""
    while True:
        try:
            time.sleep(FOLLOW_UP_CHECK_INTERVAL_SECONDS)
            logger.info("Running periodic follow-up check...")
            bot_core.check_follow_ups()
        except Exception as e:
            logger.error(f"Error in periodic follow-up checker: {e}")


def log_startup_configuration():
    """Log the key runtime configuration for the current process."""
    process_orphaned_merge_queues()
    logger.info("Starting WhatsApp Bot with Timezone Support...")
    logger.info(f"WhatsApp API Mode: {WHATSAPP_API_MODE.upper()}")
    if WHATSAPP_API_MODE == "green":
        logger.info(f"Green API Instance ID: {GREEN_API_ID_INSTANCE}")
    else:
        logger.info(f"Meta Phone Number ID: {PHONE_NUMBER_ID}")
    logger.info(f"OpenAI Model: {OPENAI_MODEL}")
    logger.info(f"Business Hours: Mon-Sun, 9 AM - 9 PM {BUSINESS_TIMEZONE}")


def start_follow_up_thread():
    """Start the background follow-up worker thread."""
    follow_up_thread = threading.Thread(target=run_follow_up_loop, daemon=True)
    follow_up_thread.start()
    logger.info("Follow-up checker thread started (checks every hour)")
    return follow_up_thread


def main():
    """Run the local Flask development server."""
    log_startup_configuration()
    start_follow_up_thread()
    app.run(host="0.0.0.0", port=PORT, debug=False)


if __name__ == "__main__":
    main()
