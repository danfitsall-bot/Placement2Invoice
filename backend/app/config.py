from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Auth
    api_key: str = ""

    # Xero
    xero_client_id: str = ""
    xero_client_secret: str = ""
    xero_redirect_uri: str = "http://localhost:8000/xero/callback"

    # Gmail
    gmail_client_id: str = ""
    gmail_client_secret: str = ""
    gmail_redirect_uri: str = "http://localhost:8000/gmail/callback"

    # Agency defaults (overridden by agency_settings table)
    agency_name: str = "Your Agency"
    agency_address: str = ""
    agency_abn: str = ""
    agency_email: str = ""
    agency_phone: str = ""
    bank_account_name: str = ""
    bank_bsb: str = ""
    bank_account_number: str = ""
    gst_rate: float = 0.10

    # Storage paths
    @property
    def storage_dir(self) -> Path:
        return BASE_DIR / "storage"

    @property
    def uploads_dir(self) -> Path:
        return self.storage_dir / "uploads"

    @property
    def invoices_dir(self) -> Path:
        return self.storage_dir / "invoices"

    @property
    def tokens_dir(self) -> Path:
        return self.storage_dir / "tokens"

    model_config = {"env_file": str(BASE_DIR / ".env"), "extra": "ignore"}


settings = Settings()
