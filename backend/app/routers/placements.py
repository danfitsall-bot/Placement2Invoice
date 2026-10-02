from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
import shutil
import uuid
from pathlib import Path

from app.database import get_db
from app.models import Placement, AgencySettings
from app.schemas import PlacementOut, PlacementUpdate, UploadResponse, AgencySettingsBase, AgencySettingsOut
from app.services.parser import parse_placement_file
from app.config import settings
from app.auth import require_api_key

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.post("/upload", response_model=UploadResponse)
async def upload_placement_sheet(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload an Excel or CSV placement sheet. Returns parsed placements for preview."""
    suffix = Path(file.filename).suffix.lower()
    if suffix not in (".xlsx", ".xls", ".csv"):
        raise HTTPException(400, "Only .xlsx, .xls, or .csv files are accepted.")

    # Save upload to temp location
    temp_name = f"{uuid.uuid4()}{suffix}"
    temp_path = settings.uploads_dir / temp_name
    with open(temp_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        rows = parse_placement_file(temp_path)
    except ValueError as e:
        temp_path.unlink(missing_ok=True)
        raise HTTPException(422, str(e))
    finally:
        temp_path.unlink(missing_ok=True)

    # Insert into DB
    created = []
    for row in rows:
        amount = row["invoice_amount"]
        if amount is None or amount <= 0 or amount > 1_000_000:
            raise HTTPException(422, f"Invalid invoice amount: {amount}. Must be between 0 and 1,000,000.")
        placement = Placement(
            candidate_name=row["candidate_name"],
            client_company=row["client_company"],
            job_title=row.get("job_title"),
            invoice_amount=amount,
            start_date=row.get("start_date"),
            client_contact_name=row.get("client_contact_name"),
            client_contact_email=row["client_contact_email"],
            payment_terms=row.get("payment_terms", "Net 30"),
            source_file=file.filename,
            status="draft",
        )
        db.add(placement)
        db.flush()
        created.append(placement)

    db.commit()
    for p in created:
        db.refresh(p)

    return UploadResponse(
        placements=[PlacementOut.model_validate(p) for p in created],
        total=len(created),
        filename=file.filename,
    )


@router.get("/placements", response_model=list[PlacementOut])
def list_placements(db: Session = Depends(get_db)):
    return db.query(Placement).order_by(Placement.created_at.desc()).all()


@router.get("/placements/{placement_id}", response_model=PlacementOut)
def get_placement(placement_id: int, db: Session = Depends(get_db)):
    p = db.query(Placement).filter(Placement.id == placement_id).first()
    if not p:
        raise HTTPException(404, "Placement not found")
    return p


@router.patch("/placements/{placement_id}", response_model=PlacementOut)
def update_placement(placement_id: int, data: PlacementUpdate, db: Session = Depends(get_db)):
    p = db.query(Placement).filter(Placement.id == placement_id).first()
    if not p:
        raise HTTPException(404, "Placement not found")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(p, field, value)

    db.commit()
    db.refresh(p)
    return p


@router.delete("/placements/{placement_id}")
def delete_placement(placement_id: int, db: Session = Depends(get_db)):
    p = db.query(Placement).filter(Placement.id == placement_id).first()
    if not p:
        raise HTTPException(404, "Placement not found")
    db.delete(p)
    db.commit()
    return {"ok": True}


@router.get("/settings/agency", response_model=AgencySettingsOut)
def get_agency_settings(db: Session = Depends(get_db)):
    row = db.query(AgencySettings).filter(AgencySettings.id == 1).first()
    if not row:
        raise HTTPException(404, "Agency settings not found")
    return row


@router.put("/settings/agency", response_model=AgencySettingsOut)
def update_agency_settings(data: AgencySettingsBase, db: Session = Depends(get_db)):
    row = db.query(AgencySettings).filter(AgencySettings.id == 1).first()
    if not row:
        row = AgencySettings(id=1)
        db.add(row)

    for field, value in data.model_dump().items():
        setattr(row, field, value)

    db.commit()
    db.refresh(row)
    return row
