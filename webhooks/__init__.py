"""webhooks — modular WhatsApp webhook processing pipeline.

Public API
----------
``process_meta_webhook(data, svc, **state)``
    Handle a Meta WhatsApp Cloud API webhook payload.

``process_green_webhook(data, svc, **state)``
    Handle a Green API webhook payload.

Both return ``(response_body_dict, http_status_code)`` ready for Flask.

Sub-modules
-----------
- ``payload``           — IncomingMessage model + per-provider parsers
- ``image_classifier``  — classify vision-model output into categories
- ``confirmation``      — gemstone confirmation flow + i18n templates
- ``media``             — extract text from every message type
- ``dispatcher``        — dedup, mute, greeting, merge queue, orchestration
"""

from webhooks.dispatcher import process_green_webhook, process_meta_webhook

__all__ = [
    "process_meta_webhook",
    "process_green_webhook",
]
