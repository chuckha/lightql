from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional

@dataclass
class Query:
    name: str
    mode: str  # one|many|affected|script
    sql: str


class QueryRegistry:
    def __init__(self, conn, queries: Dict[str, Query]):
        self._conn = conn
        self._queries = queries

    def __getattr__(self, item: str) -> Callable[..., Any]:
        if item in self._queries:
            def runner(**params):
                return self.execute(item, **params)
            return runner
        raise AttributeError(item)

    def names(self) -> List[str]:
        return sorted(self._queries.keys())

    def execute(self, name: str, **params) -> Any:
        q = self._queries[name]
        cur = self._conn.cursor()
        mode = q.mode
        if mode == "script":
            self._conn.executescript(q.sql)
            return None
        cur.execute(q.sql, params)
        if mode == "affected":
            return cur.rowcount
        if mode == "one":
            row = cur.fetchone()
            return _row_to_dict(row) if row is not None else None
        # default: many
        rows = cur.fetchall()
        return [_row_to_dict(r) for r in rows]


def _row_to_dict(row) -> Optional[dict]:
    if row is None:
        return None
    # sqlite3.Row behaves like mapping; other drivers may return tuples
    try:
        return dict(row)
    except Exception:
        # fallback: cursor.description-driven mapping not available here
        return row  # as-is
