"""webhooks — modular WhatsApp webhook processing pipeline.

Initialisation:
    ``dispatcher.init(bot_core, runtime_state_dict)`` — called once from
    ``routes/webhooks.py`` at import time.  After that, every function
    accesses bot_core and state directly — zero per-request overhead.

Sub-modules:
    payload           — IncomingMessage model + per-provider parsers
    image_classifier  — classify vision-model output into categories
    confirmation      — gemstone confirmation flow + i18n templates
    media             — extract text from every message type
    dispatcher        — dedup, mute, greeting, merge queue, orchestration
"""
