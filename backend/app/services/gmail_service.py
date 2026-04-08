"""
Gmail OAuth 2.0 integration: create drafts, update drafts, send emails.
"""

import base64
import json
import os
from datetime import date, timedelta
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from urllib.parse import urlencode

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

from app.config import settings
from app.models import Placement, AgencySettings

TOKEN_PATH = settings.tokens_dir / "gmail_token.json"
CLIENT_SECRET_PATH = settings.tokens_dir / "gmail_client_secret.json"

SCOPES = [
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/gmail.send",
]

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


# ── Token persistence ────────────────────────────────────────────────────────

def _save_token(creds: Credentials):
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(TOKEN_PATH, "w") as f:
        f.write(creds.to_json())


def _load_credentials() -> Credentials | None:
    if not TOKEN_PATH.exists():
        return None
    try:
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            _save_token(creds)
        return creds
    except Exception:
        return None


def is_connected() -> bool:
    creds = _load_credentials()
    return creds is not None and creds.valid


def get_connected_email() -> str:
    """Return the email address of the connected Gmail account."""
    try:
        creds = _load_credentials()
        if not creds:
            return "Not connected"
        service = build("gmail", "v1", credentials=creds)
        profile = service.users().getProfile(userId="me").execute()
        return profile.get("emailAddress", "Connected")
    except Exception:
        return "Connected"


# ── OAuth flow ───────────────────────────────────────────────────────────────

def _get_client_config() -> dict:
    """Build OAuth client config from env or client_secret JSON file."""
    if CLIENT_SECRET_PATH.exists():
        with open(CLIENT_SECRET_PATH) as f:
            return json.load(f)

    # Build config from .env values
    return {
        "web": {
            "client_id": settings.gmail_client_id,
            "client_secret": settings.gmail_client_secret,
            "auth_uri": GOOGLE_AUTH_URL,
            "token_uri": GOOGLE_TOKEN_URL,
            "redirect_uris": [settings.gmail_redirect_uri],
        }
    }


def get_auth_url(state: str = "p2i") -> str:
    config = _get_client_config()
    flow = Flow.from_client_config(config, scopes=SCOPES, state=state)
    flow.redirect_uri = settings.gmail_redirect_uri
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return auth_url


def exchange_code(code: str) -> Credentials:
    config = _get_client_config()
    flow = Flow.from_client_config(config, scopes=SCOPES)
    flow.redirect_uri = settings.gmail_redirect_uri
    flow.fetch_token(code=code)
    creds = flow.credentials
    _save_token(creds)
    return creds


# ── Email helpers ────────────────────────────────────────────────────────────

def _parse_payment_days(terms: str | None) -> int:
    import re
    if not terms:
        return 30
    m = re.search(r"\d+", terms)
    return int(m.group()) if m else 30


def _build_email_body(placement: Placement, agency: AgencySettings) -> tuple[str, str]:
    """Return (subject, body) pre-filled with placement data."""
    payment_days = _parse_payment_days(placement.payment_terms)
    due_date = (date.today() + timedelta(days=payment_days)).strftime("%d %B %Y")

    from decimal import Decimal
    gst_rate = Decimal(str(agency.gst_rate or 0))
    amount_ex = Decimal(str(placement.invoice_amount))
    total = amount_ex + (amount_ex * gst_rate)

    contact = placement.client_contact_name or placement.client_company

    subject = f"Invoice {placement.invoice_number} — Placement of {placement.candidate_name}"

    body = f"""Dear {contact},

Please find attached invoice {placement.invoice_number} for the successful placement of {placement.candidate_name} as {placement.job_title or 'the position'} at {placement.client_company}{f', commencing {placement.start_date.strftime("%d %B %Y")}' if placement.start_date else ''}.

Invoice Details:
  Invoice Number: {placement.invoice_number}
  Amount Due:     ${total:,.2f} (inc. GST)
  Payment Terms:  {placement.payment_terms or 'Net 30'}
  Due Date:       {due_date}

Please use the invoice number as your payment reference.

If you have any questions regarding this invoice, please don't hesitate to contact us.

Kind regards,
{agency.agency_name}
{agency.agency_email or ''}
{agency.agency_phone or ''}
""".strip()

    return subject, body


def _encode_message(msg: MIMEMultipart) -> str:
    raw = msg.as_bytes()
    return base64.urlsafe_b64encode(raw).decode("utf-8")


# ── Draft management ─────────────────────────────────────────────────────────

def create_draft(placement: Placement, agency: AgencySettings, pdf_path: Path) -> dict:
    """
    Create a Gmail draft with the PDF attached.
    Returns dict with draft_id, to, subject, body.
    """
    creds = _load_credentials()
    if not creds or not creds.valid:
        raise RuntimeError("Gmail not connected. Please connect Gmail in Settings.")

    subject, body = _build_email_body(placement, agency)
    to_email = placement.client_contact_email

    msg = MIMEMultipart()
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    # Attach PDF
    with open(pdf_path, "rb") as f:
        pdf_data = f.read()
    attachment = MIMEApplication(pdf_data, _subtype="pdf")
    attachment.add_header(
        "Content-Disposition",
        "attachment",
        filename=f"{placement.invoice_number}.pdf",
    )
    msg.attach(attachment)

    service = build("gmail", "v1", credentials=creds)
    draft_body = {"message": {"raw": _encode_message(msg)}}
    draft = service.users().drafts().create(userId="me", body=draft_body).execute()

    return {
        "draft_id": draft["id"],
        "to": to_email,
        "subject": subject,
        "body": body,
        "attachment_name": f"{placement.invoice_number}.pdf",
    }


def update_draft(draft_id: str, to: str, subject: str, body: str,
                 placement: Placement, pdf_path: Path) -> str:
    """Delete old draft and create a new one with updated content. Returns new draft_id."""
    creds = _load_credentials()
    if not creds or not creds.valid:
        raise RuntimeError("Gmail not connected.")

    service = build("gmail", "v1", credentials=creds)

    # Delete old draft
    try:
        service.users().drafts().delete(userId="me", id=draft_id).execute()
    except Exception:
        pass  # If it doesn't exist, continue

    msg = MIMEMultipart()
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    with open(pdf_path, "rb") as f:
        pdf_data = f.read()
    attachment = MIMEApplication(pdf_data, _subtype="pdf")
    attachment.add_header(
        "Content-Disposition",
        "attachment",
        filename=f"{placement.invoice_number}.pdf",
    )
    msg.attach(attachment)

    draft_body = {"message": {"raw": _encode_message(msg)}}
    new_draft = service.users().drafts().create(userId="me", body=draft_body).execute()
    return new_draft["id"]


def send_draft(draft_id: str) -> str:
    """Send a draft by ID. Returns sent message ID."""
    creds = _load_credentials()
    if not creds or not creds.valid:
        raise RuntimeError("Gmail not connected.")

    service = build("gmail", "v1", credentials=creds)
    result = service.users().drafts().send(userId="me", body={"id": draft_id}).execute()
    return result["id"]
