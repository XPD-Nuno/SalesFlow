"""Resize BC item pictures for email. Images are supporting context only, never evidence."""

from __future__ import annotations

import io
import logging
import re
from urllib.parse import urlparse

from PIL import Image, UnidentifiedImageError

_LOG = logging.getLogger("quoteground.pictures")
THUMB_PX = 96
ALLOWED = {"image/jpeg", "image/jpg", "image/png", "image/gif", "image/bmp", "image/webp"}
BC_HOST = "api.businesscentral.dynamics.com"


def content_id_for(item_number: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", (item_number or "item").strip())[:40].strip("-") or "item"
    return f"qg-pic-{slug}"


def _media_read_link(meta: dict) -> str | None:
    for key, value in (meta or {}).items():
        if "mediaReadLink" in str(key) and value:
            return str(value)
    return None


def content_targets_from_picture_meta(
    meta: dict,
    *,
    company_id: str,
    item_guid: str,
    base_url: str,
) -> list[tuple[str, str]]:
    """Ordered (kind, target) pairs. kind is 'url' or 'path'. Prefer mediaReadLink / pictureContent."""
    targets: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(kind: str, target: str) -> None:
        if not target or target in seen:
            return
        seen.add(target)
        targets.append((kind, target))

    link = _media_read_link(meta)
    if link:
        parsed = urlparse(link)
        if parsed.scheme in {"http", "https"} and parsed.netloc:
            if parsed.netloc.lower() == BC_HOST:
                add("url", link)
                # Also expose API-relative path when the link is under the same API root.
                marker = "/api/"
                if marker in parsed.path:
                    # path like /v2.0/{tenant}/{env}/api/v2.0/companies(...)/items(...)/picture/pictureContent
                    api_tail = parsed.path.split("/api/", 1)[1]
                    # api_tail starts with v2.0/...; strip version prefix already in base_url
                    parts = api_tail.split("/", 1)
                    if len(parts) == 2:
                        add("path", f"/{parts[1]}")
            else:
                _LOG.warning("item picture mediaReadLink host rejected")
        elif link.startswith("/"):
            # Absolute path on the BC host
            if "/companies(" in link and "/picture" in link:
                # Convert /v2.0/.../api/v2.0/companies... → /companies...
                marker = "/api/"
                if marker in link:
                    api_tail = link.split("/api/", 1)[1]
                    parts = api_tail.split("/", 1)
                    if len(parts) == 2:
                        add("path", f"/{parts[1]}")
                else:
                    add("path", link)

    # Current SaaS stream property (also used by PATCH picture docs).
    add("path", f"/companies({company_id})/items({item_guid})/picture/pictureContent")

    # Older documentation form — keep as last fallback for other tenants.
    pic_id = meta.get("id")
    if pic_id:
        add("path", f"/companies({company_id})/items({item_guid})/picture({pic_id})/content")
    return targets


def thumbnail_jpeg(raw: bytes, declared_type: str | None = None) -> dict:
    """Return JPEG thumbnail bytes or a failed/unavailable status. Never includes tokens."""
    ctype = (declared_type or "").split(";")[0].strip().lower()
    if ctype and ctype not in ALLOWED and not ctype.startswith("image/") and ctype != "application/octet-stream":
        _LOG.warning("item picture unsupported content-type")
        return {"status": "failed", "jpeg_bytes": None, "content_type": "image/jpeg", "reason": "unsupported_type"}
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError, ValueError):
        _LOG.warning("item picture bytes were not a usable image")
        return {"status": "failed", "jpeg_bytes": None, "content_type": "image/jpeg", "reason": "decode_failed"}
    if image.mode not in {"RGB", "L"}:
        image = image.convert("RGB")
    elif image.mode == "L":
        image = image.convert("RGB")
    image.thumbnail((THUMB_PX, THUMB_PX))
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=70, optimize=True)
    data = out.getvalue()
    if not data:
        return {"status": "failed", "jpeg_bytes": None, "content_type": "image/jpeg", "reason": "empty_thumbnail"}
    return {"status": "available", "jpeg_bytes": data, "content_type": "image/jpeg", "reason": "ok"}
