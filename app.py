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


def periodic_follow_up_checker():
    """Run follow-up checks every hour."""
    while True:
        try:
            time.sleep(3600)
            logger.info("Running periodic follow-up check...")
            bot_core.check_follow_ups()
        except Exception as e:
            logger.error(f"Error in periodic follow-up checker: {e}")


if __name__ == "__main__":
    logger.info("Starting WhatsApp Bot with Timezone Support...")
    logger.info(f"WhatsApp API Mode: {WHATSAPP_API_MODE.upper()}")
    if WHATSAPP_API_MODE == "green":
        logger.info(f"Green API Instance ID: {GREEN_API_ID_INSTANCE}")
    else:
        logger.info(f"Meta Phone Number ID: {PHONE_NUMBER_ID}")
    logger.info(f"OpenAI Model: {OPENAI_MODEL}")
    logger.info(f"Business Hours: Mon-Sun, 9 AM - 9 PM {BUSINESS_TIMEZONE}")

    follow_up_thread = threading.Thread(target=periodic_follow_up_checker, daemon=True)
    follow_up_thread.start()
    logger.info("Follow-up checker thread started (checks every hour)")

    app.run(host="0.0.0.0", port=PORT, debug=False)
