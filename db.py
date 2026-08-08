"""
SQLite storage: one row per target (domain), one row per discovered item
(subdomain, URL, IP, etc.) tagged with which category and tool found it.
Dedup is enforced at the DB level so re-scanning never creates duplicates.
"""

import sqlite3
import time
from contextlib import contextmanager

DB_PATH = "recon.db"


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS targets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT UNIQUE NOT NULL,
                created_at REAL NOT NULL,
                last_scanned_at REAL,
                status TEXT NOT NULL DEFAULT 'idle'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                tool TEXT NOT NULL,
                value TEXT NOT NULL,
                found_at REAL NOT NULL,
                FOREIGN KEY(target_id) REFERENCES targets(id),
                UNIQUE(target_id, category, value)
            )
        """)
        conn.commit()


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def get_or_create_target(domain: str) -> int:
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM targets WHERE domain = ?", (domain,)).fetchone()
        if row:
            return row["id"]
        cur = conn.execute(
            "INSERT INTO targets (domain, created_at, status) VALUES (?, ?, 'idle')",
            (domain, time.time()),
        )
        conn.commit()
        return cur.lastrowid


def set_target_status(domain: str, status: str):
    with get_conn() as conn:
        conn.execute(
            "UPDATE targets SET status = ?, last_scanned_at = ? WHERE domain = ?",
            (status, time.time(), domain),
        )
        conn.commit()


def save_results(domain: str, category: str, tool_results: dict[str, list[str]]):
    """tool_results: {tool_name: [values]} — inserts, ignoring duplicates."""
    target_id = get_or_create_target(domain)
    now = time.time()
    with get_conn() as conn:
        for tool, values in tool_results.items():
            for value in values:
                conn.execute(
                    "INSERT OR IGNORE INTO results (target_id, category, tool, value, found_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (target_id, category, tool, value, now),
                )
        conn.commit()


def list_targets() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT t.domain, t.status, t.created_at, t.last_scanned_at,
                   COUNT(r.id) as total_results
            FROM targets t
            LEFT JOIN results r ON r.target_id = t.id
            GROUP BY t.id
            ORDER BY t.last_scanned_at DESC NULLS LAST, t.created_at DESC
        """).fetchall()
        return [dict(r) for r in rows]


def get_target_results(domain: str) -> dict | None:
    with get_conn() as conn:
        target = conn.execute("SELECT * FROM targets WHERE domain = ?", (domain,)).fetchone()
        if not target:
            return None
        rows = conn.execute(
            "SELECT category, tool, value FROM results WHERE target_id = ? ORDER BY category, value",
            (target["id"],),
        ).fetchall()

    by_category: dict[str, list[dict]] = {}
    for r in rows:
        by_category.setdefault(r["category"], []).append({"value": r["value"], "tool": r["tool"]})

    return {
        "domain": target["domain"],
        "status": target["status"],
        "created_at": target["created_at"],
        "last_scanned_at": target["last_scanned_at"],
        "categories": by_category,
    }


def delete_target(domain: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM targets WHERE domain = ?", (domain,)).fetchone()
        if not row:
            return False
        conn.execute("DELETE FROM results WHERE target_id = ?", (row["id"],))
        conn.execute("DELETE FROM targets WHERE id = ?", (row["id"],))
        conn.commit()
        return True
