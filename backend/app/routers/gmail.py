from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Placement, AgencySettings
from app.schemas import EmailDraftResponse, ConnectionStatus
from app.services import gmail_service
from app.auth import require_api_key

router = APIRouter(dependencies=[Depends(require_api_key)])

FRONTEND_URL = "http://localhost:5173"


@router.get("/gmail/auth")
def gmail_auth():
    """Redirect browser to Google authorization page."""
    from app.config import settings
    if not settings.gmail_client_id and not (settings.tokens_dir / "gmail_client_secret.json").exists():
        raise HTTPException(
            422,
            "Gmail not configured. Add GMAIL_CLIENT_ID/GMAIL_CLIENT_SECRET to .env "
            "or place gmail_client_secret.json in backend/storage/tokens/."
        )
    url = gmail_service.get_auth_url()
    return RedirectResponse(url)


@router.get("/gmail/callback")
def gmail_callback(code: str = None, error: str = None, state: str = None):
    if error or not code:
        return RedirectResponse(f"{FRONTEND_URL}/settings?gmail=error&message={error or 'no_code'}")

    try:
        creds = gmail_service.exchange_code(code)
        email = gmail_service.get_connected_email()
        return RedirectResponse(f"{FRONTEND_URL}/settings?gmail=success&email={email}")
    except Exception as e:
        return RedirectResponse(f"{FRONTEND_URL}/settings?gmail=error&message={str(e)}")


@router.get("/gmail/status", response_model=ConnectionStatus)
def gmail_status():
    connected = gmail_service.is_connected()
    return ConnectionStatus(
        connected=connected,
        label=gmail_service.get_connected_email() if connected else "Not connected",
    )


@router.post("/gmail/draft/{placement_id}", response_model=EmailDraftResponse)
def prepare_draft(placement_id: int, db: Session = Depends(get_db)):
    """Generate a Gmail draft with the PDF invoice attached."""
    if not gmail_service.is_connected():
        raise HTTPException(422, "Gmail is not connected. Please connect Gmail in Settings first.")

    placement = db.query(Placement).filter(Placement.id == placement_id).first()
    if not placement:
        raise HTTPException(404, "Placement not found")

    if not placement.invoice_pdf_path:
        raise HTTPException(422, "Generate a PDF invoice first before preparing the email.")

    pdf_path = Path(placement.invoice_pdf_path)
    if not pdf_path.exists():
        raise HTTPException(422, "Invoice PDF file not found. Try regenerating the invoice.")

    agency = db.query(AgencySettings).filter(AgencySettings.id == 1).first()

    try:
        result = gmail_service.create_draft(placement, agency, pdf_path)
    except RuntimeError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(500, f"Gmail API error: {str(e)}")

    placement.gmail_draft_id = result["draft_id"]
    db.commit()

    return EmailDraftResponse(**result)


class DraftUpdate(BaseModel):
    to: str
    subject: str
    body: str


@router.patch("/gmail/draft/{placement_id}", response_model=EmailDraftResponse)
def update_draft(placement_id: int, data: DraftUpdate, db: Session = Depends(get_db)):
    """Update the draft content (deletes old draft, creates new one)."""
    placement = db.query(Placement).filter(Placement.id == placement_id).first()
    if not placement:
        raise HTTPException(404, "Placement not found")

    if not placement.gmail_draft_id:
        raise HTTPException(422, "No draft exists yet. Use POST /gmail/draft first.")

    pdf_path = Path(placement.invoice_pdf_path)

    try:
        new_draft_id = gmail_service.update_draft(
            draft_id=placement.gmail_draft_id,
            to=data.to,
            subject=data.subject,
            body=data.body,
            placement=placement,
            pdf_path=pdf_path,
        )
    except Exception as e:
        raise HTTPException(500, f"Gmail API error: {str(e)}")

    placement.gmail_draft_id = new_draft_id
    db.commit()

    return EmailDraftResponse(
        draft_id=new_draft_id,
        to=data.to,
        subject=data.subject,
        body=data.body,
        attachment_name=f"{placement.invoice_number}.pdf",
    )


@router.post("/gmail/send/{placement_id}")
def send_email(placement_id: int, db: Session = Depends(get_db)):
    """Send the Gmail draft."""
    placement = db.query(Placement).filter(Placement.id == placement_id).first()
    if not placement:
        raise HTTPException(404, "Placement not found")

    if not placement.gmail_draft_id:
        raise HTTPException(422, "No email draft prepared. Use POST /gmail/draft first.")

    try:
        message_id = gmail_service.send_draft(placement.gmail_draft_id)
    except RuntimeError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(500, f"Gmail send error: {str(e)}")

    placement.status = "email_sent"
    placement.email_sent_at = datetime.utcnow()
    placement.gmail_draft_id = None
    db.commit()
    db.refresh(placement)

    return {
        "ok": True,
        "message_id": message_id,
        "sent_at": placement.email_sent_at.isoformat(),
        "to": placement.client_contact_email,
    }


@router.delete("/gmail/disconnect")
def gmail_disconnect():
    token_path = gmail_service.TOKEN_PATH
    if token_path.exists():
        token_path.unlink()
    return {"ok": True}
