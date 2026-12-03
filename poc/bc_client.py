"""Business Central API v2.0 client. Environment is injected; nothing is BC-branded in the agent."""

from __future__ import annotations

import logging
import re
from typing import Any

import requests

from poc.bc_config import BcEnvironment

_LOG = logging.getLogger("quoteground.bc")


def sanitize_http_body(text: str, limit: int = 600) -> str:
    """Strip tokens, secrets, and Authorization values from error text."""
    if not text:
        return ""
    cleaned = re.sub(r"(?i)bearer\s+[A-Za-z0-9._\-+=/]+", "Bearer [redacted]", text)
    cleaned = re.sub(r"eyJ[A-Za-z0-9_\-]+=*\.[A-Za-z0-9_\-]+=*\.[A-Za-z0-9_\-]+=*", "[redacted-jwt]", cleaned)
    cleaned = re.sub(r"(?i)client_secret=[^&\s]+", "client_secret=[redacted]", cleaned)
    cleaned = re.sub(r"(?i)\"access_token\"\s*:\s*\"[^\"]+\"", '"access_token":"[redacted]"', cleaned)
    return cleaned[:limit]


class BusinessCentralApiError(RuntimeError):
    def __init__(self, message: str, *, stage: str = "unknown", status_code: int | None = None, body: str = ""):
        super().__init__(message)
        self.stage = stage
        self.status_code = status_code
        self.body = sanitize_http_body(body)


class BusinessCentralClient:
    def __init__(self, env: BcEnvironment):
        self.env = env
        self._token: str | None = env.access_token or None

    def _headers(self) -> dict[str, str]:
        token = self._token or self.get_token()
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }

    def get_token(self) -> str:
        if self._token:
            return self._token
        if not self.env.ready_for_oauth():
            raise BusinessCentralApiError(
                "Missing BC_CLIENT_ID and BC_CLIENT_SECRET (or BC_ACCESS_TOKEN). "
                "See n8n/BC_CONNECTION.md.",
                stage="token_acquisition",
            )
        response = requests.post(
            self.env.token_url,
            data={
                "grant_type": "client_credentials",
                "client_id": self.env.client_id,
                "client_secret": self.env.client_secret,
                "scope": self.env.scope,
            },
            timeout=30,
        )
        if response.status_code >= 400:
            raise BusinessCentralApiError(
                f"Token request failed ({response.status_code})",
                stage="token_acquisition",
                status_code=response.status_code,
                body=response.text,
            )
        token = response.json().get("access_token")
        if not token:
            raise BusinessCentralApiError(
                "Token response had no access_token.",
                stage="token_acquisition",
                status_code=response.status_code,
                body="missing access_token field",
            )
        self._token = token
        return token

    def _get(self, path: str, params: dict | None = None) -> Any:
        url = f"{self.env.base_url}{path}"
        response = requests.get(url, headers=self._headers(), params=params, timeout=60)
        if response.status_code >= 400:
            if "/picture" in path:
                stage = "item_picture"
            elif "/items" in path:
                stage = "items_endpoint"
            elif path.startswith("/companies"):
                stage = "companies_endpoint"
            else:
                stage = "bc_api"
            raise BusinessCentralApiError(
                f"GET {path} failed ({response.status_code})",
                stage=stage,
                status_code=response.status_code,
                body=response.text,
            )
        return response.json()

    def _get_bytes(self, path: str) -> tuple[bytes, str]:
        return self._get_bytes_url(f"{self.env.base_url}{path}")

    def _get_bytes_url(self, url: str) -> tuple[bytes, str]:
        headers = self._headers()
        headers["Accept"] = "*/*"
        response = requests.get(url, headers=headers, timeout=60)
        if response.status_code >= 400:
            raise BusinessCentralApiError(
                f"GET picture content failed ({response.status_code})",
                stage="item_picture",
                status_code=response.status_code,
                body=sanitize_http_body(response.text or ""),
            )
        ctype = (response.headers.get("Content-Type") or "application/octet-stream").split(";")[0].strip()
        return response.content, ctype

    def list_companies(self) -> list[dict]:
        payload = self._get("/companies")
        return payload.get("value") or []

    def pick_company(self) -> dict:
        companies = self.list_companies()
        if not companies:
            raise BusinessCentralApiError("No companies returned. Check environment name and permissions.")
        needle = (self.env.company_name_contains or "").upper()
        if needle:
            for company in companies:
                name = f"{company.get('name', '')} {company.get('displayName', '')}".upper()
                if needle in name:
                    return company
        return companies[0]

    def resolve_company_id(self) -> str:
        if self.env.company_id:
            return self.env.company_id
        return str(self.pick_company()["id"])

    def get_company(self, company_id: str) -> dict:
        payload = self._get(f"/companies({company_id})")
        if isinstance(payload, dict) and payload.get("id"):
            return payload
        return (payload or {}).get("value") or payload or {}

    def get_general_ledger_setup(self, company_id: str) -> dict:
        payload = self._get(
            f"/companies({company_id})/generalLedgerSetup",
            params={"$select": "id,localCurrencyCode,localCurrencySymbol,additionalReportingCurrency", "$top": 1},
        )
        rows = payload.get("value") if isinstance(payload, dict) else None
        if rows:
            return rows[0]
        if isinstance(payload, dict) and payload.get("localCurrencyCode") is not None:
            return payload
        return {}

    def resolve_currency_code(self, company_id: str) -> tuple[str | None, str]:
        """Company LCY from generalLedgerSetup.localCurrencyCode. BC_CURRENCY is override only if API has no code."""
        try:
            setup = self.get_general_ledger_setup(company_id)
            code = (setup.get("localCurrencyCode") or "").strip().upper()
            if code:
                return code, "bc_general_ledger_setup"
        except BusinessCentralApiError:
            pass
        if self.env.currency_code:
            return self.env.currency_code, "configured_override"
        return None, "missing"

    def list_items(self, company_id: str, top: int = 200) -> list[dict]:
        payload = self._get(f"/companies({company_id})/items", params={"$top": top})
        return payload.get("value") or []

    def search_items(
        self,
        company_id: str,
        *,
        numbers: list[str] | None = None,
        display_contains: list[str] | None = None,
        top: int = 20,
    ) -> list[dict]:
        """Targeted Item read. Does not download the full catalogue."""
        if not numbers and not display_contains:
            return []
        found: dict[str, dict] = {}
        select = "id,number,displayName,unitPrice,inventory,itemCategoryCode,type,baseUnitOfMeasureCode,blocked"
        path = f"/companies({company_id})/items"
        if numbers:
            clauses = [f"number eq '{n.replace(chr(39), chr(39) + chr(39))}'" for n in numbers]
            payload = self._get(
                path,
                params={"$select": select, "$top": top, "$filter": " or ".join(clauses)},
            )
            for item in payload.get("value") or []:
                found[str(item.get("id") or item.get("number"))] = item
        if display_contains:
            and_filters = [
                f"contains(displayName,'{term.replace(chr(39), chr(39) + chr(39))}')" for term in display_contains
            ]
            payload = self._get(
                path,
                params={"$select": select, "$top": top, "$filter": " and ".join(and_filters)},
            )
            for item in payload.get("value") or []:
                found[str(item.get("id") or item.get("number"))] = item
        # Numeric CRONUS codes sometimes fail `eq` with a hyphenated string filter only.
        missing_numeric = [n for n in (numbers or []) if n.isdigit() and n not in {str(i.get("number")) for i in found.values()}]
        for n in missing_numeric:
            payload = self._get(
                path,
                params={"$select": select, "$top": 5, "$filter": f"contains(number,'{n}')"},
            )
            for item in payload.get("value") or []:
                if str(item.get("number")) == n:
                    found[str(item.get("id") or n)] = item
        return list(found.values())

    def get_item_picture(self, company_id: str, item_guid: str) -> dict:
        """Fetch item picture bytes after the item is known. Never raises to the caller.

        Live BC returns pictureContent@odata.mediaReadLink pointing at
        /items({id})/picture/pictureContent. The older /picture({id})/content form
        returns query-syntax 404 on current SaaS tenants.
        """
        from poc.item_pictures import content_targets_from_picture_meta, thumbnail_jpeg

        empty = {
            "status": "unavailable",
            "jpeg_bytes": None,
            "content_type": "image/jpeg",
            "reason": "no_picture",
        }
        failed = {
            "status": "failed",
            "jpeg_bytes": None,
            "content_type": "image/jpeg",
            "reason": "technical_failure",
        }
        if not company_id or not item_guid:
            return empty
        path_meta = f"/companies({company_id})/items({item_guid})/picture"
        try:
            meta = self._get(path_meta)
        except BusinessCentralApiError as exc:
            if exc.status_code == 404:
                return empty
            _LOG.warning("item picture metadata failed status=%s", exc.status_code)
            return {**failed, "reason": f"metadata_http_{exc.status_code}"}
        rec = meta
        if isinstance(meta, dict) and isinstance(meta.get("value"), list):
            if not meta["value"]:
                return empty
            rec = meta["value"][0]
        if not isinstance(rec, dict):
            return empty
        pic_id = rec.get("id")
        width = rec.get("width")
        height = rec.get("height")
        if not pic_id or str(pic_id).startswith("00000000-0000-0000-0000"):
            return empty
        if width == 0 and height == 0:
            return empty

        targets = content_targets_from_picture_meta(
            rec,
            company_id=company_id,
            item_guid=item_guid,
            base_url=self.env.base_url,
        )
        last_status = None
        for kind, target in targets:
            try:
                if kind == "url":
                    raw, ctype = self._get_bytes_url(target)
                else:
                    raw, ctype = self._get_bytes(target)
            except BusinessCentralApiError as exc:
                last_status = exc.status_code
                _LOG.warning("item picture content candidate failed status=%s", exc.status_code)
                continue
            except Exception:
                _LOG.warning("item picture content candidate failed unexpectedly")
                continue
            if not raw:
                continue
            try:
                result = thumbnail_jpeg(raw, declared_type=ctype or rec.get("contentType"))
            except Exception:
                _LOG.warning("item picture could not be decoded or resized")
                return {**failed, "reason": "decode_failed"}
            if result.get("status") == "available":
                result["reason"] = "ok"
                return result
            return {**result, "reason": result.get("reason") or "decode_failed"}
        if last_status is not None:
            return {**failed, "reason": f"content_http_{last_status}"}
        return empty


def item_to_connector_row(
    item: dict,
    source_system: str = "business_central",
    currency_code: str | None = None,
) -> dict:
    number = str(item.get("number") or "")
    price = item.get("unitPrice")
    stock = item.get("inventory")
    amount = float(price) if price is not None else 0.0
    return {
        "source_system": source_system,
        "source_id": str(item.get("id") or number),
        "item_id": number,
        "sku": number,
        "manufacturer": "",
        "description": str(item.get("displayName") or ""),
        "family": str(item.get("itemCategoryCode") or ""),
        "unit_price": amount,
        "list_price": amount,
        "currency_code": currency_code,
        "stock_qty": int(stock) if stock is not None else 0,
        "warehouse": "",
        "lead_time_days": None,
        "attributes": {
            "type": item.get("type"),
            "base_uom": item.get("baseUnitOfMeasureCode"),
            "blocked": item.get("blocked"),
        },
        "compatible_with": [],
        "document_refs": [f"bc:item:{number}"],
        "datasheet_ref": f"bc:item:{number}",
    }
