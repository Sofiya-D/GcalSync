#!/usr/bin/env python3
"""Sync easy@work .ics → Google Calendar (wipe + reimport)."""
import json
import keyring
from pathlib import Path
from icalendar import Calendar
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from config import get_ics_path

SCOPES = ["https://www.googleapis.com/auth/calendar"]
SERVICE = "gcal-sync"


def get_service():
    raw = keyring.get_password(SERVICE, "credentials")
    if not raw:
        raise SystemExit("No credentials in keyring. Run gcal_agenda_select.py first.")

    creds = Credentials.from_authorized_user_info(json.loads(raw), SCOPES)
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            keyring.set_password(SERVICE, "credentials", creds.to_json())
        else:
            raise SystemExit("Credentials expired without refresh token. Re-run gcal_select.py.")
    return build("calendar", "v3", credentials=creds)


def wipe_calendar(service, calendar_id: str) -> int:
    count = 0
    page_token = None
    while True:
        resp = service.events().list(
            calendarId=calendar_id,
            maxResults=250,
            pageToken=page_token,
            singleEvents=True,
        ).execute()
        for event in resp.get("items", []):
            service.events().delete(calendarId=calendar_id, eventId=event["id"]).execute()
            count += 1
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return count


def import_ics(service, calendar_id: str, ics_path: Path) -> int:
    if not ics_path.exists():
        raise SystemExit(f"ICS file not found: {ics_path}")

    cal = Calendar.from_ical(ics_path.read_bytes())
    batch = service.new_batch_http_request()
    count = 0
    for component in cal.walk("VEVENT"):
        dtstart = component["DTSTART"].dt
        dtend = component["DTEND"].dt
        event_body = {
            "summary": str(component.get("SUMMARY", "")),
            "start": {
                "dateTime": dtstart.isoformat()
                if hasattr(dtstart, "hour")
                else {"date": dtstart.isoformat()}
            },
            "end": {
                "dateTime": dtend.isoformat()
                if hasattr(dtend, "hour")
                else {"date": dtend.isoformat()}
            },
        }
        if component.get("LOCATION"):
            event_body["location"] = str(component["LOCATION"])
        if component.get("DESCRIPTION"):
            event_body["description"] = str(component["DESCRIPTION"])
        batch.add(
            service.events().insert(calendarId=calendar_id, body=event_body, sendUpdates="none")
        )
        count += 1
    batch.execute()
    return count


def main():
    calendar_id = keyring.get_password(SERVICE, "calendar_id")
    if not calendar_id:
        raise SystemExit("No calendar_id in keyring. Run gcal_agenda_select.py first.")

    ics_path = get_ics_path()
    service = get_service()

    deleted = wipe_calendar(service, calendar_id)
    added = import_ics(service, calendar_id, ics_path)
    print(f"✓ Google Calendar sync: {deleted} deleted, {added} added.")


if __name__ == "__main__":
    main()
