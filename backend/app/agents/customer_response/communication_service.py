"""
CommunicationService
====================
Adapter-pattern email sending service.

The business logic layer (CustomerResponseAgent) always calls:
    CommunicationService.send(to, subject, body)

The concrete transport adapter is resolved at runtime from
settings.EMAIL_PROVIDER (mock | resend | smtp | gmail).

To add a new provider: implement EmailAdapter and register it in
_ADAPTER_REGISTRY — zero changes required elsewhere.
"""
import time
from abc import ABC, abstractmethod
from typing import Dict, Optional

from app.core.config import settings
from app.core.logging import logger


# ── Abstract Adapter ──────────────────────────────────────────────────────────

class EmailAdapter(ABC):
    """Contract that every email transport must satisfy."""

    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    @abstractmethod
    async def send(
        self,
        to: str,
        subject: str,
        body: str,
        from_address: str = "noreply@opspilot.ai",
    ) -> Dict:
        """
        Send an email and return a result dict with at minimum:
            { "delivery_status": str, "response_time_ms": int }
        """
        ...


# ── Concrete Adapters ─────────────────────────────────────────────────────────

class MockEmailAdapter(EmailAdapter):
    """
    Default adapter — simulates sending without any network calls.
    Perfect for development, tests, and demo environments.
    """

    @property
    def provider_name(self) -> str:
        return "mock"

    async def send(
        self,
        to: str,
        subject: str,
        body: str,
        from_address: str = "noreply@opspilot.ai",
    ) -> Dict:
        start = time.monotonic()
        logger.info(
            f"[MockEmailAdapter] 📧 Simulated send → TO: {to} | SUBJECT: {subject[:60]}"
        )
        elapsed_ms = int((time.monotonic() - start) * 1000)
        return {
            "delivery_status": "simulated",
            "provider": self.provider_name,
            "response_time_ms": elapsed_ms,
            "error": None,
        }


class ResendEmailAdapter(EmailAdapter):
    """
    Resend.com adapter.
    Set settings.EMAIL_PROVIDER = "resend" and settings.RESEND_API_KEY to activate.
    """

    @property
    def provider_name(self) -> str:
        return "resend"

    async def send(
        self,
        to: str,
        subject: str,
        body: str,
        from_address: str = "noreply@opspilot.ai",
    ) -> Dict:
        start = time.monotonic()
        try:
            import resend  # type: ignore
            resend.api_key = getattr(settings, "RESEND_API_KEY", "")
            resend.Emails.send({
                "from": from_address,
                "to": [to],
                "subject": subject,
                "text": body,
            })
            elapsed_ms = int((time.monotonic() - start) * 1000)
            return {"delivery_status": "delivered", "provider": self.provider_name, "response_time_ms": elapsed_ms, "error": None}
        except Exception as exc:
            elapsed_ms = int((time.monotonic() - start) * 1000)
            logger.error(f"[ResendEmailAdapter] Send failed: {exc}")
            return {"delivery_status": "failed", "provider": self.provider_name, "response_time_ms": elapsed_ms, "error": str(exc)}


class SmtpEmailAdapter(EmailAdapter):
    """
    SMTP adapter using Python's built-in smtplib.
    Configure via settings.SMTP_HOST / SMTP_PORT / SMTP_USER / SMTP_PASSWORD.
    """

    @property
    def provider_name(self) -> str:
        return "smtp"

    async def send(
        self,
        to: str,
        subject: str,
        body: str,
        from_address: str = "noreply@opspilot.ai",
    ) -> Dict:
        start = time.monotonic()
        try:
            import smtplib
            from email.mime.text import MIMEText
            msg = MIMEText(body)
            msg["Subject"] = subject
            msg["From"] = from_address
            msg["To"] = to
            host = getattr(settings, "SMTP_HOST", "localhost")
            port = int(getattr(settings, "SMTP_PORT", 587))
            with smtplib.SMTP(host, port) as server:
                user = getattr(settings, "SMTP_USER", "")
                password = getattr(settings, "SMTP_PASSWORD", "")
                if user and password:
                    server.starttls()
                    server.login(user, password)
                server.sendmail(from_address, [to], msg.as_string())
            elapsed_ms = int((time.monotonic() - start) * 1000)
            return {"delivery_status": "delivered", "provider": self.provider_name, "response_time_ms": elapsed_ms, "error": None}
        except Exception as exc:
            elapsed_ms = int((time.monotonic() - start) * 1000)
            logger.error(f"[SmtpEmailAdapter] Send failed: {exc}")
            return {"delivery_status": "failed", "provider": self.provider_name, "response_time_ms": elapsed_ms, "error": str(exc)}


class GmailApiEmailAdapter(EmailAdapter):
    """
    Gmail API adapter (stub — requires OAuth2 setup).
    Implement by injecting a google-auth credentials object via settings.
    """

    @property
    def provider_name(self) -> str:
        return "gmail"

    async def send(
        self,
        to: str,
        subject: str,
        body: str,
        from_address: str = "noreply@opspilot.ai",
    ) -> Dict:
        # Full implementation requires Google OAuth2 flow
        logger.warning("[GmailApiEmailAdapter] Gmail API not configured. Using mock fallback.")
        return await MockEmailAdapter().send(to, subject, body, from_address)


# ── Adapter Registry & Factory ────────────────────────────────────────────────

_ADAPTER_REGISTRY: Dict[str, EmailAdapter] = {
    "mock": MockEmailAdapter(),
    "resend": ResendEmailAdapter(),
    "smtp": SmtpEmailAdapter(),
    "gmail": GmailApiEmailAdapter(),
}


def get_email_adapter(provider: Optional[str] = None) -> EmailAdapter:
    """
    Returns the adapter for the requested provider name.
    Falls back to MockEmailAdapter if the provider is unknown.
    """
    name = provider or getattr(settings, "EMAIL_PROVIDER", "mock")
    adapter = _ADAPTER_REGISTRY.get(name)
    if not adapter:
        logger.warning(f"[CommunicationService] Unknown provider '{name}'. Falling back to mock.")
        adapter = _ADAPTER_REGISTRY["mock"]
    return adapter


class CommunicationService:
    """
    Thin facade over EmailAdapter.
    Business code only calls CommunicationService.send() — no provider coupling.
    """

    def __init__(self, adapter: Optional[EmailAdapter] = None):
        self._adapter = adapter or get_email_adapter()

    @property
    def provider_name(self) -> str:
        return self._adapter.provider_name

    async def send(
        self,
        to: str,
        subject: str,
        body: str,
        from_address: str = "noreply@opspilot.ai",
    ) -> Dict:
        return await self._adapter.send(to, subject, body, from_address)
