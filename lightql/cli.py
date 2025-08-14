from __future__ import annotations
import argparse
import os
from .db import connect
from .migrations import apply_migrations, migrations_status, create_migration


def main(argv=None):
    parser = argparse.ArgumentParser(prog="lightql", description="SQL queries + forward-only migrations")
    sub = parser.add_subparsers(dest="command", required=True)

    mig = sub.add_parser("migrations", help="Manage migrations")
    mig_sub = mig.add_subparsers(dest="action", required=True)

    p_status = mig_sub.add_parser("status", help="Show applied/pending migrations")
    p_status.add_argument("--sql-dir", default="sql")
    p_status.add_argument("--dsn", default=os.getenv("LIGHTQL_DATABASE_URL") or os.getenv("DATABASE_URL"))

    p_apply = mig_sub.add_parser("apply", help="Apply pending migrations")
    p_apply.add_argument("--sql-dir", default="sql")
    p_apply.add_argument("--limit", type=int, default=None)
    p_apply.add_argument("--dsn", default=os.getenv("LIGHTQL_DATABASE_URL") or os.getenv("DATABASE_URL"))

    p_create = mig_sub.add_parser("create", help="Create a new migration file")
    p_create.add_argument("name", help="Descriptive name, e.g. add_users_table")
    p_create.add_argument("--sql-dir", default="sql")

    args = parser.parse_args(argv)

    if args.command == "migrations":
        if args.action == "status":
            conn = connect(args.dsn)
            rows = migrations_status(conn, sql_dir=args.sql_dir)
            for ver, name, st in rows:
                print(f"{ver:04d}  {name:30}  {st}")
            return 0

        if args.action == "apply":
            conn = connect(args.dsn)
            applied = apply_migrations(conn, sql_dir=args.sql_dir, limit=args.limit)
            if not applied:
                print("No pending migrations.")
            else:
                for ver, name in applied:
                    print(f"applied {ver:04d} {name}")
            return 0

        if args.action == "create":
            path = create_migration(args.name, sql_dir=args.sql_dir)
            print(path)
            return 0

    parser.print_help()
    return 1
