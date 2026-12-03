"""Load Business Central environment settings. Swap tenant + environment for other BC tenants."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


@dataclass
class BcEnvironment:
    tenant_id: str
    environment: str
    api_version: str = "v2.0"
    company_name_contains: str = "CRONUS"
    company_id: str = ""
    currency_code: str = ""
    client_id: str = ""
    client_secret: str = ""
    access_token: str = ""

    @property
    def base_url(self) -> str:
        env = quote(self.environment, safe="-_")
        return (
            f"https://api.businesscentral.dynamics.com/v2.0/"
            f"{self.tenant_id}/{env}/api/{self.api_version}"
        )

    @property
    def token_url(self) -> str:
        return f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"

    @property
    def scope(self) -> str:
        return "https://api.businesscentral.dynamics.com/.default"

    def ready_for_oauth(self) -> bool:
        return bool(self.client_id and self.client_secret)

    def ready_for_token(self) -> bool:
        return bool(self.access_token) or self.ready_for_oauth()


def load_bc_environment() -> BcEnvironment:
    local = ROOT / "config" / "bc.local.json"
    data: dict = {}
    example = ROOT / "config" / "bc_environment.example.json"
    if example.exists():
        data = json.loads(example.read_text(encoding="utf-8"))
        data.pop("_comment", None)
        data.pop("do_not_use_for_api", None)
        data.pop("product_version_note", None)
        data.pop("country", None)
    if local.exists():
        overlay = json.loads(local.read_text(encoding="utf-8"))
        overlay.pop("_comment", None)
        data.update({k: v for k, v in overlay.items() if v not in (None, "")})

    return BcEnvironment(
        tenant_id=os.getenv("BC_TENANT_ID") or data.get("tenant_id") or "",
        environment=os.getenv("BC_ENVIRONMENT") or data.get("environment") or "",
        api_version=os.getenv("BC_API_VERSION") or data.get("api_version") or "v2.0",
        company_name_contains=os.getenv("BC_COMPANY_NAME_CONTAINS")
        or data.get("company_name_contains")
        or "CRONUS",
        company_id=os.getenv("BC_COMPANY_ID") or data.get("company_id") or "",
        currency_code=(os.getenv("BC_CURRENCY") or data.get("currency_code") or "").strip().upper(),
        client_id=os.getenv("BC_CLIENT_ID") or data.get("client_id") or "",
        client_secret=os.getenv("BC_CLIENT_SECRET") or data.get("client_secret") or "",
        access_token=os.getenv("BC_ACCESS_TOKEN") or "",
    )
