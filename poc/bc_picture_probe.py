"""Diagnose BC item picture metadata and content for one SKU. Never prints secrets."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.bc_client import BusinessCentralApiError, BusinessCentralClient, sanitize_http_body
from poc.bc_config import load_bc_environment

SKU = (sys.argv[1] if len(sys.argv) > 1 else "1896-S").strip()


def _safe_meta(payload: dict) -> dict:
    if not isinstance(payload, dict):
        return {"type": type(payload).__name__}
    rec = payload
    if isinstance(payload.get("value"), list):
        rec = payload["value"][0] if payload["value"] else {}
        out = {"collection_count": len(payload["value"])}
    else:
        out = {"collection_count": None}
    if not isinstance(rec, dict):
        out["record"] = str(type(rec))
        return out
    keys = sorted(rec.keys())
    out["keys"] = keys
    out["id"] = rec.get("id")
    out["width"] = rec.get("width")
    out["height"] = rec.get("height")
    out["contentType"] = rec.get("contentType")
    out["parentType"] = rec.get("parentType")
    for key in keys:
        if "mediaReadLink" in key or "mediaEditLink" in key:
            link = str(rec.get(key) or "")
            parsed = urlparse(link)
            # Keep path only — host/tenant already known from base_url
            out[key] = parsed.path or link[:120]
    return out


def _probe_bytes(client: BusinessCentralClient, path_or_url: str, *, absolute: bool = False) -> dict:
    if absolute:
        url = path_or_url
    else:
        url = f"{client.env.base_url}{path_or_url}"
    headers = client._headers()
    headers["Accept"] = "*/*"
    response = requests.get(url, headers=headers, timeout=60)
    ctype = (response.headers.get("Content-Type") or "").split(";")[0].strip()
    magic = response.content[:8].hex() if response.content else ""
    return {
        "http_status": response.status_code,
        "content_type": ctype,
        "byte_length": len(response.content or b""),
        "magic_hex": magic,
        "body_snip": sanitize_http_body(response.text or "") if response.status_code >= 400 else "",
    }


def main() -> None:
    env = load_bc_environment()
    print("sku:", SKU)
    print("environment:", env.environment)
    print("base_url:", env.base_url)
    client = BusinessCentralClient(env)
    client.get_token()
    company_id = client.resolve_company_id()
    print("company_id:", company_id)
    items = client.search_items(company_id, numbers=[SKU])
    if not items:
        print("FAIL: item not found")
        raise SystemExit(1)
    item = items[0]
    item_id = item.get("id")
    print("item_number:", item.get("number"))
    print("item_displayName:", item.get("displayName"))
    print("item_id:", item_id)

    path_meta = f"/companies({company_id})/items({item_id})/picture"
    print("meta_path:", path_meta)
    try:
        meta = client._get(path_meta)
        print("meta_http_status: 200")
        print("meta_safe:")
        print(json.dumps(_safe_meta(meta), indent=2))
    except BusinessCentralApiError as exc:
        print("meta_http_status:", exc.status_code)
        print("meta_body:", sanitize_http_body(exc.body))
        raise SystemExit(1) from exc

    rec = meta
    if isinstance(meta.get("value"), list):
        rec = meta["value"][0] if meta["value"] else {}
    pic_id = rec.get("id") if isinstance(rec, dict) else None
    media_link = None
    if isinstance(rec, dict):
        for key, value in rec.items():
            if "mediaReadLink" in key and value:
                media_link = str(value)
                break

    candidates = []
    if pic_id:
        candidates.append(("constructed_from_id", f"/companies({company_id})/items({item_id})/picture({pic_id})/content", False))
    if item_id and pic_id != item_id:
        candidates.append(("constructed_from_item_id", f"/companies({company_id})/items({item_id})/picture({item_id})/content", False))
    if media_link:
        # Prefer path relative to BC API host when same host
        parsed = urlparse(media_link)
        if "businesscentral.dynamics.com" in (parsed.netloc or ""):
            # base_url ends at /api/v2.0 — media link usually includes full path from /v2.0/...
            # Try absolute URL first (supported method from docs)
            candidates.append(("mediaReadLink_absolute", media_link, True))
            # Also try stripping to path under base if possible
            marker = f"/api/{env.api_version}"
            if marker in parsed.path:
                rel = parsed.path.split(marker, 1)[1]
                candidates.append(("mediaReadLink_relative", rel, False))
        else:
            candidates.append(("mediaReadLink_absolute_other_host", media_link, True))

    # Also try $value style sometimes used in OData media
    if pic_id:
        candidates.append(("odata_value", f"/companies({company_id})/items({item_id})/picture({pic_id})/$value", False))

    print("content_candidates:", len(candidates))
    for label, target, absolute in candidates:
        result = _probe_bytes(client, target, absolute=absolute)
        print(f"--- {label} ---")
        print("target:", target if absolute else target)
        print(json.dumps(result, indent=2))

    current = client.get_item_picture(company_id, str(item_id))
    print("current_get_item_picture_status:", current.get("status"))
    print("current_jpeg_bytes:", len(current.get("jpeg_bytes") or b""))


if __name__ == "__main__":
    main()
