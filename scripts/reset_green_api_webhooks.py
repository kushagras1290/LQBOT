#!/usr/bin/env python3
"""Reset Green API webhook delivery state and drain queued notifications.

Run this ONCE after deploying a fix to clear any accumulated backoff
that Green API built up from previous slow/failed responses.

Usage:
    python scripts/reset_green_api_webhooks.py

Requires env vars:  GREEN_API_ID_INSTANCE, GREEN_API_TOKEN_INSTANCE
Or pass directly:   python scripts/reset_green_api_webhooks.py --instance ID --token TOKEN
"""

from __future__ import annotations

import argparse
import os
import sys
import time

import requests

def main() -> int:
    parser = argparse.ArgumentParser(description="Reset Green API webhook state")
    parser.add_argument("--instance", default=os.getenv("GREEN_API_ID_INSTANCE"))
    parser.add_argument("--token", default=os.getenv("GREEN_API_TOKEN_INSTANCE"))
    parser.add_argument("--webhook-url", default=None,
                        help="Re-register this webhook URL (optional — reads current if omitted)")
    args = parser.parse_args()

    if not args.instance or not args.token:
        print("ERROR: Set GREEN_API_ID_INSTANCE and GREEN_API_TOKEN_INSTANCE env vars", file=sys.stderr)
        return 1

    base = f"https://api.green-api.com/waInstance{args.instance}"
    token = args.token

    # --- Step 1: Get current settings ---
    print("\n[1/4] Reading current Green API settings...")
    resp = requests.get(f"{base}/getSettings/{token}", timeout=15)
    if resp.status_code != 200:
        print(f"  FAILED: {resp.status_code} {resp.text[:200]}")
        return 1

    settings = resp.json()
    current_url = settings.get("webhookUrl", "")
    print(f"  Current webhook URL: {current_url}")
    print(f"  webhookUrlToken:     {settings.get('webhookUrlToken', '(none)')}")
    print(f"  delaySendMessages:   {settings.get('delaySendMessagesMilliseconds', '(not set)')}")
    print(f"  incomingWebhook:     {settings.get('incomingWebhook', '(not set)')}")
    print(f"  outgoingWebhook:     {settings.get('outgoingWebhook', '(not set)')}")

    # --- Step 2: Drain queued notifications ---
    print("\n[2/4] Draining queued notifications...")
    drained = 0
    while True:
        resp = requests.get(f"{base}/receiveNotification/{token}", timeout=15)
        if resp.status_code != 200:
            print(f"  Error reading notification: {resp.status_code}")
            break
        data = resp.json()
        if data is None:
            print(f"  Queue empty — drained {drained} notifications")
            break
        receipt_id = data.get("receiptId")
        if receipt_id:
            requests.delete(f"{base}/deleteNotification/{token}/{receipt_id}", timeout=10)
            drained += 1
            if drained % 10 == 0:
                print(f"  Drained {drained} notifications...")

    # --- Step 3: Re-register webhook URL (resets delivery state) ---
    webhook_url = args.webhook_url or current_url
    if not webhook_url:
        print("\n[3/4] SKIPPED — no webhook URL to re-register")
    else:
        print(f"\n[3/4] Re-registering webhook URL: {webhook_url}")
        payload = {
            "webhookUrl": webhook_url,
            "incomingWebhook": "yes",
            "outgoingWebhook": "no",
            "outgoingAPIMessageWebhook": "no",
            "outgoingMessageWebhook": "no",
            "stateInstanceChangedWebhook": "no",
            "deviceInfoWebhook": "no",
            "statusInstanceChangedWebhook": "yes",
            "delaySendMessagesMilliseconds": 1000,
        }
        resp = requests.post(f"{base}/setSettings/{token}", json=payload, timeout=15)
        if resp.status_code == 200:
            print(f"  OK: {resp.json()}")
        else:
            print(f"  FAILED: {resp.status_code} {resp.text[:200]}")

    # --- Step 4: Verify ---
    print("\n[4/4] Verifying updated settings...")
    time.sleep(2)
    resp = requests.get(f"{base}/getSettings/{token}", timeout=15)
    if resp.status_code == 200:
        new_settings = resp.json()
        print(f"  webhookUrl:          {new_settings.get('webhookUrl', '')}")
        print(f"  incomingWebhook:     {new_settings.get('incomingWebhook', '')}")
        print(f"  delaySendMessages:   {new_settings.get('delaySendMessagesMilliseconds', '')}")
    else:
        print(f"  Could not verify: {resp.status_code}")

    print("\nDone. Green API webhook state has been reset.")
    print("Deploy the updated code and monitor webhook timestamps for improvement.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
