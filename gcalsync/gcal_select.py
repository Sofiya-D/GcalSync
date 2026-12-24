#!/usr/bin/env python3
"""OAuth flow (headless) + calendar ID selection. Stores everything in keyring."""
import json
import os
import tempfile
import keyring
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/calendar"]
SERVICE = "gcal-sync"
PORT = 8080


def get_credentials() -> Credentials:
    """Check if valid credentials already exist in keyring."""
    existing = keyring.get_password(SERVICE, "credentials")
    if existing:
        creds = Credentials.from_authorized_user_info(json.loads(existing), SCOPES)
        if creds.valid or (creds.expired and creds.refresh_token):
            return creds
    return None


def run_oauth() -> Credentials:
    """Run the OAuth flow and store the refresh token in keyring."""
    client_id = keyring.get_password(SERVICE, "client_id")
    client_secret = keyring.get_password(SERVICE, "client_secret")

    if not client_id or not client_secret:
        raise SystemExit("Missing client credential. First run gcal_auth.py.")

    cs_dict = {"installed": {
        "client_id": client_id,
        "client_secret": client_secret,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
    }}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(cs_dict, f)
        tmp_path = f.name

    try:
        flow = InstalledAppFlow.from_client_secrets_file(tmp_path, SCOPES)
        flow.consent = "consent"
        flow.access_type = "offline"
        print(f"\nOpen this URL in your web browser (via SSH tunnel) :\n")
        creds = flow.run_local_server(port=PORT, open_browser=False)
    finally:
        os.unlink(tmp_path)

    keyring.set_password(SERVICE, "credentials", creds.to_json())
    print("✓ Refresh token saved in keyring")
    return creds


def select_calendar(creds: Credentials) -> None:
    """List calendars, let user pick one, store the ID in keyring."""
    service = build("calendar", "v3", credentials=creds)
    calendars = service.calendarList().list().execute()["items"]

    print("\nAvailable calendars :")
    for i, cal in enumerate(calendars, 1):
        print(f"  {i}. {cal['summary']}  ({cal['id']})")

    choice = input("\nTargeted calendar's number : ").strip()
    try:
        cal = calendars[int(choice) - 1]
    except (ValueError, IndexError):
        raise SystemExit("Invalid selection.")

    keyring.set_password(SERVICE, "calendar_id", cal["id"])
    print(f"✓ Calendar '{cal['summary']}' ({cal['id']}) saved in keyring.")


def main():
    import sys
    args = sys.argv[1:]

    # --reauth : delete credentials and re-launch OAuth
    if "--reauth" in args:
        keyring.delete_password(SERVICE, "credentials")
        keyring.delete_password(SERVICE, "calendar_id")
        print("✓ Credentials and calendar removed from keyring.")
        creds = run_oauth()
        select_calendar(creds)
        return

    # --reset : only change calendar
    creds = get_credentials()
    if creds:
        print("✓ Credentials already in keyring.")
    else:
        creds = run_oauth()

    existing_cal = keyring.get_password(SERVICE, "calendar_id")
    if existing_cal and "--reset" not in args:
        print(f"✓ Calendar already configured : {existing_cal}")
        print("  (--reset to change calendar, --reauth to change account)")
        return

    select_calendar(creds)


if __name__ == "__main__":
    main()
