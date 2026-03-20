from extensions import app
from bot_core import *
from bot_core import _test_chat_local

def parse_test_chat_bool(value, default=False):
    """Parse bool-like input from JSON, form, or querystring values."""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def reset_test_phone_state(phone):
    """Clear runtime and stored state for a phone so /test-chat can start fresh."""
    phone_normalized = str(phone).strip()
    phone_clean = phone_normalized.lstrip("+")

    if supabase:
        try:
            supabase.table("leads").delete().eq("phone", phone_normalized).execute()
            logger.info(f"[TEST-CHAT] Cleared Supabase leads for {phone_normalized}")
        except Exception as e:
            logger.error(f"[TEST-CHAT] Failed clearing Supabase leads for {phone_normalized}: {e}")

    try:
        if os.path.exists(LEAD_LOG):
            with open(LEAD_LOG, "r", encoding="utf-8") as f:
                all_leads = [json.loads(line) for line in f if line.strip()]
            filtered_leads = [
                lead for lead in all_leads
                if str(lead.get("phone", "")).strip().lstrip("+") != phone_clean
            ]
            with open(LEAD_LOG, "w", encoding="utf-8") as f:
                for lead in filtered_leads:
                    f.write(json.dumps(lead, ensure_ascii=False) + "\n")

        if os.path.exists(DISQUALIFIED_LEAD_LOG):
            with open(DISQUALIFIED_LEAD_LOG, "r", encoding="utf-8") as f:
                all_disqualified = [json.loads(line) for line in f if line.strip()]
            filtered_disqualified = [
                lead for lead in all_disqualified
                if str(lead.get("phone", "")).strip().lstrip("+") != phone_clean
            ]
            with open(DISQUALIFIED_LEAD_LOG, "w", encoding="utf-8") as f:
                for lead in filtered_disqualified:
                    f.write(json.dumps(lead, ensure_ascii=False) + "\n")
    except Exception as e:
        logger.error(f"[TEST-CHAT] Failed clearing lead logs for {phone_normalized}: {e}")

    save_history(phone_normalized, [])
    cancel_ping_cycle(phone_normalized)

    pending_messages.pop(phone_normalized, None)
    last_msg_time.pop(phone_normalized, None)
    merge_threads.pop(phone_normalized, None)
    last_sent_time.pop(phone_normalized, None)
    qualified_leads.discard(phone_normalized)
    disqualified_leads.pop(phone_normalized, None)
    user_responded_after_ping.discard(phone_normalized)
    user_country_codes.pop(phone_normalized, None)
    user_business_hours_notified.discard(phone_normalized)
    processed_media_ids.pop(phone_normalized, None)
    pending_confirmations.pop(phone_normalized, None)
    conversation_state_db.pop(phone_normalized, None)

    try:
        merge_file = get_merge_file_path(phone_normalized)
        if os.path.exists(merge_file):
            os.remove(merge_file)
    except Exception:
        pass

    clear_ping_scheduled_file(phone_normalized)


def ensure_static_greeting_for_test_chat(phone):
    """Mirror production first-message greeting in the local /test-chat flow."""
    history = load_history(phone)
    if history:
        return

    greeting = "Hello, I'm Ananya from GemPundit."
    send_whatsapp_text(phone, greeting)
    save_history(phone, [{"role": "assistant", "content": greeting}])


@contextmanager
def test_chat_context(persist_leads=False, persist_pings=False):
    """Capture outbound messages and suppress side effects for local /test-chat runs."""
    previous_state = getattr(_test_chat_local, "state", None)
    _test_chat_local.state = {
        "outbound_messages": [],
        "logged_leads": [],
        "suppressed_pings": [],
        "persist_leads": persist_leads,
        "persist_pings": persist_pings,
    }
    try:
        yield _test_chat_local.state
    finally:
        if previous_state is None:
            try:
                delattr(_test_chat_local, "state")
            except AttributeError:
                pass
        else:
            _test_chat_local.state = previous_state

@app.route("/test-chat", methods=["GET", "POST"])
def test_chat():
    """
    Local-only chat driver for manual testing.

    Inputs:
      - message: required
      - phone: optional, defaults to a fake test number
      - reset: optional bool, clears history/state before handling message
      - include_history: optional bool, returns updated conversation history
      - persist_leads: optional bool, allow dashboard lead logging during test
      - persist_pings: optional bool, allow ping scheduling during test
    """
    try:
        if request.remote_addr not in {"127.0.0.1", "::1"}:
            return jsonify({
                "status": "forbidden",
                "error": "/test-chat is available only from localhost"
            }), 403

        payload = request.get_json(silent=True) or {}
        if request.method == "GET":
            payload.update(request.args.to_dict())
        elif request.form:
            payload.update(request.form.to_dict())

        message = str(payload.get("message", "")).strip()
        if not message:
            return jsonify({
                "error": "message is required",
                "example": {
                    "message": "I want amethyst",
                    "phone": "+19990000001",
                    "reset": True
                }
            }), 400

        phone = str(payload.get("phone") or "+19990000001").strip()
        reset = parse_test_chat_bool(payload.get("reset"), default=False)
        include_history = parse_test_chat_bool(payload.get("include_history"), default=True)
        persist_leads = parse_test_chat_bool(payload.get("persist_leads"), default=False)
        persist_pings = parse_test_chat_bool(payload.get("persist_pings"), default=False)

        if reset:
            reset_test_phone_state(phone)

        with test_chat_context(persist_leads=persist_leads, persist_pings=persist_pings) as test_state:
            if message.lower() != "sinku94":
                ensure_static_greeting_for_test_chat(phone)
            handle_combined_message(phone, message)

        history = load_history(phone) if include_history else []
        assistant_reply = "\n\n".join(test_state["outbound_messages"]).strip()

        return jsonify({
            "status": "ok",
            "phone": phone,
            "message": message,
            "reset_applied": reset,
            "assistant_messages": test_state["outbound_messages"],
            "assistant_reply": assistant_reply,
            "history_length": len(history),
            "history": history,
            "logged_leads": test_state["logged_leads"],
            "suppressed_pings": test_state["suppressed_pings"],
            "persist_leads": persist_leads,
            "persist_pings": persist_pings,
            "openai_key_configured": bool(OPENAI_API_KEY and OPENAI_API_KEY != "test-key")
        }), 200
    except Exception as e:
        logger.error(f"/test-chat error: {e}\n{traceback.format_exc()}")
        return jsonify({
            "status": "error",
            "error": str(e)
        }), 500
