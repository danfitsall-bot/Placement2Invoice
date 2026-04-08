from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Numeric, Date, DateTime, Text, Float
from sqlalchemy.sql import func
from app.database import Base


class Placement(Base):
    __tablename__ = "placements"

    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_name = Column(String(255), nullable=False)
    client_company = Column(String(255), nullable=False)
    job_title = Column(String(255))
    invoice_amount = Column(Numeric(10, 2), nullable=False)
    start_date = Column(Date)
    client_contact_name = Column(String(255))
    client_contact_email = Column(String(255), nullable=False)
    payment_terms = Column(String(100), default="Net 30")

    # Status: draft → invoice_generated → xero_pushed → email_sent
    status = Column(String(50), default="draft")

    # Invoice tracking
    invoice_number = Column(String(50), unique=True)
    invoice_pdf_path = Column(String(512))

    # Xero tracking
    xero_invoice_id = Column(String(255))

    # Email tracking
    gmail_draft_id = Column(String(255))
    email_sent_at = Column(DateTime)

    # Metadata
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    source_file = Column(String(255))
    notes = Column(Text)


class AgencySettings(Base):
    __tablename__ = "agency_settings"

    id = Column(Integer, primary_key=True, default=1)
    agency_name = Column(String(255), default="")
    agency_address = Column(Text, default="")
    agency_abn = Column(String(50), default="")
    agency_email = Column(String(255), default="")
    agency_phone = Column(String(50), default="")
    bank_account_name = Column(String(255), default="")
    bank_bsb = Column(String(20), default="")
    bank_account_number = Column(String(50), default="")
    logo_path = Column(String(512), default="")
    gst_rate = Column(Float, default=0.10)
    invoice_counter = Column(Integer, default=1)
