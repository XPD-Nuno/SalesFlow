"""BC item picture resize, content URL resolution, and fail-open behaviour. No secrets."""

from __future__ import annotations

import io
import sys
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poc.bc_client import BusinessCentralApiError, BusinessCentralClient
from poc.item_pictures import content_targets_from_picture_meta, thumbnail_jpeg
from poc.pipeline import picture_failure_notes


def _jpeg() -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (40, 30), (200, 10, 10)).save(buf, format="JPEG")
    return buf.getvalue()


def test_thumbnail_two_valid_images():
    a = thumbnail_jpeg(_jpeg(), declared_type="image/jpeg")
    b = thumbnail_jpeg(_jpeg(), declared_type="image/png")
    assert a["status"] == "available" and b["status"] == "available"
    assert a["jpeg_bytes"] and b["jpeg_bytes"]
    assert b"Bearer" not in a["jpeg_bytes"]


def test_thumbnail_invalid_bytes():
    out = thumbnail_jpeg(b"not-an-image", declared_type="image/jpeg")
    assert out["status"] == "failed"
    assert out["jpeg_bytes"] is None


def test_thumbnail_unsupported_type():
    out = thumbnail_jpeg(_jpeg(), declared_type="application/pdf")
    assert out["status"] == "failed"


def test_content_targets_prefer_picture_content_stream():
    meta = {
        "id": "item-guid",
        "width": 500,
        "height": 375,
        "contentType": "image/jpeg",
        "pictureContent@odata.mediaReadLink": (
            "https://api.businesscentral.dynamics.com/v2.0/tenant/Production/api/v2.0/"
            "companies(co)/items(item-guid)/picture/pictureContent"
        ),
    }
    targets = content_targets_from_picture_meta(
        meta,
        company_id="co",
        item_guid="item-guid",
        base_url="https://api.businesscentral.dynamics.com/v2.0/tenant/Production/api/v2.0",
    )
    kinds_paths = [(kind, target) for kind, target in targets]
    assert kinds_paths[0][0] == "url"
    assert kinds_paths[0][1].endswith("/picture/pictureContent")
    assert ("path", "/companies(co)/items(item-guid)/picture/pictureContent") in kinds_paths
    assert ("path", "/companies(co)/items(item-guid)/picture(item-guid)/content") in kinds_paths
    # Legacy form must not be first.
    assert not kinds_paths[0][1].endswith("/picture(item-guid)/content")


def test_content_targets_reject_foreign_host():
    meta = {
        "id": "item-guid",
        "pictureContent@odata.mediaReadLink": "https://evil.example/steal",
    }
    targets = content_targets_from_picture_meta(
        meta, company_id="co", item_guid="item-guid", base_url="https://api.businesscentral.dynamics.com/x"
    )
    assert all("evil.example" not in target for _kind, target in targets)
    assert ("path", "/companies(co)/items(item-guid)/picture/pictureContent") in targets


def test_get_item_picture_missing_is_unavailable():
    client = BusinessCentralClient.__new__(BusinessCentralClient)

    def boom(*_a, **_k):
        raise BusinessCentralApiError("missing", stage="item_picture", status_code=404)

    client._get = boom
    pic = client.get_item_picture("company", "item-guid")
    assert pic["status"] == "unavailable"
    assert pic["jpeg_bytes"] is None
    assert pic["reason"] == "no_picture"


def test_get_item_picture_metadata_failure_is_failed_not_raise():
    client = BusinessCentralClient.__new__(BusinessCentralClient)

    def boom(*_a, **_k):
        raise BusinessCentralApiError("down", stage="item_picture", status_code=503)

    client._get = boom
    pic = client.get_item_picture("company", "item-guid")
    assert pic["status"] == "failed"
    assert "503" in pic["reason"]


def test_get_item_picture_uses_picture_content_when_legacy_404():
    client = BusinessCentralClient.__new__(BusinessCentralClient)
    client.env = MagicMock()
    client.env.base_url = "https://api.businesscentral.dynamics.com/v2.0/t/Production/api/v2.0"
    jpeg = _jpeg()

    def fake_get(path, params=None):
        assert path.endswith("/picture")
        return {
            "id": "item-guid",
            "width": 40,
            "height": 30,
            "contentType": "image/jpeg",
            "pictureContent@odata.mediaReadLink": (
                "https://api.businesscentral.dynamics.com/v2.0/t/Production/api/v2.0/"
                "companies(co)/items(item-guid)/picture/pictureContent"
            ),
        }

    def fake_bytes_url(url):
        assert url.endswith("/picture/pictureContent")
        return jpeg, "application/octet-stream"

    def fake_bytes(path):
        if "/picture(" in path and path.endswith("/content"):
            raise BusinessCentralApiError("legacy", stage="item_picture", status_code=404)
        if path.endswith("/picture/pictureContent"):
            return jpeg, "application/octet-stream"
        raise AssertionError(path)

    client._get = fake_get
    client._get_bytes_url = fake_bytes_url
    client._get_bytes = fake_bytes
    pic = client.get_item_picture("co", "item-guid")
    assert pic["status"] == "available"
    assert pic["jpeg_bytes"]
    assert pic["jpeg_bytes"][:2] == b"\xff\xd8"


def test_get_item_picture_zero_dimensions_is_unavailable():
    client = BusinessCentralClient.__new__(BusinessCentralClient)

    def fake_get(_path, params=None):
        return {"id": "item-guid", "width": 0, "height": 0, "contentType": "image/jpeg"}

    client._get = fake_get
    pic = client.get_item_picture("co", "item-guid")
    assert pic["status"] == "unavailable"


def test_get_item_picture_all_content_candidates_fail():
    client = BusinessCentralClient.__new__(BusinessCentralClient)
    client.env = MagicMock()
    client.env.base_url = "https://api.businesscentral.dynamics.com/v2.0/t/Production/api/v2.0"

    def fake_get(_path, params=None):
        return {
            "id": "item-guid",
            "width": 10,
            "height": 10,
            "pictureContent@odata.mediaReadLink": (
                "https://api.businesscentral.dynamics.com/v2.0/t/Production/api/v2.0/"
                "companies(co)/items(item-guid)/picture/pictureContent"
            ),
        }

    def boom(*_a, **_k):
        raise BusinessCentralApiError("nope", stage="item_picture", status_code=404)

    client._get = fake_get
    client._get_bytes_url = boom
    client._get_bytes = boom
    pic = client.get_item_picture("co", "item-guid")
    assert pic["status"] == "failed"
    assert "404" in pic["reason"]


def test_picture_failure_notes_only_for_failed():
    notes = picture_failure_notes(
        [
            {"sku": "1896-S", "picture": {"status": "available"}},
            {"sku": "1906-S", "picture": {"status": "unavailable"}},
            {"sku": "1900-S", "picture": {"status": "failed", "reason": "content_http_404"}},
        ]
    )
    assert len(notes) == 1
    assert "1900-S" in notes[0]
    assert "visual context only" in notes[0].lower()
