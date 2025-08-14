from __future__ import annotations
import os
import sqlite3
from dataclasses import dataclass
from typing import Any, Optional
from urllib.parse import urlparse

@dataclass
class ConnectionWrapper:
    driver: str
    conn: Any

    def cursor(self):
        return self.conn.cursor()

    def commit(self):
        return self.conn.commit()

    def executescript(self, sql: str):
        if self.driver == "sqlite":
            return self.conn.executescript(sql)
        # Fallback: naive split; good enough for simple scripts
        cur = self.conn.cursor()
        for stmt in (s.strip() for s in sql.split(";")):
            if stmt:
                cur.execute(stmt)
        self.conn.commit()
        return cur

def connect(dsn: Optional[str] = None) -> ConnectionWrapper:
    """Create a DB-API connection from DSN (default sqlite file in CWD).

    DSN examples:
      - sqlite:///app.db
      - sqlite:///:memory:
    """
    if dsn is None:
        dsn = os.getenv("LIGHTQL_DATABASE_URL") or os.getenv("DATABASE_URL") or "sqlite:///.lightql.db"
    url = urlparse(dsn)
    scheme = url.scheme.lower()

    if scheme == "sqlite":
        path = url.path or ":memory:"
        # On windows, url.path may start with /C:/..., sqlite3 accepts that
        conn = sqlite3.connect(path, isolation_level=None)  # autocommit mode
        conn.row_factory = sqlite3.Row
        return ConnectionWrapper(driver="sqlite", conn=conn)

    raise ValueError(f"Unsupported DSN scheme: {scheme}")