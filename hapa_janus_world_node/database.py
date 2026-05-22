from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Optional


def now_ms() -> int:
    return int(time.time() * 1000)


def _json_dumps(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False)


def _json_loads(text: Optional[str]) -> Any:
    if text is None:
        return None
    try:
        return json.loads(text)
    except Exception:
        return None


class WorldDB:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path).expanduser().resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS world_events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    ts INTEGER NOT NULL,
                    actor_json TEXT,
                    type TEXT NOT NULL,
                    data_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS node_snapshots (
                    node_id TEXT PRIMARY KEY,
                    base_url TEXT,
                    capabilities_json TEXT,
                    health_json TEXT,
                    ok INTEGER,
                    error_json TEXT,
                    updated_ts INTEGER NOT NULL
                )
                """
            )

    def append_event(
        self,
        event_type: str,
        *,
        data: Any,
        actor: Any,
        ts: Optional[int] = None,
        event_id: Optional[str] = None,
    ) -> dict[str, Any]:
        event_type_v = str(event_type or "").strip()
        if not event_type_v:
            raise ValueError("Missing event_type")

        ts_v = int(ts) if ts is not None else now_ms()
        event_id_v = str(event_id or "").strip() or uuid.uuid4().hex

        actor_json = _json_dumps(actor) if actor is not None else None
        data_json = _json_dumps(data if data is not None else {})

        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO world_events (event_id, ts, actor_json, type, data_json) VALUES (?, ?, ?, ?, ?)",
                (event_id_v, ts_v, actor_json, event_type_v, data_json),
            )
            seq = int(cur.lastrowid)

        return {
            "seq": seq,
            "event_id": event_id_v,
            "ts": ts_v,
            "actor": actor,
            "type": event_type_v,
            "data": _json_loads(data_json) or {},
        }

    def list_events(self, *, since: int = 0, limit: int = 200) -> list[dict[str, Any]]:
        since_v = max(0, int(since))
        limit_v = max(1, min(2000, int(limit)))

        with self._connect() as conn:
            rows = conn.execute(
                "SELECT seq, event_id, ts, actor_json, type, data_json FROM world_events WHERE seq > ? ORDER BY seq ASC LIMIT ?",
                (since_v, limit_v),
            ).fetchall()

        out: list[dict[str, Any]] = []
        for r in rows:
            out.append(
                {
                    "seq": int(r["seq"]),
                    "event_id": str(r["event_id"]),
                    "ts": int(r["ts"]),
                    "actor": _json_loads(r["actor_json"]),
                    "type": str(r["type"]),
                    "data": _json_loads(r["data_json"]) or {},
                }
            )
        return out

    def list_all_events(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT seq, event_id, ts, actor_json, type, data_json FROM world_events ORDER BY seq ASC"
            ).fetchall()

        out: list[dict[str, Any]] = []
        for r in rows:
            out.append(
                {
                    "seq": int(r["seq"]),
                    "event_id": str(r["event_id"]),
                    "ts": int(r["ts"]),
                    "actor": _json_loads(r["actor_json"]),
                    "type": str(r["type"]),
                    "data": _json_loads(r["data_json"]) or {},
                }
            )
        return out

    def latest_seq(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT MAX(seq) AS s FROM world_events").fetchone()
        if not row or row["s"] is None:
            return 0
        return int(row["s"])

    def upsert_node_snapshot(
        self,
        *,
        node_id: str,
        base_url: Optional[str],
        capabilities: Any,
        health: Any,
        ok: Optional[bool],
        error: Any,
    ) -> dict[str, Any]:
        node_id_v = str(node_id or "").strip()
        if not node_id_v:
            raise ValueError("Missing node_id")

        base_url_v = str(base_url or "").strip() or None
        caps_json = _json_dumps(capabilities) if capabilities is not None else None
        health_json = _json_dumps(health) if health is not None else None
        error_json = _json_dumps(error) if error is not None else None
        ok_int = None if ok is None else (1 if bool(ok) else 0)
        ts_v = now_ms()

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO node_snapshots (node_id, base_url, capabilities_json, health_json, ok, error_json, updated_ts)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(node_id) DO UPDATE SET
                    base_url=excluded.base_url,
                    capabilities_json=excluded.capabilities_json,
                    health_json=excluded.health_json,
                    ok=excluded.ok,
                    error_json=excluded.error_json,
                    updated_ts=excluded.updated_ts
                """,
                (node_id_v, base_url_v, caps_json, health_json, ok_int, error_json, ts_v),
            )

        return {
            "node_id": node_id_v,
            "base_url": base_url_v,
            "capabilities": _json_loads(caps_json),
            "health": _json_loads(health_json),
            "ok": None if ok_int is None else bool(ok_int),
            "error": _json_loads(error_json),
            "updated_ts": ts_v,
        }

    def list_node_snapshots(self) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT node_id, base_url, capabilities_json, health_json, ok, error_json, updated_ts FROM node_snapshots ORDER BY node_id ASC"
            ).fetchall()

        out: dict[str, Any] = {}
        for r in rows:
            ok_v = r["ok"]
            out[str(r["node_id"])] = {
                "node_id": str(r["node_id"]),
                "base_url": r["base_url"],
                "capabilities": _json_loads(r["capabilities_json"]),
                "health": _json_loads(r["health_json"]),
                "ok": None if ok_v is None else bool(int(ok_v)),
                "error": _json_loads(r["error_json"]),
                "updated_ts": int(r["updated_ts"]),
            }
        return out
