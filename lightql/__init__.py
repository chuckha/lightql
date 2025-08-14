"""lightql: minimal SQL queries + migrations.

Usage (queries):
    from lightql import load_queries, connect
    conn = connect()  # or pass DSN
    q = load_queries("./sql", conn)
    rows = q.users_by_id(user_id=1)  # mode :one or :many controls return shape

Usage (CLI):
    lightql migrations status --sql-dir ./sql --dsn sqlite:///app.db
    lightql migrations apply  --sql-dir ./sql
    lightql migrations create add_users_table
"""
from .db import connect
from .queries import load_queries
from .migrations import apply_migrations, migrations_status, create_migration

__all__ = [
    "connect",
    "load_queries",
    "apply_migrations",
    "migrations_status",
    "create_migration",
]