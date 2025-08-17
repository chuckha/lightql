from __future__ import annotations
import os
import re
from datetime import datetime
from typing import List, Tuple
from . import connect

MIG_DIR_DEFAULT = os.path.join("sql", "migrations")
FILE_RE = re.compile(r"^(\d{4})_(.+)\.sql$")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TIMESTAMP NOT NULL
);
"""

def _ensure_table(conn):
    conn.executescript(SCHEMA_SQL)


def _list_files(mig_dir: str) -> List[Tuple[int, str, str]]:
    if not os.path.isdir(mig_dir):
        return []
    files = []
    for name in os.listdir(mig_dir):
        m = FILE_RE.match(name)
        if m:
            ver = int(m.group(1))
            title = m.group(2)
            files.append((ver, title, os.path.join(mig_dir, name)))
    return sorted(files, key=lambda t: t[0])


def _applied_versions(conn) -> List[int]:
    cur = conn.cursor()
    cur.execute("SELECT version FROM schema_migrations ORDER BY version")
    return [r[0] for r in cur.fetchall()]


def migrations_status(dsn: str, sql_dir: str = "sql") -> List[Tuple[int, str, str]]:
    """Return a list of (version, name, status) for all known migrations.
    status in {"applied", "pending"}
    """
    conn = connect(dsn)
    _ensure_table(conn)

    mig_dir = os.path.join(sql_dir, "migrations")
    files = _list_files(mig_dir)
    applied = set(_applied_versions(conn))
    status = [(ver, name, "applied" if ver in applied else "pending") for ver, name, _ in files]
    return status

def apply_migrations(dsn: str, sql_dir: str = "sql", limit: int | None = None) -> List[Tuple[int, str]]:
    """Apply all pending migrations in order. Returns list of (version, name) applied."""
    conn = connect(dsn)
    _ensure_table(conn)

    _ensure_table(conn)
    mig_dir = os.path.join(sql_dir, "migrations")
    files = _list_files(mig_dir)
    applied = set(_applied_versions(conn))
    to_apply = [(v, n, p) for v, n, p in files if v not in applied]
    if limit is not None:
        to_apply = to_apply[: max(0, int(limit))]
    applied_now: List[Tuple[int, str]] = []
    for ver, name, path in to_apply:
        with open(path, "r", encoding="utf-8") as f:
            sql = f.read()
        conn.executescript(sql)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO schema_migrations(version, name, applied_at) VALUES(?, ?, ?)",
            (ver, name, datetime.utcnow().isoformat(timespec="seconds")),
        )
        conn.commit()
        applied_now.append((ver, name))
    return applied_now


def create_migration(name: str, sql_dir: str = "sql") -> str:
    """Create a new forward-only migration file and return its path."""
    mig_dir = os.path.join(sql_dir, "migrations")
    os.makedirs(mig_dir, exist_ok=True)
    existing = _list_files(mig_dir)
    next_ver = (existing[-1][0] + 1) if existing else 1
    fname = f"{next_ver:04d}_{_slugify(name)}.sql"
    path = os.path.join(mig_dir, fname)
    header = (
        f"-- Migration: {name}\n-- Version: {next_ver:04d}\n-- Created: {datetime.utcnow().isoformat(timespec='seconds')}Z\n\n"
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(header)
        f.write("-- Write forward-only SQL below\n")
    return path


def _slugify(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    s = re.sub(r"_+", "_", s)
    return s.strip("_") or "migration"
