from bot_core import *

# Dashboard state colors
DASHBOARD_STATE_COLORS = {
    "Fresh": "#3182CE", "Qualified": "#38A169", "Proposal Pending": "#DD6B20",
    "Open": "#805AD5", "Checkout Fresh": "#00B5D8", "Manual Review": "#D69E2E",
    "Disqualified": "#E53E3E", "Astro Session": "#9F7AEA", "Closed": "#1A202C",
}

def dashboard_determine_state(lead_data):
    qual = lead_data.get("lead_data", {}).get("Qualification Decision", "")
    if "Closed" in qual: return "Closed"
    if "Disqualified" in qual: return "Disqualified"
    elif "Astro Session" in qual: return "Astro Session"
    elif "Manual Review" in qual or "Custom Design" in qual: return "Manual Review"
    elif "Qualified" in qual: return "Qualified"
    return "Fresh"

def dashboard_format_lead(lead_record, index):
    ld = lead_record.get("lead_data", {})
    ts = lead_record.get("timestamp", "")
    phone = lead_record.get("phone", ld.get("Customer Phone", "Unknown"))
    ticket_id = ld.get("Unique Ticket ID", "")
    lead_id = ticket_id if ticket_id else f"CHQ-{index:06d}"
    try:
        dt_obj = datetime.datetime.fromisoformat(ts.replace('Z', '+00:00'))
        created_at = dt_obj.strftime("%B %d, %Y, %I:%M %p")
        created_iso = dt_obj.isoformat()
    except: created_at, created_iso = ts, ts
    name = ld.get("Customer Name", "") or ld.get("Possible Customer Name", "") or "—"
    if name in ["Not provided", "Unknown"]: name = "—"
    state = dashboard_determine_state(lead_record)
    return {
        "lead_id": lead_id, "created_at": created_at, "created_iso": created_iso,
        "phone": phone, "name": name, "state": state,
        "state_color": DASHBOARD_STATE_COLORS.get(state, "#718096"),
        "gemstone": ld.get("Gemstone Type", ld.get("Gemstone Name", "—")),
        "budget": ld.get("Budget", ld.get("Budget (INR)", "—")),
        "purpose": ld.get("Purpose", "—"),
        "team": ld.get("Sales Team Name", ld.get("Assigned Sales Team", "—")),
        "country": ld.get("User Phone Country", "—"),
        "currency": ld.get("User Currency", "INR"),
        "qualification_decision": ld.get("Qualification Decision", "—"),
        "disqualification_reason": ld.get("Disqualification Reason", ""),
    }

def parse_leads_jsonl(filepath):
    """Load leads - from Supabase if available, else from JSONL file"""
    if supabase:
        try:
            # Determine lead_type from filepath
            if "disqualified" in filepath:
                lead_type = "disqualified"
            else:
                lead_type = "qualified"
            result = supabase.table("leads").select("*").eq("lead_type", lead_type).order("timestamp", desc=True).execute()
            records = []
            for row in (result.data or []):
                lead_data = row.get("lead_data", {})
                if isinstance(lead_data, str):
                    lead_data = json.loads(lead_data)
                records.append({
                    "timestamp": row.get("timestamp", ""),
                    "phone": row.get("phone", ""),
                    "lead_data": lead_data
                })
            return records
        except Exception as e:
            logger.error(f"Supabase parse_leads error: {e}")
            # Fallback to file
    records = []
    if not os.path.exists(filepath): return records
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line: continue
            try: records.append(json.loads(line))
            except: pass
    return records

ALLOWED_LEAD_STATUSES = [
    "Fresh",
    "Qualified", 
    "Astro Session",
    "Manual Review",
    "Proposal Pending",
    "Open",
    "Checkout Fresh",
    "Closed",
    "Disqualified"
]

def _apply_status_to_lead_data(lead_data, new_status):
    """Helper to apply a new status to lead_data dict"""
    if new_status == "Disqualified":
        lead_data["Qualification Decision"] = "Disqualified - Manual"
        lead_data["Disqualification Reason"] = "Manually set via dashboard"
    elif new_status == "Qualified":
        lead_data["Qualification Decision"] = "Qualified"
        lead_data.pop("Disqualification Reason", None)
    elif new_status == "Astro Session":
        lead_data["Qualification Decision"] = "Astro Session"
    elif new_status == "Manual Review":
        lead_data["Qualification Decision"] = "Manual Review"
    elif new_status == "Fresh":
        lead_data["Qualification Decision"] = ""
    elif new_status == "Closed":
        lead_data["Qualification Decision"] = "Closed"
        lead_data["Closed At"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    else:
        lead_data["Qualification Decision"] = new_status
    lead_data["Status Updated At"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    lead_data["Status Updated By"] = "Dashboard"
    return lead_data


def update_lead_in_jsonl(filepath, lead_id, new_status):
    """Update a lead's status. Uses Supabase if available, else JSONL file."""
    if supabase:
        try:
            # Find lead by ticket ID in Supabase
            all_leads = supabase.table("leads").select("*").execute()
            for row in (all_leads.data or []):
                ld = row.get("lead_data", {})
                if isinstance(ld, str):
                    ld = json.loads(ld)
                ticket_id = ld.get("Unique Ticket ID", "")
                if ticket_id == lead_id:
                    ld = _apply_status_to_lead_data(ld, new_status)
                    new_type = "disqualified" if "Disqualified" in ld.get("Qualification Decision", "") else "qualified"
                    supabase.table("leads").update({
                        "lead_data": ld,
                        "lead_type": new_type
                    }).eq("id", row["id"]).execute()
                    return True, {"timestamp": row["timestamp"], "phone": row["phone"], "lead_data": ld}
            return False, None
        except Exception as e:
            logger.error(f"Supabase update_lead error: {e}")
            return False, None

    # Fallback to file
    if not os.path.exists(filepath):
        return False, None
    records = []
    found_record = None
    with open(filepath, 'r', encoding='utf-8') as f:
        for idx, line in enumerate(f):
            line = line.strip()
            if not line: continue
            try:
                record = json.loads(line)
                ticket_id = record.get("lead_data", {}).get("Unique Ticket ID", "")
                formatted_id = ticket_id if ticket_id else f"CHQ-{idx+1:06d}"
                if formatted_id == lead_id:
                    record["lead_data"] = _apply_status_to_lead_data(record["lead_data"], new_status)
                    found_record = record
                records.append(record)
            except json.JSONDecodeError:
                continue
    if found_record:
        with open(filepath, 'w', encoding='utf-8') as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return True, found_record
    return False, None


def move_lead_between_files(source_file, dest_file, lead_id, new_status):
    """Move a lead between qualified/disqualified. Uses Supabase if available."""
    if supabase:
        # In Supabase, just update lead_type and status - no file moving needed
        return update_lead_in_jsonl(source_file, lead_id, new_status)

    # Fallback to file-based move
    if not os.path.exists(source_file):
        return False, None
    records = []
    found_record = None
    with open(source_file, 'r', encoding='utf-8') as f:
        for idx, line in enumerate(f):
            line = line.strip()
            if not line: continue
            try:
                record = json.loads(line)
                ticket_id = record.get("lead_data", {}).get("Unique Ticket ID", "")
                formatted_id = ticket_id if ticket_id else f"CHQ-{idx+1:06d}"
                if formatted_id == lead_id:
                    record["lead_data"] = _apply_status_to_lead_data(record["lead_data"], new_status)
                    found_record = record
                else:
                    records.append(record)
            except json.JSONDecodeError:
                continue
    if found_record:
        with open(source_file, 'w', encoding='utf-8') as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        with open(dest_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(found_record, ensure_ascii=False) + "\n")
        return True, found_record
    return False, None
