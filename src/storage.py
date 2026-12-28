# FILE_BUILD: bld-20261227T1022Z-5c8e1a4d | src/storage.py
import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import DEFAULT_POLL_INTERVAL_SEC, INSTANCES_JSON, SUPERADMIN_DB_PATH

VALID_SERVICE_TYPES = ("ac", "ventilation")


def _utc_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_service_type(val: Any) -> str:
    s = str(val or "").strip().lower()
    if s in ("vent", "ventilation", "prana", "prana_local_bridge", "recuperator"):
        return "ventilation"
    return "ac"


class SuperadminStore:
    def __init__(self, db_path: str = SUPERADMIN_DB_PATH) -> None:
        self.db_path = str(db_path or SUPERADMIN_DB_PATH)
        self._lock = threading.RLock()
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=10.0)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock, self._conn:
            if self.db_path != ":memory:":
                self._conn.execute("PRAGMA journal_mode=WAL;")
                self._conn.execute("PRAGMA synchronous=NORMAL;")
            self._conn.execute("PRAGMA busy_timeout=5000;")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS instances (
                    instance_id TEXT PRIMARY KEY,
                    display_name TEXT NOT NULL DEFAULT '',
                    service_type TEXT NOT NULL DEFAULT 'ac',
                    internal_url TEXT NOT NULL,
                    external_url TEXT NOT NULL DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 1,
                    sort_order INTEGER NOT NULL DEFAULT 100,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS poll_snapshots (
                    instance_id TEXT PRIMARY KEY,
                    online INTEGER NOT NULL DEFAULT 0,
                    http_status INTEGER NOT NULL DEFAULT 0,
                    error_text TEXT NOT NULL DEFAULT '',
                    version TEXT NOT NULL DEFAULT '',
                    instance_name TEXT NOT NULL DEFAULT '',
                    ha_location_name TEXT NOT NULL DEFAULT '',
                    service_type TEXT NOT NULL DEFAULT '',
                    appliance_type TEXT NOT NULL DEFAULT '',
                    uptime_sec INTEGER,
                    sandbox INTEGER,
                    db_ok INTEGER,
                    ha_ok INTEGER,
                    rooms_count INTEGER,
                    last_cron_at TEXT NOT NULL DEFAULT '',
                    last_cron_ok INTEGER,
                    health_state TEXT NOT NULL DEFAULT 'offline',
                    health_reason TEXT NOT NULL DEFAULT '',
                    raw_json TEXT NOT NULL DEFAULT '{}',
                    polled_at TEXT NOT NULL
                )
                """
            )
            cols = {str(r["name"]) for r in self._conn.execute("PRAGMA table_info(poll_snapshots)").fetchall()}
            if "appliance_type" not in cols:
                self._conn.execute("ALTER TABLE poll_snapshots ADD COLUMN appliance_type TEXT NOT NULL DEFAULT ''")
            if "uptime_sec" not in cols:
                self._conn.execute("ALTER TABLE poll_snapshots ADD COLUMN uptime_sec INTEGER")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS clone_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    mode TEXT NOT NULL DEFAULT 'full',
                    ok INTEGER NOT NULL DEFAULT 0,
                    summary TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """
            )

    def close(self) -> None:
        with self._lock:
            try:
                if self.db_path != ":memory:":
                    self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            except sqlite3.Error:
                pass
            try:
                self._conn.close()
            except sqlite3.Error:
                pass

    def health_check(self) -> bool:
        with self._lock:
            try:
                row = self._conn.execute("SELECT 1").fetchone()
                return bool(row and row[0] == 1)
            except sqlite3.Error:
                return False

    def get_setting(self, key: str, default: str = "") -> str:
        with self._lock:
            row = self._conn.execute("SELECT value FROM settings WHERE key=?", (str(key),)).fetchone()
            return str(row["value"]) if row else default

    def set_setting(self, key: str, value: str) -> None:
        now = _utc_iso()
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO settings(key, value, updated_at) VALUES (?, ?, ?)",
                (str(key), str(value), now),
            )

    def get_poll_interval_sec(self) -> int:
        raw = self.get_setting("poll_interval_sec", "")
        try:
            val = int(raw)
            return max(15, min(86400, val))
        except (TypeError, ValueError):
            return DEFAULT_POLL_INTERVAL_SEC

    def set_poll_interval_sec(self, sec: int) -> int:
        clamped = max(15, min(86400, int(sec)))
        self.set_setting("poll_interval_sec", str(clamped))
        return clamped

    def seed_instances_from_env(self, raw_json: str | None = None) -> int:
        txt = INSTANCES_JSON if raw_json is None else str(raw_json or "").strip()
        if not txt:
            return 0
        try:
            items = json.loads(txt)
        except (json.JSONDecodeError, TypeError, ValueError):
            return 0
        if not isinstance(items, list):
            return 0
        added = 0
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            iid = str(item.get("id") or item.get("instance_id") or "").strip()
            internal_url = str(item.get("internal_url") or item.get("url") or "").strip().rstrip("/")
            if not iid or not internal_url:
                continue
            if self.get_instance(iid) is not None:
                continue
            self.upsert_instance(
                instance_id=iid,
                display_name=str(item.get("name") or item.get("display_name") or iid).strip(),
                service_type=normalize_service_type(item.get("service_type") or item.get("type")),
                internal_url=internal_url,
                external_url=str(item.get("external_url") or "").strip().rstrip("/"),
                enabled=bool(item.get("enabled", True)),
                sort_order=int(item.get("sort_order", (idx + 1) * 10)),
            )
            added += 1
        return added

    def list_instances(self, *, only_enabled: bool = False) -> list[dict[str, Any]]:
        sql = "SELECT * FROM instances"
        if only_enabled:
            sql += " WHERE enabled = 1"
        sql += " ORDER BY sort_order ASC, instance_id ASC"
        with self._lock:
            rows = self._conn.execute(sql).fetchall()
            return [dict(r) for r in rows]

    def get_instance(self, instance_id: str) -> dict[str, Any] | None:
        iid = str(instance_id or "").strip()
        if not iid:
            return None
        with self._lock:
            row = self._conn.execute("SELECT * FROM instances WHERE instance_id=?", (iid,)).fetchone()
            return dict(row) if row else None

    def upsert_instance(
        self,
        *,
        instance_id: str,
        display_name: str,
        service_type: str,
        internal_url: str,
        external_url: str = "",
        enabled: bool = True,
        sort_order: int = 100,
    ) -> dict[str, Any]:
        iid = str(instance_id or "").strip()
        i_url = str(internal_url or "").strip().rstrip("/")
        if not iid:
            raise ValueError("instance_id обязателен")
        if not i_url or not (i_url.startswith("http://") or i_url.startswith("https://")):
            raise ValueError("internal_url должен начинаться с http:// или https://")
        e_url = str(external_url or "").strip().rstrip("/")
        if e_url and not (e_url.startswith("http://") or e_url.startswith("https://")):
            raise ValueError("external_url должен начинаться с http:// или https://")
        stype = normalize_service_type(service_type)
        dname = str(display_name or iid).strip() or iid
        now = _utc_iso()
        with self._lock, self._conn:
            cur = self._conn.execute("SELECT created_at FROM instances WHERE instance_id=?", (iid,)).fetchone()
            created_at = str(cur["created_at"]) if cur else now
            self._conn.execute(
                """
                INSERT OR REPLACE INTO instances(
                    instance_id, display_name, service_type, internal_url, external_url,
                    enabled, sort_order, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (iid, dname, stype, i_url, e_url, 1 if enabled else 0, int(sort_order), created_at, now),
            )
        return self.get_instance(iid) or {}

    def delete_instance(self, instance_id: str) -> bool:
        iid = str(instance_id or "").strip()
        if not iid:
            return False
        with self._lock, self._conn:
            cur = self._conn.execute("DELETE FROM instances WHERE instance_id=?", (iid,))
            self._conn.execute("DELETE FROM poll_snapshots WHERE instance_id=?", (iid,))
            return cur.rowcount > 0

    def save_poll_snapshot(self, snap: dict[str, Any]) -> None:
        iid = str(snap.get("instance_id") or "").strip()
        if not iid:
            return
        uptime_raw = snap.get("uptime_sec")
        uptime_val = int(uptime_raw) if uptime_raw is not None else None
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO poll_snapshots(
                    instance_id, online, http_status, error_text, version,
                    instance_name, ha_location_name, service_type, appliance_type, uptime_sec,
                    sandbox, db_ok, ha_ok, rooms_count, last_cron_at, last_cron_ok,
                    health_state, health_reason, raw_json, polled_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    iid,
                    1 if snap.get("online") else 0,
                    int(snap.get("http_status") or 0),
                    str(snap.get("error_text") or ""),
                    str(snap.get("version") or ""),
                    str(snap.get("instance_name") or ""),
                    str(snap.get("ha_location_name") or ""),
                    str(snap.get("service_type") or ""),
                    str(snap.get("appliance_type") or ""),
                    uptime_val,
                    None if snap.get("sandbox") is None else (1 if snap.get("sandbox") else 0),
                    None if snap.get("db_ok") is None else (1 if snap.get("db_ok") else 0),
                    None if snap.get("ha_ok") is None else (1 if snap.get("ha_ok") else 0),
                    None if snap.get("rooms_count") is None else int(snap.get("rooms_count")),
                    str(snap.get("last_cron_at") or ""),
                    None if snap.get("last_cron_ok") is None else (1 if snap.get("last_cron_ok") else 0),
                    str(snap.get("health_state") or "offline"),
                    str(snap.get("health_reason") or ""),
                    json.dumps(snap.get("raw") or {}, ensure_ascii=False),
                    str(snap.get("polled_at") or _utc_iso()),
                ),
            )

    def list_instances_with_snapshots(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT
                    i.*,
                    p.online, p.http_status, p.error_text, p.version,
                    p.instance_name AS snap_instance_name,
                    p.ha_location_name, p.service_type AS snap_service_type,
                    p.appliance_type, p.uptime_sec,
                    p.sandbox, p.db_ok, p.ha_ok, p.rooms_count,
                    p.last_cron_at, p.last_cron_ok,
                    p.health_state, p.health_reason, p.polled_at
                FROM instances i
                LEFT JOIN poll_snapshots p ON p.instance_id = i.instance_id
                ORDER BY i.sort_order ASC, i.instance_id ASC
                """
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                d["effective_name"] = str(d.get("snap_instance_name") or d.get("display_name") or d.get("instance_id") or "")
                d["effective_type"] = normalize_service_type(d.get("snap_service_type") or d.get("appliance_type") or d.get("service_type"))
                out.append(d)
            return out

    def add_clone_history(self, *, source_id: str, target_id: str, mode: str, ok: bool, summary: str) -> None:
        now = _utc_iso()
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO clone_history(source_id, target_id, mode, ok, summary, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (source_id, target_id, mode, 1 if ok else 0, summary, now),
            )

    def list_clone_history(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM clone_history ORDER BY id DESC LIMIT ?",
                (max(1, min(100, int(limit))),),
            ).fetchall()
            return [dict(r) for r in rows]
# BUILD_END: bld-20261227T1022Z-5c8e1a4d | src/storage.py | support appliance_type, uptime_sec, and extended service_type normalization
