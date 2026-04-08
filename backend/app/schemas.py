from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import date, datetime
from decimal import Decimal


class PlacementBase(BaseModel):
    candidate_name: str
    client_company: str
    job_title: Optional[str] = None
    invoice_amount: Decimal
    start_date: Optional[date] = None
    client_contact_name: Optional[str] = None
    client_contact_email: str
    payment_terms: Optional[str] = "Net 30"
    notes: Optional[str] = None


class PlacementCreate(PlacementBase):
    source_file: Optional[str] = None


class PlacementUpdate(BaseModel):
    candidate_name: Optional[str] = None
    client_company: Optional[str] = None
    job_title: Optional[str] = None
    invoice_amount: Optional[Decimal] = None
    start_date: Optional[date] = None
    client_contact_name: Optional[str] = None
    client_contact_email: Optional[str] = None
    payment_terms: Optional[str] = None
    notes: Optional[str] = None


class PlacementOut(PlacementBase):
    id: int
    status: str
    invoice_number: Optional[str] = None
    invoice_pdf_path: Optional[str] = None
    xero_invoice_id: Optional[str] = None
    gmail_draft_id: Optional[str] = None
    email_sent_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    source_file: Optional[str] = None

    model_config = {"from_attributes": True}


class AgencySettingsBase(BaseModel):
    agency_name: str = ""
    agency_address: str = ""
    agency_abn: str = ""
    agency_email: str = ""
    agency_phone: str = ""
    bank_account_name: str = ""
    bank_bsb: str = ""
    bank_account_number: str = ""
    gst_rate: float = 0.10


class AgencySettingsOut(AgencySettingsBase):
    id: int
    invoice_counter: int
    logo_path: str = ""

    model_config = {"from_attributes": True}


class UploadResponse(BaseModel):
    placements: list[PlacementOut]
    total: int
    filename: str


class InvoiceResponse(BaseModel):
    placement_id: int
    invoice_number: str
    pdf_url: str
    status: str


class EmailDraftResponse(BaseModel):
    draft_id: str
    to: str
    subject: str
    body: str
    attachment_name: str


class ConnectionStatus(BaseModel):
    connected: bool
    label: str
