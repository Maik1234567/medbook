"""Third-party delivery clients with their own interfaces, incompatible with Notifier.

* E-mail clients have an smtplib-like interface: ``sendmail(from, to, raw_message)``.
* The SMS gateway emulates an SMS provider's HTTP API: ``post_message(payload) -> dict``.

In development, messages are not sent anywhere; they are written to the
``instance/outbox`` folder so you can see exactly what the patient would receive.
"""
from __future__ import annotations

import json
import smtplib
import uuid
from datetime import datetime
from pathlib import Path
from typing import Protocol


class EmailClient(Protocol):
    def sendmail(self, from_addr: str, to_addrs: list[str], msg: str) -> dict: ...


class SmtpEmailClient:
    """Real delivery through an SMTP server (if MEDBOOK_SMTP_HOST is set)."""

    def __init__(self, host: str, port: int, user: str = "", password: str = "") -> None:
        self.host, self.port, self.user, self.password = host, port, user, password

    def sendmail(self, from_addr: str, to_addrs: list[str], msg: str) -> dict:
        with smtplib.SMTP(self.host, self.port, timeout=10) as smtp:
            smtp.starttls()
            if self.user:
                smtp.login(self.user, self.password)
            return smtp.sendmail(from_addr, to_addrs, msg.encode("utf-8"))


class OutboxEmailClient:
    """Dev SMTP stub: saves the message to an .eml file."""

    def __init__(self, outbox_dir: str) -> None:
        self.dir = Path(outbox_dir) / "email"

    def sendmail(self, from_addr: str, to_addrs: list[str], msg: str) -> dict:
        self.dir.mkdir(parents=True, exist_ok=True)
        name = f"{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}.eml"
        (self.dir / name).write_text(msg, encoding="utf-8")
        return {}


class RoutingEmailClient:
    """Sends through real SMTP only to real addresses; demo domains go to the outbox.

    Seeded patients have made-up addresses (patient001@example.com etc.). With a
    real SMTP server configured, reminders for them would go to non-existent
    mailboxes and bounce, so mail to MEDBOOK_DEMO_EMAIL_DOMAINS is still written
    to files and everything else is sent through SMTP.
    """

    def __init__(self, real: EmailClient, fallback: EmailClient, demo_domains: list[str]) -> None:
        self._real, self._fallback = real, fallback
        self._demo = {d.strip().lower() for d in demo_domains if d.strip()}

    def is_demo(self, address: str) -> bool:
        return address.rsplit("@", 1)[-1].strip(" >").lower() in self._demo

    def sendmail(self, from_addr: str, to_addrs: list[str], msg: str) -> dict:
        demo = [a for a in to_addrs if self.is_demo(a)]
        real = [a for a in to_addrs if not self.is_demo(a)]
        refused: dict = {}
        if demo:
            refused.update(self._fallback.sendmail(from_addr, demo, msg) or {})
        if real:
            refused.update(self._real.sendmail(from_addr, real, msg) or {})
        return refused


class SmsGatewayClient:
    """Emulates an SMS provider's HTTP API (request format as in TurboSMS)."""

    def __init__(self, outbox_dir: str) -> None:
        self.log_file = Path(outbox_dir) / "sms.log"

    def post_message(self, payload: dict) -> dict:
        recipients = payload.get("recipients") or []
        text = (payload.get("sms") or {}).get("text", "")
        if not recipients or not text:
            return {"response_code": 406, "response_status": "REQUIRED_FIELDS_MISSING"}
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": datetime.now().isoformat(timespec="seconds"), **payload},
                                ensure_ascii=False) + "\n")
        return {"response_code": 0, "response_status": "OK",
                "response_result": [{"phone": r, "message_id": uuid.uuid4().hex} for r in recipients]}
