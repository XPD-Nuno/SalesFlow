"""Microsoft Graph mailbox adapter. QuoteGround core must call EmailReceiver/EmailSender only."""

from __future__ import annotations

import base64
from typing import Any
from urllib.parse import quote

import requests

from poc.bc_client import sanitize_http_body
from poc.email_ports import EmailReceiver, EmailSender
from poc.html_text import html_to_plain_text, normalize_mail_body
from poc.settings import QuoteGroundSettings, load_quoteground_settings

GRAPH = "https://graph.microsoft.com/v1.0"
MESSAGE_SELECT = (
    "id,internetMessageId,conversationId,subject,from,receivedDateTime,"
    "body,hasAttachments,internetMessageHeaders,isRead"
)
TOKEN_SCOPE = "https://graph.microsoft.com/.default"


class GraphApiError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class GraphClient:
    def __init__(self, settings: QuoteGroundSettings | None = None):
        self.settings = settings or load_quoteground_settings()
        self._token: str | None = None

    def token(self) -> str:
        if self._token:
            return self._token
        response = requests.post(
            f"https://login.microsoftonline.com/{self.settings.graph_tenant_id}/oauth2/v2.0/token",
            data={
                "grant_type": "client_credentials",
                "client_id": self.settings.graph_client_id,
                "client_secret": self.settings.graph_client_secret,
                "scope": TOKEN_SCOPE,
            },
            timeout=30,
        )
        if response.status_code >= 400:
            raise GraphApiError("graph_token_failed", status_code=response.status_code)
        token = response.json().get("access_token")
        if not token:
            raise GraphApiError("graph_token_missing")
        self._token = token
        return token

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token()}", "Accept": "application/json"}

    def get(self, path: str, params: dict | None = None) -> dict:
        url = path if path.startswith("http") else f"{GRAPH}{path}"
        response = requests.get(url, headers=self._headers(), params=params, timeout=30)
        return self._parse(response)

    def post(self, path: str, json_body: dict | None = None) -> dict:
        url = path if path.startswith("http") else f"{GRAPH}{path}"
        response = requests.post(url, headers=self._headers(), json=json_body or {}, timeout=30)
        return self._parse(response)

    def patch(self, path: str, json_body: dict) -> dict:
        url = path if path.startswith("http") else f"{GRAPH}{path}"
        response = requests.patch(url, headers=self._headers(), json=json_body, timeout=30)
        return self._parse(response)

    def delete(self, path: str) -> dict:
        url = path if path.startswith("http") else f"{GRAPH}{path}"
        response = requests.delete(url, headers=self._headers(), timeout=30)
        return self._parse(response)

    def _parse(self, response: requests.Response) -> dict:
        if response.status_code >= 400:
            sanitize_http_body(response.text or "")
            return {"error": True, "status_code": response.status_code}
        if not response.content:
            return {}
        try:
            return response.json()
        except ValueError:
            return {"error": True, "status_code": response.status_code}


def _text_body(body: dict | None) -> str:
    """Plain text for intake/parsing. Preserves line breaks; decodes HTML entities."""
    if not body:
        return ""
    content = body.get("content") or ""
    if (body.get("contentType") or "").lower() == "html":
        return html_to_plain_text(str(content))
    return normalize_mail_body(str(content))


def _headers_map(raw: list | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in raw or []:
        name = str(item.get("name") or "")
        value = str(item.get("value") or "")
        if name:
            out[name] = value
    return out


class GraphMailAdapter:
    def __init__(self, client: GraphClient | None = None, settings: QuoteGroundSettings | None = None):
        self.settings = settings or load_quoteground_settings()
        self.client = client or GraphClient(self.settings)

    def _user_path(self) -> str:
        mailbox = quote(self.settings.mailbox_address)
        return f"/users/{mailbox}"

    def _row_from_item(self, item: dict) -> dict:
        from_addr = ((item.get("from") or {}).get("emailAddress") or {}).get("address") or ""
        return {
            "authenticated_sender": from_addr,
            "subject": item.get("subject") or "",
            "body": _text_body(item.get("body")),
            "mailbox_message_id": item.get("id") or "",
            "internet_message_id": item.get("internetMessageId") or "",
            "conversation_id": item.get("conversationId") or "",
            "received_at": item.get("receivedDateTime") or "",
            "mailbox": self.settings.mailbox_address,
            "headers": _headers_map(item.get("internetMessageHeaders")),
            "attachments": self._safe_attachments(item.get("id"), bool(item.get("hasAttachments"))),
        }

    def list_new_messages(self) -> list[dict]:
        path = f"{self._user_path()}/mailFolders/Inbox/messages"
        payload = self.client.get(
            path,
            params={
                "$top": "15",
                "$select": MESSAGE_SELECT,
                "$filter": "isRead eq false",
            },
        )
        if payload.get("error"):
            raise GraphApiError("list_messages_failed", status_code=payload.get("status_code"))
        return [self._row_from_item(item) for item in payload.get("value") or []]

    def get_message(self, message_id: str) -> dict:
        """One message of the dedicated mailbox by Graph id. Raises GraphApiError (404 when unknown)."""
        path = f"{self._user_path()}/messages/{quote(message_id, safe='')}"
        payload = self.client.get(path, params={"$select": MESSAGE_SELECT})
        if payload.get("error"):
            raise GraphApiError("get_message_failed", status_code=payload.get("status_code"))
        return self._row_from_item(payload)

    def _safe_attachments(self, message_id: str, has_attachments: bool) -> list[dict]:
        if not has_attachments or not message_id:
            return []
        payload = self.client.get(f"{self._user_path()}/messages/{quote(message_id, safe='')}/attachments")
        if payload.get("error"):
            return [{"filename": "unreadable", "size": 0, "text": None}]
        out = []
        for att in payload.get("value") or []:
            name = att.get("name") or "unnamed"
            size = int(att.get("size") or 0)
            content = att.get("contentBytes")
            raw = b""
            if isinstance(content, str):
                try:
                    raw = base64.b64decode(content)
                except (ValueError, TypeError):
                    raw = b""
            text = None
            if raw:
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    text = None
            out.append(
                {
                    "filename": name,
                    "size": size or len(raw),
                    "text": text,
                    "content_bytes": raw,
                }
            )
        return out

    def mark_processed(self, message_id: str) -> None:
        result = self.client.patch(
            f"{self._user_path()}/messages/{quote(message_id, safe='')}",
            {"isRead": True},
        )
        if result.get("error"):
            raise GraphApiError("mark_processed_failed", status_code=result.get("status_code"))

    def send_internal(
        self,
        *,
        to: str,
        subject: str,
        body: str,
        headers: dict[str, str],
        attachments: list | None = None,
    ) -> str | None:
        html = bool(body and body.lstrip().startswith("<"))
        message: dict[str, Any] = {
            "subject": subject,
            "body": {"contentType": "HTML" if html else "Text", "content": body},
            "toRecipients": [{"emailAddress": {"address": to}}],
            "ccRecipients": [],
            "bccRecipients": [],
        }
        graph_attachments = []
        for att in attachments or []:
            raw = att.get("content_bytes") or b""
            graph_attachments.append(
                {
                    "@odata.type": "#microsoft.graph.fileAttachment",
                    "name": att.get("filename") or "image.jpg",
                    "contentType": att.get("content_type") or "image/jpeg",
                    "contentBytes": base64.b64encode(raw).decode("ascii"),
                    "contentId": att.get("content_id") or "",
                    "isInline": bool(att.get("is_inline", True)),
                }
            )
        if graph_attachments:
            message["attachments"] = graph_attachments
        internet_headers = [
            {"name": key, "value": value} for key, value in headers.items() if key and value
        ]
        if internet_headers:
            message["internetMessageHeaders"] = internet_headers
        result = self.client.post(
            f"{self._user_path()}/sendMail",
            {"message": message, "saveToSentItems": True},
        )
        if result.get("error"):
            raise GraphApiError("send_failed", status_code=result.get("status_code"))
        return None

    def probe_unrelated_mailbox(self, other_upn: str) -> int:
        """Negative RBAC test. Returns HTTP status only. Does not return or log mailbox content."""
        encoded = quote(other_upn)
        payload = self.client.get(f"/users/{encoded}/messages", params={"$top": "1", "$select": "id"})
        return int(payload.get("status_code") or (200 if not payload.get("error") else 500))

    def probe_send_as_unrelated(self, other_upn: str) -> int:
        encoded = quote(other_upn)
        payload = self.client.post(
            f"/users/{encoded}/sendMail",
            {
                "message": {
                    "subject": "QuoteGround RBAC probe (must fail)",
                    "body": {"contentType": "Text", "content": "probe"},
                    "toRecipients": [{"emailAddress": {"address": other_upn}}],
                },
                "saveToSentItems": False,
            },
        )
        return int(payload.get("status_code") or (202 if not payload.get("error") else 500))


class GraphReceiver(EmailReceiver):
    def __init__(self, adapter: GraphMailAdapter):
        self.adapter = adapter

    def list_new_messages(self) -> list[dict]:
        return self.adapter.list_new_messages()

    def get_message(self, message_id: str) -> dict:
        return self.adapter.get_message(message_id)

    def mark_processed(self, message_id: str) -> None:
        self.adapter.mark_processed(message_id)


class GraphSender(EmailSender):
    def __init__(self, adapter: GraphMailAdapter):
        self.adapter = adapter

    def send_internal(
        self,
        *,
        to: str,
        subject: str,
        body: str,
        headers: dict[str, str],
        attachments: list | None = None,
    ) -> str | None:
        return self.adapter.send_internal(
            to=to, subject=subject, body=body, headers=headers, attachments=attachments
        )
