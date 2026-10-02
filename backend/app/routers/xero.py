from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Placement, AgencySettings
from app.schemas import ConnectionStatus
from app.services import xero_service
from app.auth import require_api_key

router = APIRouter(dependencies=[Depends(require_api_key)])

FRONTEND_URL = "http://localhost:5173"


@router.get("/xero/auth")
def xero_auth():
    """Redirect browser to Xero authorization page."""
    from app.config import settings
    if not settings.xero_client_id:
        raise HTTPException(422, "Xero Client ID not configured. Please add XERO_CLIENT_ID to your .env file.")
    url = xero_service.get_auth_url()
    return RedirectResponse(url)


@router.get("/xero/callback")
def xero_callback(code: str = None, error: str = None, state: str = None):
    """Handle redirect from Xero after user authorizes."""
    if error or not code:
        return RedirectResponse(f"{FRONTEND_URL}/settings?xero=error&message={error or 'no_code'}")

    try:
        token = xero_service.exchange_code(code)
        tenant_name = token.get("tenant_name", "Xero")
        return RedirectResponse(f"{FRONTEND_URL}/settings?xero=success&org={tenant_name}")
    except Exception as e:
        return RedirectResponse(f"{FRONTEND_URL}/settings?xero=error&message={str(e)}")


@router.get("/xero/status", response_model=ConnectionStatus)
def xero_status():
    connected = xero_service.is_connected()
    return ConnectionStatus(
        connected=connected,
        label=xero_service.get_connection_label() if connected else "Not connected",
    )


@router.post("/xero/push/{placement_id}")
def push_to_xero(placement_id: int, db: Session = Depends(get_db)):
    """Create the invoice in Xero and record the Xero invoice ID."""
    if not xero_service.is_connected():
        raise HTTPException(422, "Xero is not connected. Please connect Xero in Settings first.")

    placement = db.query(Placement).filter(Placement.id == placement_id).first()
    if not placement:
        raise HTTPException(404, "Placement not found")

    if not placement.invoice_number:
        raise HTTPException(422, "Generate a PDF invoice first before pushing to Xero.")

    agency = db.query(AgencySettings).filter(AgencySettings.id == 1).first()

    try:
        xero_id = xero_service.create_xero_invoice(placement, agency)
    except RuntimeError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(500, f"Xero API error: {str(e)}")

    placement.xero_invoice_id = xero_id
    placement.status = "xero_pushed"
    db.commit()
    db.refresh(placement)

    return {
        "ok": True,
        "xero_invoice_id": xero_id,
        "placement_id": placement_id,
        "status": placement.status,
    }


@router.delete("/xero/disconnect")
def xero_disconnect():
    token_path = xero_service.TOKEN_PATH
    if token_path.exists():
        token_path.unlink()
    return {"ok": True}
