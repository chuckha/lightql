from __future__ import annotations
import glob
import os
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

from .registry import QueryRegistry, Query

HEADER_PREFIX = "-- :name "


def _parse_sql_file(path: str) -> List[Query]:
    """Parse a .sql file with pugsql-like blocks.

    Block header format (on its own line):
        -- :name users.by_id :one
        -- :name users.list :many
        -- :name users.upsert :affected
        -- :name bootstrap :script

    Body continues until next header or EOF.
    """
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    queries: List[Query] = []
    cur_name: Optional[str] = None
    cur_mode: str = "many"
    cur_body: List[str] = []

    def flush():
        nonlocal cur_name, cur_mode, cur_body
        if cur_name is not None and cur_body:
            sql = "\n".join(cur_body).strip()
            queries.append(Query(name=cur_name, mode=cur_mode, sql=sql))
        cur_name, cur_mode, cur_body = None, "many", []

    for line in lines:
        if line.startswith(HEADER_PREFIX):
            # push previous
            flush()
            parts = line[len(HEADER_PREFIX):].strip().split()
            if not parts:
                raise ValueError(f"Malformed header in {path}: {line}")
            cur_name = parts[0]
            # modes: :one, :many, :affected, :script
            cur_mode = next((p[1:] for p in parts[1:] if p.startswith(":")), "many")
        else:
            cur_body.append(line)
    flush()
    return queries


def load_queries(sql_dir: str, conn) -> QueryRegistry:
    """Load all queries from sql_dir (excluding migrations/) into a registry.
    Recurses into subdirectories.
    """
    sql_dir = os.path.abspath(sql_dir)
    paths = [
        p for p in glob.glob(os.path.join(sql_dir, "**", "*.sql"), recursive=True)
        if os.path.normpath(p).split(os.sep)[-2] != "migrations"
    ]
    queries: Dict[str, Query] = {}
    for path in sorted(paths):
        for q in _parse_sql_file(path):
            if q.name in queries:
                raise ValueError(f"Duplicate query name: {q.name} ({path})")
            queries[q.name] = q
    return QueryRegistry(conn=conn, queries=queries)