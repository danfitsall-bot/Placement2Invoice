"""
Parse Excel (.xlsx) or CSV placement sheets into a canonical list of dicts.

Flexible column mapping handles real-world sheet headers that are never perfectly named.
"""

import pandas as pd
from pathlib import Path
from datetime import date
from decimal import Decimal, InvalidOperation
import re


# Maps normalised column name fragments → canonical field name
COLUMN_MAP = {
    # candidate_name
    "candidate": "candidate_name",
    "candidate_name": "candidate_name",
    "candidate name": "candidate_name",
    "name": "candidate_name",
    "full_name": "candidate_name",
    "full name": "candidate_name",
    "applicant": "candidate_name",

    # client_company
    "client": "client_company",
    "client_company": "client_company",
    "client company": "client_company",
    "company": "client_company",
    "employer": "client_company",
    "organisation": "client_company",
    "organization": "client_company",
    "business": "client_company",

    # job_title
    "job_title": "job_title",
    "job title": "job_title",
    "role": "job_title",
    "position": "job_title",
    "title": "job_title",
    "job": "job_title",

    # invoice_amount
    "invoice_amount": "invoice_amount",
    "invoice amount": "invoice_amount",
    "fee": "invoice_amount",
    "amount": "invoice_amount",
    "placement_fee": "invoice_amount",
    "placement fee": "invoice_amount",
    "charge": "invoice_amount",
    "invoice": "invoice_amount",
    "total": "invoice_amount",
    "value": "invoice_amount",

    # start_date
    "start_date": "start_date",
    "start date": "start_date",
    "commencement": "start_date",
    "commencement_date": "start_date",
    "commencement date": "start_date",
    "date": "start_date",
    "placement_date": "start_date",
    "placement date": "start_date",

    # client_contact_name
    "client_contact_name": "client_contact_name",
    "client contact name": "client_contact_name",
    "contact_name": "client_contact_name",
    "contact name": "client_contact_name",
    "contact": "client_contact_name",
    "billing_contact": "client_contact_name",
    "billing contact": "client_contact_name",

    # client_contact_email
    "client_contact_email": "client_contact_email",
    "client contact email": "client_contact_email",
    "contact_email": "client_contact_email",
    "contact email": "client_contact_email",
    "email": "client_contact_email",
    "billing_email": "client_contact_email",
    "billing email": "client_contact_email",
    "invoice_email": "client_contact_email",
    "invoice email": "client_contact_email",

    # payment_terms
    "payment_terms": "payment_terms",
    "payment terms": "payment_terms",
    "terms": "payment_terms",
    "payment": "payment_terms",
}

REQUIRED_FIELDS = {"candidate_name", "client_company", "invoice_amount", "client_contact_email"}


def _normalise_col(col: str) -> str:
    """Strip, lowercase, collapse whitespace."""
    return re.sub(r"\s+", " ", str(col).strip().lower())


def _map_columns(df: pd.DataFrame) -> dict[str, str]:
    """Return a mapping of df column → canonical field name."""
    mapping = {}
    seen_canonical = set()

    for col in df.columns:
        norm = _normalise_col(col)
        canonical = COLUMN_MAP.get(norm)
        if canonical and canonical not in seen_canonical:
            mapping[col] = canonical
            seen_canonical.add(canonical)

    return mapping


def _parse_amount(value) -> Decimal | None:
    if pd.isna(value):
        return None
    cleaned = re.sub(r"[^\d.]", "", str(value))
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _parse_date(value) -> date | None:
    if pd.isna(value):
        return None
    if isinstance(value, (pd.Timestamp, date)):
        return value.date() if hasattr(value, "date") else value
    try:
        return pd.to_datetime(str(value), dayfirst=True).date()
    except Exception:
        return None


def parse_placement_file(file_path: str | Path) -> list[dict]:
    """
    Parse a placement sheet and return a list of canonical placement dicts.
    Raises ValueError with a helpful message if required columns are missing.
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix in (".xlsx", ".xls"):
        df = pd.read_excel(path, engine="openpyxl")
    elif suffix == ".csv":
        df = pd.read_csv(path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}. Please upload .xlsx or .csv")

    # Drop completely empty rows
    df = df.dropna(how="all")

    if df.empty:
        raise ValueError("The uploaded file has no data rows.")

    col_map = _map_columns(df)

    if not col_map:
        raise ValueError(
            "Could not recognise any column headers. "
            "Expected columns like: Candidate Name, Client Company, Fee, Email, Start Date."
        )

    # Check required fields are covered
    mapped_canonical = set(col_map.values())
    missing = REQUIRED_FIELDS - mapped_canonical
    if missing:
        friendly = {
            "candidate_name": "Candidate Name",
            "client_company": "Client Company",
            "invoice_amount": "Invoice Amount / Fee",
            "client_contact_email": "Client Contact Email",
        }
        missing_labels = [friendly.get(f, f) for f in missing]
        raise ValueError(
            f"Missing required columns: {', '.join(missing_labels)}. "
            "Please check your spreadsheet headers."
        )

    placements = []
    for _, row in df.iterrows():
        record: dict = {}
        for df_col, canonical in col_map.items():
            record[canonical] = row.get(df_col)

        # Type coercions
        record["invoice_amount"] = _parse_amount(record.get("invoice_amount"))
        record["start_date"] = _parse_date(record.get("start_date"))

        # Sanitise strings
        for str_field in ("candidate_name", "client_company", "job_title",
                          "client_contact_name", "client_contact_email", "payment_terms"):
            val = record.get(str_field)
            if val is not None and not pd.isna(val):
                record[str_field] = str(val).strip()
            else:
                record[str_field] = None

        # Skip rows with no email or no amount (genuinely empty data rows)
        if not record.get("client_contact_email") or not record.get("invoice_amount"):
            continue

        # Default payment terms
        if not record.get("payment_terms"):
            record["payment_terms"] = "Net 30"

        placements.append(record)

    if not placements:
        raise ValueError("No valid placement rows found. Check that rows have an email and fee amount.")

    return placements
