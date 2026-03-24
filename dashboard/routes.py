import mimetypes

from flask import render_template

from extensions import app
from bot_core import *
from state.runtime import _delete_mute_flag, _write_mute_flag
from dashboard.helpers import (
    ALLOWED_LEAD_STATUSES,
    dashboard_determine_state,
    dashboard_format_lead,
    move_lead_between_files,
    parse_leads_jsonl,
    update_lead_in_jsonl,
)
from dashboard.history import fetch_all_conversation_rows, fetch_conversation_history
from dashboard.log_reader import collect_log_sections
from dashboard.media import list_saved_images

@app.route('/')
def serve_dashboard_root():
    return render_template('dashboard.html')

@app.route('/dashboard')
def serve_dashboard():
    return render_template('dashboard.html')

@app.route('/leads-viewer')
def serve_leads_viewer():
    """Serve the leads viewer dashboard for viewing qualified and disqualified leads"""
    return render_template('leads_viewer.html')


@app.route('/logs')
def serve_logs():
    log_sections = collect_log_sections()
    return render_template(
        'logs.html',
        log_sections=log_sections,
        log_count=len(log_sections),
        text_log_count=sum(1 for section in log_sections if section["is_text"]),
        image_count=len(list_saved_images(IMAGES_DIR)),
        generated_at=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )


@app.route('/image')
@app.route('/images')
def serve_images_gallery():
    phone_query = request.args.get('phone', '').strip()
    images = list_saved_images(IMAGES_DIR, phone_query=phone_query)
    return render_template(
        'images.html',
        images=images,
        image_count=len(images),
        phone_query=phone_query,
        images_dir=IMAGES_DIR,
    )

@app.route('/images/<filename>')
def serve_image(filename):
    """Serve customer images from the images directory"""
    try:
        filepath = os.path.join(IMAGES_DIR, filename)
        if os.path.exists(filepath):
            mimetype = mimetypes.guess_type(filepath)[0] or 'application/octet-stream'
            return send_file(filepath, mimetype=mimetype)
        else:
            return "Image not found", 404
    except Exception as e:
        logger.error(f"Error serving image {filename}: {e}")
        return "Error loading image", 500

@app.route('/api/leads')
def api_get_leads():
    state_filter = request.args.get('state', None)
    team_filter = request.args.get('team', None)
    search = request.args.get('search', '').lower()
    sort_order = request.args.get('order', 'desc')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 15))
    include_dq = request.args.get('include_disqualified', 'false').lower() == 'true'
    
    leads = parse_leads_jsonl(LEAD_LOG)
    if include_dq: leads.extend(parse_leads_jsonl(DISQUALIFIED_LEAD_LOG))
    
    formatted = [dashboard_format_lead(l, i) for i, l in enumerate(leads, 1)]
    if state_filter:
        formatted = [l for l in formatted if l['state'] == state_filter]
    else:
        formatted = [l for l in formatted if l['state'] != 'Closed']
    if team_filter and team_filter != 'all-teams': formatted = [l for l in formatted if team_filter in l.get('team', '')]
    if search: formatted = [l for l in formatted if search in l['phone'].lower() or search in l['name'].lower() or search in l['lead_id'].lower() or search in l.get('gemstone', '').lower()]
    formatted.sort(key=lambda x: x.get('created_iso', ''), reverse=(sort_order == 'desc'))
    
    total = len(formatted)
    start, end = (page - 1) * per_page, page * per_page
    return jsonify({"leads": formatted[start:end], "total": total, "page": page, "per_page": per_page, "total_pages": (total + per_page - 1) // per_page})

@app.route('/api/stats')
def api_get_stats():
    leads = parse_leads_jsonl(LEAD_LOG)
    dq = parse_leads_jsonl(DISQUALIFIED_LEAD_LOG)
    state_counts = {}
    for l in leads:
        s = dashboard_determine_state(l)
        state_counts[s] = state_counts.get(s, 0) + 1
    state_counts["Disqualified"] = len(dq)
    today = datetime.date.today()
    today_count = sum(1 for l in leads if l.get("timestamp", "")[:10] == str(today))
    return jsonify({"total_qualified": len(leads), "total_disqualified": len(dq), "today_leads": today_count, "by_state": state_counts})

@app.route('/api/lead/raw/<phone>')
def api_get_raw_lead(phone):
    """Get raw JSON data for a specific lead by phone number"""
    phone_clean = phone.strip().lstrip('+')
    
    # Search in qualified leads
    leads = parse_leads_jsonl(LEAD_LOG)
    for lead in leads:
        lead_phone = str(lead.get("phone", lead.get("lead_data", {}).get("Customer Phone", ""))).strip().lstrip('+')
        if lead_phone == phone_clean or lead.get("Customer Phone", "").strip().lstrip('+') == phone_clean:
            return jsonify({"lead": lead, "type": "qualified"})
    
    # Search in disqualified leads
    dq_leads = parse_leads_jsonl(DISQUALIFIED_LEAD_LOG)
    for lead in dq_leads:
        lead_phone = str(lead.get("phone", lead.get("lead_data", {}).get("Customer Phone", ""))).strip().lstrip('+')
        if lead_phone == phone_clean or lead.get("Customer Phone", "").strip().lstrip('+') == phone_clean:
            return jsonify({"lead": lead, "type": "disqualified"})
    
    return jsonify({"error": "Lead not found"}), 404

@app.route('/api/chat/by-lead/<lead_id>')
def api_get_chat_by_lead(lead_id):
    leads = parse_leads_jsonl(LEAD_LOG) + parse_leads_jsonl(DISQUALIFIED_LEAD_LOG)
    phone, lead_info = None, None
    for i, l in enumerate(leads, 1):
        f = dashboard_format_lead(l, i)
        if f['lead_id'] == lead_id:
            phone, lead_info = f['phone'], f
            break
    if not phone: return jsonify({"error": "Lead not found"}), 404

    try:
        phone_clean = str(phone).strip()
        messages, resolved_phone, _ = fetch_conversation_history(phone_clean)

        formatted = []
        for msg in messages:
            role, content = msg.get("role", "user"), msg.get("content", "")
            msg_type = "image" if content.startswith("[Image") else "document" if content.startswith("[Document") else "text"
            formatted_msg = {
                "role": role,
                "content": content,
                "type": msg_type,
                "is_customer": role == "user",
                "timestamp": msg.get("timestamp", ""),
            }
            if "image_base64" in msg:
                formatted_msg["image_base64"] = msg["image_base64"]
            formatted.append(formatted_msg)
        return jsonify({"messages": formatted, "phone": resolved_phone or phone_clean, "lead": lead_info, "total_messages": len(formatted)})
    except Exception as e:
        return jsonify({"error": str(e), "messages": [], "lead": lead_info}), 500

@app.route('/api/chat/mute/<phone>', methods=['POST'])
def api_mute_chat(phone):
    """Mute a chat - bot will stop responding (manual takeover)"""
    phone_clean = phone.strip().lstrip('+')
    mute_data = {
        "muted_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "reason": "Manual takeover from dashboard"
    }
    # In-memory (this worker) + file (all workers)
    muted_chats[phone_clean] = mute_data
    _write_mute_flag(phone_clean, mute_data["muted_at"], mute_data["reason"])

    # Persist to Supabase
    if supabase:
        try:
            supabase.table("muted_chats").upsert({
                "phone": phone_clean,
                "muted_at": mute_data["muted_at"],
                "reason": mute_data["reason"]
            }, on_conflict="phone").execute()
        except Exception as e:
            logger.error(f"Error saving mute to Supabase: {e}")

    logger.info(f"🔇 Chat MUTED for {phone_clean} via dashboard")
    return jsonify({"success": True, "phone": phone_clean, "muted": True})

@app.route('/api/chat/unmute/<phone>', methods=['POST'])
def api_unmute_chat(phone):
    """Unmute a chat - bot will resume responding"""
    phone_clean = phone.strip().lstrip('+')
    # In-memory (this worker) + file (all workers)
    muted_chats.pop(phone_clean, None)
    _delete_mute_flag(phone_clean)

    # Remove from Supabase
    if supabase:
        try:
            supabase.table("muted_chats").delete().eq("phone", phone_clean).execute()
        except Exception as e:
            logger.error(f"Error removing mute from Supabase: {e}")

    logger.info(f"🔊 Chat UNMUTED for {phone_clean} via dashboard")
    return jsonify({"success": True, "phone": phone_clean, "muted": False})

@app.route('/api/chat/mute-status/<phone>')
def api_mute_status(phone):
    """Get mute status for a chat"""
    phone_clean = phone.strip().lstrip('+')
    is_muted = phone_clean in muted_chats
    return jsonify({"phone": phone_clean, "muted": is_muted, "details": muted_chats.get(phone_clean)})

# ============================================================================
# LEAD STATUS MANAGEMENT API
# ============================================================================


@app.route('/api/lead/update-status', methods=['POST'])
def api_update_lead_status():
    """Update lead status manually from dashboard"""
    try:
        data = request.json
        lead_id = data.get('lead_id', '').strip()
        new_status = data.get('status', '').strip()
        
        if not lead_id or not new_status:
            return jsonify({"error": "lead_id and status required"}), 400
        
        if new_status not in ALLOWED_LEAD_STATUSES:
            return jsonify({"error": f"Invalid status. Allowed: {ALLOWED_LEAD_STATUSES}"}), 400
        
        # First, find where this lead currently exists
        found_in_qualified, _ = False, None
        found_in_disqualified, _ = False, None
        
        # Check qualified leads
        for idx, record in enumerate(parse_leads_jsonl(LEAD_LOG)):
            ticket_id = record.get("lead_data", {}).get("Unique Ticket ID", "")
            formatted_id = ticket_id if ticket_id else f"CHQ-{idx+1:06d}"
            if formatted_id == lead_id:
                found_in_qualified = True
                break
        
        # Check disqualified leads
        for idx, record in enumerate(parse_leads_jsonl(DISQUALIFIED_LEAD_LOG)):
            ticket_id = record.get("lead_data", {}).get("Unique Ticket ID", "")
            formatted_id = ticket_id if ticket_id else f"CHQ-{idx+1:06d}"
            if formatted_id == lead_id:
                found_in_disqualified = True
                break
        
        if not found_in_qualified and not found_in_disqualified:
            return jsonify({"error": "Lead not found"}), 404
        
        # Determine if we need to move between files
        is_becoming_disqualified = new_status == "Disqualified"
        is_currently_disqualified = found_in_disqualified
        
        if is_becoming_disqualified and not is_currently_disqualified:
            # Move from qualified to disqualified
            success, record = move_lead_between_files(LEAD_LOG, DISQUALIFIED_LEAD_LOG, lead_id, new_status)
        elif not is_becoming_disqualified and is_currently_disqualified:
            # Move from disqualified to qualified
            success, record = move_lead_between_files(DISQUALIFIED_LEAD_LOG, LEAD_LOG, lead_id, new_status)
        else:
            # Update in place
            target_file = DISQUALIFIED_LEAD_LOG if is_currently_disqualified else LEAD_LOG
            success, record = update_lead_in_jsonl(target_file, lead_id, new_status)
        
        if success:
            logger.info(f"✏️ Lead {lead_id} status updated to '{new_status}' via dashboard")
            return jsonify({
                "success": True, 
                "lead_id": lead_id, 
                "new_status": new_status,
                "message": f"Lead status updated to {new_status}"
            })
        else:
            return jsonify({"error": "Failed to update lead"}), 500
            
    except Exception as e:
        logger.error(f"❌ Update lead status error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/lead/statuses')
def api_get_lead_statuses():
    """Get list of allowed lead statuses"""
    return jsonify({"statuses": ALLOWED_LEAD_STATUSES})

@app.route('/api/chat/send', methods=['POST'])
def api_send_message():
    """Send a message from dashboard"""
    try:
        data = request.json
        phone = data.get('phone', '').strip().lstrip('+')
        message = data.get('message', '').strip()
        
        if not phone or not message:
            return jsonify({"error": "Phone and message required"}), 400
        
        # Send the message via WhatsApp
        send_whatsapp_text(phone, message)
        
        # Add to conversation history as assistant message
        history = load_history(phone)
        history.append({"role": "assistant", "content": f"[DASHBOARD] {message}"})
        save_history(phone, history)
        
        logger.info(f"📤 Dashboard sent message to {phone}: {message[:50]}...")
        return jsonify({"success": True, "phone": phone, "message": message})
    except Exception as e:
        logger.error(f"❌ Dashboard send error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/muted-chats')
def api_get_muted_chats():
    """Get all currently muted chats"""
    return jsonify({"muted_chats": muted_chats, "count": len(muted_chats)})

@app.route('/api/live-chats')
def api_get_live_chats():
    """Get only LIVE leads - excludes Closed and Disqualified"""
    search = request.args.get('search', '').lower()
    sort_order = request.args.get('order', 'desc')
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    muted_only = request.args.get('muted_only', 'false').lower() == 'true'
    
    try:
        history_rows = fetch_all_conversation_rows()

        # Pre-load leads once (not per-row)
        all_qualified = parse_leads_jsonl(LEAD_LOG)
        all_disqualified = parse_leads_jsonl(DISQUALIFIED_LEAD_LOG)

        chats = []
        for hr in history_rows:
            phone = hr["phone"]
            if not phone:
                continue

            phone_clean = phone.lstrip('+')
            last_msg_time_val = hr["last_message_time"]
            history = hr["history"]

            msg_count = len(history)
            if msg_count == 0:
                continue

            last_customer_msg = ""
            last_bot_msg = ""
            for m in reversed(history):
                if m.get("role") == "user" and not last_customer_msg:
                    last_customer_msg = m.get("content", "")[:100]
                elif m.get("role") == "assistant" and not last_bot_msg:
                    last_bot_msg = m.get("content", "")[:100]
                if last_customer_msg and last_bot_msg:
                    break

            is_muted = phone_clean in muted_chats

            has_lead = False
            lead_id = None
            lead_status = None

            for l in all_qualified:
                lead_phone = str(l.get("phone", l.get("lead_data", {}).get("Customer Phone", ""))).strip().lstrip('+')
                if lead_phone == phone_clean:
                    has_lead = True
                    lead_id = l.get("lead_data", {}).get("Unique Ticket ID", "")
                    lead_status = dashboard_determine_state(l)
                    break

            if not has_lead:
                for l in all_disqualified:
                    lead_phone = str(l.get("phone", l.get("lead_data", {}).get("Customer Phone", ""))).strip().lstrip('+')
                    if lead_phone == phone_clean:
                        has_lead = True
                        lead_id = l.get("lead_data", {}).get("Unique Ticket ID", "")
                        lead_status = "Disqualified"
                        break

            chat_data = {
                "phone": phone,
                "phone_clean": phone_clean,
                "name": get_display_name(phone_clean),
                "last_message_time": last_msg_time_val,
                "message_count": msg_count,
                "last_customer_msg": last_customer_msg,
                "last_bot_msg": last_bot_msg,
                "is_muted": is_muted,
                "mute_details": muted_chats.get(phone_clean),
                "has_lead": has_lead,
                "lead_id": lead_id,
                "lead_status": lead_status,
            }

            if muted_only and not is_muted:
                continue
            if search and search not in phone.lower() and search not in last_customer_msg.lower() and search not in chat_data["name"].lower():
                continue

            if lead_status == "Closed":
                continue

            chats.append(chat_data)
        
        # Sort by last message time
        def sort_key(c):
            t = c.get("last_message_time", "")
            try:
                return datetime.datetime.fromisoformat(t.replace('Z', '+00:00'))
            except:
                return datetime.datetime.min
        
        chats.sort(key=sort_key, reverse=(sort_order == 'desc'))
        
        total = len(chats)
        start, end = (page - 1) * per_page, page * per_page
        
        return jsonify({
            "chats": chats[start:end],
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page if total > 0 else 0,
            "muted_count": sum(1 for c in chats if c["is_muted"])
        })
    except Exception as e:
        logger.error(f"❌ Live chats API error: {e}")
        return jsonify({"error": str(e), "chats": []}), 500

@app.route('/api/chat/by-phone/<phone>')
def api_get_chat_by_phone(phone):
    """Get chat history directly by phone number (for live chats without lead)"""
    try:
        phone_clean = phone.strip().lstrip('+')
        messages, resolved_phone, _ = fetch_conversation_history(phone_clean)

        formatted = []
        for msg in messages:
            role, content = msg.get("role", "user"), msg.get("content", "")
            msg_type = "image" if content.startswith("[Image") else "document" if content.startswith("[Document") else "text"
            formatted_msg = {
                "role": role,
                "content": content,
                "type": msg_type,
                "is_customer": role == "user",
                "timestamp": msg.get("timestamp", ""),
            }
            if "image_base64" in msg:
                formatted_msg["image_base64"] = msg["image_base64"]
            formatted.append(formatted_msg)

        is_muted = phone_clean in muted_chats

        return jsonify({
            "messages": formatted,
            "phone": resolved_phone or phone_clean,
            "total_messages": len(formatted),
            "is_muted": is_muted,
            "mute_details": muted_chats.get(phone_clean)
        })
    except Exception as e:
        return jsonify({"error": str(e), "messages": []}), 500

# ============================================================================
# END DASHBOARD CODE
# ============================================================================

# ============================================================================


