# FILE_BUILD: bld-20270101T1140Z-3a7c9e2f | src/storage.py
import ipaddress
import json
import sqlite3
import threading

from crypto_keys import generate_ed25519_keypair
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
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ha_hosts (
                    ha_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL DEFAULT '',
                    internal_host TEXT NOT NULL DEFAULT '',
                    ha_url TEXT NOT NULL DEFAULT '',
                    browser_url TEXT NOT NULL DEFAULT '',
                    ha_ok INTEGER,
                    supervisor_ok INTEGER,
                    oauth_refresh_token_enc TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS controller_keys (
                    kid TEXT PRIMARY KEY,
                    privkey_b64 TEXT NOT NULL,
                    pubkey_b64 TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                )
                """
            )
            inst_cols = {str(r["name"]) for r in self._conn.execute("PRAGMA table_info(instances)").fetchall()}
            for col_name, col_def in (
                ("ha_id", "TEXT NOT NULL DEFAULT ''"),
                ("instance_uuid", "TEXT NOT NULL DEFAULT ''"),
                ("host_id", "TEXT NOT NULL DEFAULT ''"),
                ("runtime_mode", "TEXT NOT NULL DEFAULT ''"),
                ("trusted_kid", "TEXT NOT NULL DEFAULT ''"),
                ("paired_at", "TEXT NOT NULL DEFAULT ''"),
            ):
                if col_name not in inst_cols:
                    self._conn.execute(f"ALTER TABLE instances ADD COLUMN {col_name} {col_def}")
            ha_cols = {str(r["name"]) for r in self._conn.execute("PRAGMA table_info(ha_hosts)").fetchall()}
            if "internal_host" not in ha_cols:
                self._conn.execute("ALTER TABLE ha_hosts ADD COLUMN internal_host TEXT NOT NULL DEFAULT ''")
            snap_cols = {str(r["name"]) for r in self._conn.execute("PRAGMA table_info(poll_snapshots)").fetchall()}
            for col_name, col_def in (
                ("instance_uuid", "TEXT NOT NULL DEFAULT ''"),
                ("host_id", "TEXT NOT NULL DEFAULT ''"),
                ("runtime_mode", "TEXT NOT NULL DEFAULT ''"),
                ("listen_ports", "TEXT NOT NULL DEFAULT ''"),
            ):
                if col_name not in snap_cols:
                    self._conn.execute(f"ALTER TABLE poll_snapshots ADD COLUMN {col_name} {col_def}")
            self._conn.execute("DELETE FROM poll_snapshots WHERE instance_id NOT IN (SELECT instance_id FROM instances)")

    def close(self) -> None:
        with self._lock:
            try:
                if self.db_path != ":memory:":
                    self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            except sqlite3.Error as exc:
                _ = str(exc)
            try:
                self._conn.close()
            except sqlite3.Error as exc:
                _ = str(exc)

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
        ha_id: str | None = None,
        instance_uuid: str | None = None,
        host_id: str | None = None,
        runtime_mode: str | None = None,
        trusted_kid: str | None = None,
        paired_at: str | None = None,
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
            cur = self._conn.execute(
                "SELECT created_at, ha_id, instance_uuid, host_id, runtime_mode, trusted_kid, paired_at FROM instances WHERE instance_id=?",
                (iid,),
            ).fetchone()
            created_at = str(cur["created_at"]) if cur else now
            eff_ha_id = str(cur["ha_id"] or "") if (ha_id is None and cur) else str(ha_id or "").strip()
            eff_uuid = str(cur["instance_uuid"] or "") if (instance_uuid is None and cur) else str(instance_uuid or "").strip()
            eff_host = str(cur["host_id"] or "") if (host_id is None and cur) else str(host_id or "").strip()
            eff_rt = str(cur["runtime_mode"] or "") if (runtime_mode is None and cur) else str(runtime_mode or "").strip()
            eff_kid = str(cur["trusted_kid"] or "") if (trusted_kid is None and cur) else str(trusted_kid or "").strip()
            eff_paired = str(cur["paired_at"] or "") if (paired_at is None and cur) else str(paired_at or "").strip()
            self._conn.execute(
                """
                INSERT OR REPLACE INTO instances(
                    instance_id, display_name, service_type, internal_url, external_url,
                    enabled, sort_order, created_at, updated_at,
                    ha_id, instance_uuid, host_id, runtime_mode, trusted_kid, paired_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    iid, dname, stype, i_url, e_url, 1 if enabled else 0, int(sort_order), created_at, now,
                    eff_ha_id, eff_uuid, eff_host, eff_rt, eff_kid, eff_paired,
                ),
            )
        return self.get_instance(iid) or {}

    def clear_instance_trust(self, instance_id: str) -> bool:
        iid = str(instance_id or "").strip()
        if not iid:
            return False
        now = _utc_iso()
        with self._lock, self._conn:
            cur = self._conn.execute(
                "UPDATE instances SET trusted_kid='', paired_at='', updated_at=? WHERE instance_id=? AND (trusted_kid != '' OR paired_at != '')",
                (now, iid),
            )
            return cur.rowcount > 0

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
            prev = self._conn.execute(
                """
                SELECT version, instance_name, ha_location_name, service_type, appliance_type,
                       instance_uuid, host_id, runtime_mode, listen_ports
                FROM poll_snapshots WHERE instance_id=?
                """,
                (iid,),
            ).fetchone()
            def _keep(key: str) -> str:
                val = str(snap.get(key) or "").strip()
                if val:
                    return val
                return str(prev[key] or "") if prev else ""

            self._conn.execute(
                """
                INSERT OR REPLACE INTO poll_snapshots(
                    instance_id, online, http_status, error_text, version,
                    instance_name, ha_location_name, service_type, appliance_type, uptime_sec,
                    sandbox, db_ok, ha_ok, rooms_count, last_cron_at, last_cron_ok,
                    health_state, health_reason, raw_json, polled_at,
                    instance_uuid, host_id, runtime_mode, listen_ports
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    iid,
                    1 if snap.get("online") else 0,
                    int(snap.get("http_status") or 0),
                    str(snap.get("error_text") or ""),
                    _keep("version"),
                    _keep("instance_name"),
                    _keep("ha_location_name"),
                    _keep("service_type"),
                    _keep("appliance_type"),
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
                    _keep("instance_uuid"),
                    _keep("host_id"),
                    _keep("runtime_mode"),
                    _keep("listen_ports"),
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
                    p.health_state, p.health_reason, p.raw_json, p.polled_at, p.listen_ports
                FROM instances i
                LEFT JOIN poll_snapshots p ON p.instance_id = i.instance_id
                ORDER BY i.sort_order ASC, i.instance_id ASC
                """
            ).fetchall()
            out: list[dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                raw_s = d.pop("raw_json", None)
                ha_err = ""
                ha_tgt = ""
                if raw_s:
                    try:
                        raw_obj = json.loads(raw_s)
                        if isinstance(raw_obj, dict):
                            ha_err = str(raw_obj.get("ha_error") or "").strip()
                            ha_tgt = str(raw_obj.get("ha_target") or "").strip()
                    except (TypeError, ValueError, json.JSONDecodeError):
                        pass
                d["ha_error"] = ha_err
                d["ha_target"] = ha_tgt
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

    @staticmethod
    def parse_probe_ports(raw: Any, *, max_ports: int = 64) -> list[int]:
        if isinstance(raw, (list, tuple)):
            parts = [str(x).strip() for x in raw]
        else:
            parts = [p.strip() for p in str(raw or "").replace(";", ",").replace("\n", ",").split(",")]
        out: list[int] = []
        for s in parts:
            if not s:
                continue
            if "-" in s:
                bounds = [b.strip() for b in s.split("-", 1)]
                if len(bounds) != 2 or not bounds[0] or not bounds[1]:
                    raise ValueError(f"Некорректный диапазон портов: {s}")
                try:
                    p_start = int(bounds[0])
                    p_end = int(bounds[1])
                except ValueError as exc:
                    raise ValueError(f"Некорректный диапазон портов: {s}") from exc
                if p_start < 1 or p_end > 65535 or p_start > p_end:
                    raise ValueError(f"Диапазон портов вне 1-65535 или перевёрнут: {s}")
                if (p_end - p_start + 1) > max_ports:
                    raise ValueError(f"Слишком широкий диапазон {s} (максимум {max_ports} портов).")
                for p in range(p_start, p_end + 1):
                    if p not in out:
                        out.append(p)
                        if len(out) > max_ports:
                            raise ValueError(f"Слишком много портов для fastprobe (максимум {max_ports}).")
            else:
                try:
                    p = int(s)
                except ValueError as exc:
                    raise ValueError(f"Некорректный порт: {s}") from exc
                if p < 1 or p > 65535:
                    raise ValueError(f"Порт вне диапазона 1-65535: {p}")
                if p not in out:
                    out.append(p)
                    if len(out) > max_ports:
                        raise ValueError(f"Слишком много портов для fastprobe (максимум {max_ports}).")
        if not out:
            raise ValueError("Укажите хотя бы один порт для fastprobe.")
        return out

    def get_probe_ports(self) -> list[int]:
        raw = self.get_setting("fastprobe_ports", "")
        if not raw.strip():
            return [8098, 8099]
        try:
            return self.parse_probe_ports(raw, max_ports=64)
        except ValueError:
            return [8098, 8099]

    def set_probe_ports(self, raw: Any) -> list[int]:
        out = self.parse_probe_ports(raw, max_ports=64)
        self.set_setting("fastprobe_ports", ",".join(str(p) for p in out))
        return out

    @staticmethod
    def validate_netscan_cidr(cidr_str: str) -> ipaddress.IPv4Network:
        net = ipaddress.ip_network(str(cidr_str or "").strip(), strict=False)
        if not isinstance(net, ipaddress.IPv4Network):
            raise ValueError(f"Netscan поддерживает только IPv4-подсети: {cidr_str}")
        if net.is_unspecified or net.is_loopback or net.is_multicast:
            raise ValueError(f"Подсеть {net} запрещена для Netscan.")
        if net.prefixlen < 24:
            raise ValueError(f"Подсеть {net} слишком широкая для Netscan (максимум /24).")
        return net

    def get_controller_cidrs(self) -> list[dict[str, Any]]:
        raw = self.get_setting("controller_cidrs_json", "")
        if not raw.strip():
            return [{"cidr": "192.168.1.0/24", "label": "Локальная сеть", "enabled": False}]
        try:
            items = json.loads(raw)
        except (json.JSONDecodeError, TypeError, ValueError):
            items = []
        out: list[dict[str, Any]] = []
        seen: set[str] = set()
        for it in items if isinstance(items, list) else []:
            if not isinstance(it, dict):
                continue
            c_raw = str(it.get("cidr") or "").strip()
            if not c_raw:
                continue
            try:
                norm = str(ipaddress.ip_network(c_raw, strict=False))
            except ValueError:
                continue
            if norm in seen:
                continue
            seen.add(norm)
            out.append(
                {
                    "cidr": norm,
                    "label": str(it.get("label") or "").strip(),
                    "enabled": bool(it.get("enabled", False)),
                }
            )
        if not out:
            return [{"cidr": "192.168.1.0/24", "label": "Локальная сеть", "enabled": False}]
        return out

    def set_controller_cidrs(self, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        seen: set[str] = set()
        for it in entries:
            c_raw = str(it.get("cidr") or "").strip()
            if not c_raw:
                continue
            norm = str(ipaddress.ip_network(c_raw, strict=False))
            if norm in seen:
                continue
            seen.add(norm)
            out.append(
                {
                    "cidr": norm,
                    "label": str(it.get("label") or "").strip(),
                    "enabled": bool(it.get("enabled", False)),
                }
            )
        self.set_setting("controller_cidrs_json", json.dumps(out, ensure_ascii=False))
        return out

    def get_active_controller_key(self) -> dict[str, str]:
        with self._lock:
            row = self._conn.execute(
                "SELECT kid, privkey_b64, pubkey_b64, created_at FROM controller_keys WHERE active = 1 ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
            if row:
                return dict(row)
        return self.rotate_controller_key()

    def rotate_controller_key(self) -> dict[str, str]:
        kp = generate_ed25519_keypair()
        now = _utc_iso()
        with self._lock, self._conn:
            self._conn.execute("UPDATE controller_keys SET active = 0 WHERE active = 1")
            self._conn.execute(
                "INSERT INTO controller_keys (kid, privkey_b64, pubkey_b64, active, created_at) VALUES (?, ?, ?, 1, ?)",
                (kp["kid"], kp["privkey_b64"], kp["pubkey_b64"], now),
            )
        return {"kid": kp["kid"], "privkey_b64": kp["privkey_b64"], "pubkey_b64": kp["pubkey_b64"], "created_at": now}

    def list_ha_hosts(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM ha_hosts ORDER BY name ASC, ha_id ASC").fetchall()
            return [dict(r) for r in rows]

    def get_ha_host(self, ha_id: str) -> dict[str, Any] | None:
        clean = str(ha_id or "").strip()
        if not clean:
            return None
        with self._lock:
            row = self._conn.execute("SELECT * FROM ha_hosts WHERE ha_id = ?", (clean,)).fetchone()
            return dict(row) if row else None

    def upsert_ha_host(
        self,
        *,
        ha_id: str,
        name: str,
        internal_host: str = "",
        ha_url: str = "",
        browser_url: str = "",
        ha_ok: bool | None = None,
        supervisor_ok: bool | None = None,
    ) -> dict[str, Any]:
        import urllib.parse as _up

        clean_id = str(ha_id or "").strip()
        if not clean_id:
            raise ValueError("ha_id обязателен")
        clean_ha_url = str(ha_url or "").strip().rstrip("/")
        if clean_ha_url and not (clean_ha_url.startswith("http://") or clean_ha_url.startswith("https://")):
            clean_ha_url = "http://" + clean_ha_url
        raw_ihost = str(internal_host or "").strip().rstrip("/")
        if not raw_ihost and clean_ha_url:
            p_ha = _up.urlparse(clean_ha_url)
            if p_ha.hostname:
                raw_ihost = f"{p_ha.scheme}://{p_ha.hostname}"
        if raw_ihost and not (raw_ihost.startswith("http://") or raw_ihost.startswith("https://")):
            raw_ihost = "http://" + raw_ihost
        if not raw_ihost:
            raise ValueError("Внутренний адрес хоста обязателен")
        p_ih = _up.urlparse(raw_ihost)
        if not p_ih.hostname:
            raise ValueError("Некорректный внутренний адрес хоста")
        clean_ihost = f"{p_ih.scheme}://{p_ih.hostname}"
        b_url = str(browser_url or "").strip().rstrip("/")
        if b_url and not (b_url.startswith("http://") or b_url.startswith("https://")):
            b_url = "http://" + b_url
        now = _utc_iso()
        with self._lock, self._conn:
            cur = self._conn.execute(
                "SELECT internal_host, created_at, oauth_refresh_token_enc FROM ha_hosts WHERE ha_id = ?",
                (clean_id,),
            ).fetchone()
            created_at = str(cur["created_at"]) if cur else now
            tok_enc = str(cur["oauth_refresh_token_enc"] or "") if cur else ""
            old_ihost = str(cur["internal_host"] or "") if cur else ""
            self._conn.execute(
                """
                INSERT OR REPLACE INTO ha_hosts (
                    ha_id, name, internal_host, ha_url, browser_url, ha_ok, supervisor_ok, oauth_refresh_token_enc, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    clean_id,
                    str(name or clean_id).strip() or clean_id,
                    clean_ihost,
                    clean_ha_url,
                    b_url,
                    None if ha_ok is None else (1 if ha_ok else 0),
                    None if supervisor_ok is None else (1 if supervisor_ok else 0),
                    tok_enc,
                    created_at,
                    now,
                ),
            )
            if cur and old_ihost != clean_ihost:
                bound_rows = self._conn.execute(
                    "SELECT instance_id, internal_url FROM instances WHERE ha_id = ?",
                    (clean_id,),
                ).fetchall()
                for brow in bound_rows:
                    old_iurl = str(brow["internal_url"] or "")
                    p_old = _up.urlparse(old_iurl)
                    if p_old.port:
                        new_iurl = f"{clean_ihost}:{p_old.port}"
                    else:
                        new_iurl = clean_ihost
                    if new_iurl != old_iurl:
                        self._conn.execute(
                            "UPDATE instances SET internal_url = ?, updated_at = ? WHERE instance_id = ?",
                            (new_iurl, now, str(brow["instance_id"])),
                        )
        return self.get_ha_host(clean_id) or {}

    def delete_ha_host(self, ha_id: str, *, delete_instances: bool = False) -> bool:
        clean = str(ha_id or "").strip()
        if not clean:
            return False
        with self._lock, self._conn:
            cur = self._conn.execute("DELETE FROM ha_hosts WHERE ha_id = ?", (clean,))
            if delete_instances:
                self._conn.execute(
                    "DELETE FROM poll_snapshots WHERE instance_id IN (SELECT instance_id FROM instances WHERE ha_id = ?)",
                    (clean,),
                )
                self._conn.execute("DELETE FROM instances WHERE ha_id = ?", (clean,))
            else:
                self._conn.execute("UPDATE instances SET ha_id = '' WHERE ha_id = ?", (clean,))
            return cur.rowcount > 0
# BUILD_END: bld-20270101T1140Z-3a7c9e2f | src/storage.py | extract ha_error and ha_target from poll snapshot raw_json
