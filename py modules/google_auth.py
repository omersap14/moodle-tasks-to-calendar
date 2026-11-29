"""Google sign-in and the Calendar API service. Run this file directly to sign in."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import Resource, build

log = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/calendar"]
PROJECT_DIR = Path(__file__).resolve().parents[1]  # the project root, one level above this folder
TOKEN_FILE = PROJECT_DIR / "token.json"
CREDENTIALS_FILE = PROJECT_DIR / "credentials.json"


class GoogleSignInError(RuntimeError):
    """No usable Google sign-in."""


def _save_token(creds: Credentials) -> None:
    """Write token.json safely: a stopped run can't leave it half-written."""
    temp = TOKEN_FILE.with_suffix(".tmp")
    temp.write_text(creds.to_json(), encoding="utf-8")
    os.replace(temp, TOKEN_FILE)


def get_calendar_service(interactive: bool = True) -> Resource:
    """Return a Calendar API service.

    Uses token.json, refreshing it if needed. Opens a browser sign-in only when
    interactive is True; background runs raise GoogleSignInError instead.
    """
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if creds and not creds.valid and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _save_token(creds)
        except RefreshError:
            log.warning("Saved Google sign-in can no longer be refreshed")
            creds = None

    if not creds or not creds.valid:
        if not interactive:
            raise GoogleSignInError(
                "Google sign-in expired: run scripts\\setup.bat to sign in again"
            )
        if not CREDENTIALS_FILE.exists():
            raise GoogleSignInError(f"{CREDENTIALS_FILE} not found: see README, Google setup")
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
        creds = flow.run_local_server(port=0)
        _save_token(creds)

    return build("calendar", "v3", credentials=creds)


if __name__ == "__main__":
    get_calendar_service(interactive=True)
    print("Signed in to Google. token.json is saved.")
