import sqlite3
import threading
import time
from typing import Dict, List, Optional, Tuple


class Storage:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS checks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    url TEXT NOT NULL,
                    method TEXT NOT NULL,
                    status_code INTEGER,
                    ok INTEGER NOT NULL,
                    latency_ms INTEGER,
                    checked_at INTEGER NOT NULL,
                    error TEXT
                )
                """
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_checks_name_time ON checks (name, checked_at)"
            )

    def record_check(
        self,
        name: str,
        url: str,
        method: str,
        status_code: Optional[int],
        ok: bool,
        latency_ms: Optional[int],
        error: Optional[str],
    ) -> None:
        checked_at = int(time.time())
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO checks (name, url, method, status_code, ok, latency_ms, checked_at, error)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    url,
                    method,
                    status_code,
                    1 if ok else 0,
                    latency_ms,
                    checked_at,
                    error,
                ),
            )

    def get_latest_statuses(self) -> List[sqlite3.Row]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT c.*
                FROM checks c
                JOIN (
                    SELECT name, MAX(checked_at) AS max_time
                    FROM checks
                    GROUP BY name
                ) m
                ON c.name = m.name AND c.checked_at = m.max_time
                ORDER BY c.name ASC
                """
            ).fetchall()
        return rows

    def get_uptime_percent(self, name: str, window_hours: int) -> Tuple[float, int]:
        now = int(time.time())
        window_start = now - window_hours * 3600
        with self._lock:
            row = self._conn.execute(
                """
                SELECT COUNT(*) AS total, SUM(ok) AS ok_count
                FROM checks
                WHERE name = ? AND checked_at >= ?
                """,
                (name, window_start),
            ).fetchone()
        total = row["total"] or 0
        ok_count = row["ok_count"] or 0
        if total == 0:
            return 0.0, 0
        return (ok_count / total) * 100.0, total

    def get_incidents(self, window_hours: int) -> List[sqlite3.Row]:
        now = int(time.time())
        window_start = now - window_hours * 3600
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT *
                FROM checks
                WHERE ok = 0 AND checked_at >= ?
                ORDER BY checked_at DESC
                """,
                (window_start,),
            ).fetchall()
        return rows
