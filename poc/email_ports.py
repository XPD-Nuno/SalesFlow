"""Provider-neutral email and authorisation ports. Core quoting must not import Graph."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class AuthzDecision:
    authorised: bool
    reason: str
    unavailable: bool = False


class AuthorisationProvider(Protocol):
    def decide(self, authenticated_sender: str) -> AuthzDecision:
        """Fail closed: unavailable True means do not process."""


class EmailReceiver(Protocol):
    def list_new_messages(self) -> list[dict]:
        ...

    def get_message(self, message_id: str) -> dict:
        """One message by provider id, in the same shape as list_new_messages rows."""
        ...

    def mark_processed(self, message_id: str) -> None:
        ...


class EmailSender(Protocol):
    def send_internal(
        self,
        *,
        to: str,
        subject: str,
        body: str,
        headers: dict[str, str],
        attachments: list | None = None,
    ) -> str | None:
        """Send one internal message. CC/BCC must be empty. Returns provider message id if known."""
