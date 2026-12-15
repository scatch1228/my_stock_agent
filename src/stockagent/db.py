from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .brokers.base import Quote

STOCK_CODE_RE = re.compile(r"^[0-9A-Z]{6}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS watchlist (
    stock_code TEXT PRIMARY KEY,
    added_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quotes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    stock_code    TEXT NOT NULL,
    stock_name    TEXT,
    fetched_at    TEXT NOT NULL,
    price         INTEGER,
    change_amount INTEGER,
    change_rate   REAL,
    volume        INTEGER,
    per           REAL,
    pbr           REAL,
    raw_json      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_quotes_code_time ON quotes (stock_code, fetched_at);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Repository:
    def __init__(self, path: Path | str):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path))
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)

    def close(self) -> None:
        self._conn.close()

    # watchlist
    def add_watch(self, code: str) -> None:
        if not STOCK_CODE_RE.match(code):
            raise ValueError(f"Invalid stock code: {code!r} (expected 6 characters)")
        with self._conn:
            self._conn.execute(
                "INSERT OR IGNORE INTO watchlist (stock_code, added_at) VALUES (?, ?)", (code, _now())
            )

    def remove_watch(self, code: str) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM watchlist WHERE stock_code = ?", (code,))

    def list_watch(self) -> list[str]:
        rows = self._conn.execute("SELECT stock_code FROM watchlist ORDER BY added_at, stock_code")
        return [r["stock_code"] for r in rows]

    # quotes
    def save_quote(self, q: Quote) -> None:
        with self._conn:
            self._conn.execute(
                """INSERT INTO quotes (stock_code, stock_name, fetched_at, price, change_amount,
                                       change_rate, volume, per, pbr, raw_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (q.stock_code, q.stock_name, _now(), q.price, q.change_amount, q.change_rate,
                 q.volume, q.per, q.pbr, json.dumps(q.raw, ensure_ascii=False)),
            )

    def latest_quotes(self) -> list[sqlite3.Row]:
        return list(self._conn.execute(
            """SELECT q.* FROM quotes q
               JOIN (SELECT stock_code, MAX(id) AS max_id FROM quotes GROUP BY stock_code) m
                 ON q.id = m.max_id
               ORDER BY q.stock_code"""
        ))
