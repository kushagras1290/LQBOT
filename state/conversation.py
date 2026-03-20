conversation_state_db = {}  # {phone: {last_activity, stage, follow_up_scheduled, data}}

FOLLOW_UP_STAGES = {
    "viewed_product": {"wait_hours": 24, "message": "Hi! Just checking - are you still interested in the {gemstone} we discussed?"},
    "got_quote": {"wait_hours": 72, "message": "Hello! I wanted to follow up on the {gemstone} quote I sent you. Any questions I can help with?"},
    "interested_but_busy": {"wait_hours": 168, "message": "Hi! Hope you're doing well. Just wanted to check if you're still looking for {gemstone}?"},
    "asked_budget_no_answer": {"wait_hours": 48, "message": "Hi! I was helping you find {gemstone}. Do you have a budget range in mind so I can suggest options?"},
}
