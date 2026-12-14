"""GoF Adapter: fit third-party clients to the Notifier interface.

The rest of the system works only with Notifier.send(Message). If the clinic
changes its SMS provider, a new adapter is enough (Protected Variations).
"""
from __future__ import annotations

import re
from email.message import EmailMessage

from app.domain.entities import Message
from app.domain.enums import NotificationChannel

from .gateways import EmailClient, SmsGatewayClient
from .notifier import DeliveryResult, Notifier


class EmailNotifierAdapter(Notifier):
    channel = NotificationChannel.EMAIL

    def __init__(self, client: EmailClient, sender: str = "MedBook <no-reply@medbook.ua>") -> None:
        self._client = client
        self._sender = sender

    def send(self, message: Message) -> DeliveryResult:
        if not message.email:
            return DeliveryResult(False, info="Немає e-mail адреси")
        mime = EmailMessage()
        mime["From"] = self._sender
        mime["To"] = message.email
        mime["Subject"] = message.subject
        mime.set_content(message.body)
        refused = self._client.sendmail(self._sender, [message.email], mime.as_string())
        return DeliveryResult(not refused, recipient=message.email)


class SmsNotifierAdapter(Notifier):
    channel = NotificationChannel.SMS
    MAX_LEN = 300

    def __init__(self, gateway: SmsGatewayClient, sender_name: str = "MedBook") -> None:
        self._gateway = gateway
        self._sender = sender_name

    @staticmethod
    def normalize_phone(phone: str) -> str:
        digits = re.sub(r"\D", "", phone or "")
        if digits.startswith("0") and len(digits) == 10:
            digits = "38" + digits
        return digits

    def send(self, message: Message) -> DeliveryResult:
        phone = self.normalize_phone(message.phone)
        if len(phone) < 11:
            return DeliveryResult(False, info="Немає коректного номера телефону")
        text = f"{message.subject}. {message.body}"[: self.MAX_LEN]
        response = self._gateway.post_message({"recipients": [phone],
                                               "sms": {"sender": self._sender, "text": text}})
        ok = response.get("response_code") == 0
        return DeliveryResult(ok, recipient="+" + phone, info=response.get("response_status", ""))
