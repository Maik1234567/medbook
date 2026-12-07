"""Репозиторії журналу сповіщень і журналу подій (аудиту)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any, Optional

from app.domain.entities import Notification
from app.domain.enums import NotificationChannel

from .base import BaseRepository, dt_from_db, dt_to_db

N_SELECT = """
SELECT n.*, u.full_name AS user_name FROM notifications n JOIN users u ON u.id = n.user_id
"""


class NotificationRepository(BaseRepository[Notification]):

    def _to_entity(self, row: sqlite3.Row) -> Notification:
        return Notification(
            id=row["id"], user_id=row["user_id"], channel=NotificationChannel(row["channel"]),
            recipient=row["recipient"], subject=row["subject"], body=row["body"], status=row["status"],
            event=row["event"], created_at=dt_from_db(row["created_at"]), user_name=row["user_name"])

    def add(self, n: Notification) -> Notification:
        cur = self.db.execute(
            "INSERT INTO notifications (user_id, channel, recipient, subject, body, status, event, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (n.user_id, n.channel.value, n.recipient, n.subject, n.body, n.status, n.event,
             dt_to_db(n.created_at or datetime.now().replace(microsecond=0))))
        n.id = cur.lastrowid
        return n

    def for_user(self, user_id: int, limit: int = 100) -> list[Notification]:
        return self._fetch_all(N_SELECT + " WHERE n.user_id = ? ORDER BY n.id DESC LIMIT ?", (user_id, limit))

    def latest(self, channel: Optional[str] = None, limit: int = 300) -> list[Notification]:
        if channel:
            return self._fetch_all(N_SELECT + " WHERE n.channel = ? ORDER BY n.id DESC LIMIT ?", (channel, limit))
        return self._fetch_all(N_SELECT + " ORDER BY n.id DESC LIMIT ?", (limit,))

    def count_sent(self) -> int:
        return self.db.query_one("SELECT COUNT(*) AS n FROM notifications WHERE status = 'sent'")["n"]


class AuditLogRepository(BaseRepository[dict]):

    def _to_entity(self, row: sqlite3.Row) -> dict:
        return {"id": row["id"], "event": row["event"], "payload": json.loads(row["payload"]),
                "created_at": row["created_at"][:16]}

    def add(self, event: str, payload: dict[str, Any], at: datetime) -> None:
        self.db.execute("INSERT INTO audit_log (event, payload, created_at) VALUES (?, ?, ?)",
                        (event, json.dumps(payload, ensure_ascii=False, default=str), dt_to_db(at)))

    def latest(self, limit: int = 300) -> list[dict]:
        return self._fetch_all("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))
