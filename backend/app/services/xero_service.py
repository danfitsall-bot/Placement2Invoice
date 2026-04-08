"""
Xero OAuth 2.0 integration and invoice creation.
Uses the xero-python SDK.
"""

import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode

import httpx
from xero_python.accounting import AccountingApi, Invoice, Invoices, Contact, LineItem, LineAmountTypes
from xero_python.api_client import ApiClient
from xero_python.api_client.configuration import Configuration
from xero_python.api_client.oauth2 import OAuth2Token

from app.config import settings
from app.models import Placement, AgencySettings

TOKEN_PATH = settings.tokens_dir / "xero_token.json"

XERO_AUTH_URL = "https://login.xero.com/identity/connect/authorize"
XERO_TOKEN_URL = "https://identity.xero.com/connect/token"
XERO_CONNECTIONS_URL = "https://api.xero.com/connections"

SCOPES = "openid profile email accounting.transactions accounting.contacts offline_access"


# ── Token persistence ────────────────────────────────────────────────────────

def _save_token(token_data: dict):
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(TOKEN_PATH, "w") as f:
        json.dump(token_data, f, indent=2)


def _load_token() -> dict | None:
    if not TOKEN_PATH.exists():
        return None
    try:
        with open(TOKEN_PATH) as f:
            return json.load(f)
    except Exception:
        return None


def is_connected() -> bool:
    token = _load_token()
    return bool(token and token.get("access_token"))


# ── OAuth flow ───────────────────────────────────────────────────────────────

def get_auth_url(state: str = "p2i") -> str:
    params = {
        "response_type": "code",
        "client_id": settings.xero_client_id,
        "redirect_uri": settings.xero_redirect_uri,
        "scope": SCOPES,
        "state": state,
    }
    return f"{XERO_AUTH_URL}?{urlencode(params)}"


def exchange_code(code: str) -> dict:
    """Exchange auth code for tokens and save to disk."""
    response = httpx.post(
        XERO_TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.xero_redirect_uri,
        },
        auth=(settings.xero_client_id, settings.xero_client_secret),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=30,
    )
    response.raise_for_status()
    token_data = response.json()

    # Fetch tenant_id
    connections_resp = httpx.get(
        XERO_CONNECTIONS_URL,
        headers={"Authorization": f"Bearer {token_data['access_token']}"},
        timeout=15,
    )
    connections_resp.raise_for_status()
    connections = connections_resp.json()
    if connections:
        token_data["tenant_id"] = connections[0]["tenantId"]
        token_data["tenant_name"] = connections[0].get("tenantName", "")

    _save_token(token_data)
    return token_data


def _refresh_token(token_data: dict) -> dict:
    response = httpx.post(
        XERO_TOKEN_URL,
        data={
            "grant_type": "refresh_token",
            "refresh_token": token_data["refresh_token"],
        },
        auth=(settings.xero_client_id, settings.xero_client_secret),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=30,
    )
    response.raise_for_status()
    new_token = response.json()
    # Preserve tenant info
    new_token["tenant_id"] = token_data.get("tenant_id", "")
    new_token["tenant_name"] = token_data.get("tenant_name", "")
    _save_token(new_token)
    return new_token


def get_accounting_api() -> tuple[AccountingApi, str]:
    """Return an authenticated AccountingApi and tenant_id. Refreshes token if needed."""
    token_data = _load_token()
    if not token_data:
        raise RuntimeError("Xero not connected. Please connect Xero in Settings.")

    # Try to refresh proactively (xero tokens expire in 30 min)
    try:
        token_data = _refresh_token(token_data)
    except Exception:
        pass  # If refresh fails we try with existing token

    config = Configuration()
    api_client = ApiClient(configuration=config)
    api_client.set_oauth2_token(token_data["access_token"])

    tenant_id = token_data.get("tenant_id", "")
    return AccountingApi(api_client), tenant_id


# ── Invoice creation ─────────────────────────────────────────────────────────

def _parse_payment_days(terms: str | None) -> int:
    import re
    if not terms:
        return 30
    m = re.search(r"\d+", terms)
    return int(m.group()) if m else 30


def create_xero_invoice(placement: Placement, agency: AgencySettings) -> str:
    """
    Create an invoice in Xero and return the Xero invoice ID.
    The invoice is created in AUTHORISED status so it appears immediately.
    """
    api, tenant_id = get_accounting_api()

    if not tenant_id:
        raise RuntimeError("Xero tenant_id not found. Please reconnect Xero in Settings.")

    gst_rate = float(agency.gst_rate or 0)
    amount = float(placement.invoice_amount)
    payment_days = _parse_payment_days(placement.payment_terms)
    due_date = date.today() + timedelta(days=payment_days)

    description = (
        f"Recruitment / Placement Fee\n"
        f"Candidate: {placement.candidate_name}\n"
        f"Role: {placement.job_title or 'N/A'}\n"
        f"Commencement: {placement.start_date.strftime('%d %B %Y') if placement.start_date else 'TBC'}"
    )

    line_item = LineItem(
        description=description,
        quantity=1.0,
        unit_amount=amount,
        tax_type="OUTPUT" if gst_rate > 0 else "NONE",
        account_code="200",  # Default Xero sales account; user can remap in Xero
    )

    contact = Contact(name=placement.client_company)
    if placement.client_contact_email:
        contact.email_address = placement.client_contact_email

    invoice = Invoice(
        type="ACCREC",
        contact=contact,
        line_items=[line_item],
        line_amount_types=LineAmountTypes.EXCLUSIVE if gst_rate > 0 else LineAmountTypes.NOTAX,
        invoice_number=placement.invoice_number,
        reference=placement.candidate_name,
        date=date.today(),
        due_date=due_date,
        status="AUTHORISED",
    )

    result = api.create_invoices(
        xero_tenant_id=tenant_id,
        invoices=Invoices(invoices=[invoice]),
    )

    created = result.invoices[0]
    if created.validation_errors:
        errors = "; ".join(str(e) for e in created.validation_errors)
        raise RuntimeError(f"Xero invoice validation failed: {errors}")

    return str(created.invoice_id)


def get_connection_label() -> str:
    token = _load_token()
    if not token:
        return "Not connected"
    return token.get("tenant_name", "Connected")
