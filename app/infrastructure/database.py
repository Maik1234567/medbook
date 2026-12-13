"""SQLite database access.

GoF Singleton: the process has exactly one ``Database`` object, which knows the
path to the database file and gives each thread its own connection (sqlite3 does
not allow sharing one connection between threads).
"""
from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class SingletonMeta(type):
    """Thread-safe singleton metaclass (GoF Singleton)."""

    _instances: dict = {}
    _lock = threading.Lock()

    def __call__(cls, *args: Any, **kwargs: Any):
        if cls not in cls._instances:
            with cls._lock:
                if cls not in cls._instances:
                    cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

    def reset_instance(cls) -> None:
        """Resets the instance (needed only in tests)."""
        with cls._lock:
            cls._instances.pop(cls, None)


class Database(metaclass=SingletonMeta):
    """The single access point to SQLite (Singleton)."""

    def __init__(self) -> None:
        self._path: Optional[str] = None
        self._local = threading.local()

    def configure(self, path: str) -> None:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.close()
        self._path = path
        self._local = threading.local()

    @property
    def path(self) -> str:
        if self._path is None:
            raise RuntimeError("Database is not configured; call configure(path) first")
        return self._path

    def connection(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.path, isolation_level=None, timeout=10)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA journal_mode = WAL")
            self._local.conn = conn
        return conn

    def close(self) -> None:
        conn = getattr(self._local, "conn", None)
        if conn is not None:
            conn.close()
            self._local.conn = None

    def execute(self, sql: str, params: tuple | dict = ()) -> sqlite3.Cursor:
        return self.connection().execute(sql, params)

    def query_all(self, sql: str, params: tuple | dict = ()) -> list[sqlite3.Row]:
        return self.execute(sql, params).fetchall()

    def query_one(self, sql: str, params: tuple | dict = ()) -> Optional[sqlite3.Row]:
        return self.execute(sql, params).fetchone()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Explicit transaction (Unit of Work). BEGIN IMMEDIATE locks writes for
        other connections, which rules out double-booking a slot."""
        conn = self.connection()
        if conn.in_transaction:
            yield conn
            return
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except Exception:
            conn.execute("ROLLBACK")
            raise
        else:
            conn.execute("COMMIT")

    def init_schema(self) -> None:
        self.connection().executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    def drop_all(self) -> None:
        conn = self.connection()
        conn.execute("PRAGMA foreign_keys = OFF")
        tables = [r["name"] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        for name in tables:
            conn.execute(f'DROP TABLE IF EXISTS "{name}"')
        conn.execute("PRAGMA foreign_keys = ON")
