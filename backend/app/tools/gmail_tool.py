"""
Gmail Tool
==========
Reads recent emails and sends emails via the Gmail API.

Powers APEX's email features:
  - Commitment extraction: "I'll send that over Friday" -> auto-created task
  - Email sending: compose and send emails on behalf of the user
"""

import base64
import logging
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)


class GmailTool:
    """Read Gmail messages, extract plain text bodies, and send emails."""

    def __init__(self, token_data: dict) -> None:
        creds = Credentials(
            token=token_data["access_token"],
            refresh_token=token_data.get("refresh_token"),
            token_uri=token_data["token_uri"],
            client_id=token_data["client_id"],
            client_secret=token_data["client_secret"],
            scopes=token_data.get("scopes"),
        )
        self._service = build("gmail", "v1", credentials=creds)

    # -- Fetch Recent Emails --

    def get_recent_emails(
        self,
        max_results: int = 20,
        query: str = "in:inbox -category:promotions -category:social newer_than:3d",
    ) -> list[dict]:
        """
        Return a list of recent email dicts with keys:
          message_id, subject, sender, snippet, body (plain text), date
        """
        try:
            result = (
                self._service.users()
                .messages()
                .list(userId="me", q=query, maxResults=max_results)
                .execute()
            )
            messages = result.get("messages", [])
            return [self._fetch_message(m["id"]) for m in messages if m.get("id")]
        except HttpError as exc:
            logger.error("Gmail API error: %s", exc)
            return []

    # -- Send Email --

    def send_email(self, to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> dict:
        """
        Send an email via the Gmail API.

        Args:
            to: Recipient email address (comma-separated for multiple)
            subject: Email subject
            body: Plain text email body
            cc: CC recipients (comma-separated, optional)
            bcc: BCC recipients (comma-separated, optional)

        Returns:
            dict with message_id and status, or error message
        """
        try:
            message = MIMEMultipart()
            message["To"] = to
            message["Subject"] = subject
            if cc:
                message["Cc"] = cc
            if bcc:
                message["Bcc"] = bcc

            message.attach(MIMEText(body, "plain"))

            # Encode the message
            raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

            sent = (
                self._service.users()
                .messages()
                .send(userId="me", body={"raw": raw})
                .execute()
            )

            return {
                "status": "sent",
                "message_id": sent.get("id", ""),
                "to": to,
                "subject": subject,
            }
        except HttpError as exc:
            logger.error("Gmail send error: %s", exc)
            return {"status": "error", "error": str(exc)}

    # -- Private Helpers --

    def _fetch_message(self, message_id: str) -> dict:
        """Fetch a single message and extract its text body."""
        try:
            msg = (
                self._service.users()
                .messages()
                .get(userId="me", id=message_id, format="full")
                .execute()
            )
            headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
            body = self._extract_body(msg.get("payload", {}))

            return {
                "message_id": message_id,
                "subject": headers.get("Subject", ""),
                "sender": headers.get("From", ""),
                "date": headers.get("Date", ""),
                "snippet": msg.get("snippet", ""),
                "body": body,
            }
        except HttpError as exc:
            logger.warning("Could not fetch message %s: %s", message_id, exc)
            return {}

    def _extract_body(self, payload: dict) -> str:
        """
        Recursively extract plain-text body from a Gmail message payload.
        Falls back to HTML -> strip tags if plain text is unavailable.
        """
        mime_type = payload.get("mimeType", "")

        if mime_type == "text/plain":
            data = payload.get("body", {}).get("data", "")
            return self._decode_base64(data)

        if mime_type == "text/html":
            data = payload.get("body", {}).get("data", "")
            html = self._decode_base64(data)
            return re.sub(r"<[^>]+>", " ", html).strip()

        # Multipart -- recurse into parts
        for part in payload.get("parts", []):
            result = self._extract_body(part)
            if result:
                return result

        return ""

    @staticmethod
    def _decode_base64(data: str) -> str:
        """Decode URL-safe base64 encoded email body data."""
        if not data:
            return ""
        padded = data + "=" * (4 - len(data) % 4)
        decoded = base64.urlsafe_b64decode(padded)
        return decoded.decode("utf-8", errors="replace")
