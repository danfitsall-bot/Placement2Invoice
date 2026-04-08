from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.database import engine, Base, SessionLocal
from app.models import AgencySettings
from app.config import settings
from app.routers import placements, invoices, xero, gmail


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create all tables on startup
    Base.metadata.create_all(bind=engine)

    # Seed default agency_settings row if not present
    db = SessionLocal()
    try:
        existing = db.query(AgencySettings).filter(AgencySettings.id == 1).first()
        if not existing:
            row = AgencySettings(
                id=1,
                agency_name=settings.agency_name,
                agency_address=settings.agency_address,
                agency_abn=settings.agency_abn,
                agency_email=settings.agency_email,
                agency_phone=settings.agency_phone,
                bank_account_name=settings.bank_account_name,
                bank_bsb=settings.bank_bsb,
                bank_account_number=settings.bank_account_number,
                gst_rate=settings.gst_rate,
            )
            db.add(row)
            db.commit()
    finally:
        db.close()

    # Ensure storage directories exist
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    settings.invoices_dir.mkdir(parents=True, exist_ok=True)
    settings.tokens_dir.mkdir(parents=True, exist_ok=True)

    yield


app = FastAPI(title="Placement2Invoice API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(placements.router, tags=["Placements"])
app.include_router(invoices.router, tags=["Invoices"])
app.include_router(xero.router, tags=["Xero"])
app.include_router(gmail.router, tags=["Gmail"])


@app.get("/health")
def health():
    return {"status": "ok"}
