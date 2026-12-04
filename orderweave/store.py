"""Thread-affine Relate connections and parameterized Cypher helpers.

A Relate connection belongs to the thread that opened it. FastAPI sync
routes may run on a thread pool, so we keep one read-only connection per
thread and never share it. All statements take a parameter dict; values
are never interpolated into Cypher.
"""

from __future__ import annotations

import threading
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence

import relate

from . import paths

_local = threading.local()


def jsonable(value: Any) -> Any:
    """Convert Relate/Python values into JSON-serializable forms."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    if hasattr(value, "__dict__") and type(value).__name__ in {"Node", "Relationship", "Path"}:
        return str(value)
    return str(value)


def connect(path: Path | str | None = None, *, read_only: bool = True) -> relate.Connection:
    target = str(path or paths.STORE_PATH)
    return relate.connect(target, read_only=read_only)


def close_thread_connections() -> None:
    cache: dict = getattr(_local, "cache", {})
    for conn in list(cache.values()):
        try:
            if conn is not None and not conn.closed:
                conn.close()
        except Exception:
            pass
    _local.cache = {}


def thread_connection(path: Path | str | None = None, *, read_only: bool = True) -> relate.Connection:
    target = str(path or paths.STORE_PATH)
    key = (target, read_only)
    cache = getattr(_local, "cache", None)
    if cache is None:
        cache = {}
        _local.cache = cache
    conn = cache.get(key)
    if conn is None or getattr(conn, "closed", False):
        conn = relate.connect(target, read_only=read_only)
        cache[key] = conn
    return conn


def execute(
    cypher: str,
    params: Optional[Mapping[str, Any]] = None,
    *,
    path: Path | str | None = None,
    read_only: bool = True,
    conn: Optional[relate.Connection] = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run one parameterized statement and return (rows, stats)."""
    if conn is None:
        conn = thread_connection(path, read_only=read_only)
    cur = conn.execute(cypher, dict(params or {}))
    rows = [jsonable(dict(row)) for row in cur]
    stats = dict(cur.stats or {})
    return rows, stats


def execute_on(conn: relate.Connection, cypher: str, params: Optional[Mapping[str, Any]] = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    return execute(cypher, params, conn=conn)


def scalar(cypher: str, params: Optional[Mapping[str, Any]] = None, *, path: Path | str | None = None, read_only: bool = True, conn: Optional[relate.Connection] = None) -> Any:
    rows, _ = execute(cypher, params, path=path, read_only=read_only, conn=conn)
    if not rows:
        return None
    row = rows[0]
    return next(iter(row.values())) if row else None


def batched(items: Sequence[Any], size: int = 50) -> Iterable[Sequence[Any]]:
    for i in range(0, len(items), size):
        yield items[i : i + size]
