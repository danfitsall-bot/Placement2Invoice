from datetime import date
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Placement, AgencySettings
from app.schemas import InvoiceResponse
from app.services.pdf_generator import generate_invoice_pdf
from app.config import settings
from app.auth import require_api_key

router = APIRouter(dependencies=[Depends(require_api_key)])


def _next_invoice_number(db: Session) -> str:
    """Generate INV-YYYY-NNNN and increment the counter atomically."""
    agency = db.query(AgencySettings).filter(AgencySettings.id == 1).first()
    if not agency:
        raise HTTPException(500, "Agency settings not found. Please configure your agency details first.")

    year = date.today().year
    number = f"INV-{year}-{agency.invoice_counter:04d}"
    agency.invoice_counter += 1
    db.flush()
    return number


@router.post("/invoices/generate/{placement_id}", response_model=InvoiceResponse)
def generate_invoice(placement_id: int, db: Session = Depends(get_db)):
    """Generate a PDF invoice for a placement. Assigns an invoice number."""
    placement = db.query(Placement).filter(Placement.id == placement_id).first()
    if not placement:
        raise HTTPException(404, "Placement not found")

    agency = db.query(AgencySettings).filter(AgencySettings.id == 1).first()
    if not agency or not agency.agency_name:
        raise HTTPException(422, "Please fill in your agency details in Settings before generating invoices.")

    # Assign invoice number if not already set
    if not placement.invoice_number:
        placement.invoice_number = _next_invoice_number(db)

    try:
        pdf_path = generate_invoice_pdf(placement, agency)
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"PDF generation failed: {str(e)}")

    placement.invoice_pdf_path = str(pdf_path)
    placement.status = "invoice_generated"
    db.commit()
    db.refresh(placement)

    return InvoiceResponse(
        placement_id=placement.id,
        invoice_number=placement.invoice_number,
        pdf_url=f"/invoices/{placement.id}/pdf",
        status=placement.status,
    )


@router.get("/invoices/{placement_id}/pdf")
def get_invoice_pdf(placement_id: int, db: Session = Depends(get_db)):
    """Stream the generated PDF invoice to the browser."""
    placement = db.query(Placement).filter(Placement.id == placement_id).first()
    if not placement:
        raise HTTPException(404, "Placement not found")
    if not placement.invoice_pdf_path:
        raise HTTPException(404, "No invoice PDF generated yet. Generate the invoice first.")

    from pathlib import Path
    pdf_path = Path(placement.invoice_pdf_path)
    if not pdf_path.exists():
        raise HTTPException(404, "PDF file not found on disk. Try regenerating the invoice.")

    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=f"{placement.invoice_number}.pdf",
    )
