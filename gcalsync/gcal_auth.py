# /home/sofyo/EasyAtCal/gcal_auth.py
import json, os, tempfile, keyring
from getpass import getpass
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/calendar"]
SERVICE = "gcal-sync"

def main():
    # --- Check for existing credentials ---
    existing = keyring.get_password(SERVICE, "credentials")
    if existing:
        creds = Credentials.from_authorized_user_info(json.loads(existing), SCOPES)
        if creds.valid or (creds.expired and creds.refresh_token):
            print("✓ Credentials already in keyring. Nothing to do.")
            return

    # --- Interactive rompt ---
    client_id = input("Client ID : ").strip()
    client_secret = getpass("Client Secret : ").strip()  # masked

    if not client_id or not client_secret:
        raise SystemExit("Client ID and Secret required.")

    # --- Save credentials in keyring ---
    keyring.set_password(SERVICE, "client_id", client_id)
    keyring.set_password(SERVICE, "client_secret", client_secret)
    print("✓ Client ID + Secret saved in keyring.")

if __name__ == "__main__":
    main()
