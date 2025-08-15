from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

@dataclass
class Query:
    name: str
    mode: str  # one|many|affected|script
    sql: str

class NamespaceProxy:
    def __init__(self, registry: "QueryRegistry", prefix: str):
        self._reg = registry
        self._prefix = prefix  # e.g., "bars."

    def __getattr__(self, item: str):
        name = f"{self._prefix}{item}"  # e.g., "bars.window"
        if name in self._reg._queries:
            def runner(**params):
                return self._reg.execute(name, **params)
            return runner
        # nested namespace support: e.g., "users.by"
        subprefix = name + "."
        if any(k.startswith(subprefix) for k in self._reg._queries):
            return NamespaceProxy(self._reg, subprefix)
        raise AttributeError(item)

    def names(self) -> List[str]:
        p = self._prefix
        return sorted(k[len(p):] for k in self._reg._queries if k.startswith(p))

class QueryRegistry:
    def __init__(self, conn, queries: Dict[str, Query]):
        self._conn = conn
        self._queries = queries

    def __getattr__(self, item: str):
        if item in self._queries:
            def runner(**params):
                return self.execute(item, **params)
            return runner
        # namespace proxy, e.g., "bars"
        prefix = item + "."
        if any(k.startswith(prefix) for k in self._queries):
            return NamespaceProxy(self, prefix)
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
            return dict(row) if row is not None else None
        rows = cur.fetchall()
        return [dict(r) for r in rows]
