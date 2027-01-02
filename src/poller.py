# FILE_BUILD: bld-20270102T1035Z-7b9d2e4a | src/poller.py
from concurrent.futures import ThreadPoolExecutor
import ipaddress
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from config import HTTP_TIMEOUT_SEC, TZ
from crypto_keys import sign_controller_token
from storage import SuperadminStore, normalize_service_type

_SEV_ORDER = {"healthy": 0, "warn": 1, "error": 2, "offline": 3}


def _utc_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _parse_iso_dt(raw: Any) -> datetime | None:
    s = str(raw or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def _extract_db_ok(raw_val: Any) -> bool | None:
    if raw_val is None:
        return None
    if isinstance(raw_val, dict):
        ok_val = raw_val.get("ok")
        return None if ok_val is None else bool(ok_val)
    return bool(raw_val)


def _format_listen_ports(data: dict[str, Any]) -> str:
    raw = data.get("listen_ports")
    if isinstance(raw, (list, tuple)):
        parts = [str(x).strip() for x in raw if str(x).strip()]
        if parts:
            return ", ".join(parts)
    elif isinstance(raw, str) and raw.strip():
        return raw.strip()
    lp = data.get("listen_port")
    if lp is not None and not isinstance(lp, bool):
        s = str(lp).strip()
        if s:
            return s
    return ""


def _extract_uptime_sec(raw_val: Any) -> int | None:
    if raw_val is None or isinstance(raw_val, bool):
        return None
    try:
        val = int(float(raw_val))
        return max(0, val)
    except (TypeError, ValueError):
        return None


def http_json_request(
    url: str,
    *,
    method: str = "GET",
    body_text: str | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> tuple[int, Any, str, str]:
    data_bytes = body_text.encode("utf-8") if body_text is not None else None
    req_headers = {"Accept": "application/json"}
    if data_bytes is not None:
        req_headers["Content-Type"] = "application/json; charset=utf-8"
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data_bytes, headers=req_headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw) if raw.strip() else {}
            except (json.JSONDecodeError, TypeError, ValueError):
                parsed = None
            return int(resp.status), parsed, raw, ""
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        try:
            parsed = json.loads(raw) if raw.strip() else None
        except (json.JSONDecodeError, TypeError, ValueError):
            parsed = None
        return int(exc.code), parsed, raw, f"HTTP {exc.code}"
    except Exception as exc:
        return 0, None, "", str(exc)


_REVOKED_TRUST_ERRORS = {"unknown_kid", "controller_expired", "bad_signature"}


def http_raw_request(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> tuple[int, dict[str, str], str, str]:
    req_headers: dict[str, str] = {"Accept": "*/*"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            resp_hdrs = {str(k).lower(): str(v) for k, v in resp.headers.items()}
            return int(resp.status), resp_hdrs, raw, ""
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        resp_hdrs = {str(k).lower(): str(v) for k, v in (exc.headers.items() if exc.headers else [])}
        return int(exc.code), resp_hdrs, raw, f"HTTP {exc.code}"
    except Exception as exc:
        return 0, {}, "", str(exc)


def handle_controller_auth_error(
    store: SuperadminStore | None,
    inst: dict[str, Any] | None,
    status: int,
    err_code: str,
) -> bool:
    if status == 401 and str(err_code or "").strip() in _REVOKED_TRUST_ERRORS:
        iid = str((inst or {}).get("instance_id") or "").strip()
        if store is not None and iid:
            store.clear_instance_trust(iid)
        return True
    return False


def _worst_state(a: str, b: str) -> str:
    return a if _SEV_ORDER.get(a, 0) >= _SEV_ORDER.get(b, 0) else b


def _is_scoped_log_entry(item: dict[str, Any]) -> bool:
    for key in ("data", "details"):
        sub = item.get(key)
        if isinstance(sub, dict):
            if str(sub.get("device_id") or "").strip() or str(sub.get("room_alias") or "").strip():
                return True
    return False


def _compute_log_health_from_entries(entries: list[dict[str, Any]]) -> tuple[str, str]:
    today = datetime.now(timezone.utc).astimezone(TZ).date()
    worst = "healthy"
    last_err_ev = ""
    last_warn_ev = ""
    for item in entries:
        if not isinstance(item, dict) or _is_scoped_log_entry(item):
            continue
        dt = _parse_iso_dt(item.get("ts"))
        if not dt or dt.astimezone(TZ).date() != today:
            continue
        lvl = str(item.get("level") or "").strip().lower()
        ev = str(item.get("event") or "log").strip()
        if lvl in ("error", "err", "critical", "fatal"):
            worst = _worst_state(worst, "error")
            last_err_ev = ev
        elif lvl in ("warn", "warning"):
            worst = _worst_state(worst, "warn")
            last_warn_ev = ev
    if worst == "error":
        return "error", f"Ошибка в логе: {last_err_ev}" if last_err_ev else "Ошибки в суточном логе"
    if worst == "warn":
        return "warn", f"Предупреждение: {last_warn_ev}" if last_warn_ev else "Предупреждения в суточном логе"
    return "healthy", ""


def normalize_instance_url(raw_url: str, *, host: str = "", port: str | int = "") -> str:
    s = str(raw_url or "").strip().rstrip("/")
    h_in = str(host or "").strip().rstrip("/")
    p_in = str(port or "").strip()
    if not s and h_in:
        cand = h_in if "://" in h_in else f"http://{h_in}"
        try:
            parsed = urllib.parse.urlparse(cand)
        except ValueError:
            return ""
        scheme = (parsed.scheme or "http").lower()
        hostname = parsed.hostname or ""
        if not hostname:
            return ""
        host_fmt = f"[{hostname}]" if ":" in hostname else hostname
        final_port = p_in or (str(parsed.port) if parsed.port else "")
        return f"{scheme}://{host_fmt}:{final_port}" if final_port else f"{scheme}://{host_fmt}"
    if not s:
        return ""
    if "://" not in s:
        s = f"http://{s}"
    if p_in:
        try:
            parsed = urllib.parse.urlparse(s)
        except ValueError:
            return ""
        if parsed.hostname and not parsed.port:
            host_fmt = f"[{parsed.hostname}]" if ":" in parsed.hostname else parsed.hostname
            return f"{(parsed.scheme or 'http').lower()}://{host_fmt}:{p_in}"
    return s


_HOST_LABEL_RE = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$")


def validate_host_port(
    host: str,
    port: str | int = "",
    *,
    auto_port: bool = False,
) -> tuple[bool, str, str, int | None]:
    h_raw = str(host or "").strip()
    p_raw = str(port or "").strip()
    if not h_raw:
        return False, "Укажите хост (IP, URL или алиас).", "", None
    if any(ch.isspace() for ch in h_raw):
        return False, "Хост не должен содержать пробелы.", "", None
    if any(ch in h_raw for ch in ("?", "#", "@", "\\")):
        return False, "Хост содержит недопустимые символы (?, #, @, \\).", "", None
    try:
        h_raw.encode("ascii")
    except UnicodeEncodeError:
        return False, "Хост должен содержать только ASCII-символы (IP, домен или алиас).", "", None

    cand = h_raw if "://" in h_raw else f"http://{h_raw}"
    try:
        parsed = urllib.parse.urlparse(cand)
    except ValueError:
        return False, "Некорректный формат адреса хоста.", "", None

    scheme = (parsed.scheme or "http").lower()
    if scheme not in ("http", "https"):
        return False, "Поддерживаются только схемы http:// и https://.", "", None
    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        return False, "В поле хоста укажите только адрес без пути и параметров.", "", None

    hostname = (parsed.hostname or "").strip()
    if not hostname:
        return False, "Не удалось распознать имя хоста или IP.", "", None

    is_ipv4_like = bool(re.fullmatch(r"[0-9.]+", hostname))
    if is_ipv4_like:
        try:
            ipaddress.IPv4Address(hostname)
        except ValueError:
            return False, f"Некорректный IPv4-адрес: {hostname}", "", None
    else:
        is_ip = False
        try:
            ipaddress.ip_address(hostname)
            is_ip = True
        except ValueError:
            is_ip = False
        if not is_ip:
            if len(hostname) > 253 or hostname.startswith(".") or hostname.endswith("."):
                return False, f"Некорректное имя хоста: {hostname}", "", None
            labels = hostname.split(".")
            if not all(_HOST_LABEL_RE.match(lbl) for lbl in labels):
                return False, f"Некорректное имя хоста или алиас: {hostname}", "", None

    port_num: int | None = None
    if p_raw:
        if not p_raw.isdigit():
            return False, "Порт должен быть целым числом от 1 до 65535.", "", None
        port_num = int(p_raw)
        if port_num < 1 or port_num > 65535:
            return False, "Порт должен быть в диапазоне от 1 до 65535.", "", None
    elif parsed.port is not None:
        port_num = int(parsed.port)
    elif not auto_port:
        return False, "Укажите порт (1–65535) или включите «Авто».", "", None

    host_fmt = f"[{hostname}]" if ":" in hostname else hostname
    norm_host = f"{scheme}://{host_fmt}"
    return True, "", norm_host, port_num


def slugify_id(raw: str, fallback: str = "instance") -> str:
    s = re.sub(r"[^a-z0-9_-]+", "-", str(raw or "").strip().lower()).strip("-_")
    return s[:40] if s else fallback


def suggest_instance_id(
    base_url: str,
    *,
    display_name: str = "",
    service_type: str = "ac",
    existing_ids: set[str] | None = None,
) -> str:
    parsed_url = urllib.parse.urlparse(base_url)
    host_part = parsed_url.hostname or "instance"
    base_slug = slugify_id(
        host_part if host_part not in ("localhost", "127.0.0.1") else (display_name or service_type),
        fallback="instance",
    )
    if base_slug in ("localhost", "127-0-0-1", "instance") and parsed_url.port:
        base_slug = slugify_id(f"{service_type}-{parsed_url.port}", fallback="instance")
    elif parsed_url.port and re.fullmatch(r"\d+(?:-\d+){3}", base_slug):
        base_slug = slugify_id(f"{service_type}-{base_slug}-{parsed_url.port}", fallback="instance")

    taken = existing_ids or set()
    suggested_id = base_slug
    idx = 2
    while suggested_id in taken:
        suggested_id = f"{base_slug}-{idx}"
        idx += 1
    return suggested_id


def probe_instance(
    raw_url: str,
    *,
    existing_ids: set[str] | None = None,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    base_url = normalize_instance_url(raw_url)
    if not base_url:
        return {"ok": False, "internal_url": "", "error": "Укажите IP/хост и порт инстанса."}

    status, data, _raw, err = http_json_request(f"{base_url}/health", timeout=timeout)
    if status != 200 or not isinstance(data, dict) or not any(k in data for k in ("ok", "db_ok", "ha_ok")):
        return {
            "ok": False,
            "internal_url": base_url,
            "error": err or f"Не удалось получить /health (HTTP {status})",
        }

    app_type_raw = str(data.get("appliance_type") or data.get("addon_type") or "").strip().lower()
    stype_raw = str(data.get("service_type") or app_type_raw or "").strip().lower()
    if stype_raw in ("climate_superadmin", "climate-superadmin", "superadmin") or (
        "instances_count" in data and "poll_interval_sec" in data and "ha_ok" not in data
    ):
        return {
            "ok": False,
            "internal_url": base_url,
            "is_superadmin": True,
            "error": "Обнаружен инстанс Climate Superadmin (не является управляемым контроллером).",
        }
    if stype_raw:
        stype = normalize_service_type(stype_raw)
    else:
        m_status, m_data, _m_raw, _m_err = http_json_request(f"{base_url}/manifest.json", timeout=timeout)
        m_text = ""
        if m_status == 200 and isinstance(m_data, dict):
            m_text = f"{m_data.get('name', '')} {m_data.get('short_name', '')}".lower()
        if "prana" in m_text:
            stype = "ventilation"
        elif "smart-ic" in m_text or "smart_ic" in m_text:
            stype = "ac"
        else:
            parsed_u = urllib.parse.urlparse(base_url)
            port = parsed_u.port
            stype = "ventilation" if port in (8099, 18099) else "ac"

    appliance_type = app_type_raw or ("recuperator" if stype == "ventilation" else "air_conditioner")
    parsed_url = urllib.parse.urlparse(base_url)
    host_part = parsed_url.hostname or "instance"
    host_slug = f"{host_part}:{parsed_url.port}" if parsed_url.port else host_part

    inst_name = str(data.get("instance_name") or "").strip()
    ha_loc = str(data.get("ha_location_name") or "").strip()
    display_name = inst_name or ha_loc or host_slug

    suggested_id = suggest_instance_id(
        base_url,
        display_name=display_name,
        service_type=stype,
        existing_ids=existing_ids,
    )

    return {
        "ok": True,
        "internal_url": base_url,
        "external_url": base_url,
        "host": host_part,
        "port": parsed_url.port,
        "suggested_id": suggested_id,
        "display_name": display_name,
        "service_type": stype,
        "appliance_type": appliance_type,
        "uptime_sec": _extract_uptime_sec(data.get("uptime_sec")),
        "version": str(data.get("version") or ""),
        "instance_name": inst_name,
        "ha_location_name": ha_loc,
        "sandbox": data.get("sandbox"),
        "ha_ok": data.get("ha_ok"),
        "ha_error": str(data.get("ha_error") or "").strip(),
        "ha_target": str(data.get("ha_target") or "").strip(),
        "db_ok": _extract_db_ok(data.get("db_ok")),
        "rooms": data.get("rooms"),
        "instance_uuid": str(data.get("instance_uuid") or ""),
        "host_id": str(data.get("host_id") or ""),
        "runtime_mode": str(data.get("runtime_mode") or ""),
    }


DEFAULT_INSTANCE_PORTS = (8098, 8099)


def probe_instance_auto(
    raw_url: str = "",
    *,
    host: str = "",
    port: str | int = "",
    auto_port: bool = False,
    probe_ports: list[int] | tuple[int, ...] | None = None,
    existing_ids: set[str] | None = None,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    port_str = str(port or "").strip()
    candidate = normalize_instance_url(raw_url, host=host, port="" if auto_port else port_str)
    if not candidate:
        return {"ok": False, "internal_url": "", "error": "Укажите IP/хост инстанса."}

    parsed = urllib.parse.urlparse(candidate)
    if parsed.port and not auto_port:
        return probe_instance(candidate, existing_ids=existing_ids, timeout=timeout)

    if port_str and not auto_port:
        explicit = normalize_instance_url("", host=f"{parsed.scheme}://{parsed.hostname}", port=port_str)
        return probe_instance(explicit, existing_ids=existing_ids, timeout=timeout)

    base_host = f"{parsed.scheme}://{parsed.hostname}" if parsed.hostname else candidate
    ports_to_try = list(probe_ports) if probe_ports else list(DEFAULT_INSTANCE_PORTS)
    hits: list[dict[str, Any]] = []
    for p_num in ports_to_try:
        res = probe_instance(f"{base_host}:{p_num}", existing_ids=existing_ids, timeout=timeout)
        if res.get("ok"):
            hits.append(res)

    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        primary = dict(hits[0])
        primary["multiple"] = True
        primary["candidates"] = hits
        return primary

    return {
        "ok": False,
        "internal_url": "",
        "error": "Инстанс не ответил на стандартных портах (8098, 8099). Снимите галку «Авто» и укажите порт вручную.",
    }


def resolve_instance_browser_url(inst: dict[str, Any], ha_host: dict[str, Any] | None = None) -> str:
    ext = str(inst.get("external_url") or "").strip().rstrip("/")
    if ext:
        return ext
    int_url = str(inst.get("internal_url") or "").strip().rstrip("/")
    raw_br = str((ha_host or {}).get("browser_url") or "").strip().rstrip("/")
    if not raw_br:
        return int_url
    p_int = urllib.parse.urlparse(int_url).port if int_url else None
    if "$port" in raw_br:
        if p_int:
            resolved = raw_br.replace("$port", str(p_int))
        else:
            resolved = raw_br.replace(":$port", "").replace("$port", "")
        return normalize_instance_url(resolved) or resolved
    norm_br = normalize_instance_url(raw_br)
    if not norm_br:
        return int_url
    pb = urllib.parse.urlparse(norm_br)
    if p_int and pb.hostname:
        path_suffix = pb.path.rstrip("/") if pb.path and pb.path != "/" else ""
        return f"{pb.scheme}://{pb.hostname}:{p_int}{path_suffix}"
    return norm_br



def probe_ha_host(
    ip_or_url: str,
    *,
    ha_port: int = 8123,
    timeout: float = 0.8,
) -> dict[str, Any] | None:
    raw = str(ip_or_url or "").strip()
    if not raw:
        return None
    if "://" not in raw:
        base = f"http://{raw}:{int(ha_port)}"
        ip_str = raw
    else:
        parsed = urllib.parse.urlparse(raw)
        ip_str = parsed.hostname or raw
        port = parsed.port or int(ha_port)
        base = f"{parsed.scheme}://{ip_str}:{port}"

    st, data, _raw, _err = http_json_request(f"{base}/manifest.json", timeout=timeout)
    if st == 200 and isinstance(data, dict):
        nm = str(data.get("name") or "").lower()
        sn = str(data.get("short_name") or "").lower()
        if "home assistant" in nm or "assistant" in sn:
            return {
                "ip": ip_str,
                "internal_host": f"http://{ip_str}",
                "ha_url": base,
                "browser_url": f"http://{ip_str}:$port",
                "name": f"HA ({ip_str})",
            }

    st2, _d2, raw2, _err2 = http_json_request(f"{base}/api/", timeout=timeout)
    if st2 in (200, 401) and ("unauthorized" in str(raw2 or "").lower() or "api running" in str(raw2 or "").lower()):
        return {
            "ip": ip_str,
            "internal_host": f"http://{ip_str}",
            "ha_url": base,
            "browser_url": f"http://{ip_str}:$port",
            "name": f"HA ({ip_str})",
        }
    return None


def netscan_ha_hosts(
    cidrs: list[str],
    *,
    ha_port: int = 8123,
    existing_hosts: list[dict[str, Any]] | None = None,
    timeout: float = 0.8,
    max_ips: int = 512,
    skip_invalid_cidrs: bool = False,
) -> dict[str, Any]:
    clean_cidrs = [str(c or "").strip() for c in (cidrs or []) if str(c or "").strip()]
    if not clean_cidrs:
        return {"ok": False, "error": "Нет активных доверенных сетей для сканирования."}

    ips: list[str] = []
    seen_ips: set[str] = set()
    scanned: list[str] = []
    skipped: list[str] = []
    for c_str in clean_cidrs:
        try:
            net = SuperadminStore.validate_netscan_cidr(c_str)
        except ValueError as exc:
            if skip_invalid_cidrs:
                skipped.append(c_str)
                continue
            return {"ok": False, "error": str(exc)}
        scanned.append(str(net))
        hosts_iter = [net.network_address] if net.prefixlen == 32 else list(net.hosts())
        for ip_obj in hosts_iter:
            s_ip = str(ip_obj)
            if s_ip not in seen_ips:
                seen_ips.add(s_ip)
                ips.append(s_ip)
                if len(ips) > max_ips:
                    return {"ok": False, "error": f"Слишком много IP для одного сканирования (максимум {max_ips})."}
    if not scanned:
        return {"ok": False, "error": "Нет подходящих активных IPv4-подсетей (не шире /24) для сканирования."}

    ex_list = existing_hosts or []
    by_host: dict[str, str] = {}
    for h in ex_list:
        hid = str(h.get("ha_id") or "").strip()
        for key in ("internal_host", "ha_url"):
            u = str(h.get(key) or "").strip()
            if u:
                p = urllib.parse.urlparse(u if "://" in u else f"http://{u}")
                if p.hostname:
                    by_host[p.hostname] = hid

    found: list[dict[str, Any]] = []
    if ips:
        with ThreadPoolExecutor(max_workers=min(32, len(ips))) as pool:
            for item in pool.map(lambda ip: probe_ha_host(ip, ha_port=ha_port, timeout=timeout), ips):
                if item is not None:
                    ex_id = by_host.get(item["ip"], "")
                    item["already_added"] = bool(ex_id)
                    item["existing_ha_id"] = ex_id
                    found.append(item)

    return {
        "ok": True,
        "cidrs_scanned": scanned,
        "cidrs_skipped": skipped,
        "ips_checked": len(ips),
        "ha_port": int(ha_port),
        "found": found,
    }


def discover_host_instances(
    ha_host: dict[str, Any],
    *,
    probe_ports: list[int] | tuple[int, ...] | None = None,
    existing_instances: list[dict[str, Any]] | None = None,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    raw_host = str(ha_host.get("internal_host") or ha_host.get("ha_url") or ha_host.get("browser_url") or "").strip()
    norm_ha = normalize_instance_url(raw_host)
    if not norm_ha:
        return {"ok": False, "error": "У хоста не задан корректный внутренний адрес."}

    parsed_ha = urllib.parse.urlparse(norm_ha)
    if not parsed_ha.hostname:
        return {"ok": False, "error": "Не удалось извлечь имя хоста."}
    host_base = f"{parsed_ha.scheme}://{parsed_ha.hostname}"

    ports = [int(p) for p in (probe_ports or DEFAULT_INSTANCE_PORTS) if 1 <= int(p) <= 65535]
    if not ports:
        ports = list(DEFAULT_INSTANCE_PORTS)

    existing_list = existing_instances or []
    existing_ids = {str(i.get("instance_id") or "") for i in existing_list if i.get("instance_id")}
    by_uuid = {
        str(i.get("instance_uuid") or "").strip(): str(i.get("instance_id") or "")
        for i in existing_list
        if str(i.get("instance_uuid") or "").strip()
    }
    by_url = {
        str(i.get("internal_url") or "").strip().rstrip("/"): str(i.get("instance_id") or "")
        for i in existing_list
        if str(i.get("internal_url") or "").strip()
    }

    def _probe_port(p_num: int) -> dict[str, Any] | None:
        res = probe_instance(f"{host_base}:{p_num}", existing_ids=existing_ids, timeout=timeout)
        if not res.get("ok") or res.get("is_superadmin"):
            return None
        int_url = str(res.get("internal_url") or "").rstrip("/")
        uuid_val = str(res.get("instance_uuid") or "").strip()
        ex_id = (by_uuid.get(uuid_val) if uuid_val else "") or by_url.get(int_url, "")
        res["already_added"] = bool(ex_id)
        res["existing_instance_id"] = ex_id
        res["suggested_external_url"] = resolve_instance_browser_url({"internal_url": int_url}, ha_host)
        return res

    found: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=min(8, len(ports))) as pool:
        for item in pool.map(_probe_port, ports):
            if item is not None:
                found.append(item)

    return {
        "ok": True,
        "ha_id": str(ha_host.get("ha_id") or ""),
        "host_base": host_base,
        "ports_checked": ports,
        "found": found,
    }


def build_controller_auth_headers(store: SuperadminStore | None, inst: dict[str, Any] | None) -> dict[str, str]:
    if store is None or not inst:
        return {}
    inst_uuid = str(inst.get("instance_uuid") or "").strip()
    trusted_kid = str(inst.get("trusted_kid") or "").strip()
    if not inst_uuid or not trusted_kid:
        return {}
    key_row = store.get_active_controller_key()
    tok = sign_controller_token(key_row, inst_uuid)
    return {"Authorization": f"Bearer {tok}"}


def pair_instance_controller(
    store: SuperadminStore,
    inst: dict[str, Any],
    pair_code: str,
    *,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    iid = str(inst.get("instance_id") or "").strip()
    base_url = str(inst.get("internal_url") or "").rstrip("/")
    code = str(pair_code or "").strip()
    if not iid or not base_url or not code:
        return {"ok": False, "error": "Укажите код привязки."}
    key_row = store.get_active_controller_key()
    cidrs = store.get_controller_cidrs()
    body = json.dumps(
        {
            "code": code,
            "kid": key_row["kid"],
            "pubkey_b64": key_row["pubkey_b64"],
            "allowed_cidrs": cidrs,
            "label": "Climate Superadmin",
        },
        ensure_ascii=False,
    )
    status, data, _raw, err = http_json_request(
        f"{base_url}/api/v1/auth/pair",
        method="POST",
        body_text=body,
        timeout=timeout,
    )
    if status != 200 or not isinstance(data, dict) or not data.get("ok"):
        detail = (data.get("error") if isinstance(data, dict) else "") or err or f"HTTP {status}"
        return {"ok": False, "error": f"Ошибка привязки: {detail}"}
    store.upsert_instance(
        instance_id=iid,
        display_name=str(inst.get("display_name") or iid),
        service_type=str(inst.get("service_type") or "ac"),
        internal_url=base_url,
        external_url=str(inst.get("external_url") or ""),
        enabled=bool(inst.get("enabled", 1)),
        sort_order=int(inst.get("sort_order", 100)),
        instance_uuid=str(data.get("instance_uuid") or inst.get("instance_uuid") or ""),
        host_id=str(data.get("host_id") or inst.get("host_id") or ""),
        runtime_mode=str(data.get("runtime_mode") or inst.get("runtime_mode") or ""),
        trusted_kid=key_row["kid"],
        paired_at=_utc_iso(),
    )
    return {"ok": True, "kid": key_row["kid"], "instance_uuid": str(data.get("instance_uuid") or "")}


def request_instance_handoff(
    store: SuperadminStore,
    inst: dict[str, Any],
    *,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    base_url = str(inst.get("internal_url") or "").rstrip("/")
    ha_host = store.get_ha_host(str(inst.get("ha_id") or "")) if store else None
    browser_base = resolve_instance_browser_url(inst, ha_host).rstrip("/")
    hdrs = build_controller_auth_headers(store, inst)
    if not hdrs:
        return {"ok": False, "error": "Инстанс не привязан доверенным ключом."}
    status, data, _raw, err = http_json_request(
        f"{base_url}/api/v1/auth/handoff",
        method="POST",
        body_text="{}",
        headers=hdrs,
        timeout=timeout,
    )
    if status != 200 or not isinstance(data, dict) or not data.get("ok") or not data.get("ticket"):
        detail = (data.get("error") if isinstance(data, dict) else "") or err or f"HTTP {status}"
        if handle_controller_auth_error(store, inst, status, str(detail)):
            return {"ok": False, "revoked": True, "error": f"Ошибка handoff: {detail} (ключ отозван на инстансе — привяжите заново)"}
        return {"ok": False, "error": f"Ошибка handoff: {detail}"}
    return {
        "ok": True,
        "redirect_url": f"{browser_base}/auth/handoff?ticket={urllib.parse.quote(str(data['ticket']))}",
    }


def _extract_filename_from_cd(cd: str, fallback: str) -> str:
    m = re.search(r'filename="?([^";]+)"?', str(cd or ""), flags=re.IGNORECASE)
    if m and m.group(1).strip():
        return m.group(1).strip()
    return fallback


def _download_instance_file(
    store: SuperadminStore,
    inst: dict[str, Any],
    *,
    api_path: str,
    default_ext: str,
    default_ct: str,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    iid = str(inst.get("instance_id") or "").strip()
    base_url = str(inst.get("internal_url") or "").rstrip("/")
    hdrs = build_controller_auth_headers(store, inst)
    if not hdrs:
        return {"ok": False, "status": 401, "error": "Инстанс не привязан доверенным ключом."}
    status, resp_hdrs, raw, err = http_raw_request(f"{base_url}{api_path}", headers=hdrs, timeout=timeout)
    if status != 200:
        err_code = ""
        try:
            parsed = json.loads(raw) if raw.strip() else None
            if isinstance(parsed, dict):
                err_code = str(parsed.get("error") or "")
        except (json.JSONDecodeError, TypeError, ValueError):
            err_code = ""
        detail = err_code or err or f"HTTP {status}"
        if handle_controller_auth_error(store, inst, status, err_code):
            return {
                "ok": False,
                "status": 401,
                "revoked": True,
                "error": f"Ключ контроллера отозван на инстансе ({detail}) — привяжите заново.",
            }
        return {"ok": False, "status": status or 502, "error": f"Не удалось скачать файл: {detail}"}
    fallback_fn = f"{iid or 'instance'}.{default_ext}"
    cd = resp_hdrs.get("content-disposition") or ""
    fn = _extract_filename_from_cd(cd, fallback_fn)
    ct = resp_hdrs.get("content-type") or default_ct
    return {"ok": True, "filename": fn, "content_type": ct, "body": raw}


def download_instance_logs(store: SuperadminStore, inst: dict[str, Any], *, timeout: float = HTTP_TIMEOUT_SEC) -> dict[str, Any]:
    return _download_instance_file(
        store, inst,
        api_path="/api/v1/logs?download=1",
        default_ext="jsonl",
        default_ct="application/x-ndjson; charset=utf-8",
        timeout=timeout,
    )


def download_instance_telemetry(store: SuperadminStore, inst: dict[str, Any], *, timeout: float = HTTP_TIMEOUT_SEC) -> dict[str, Any]:
    return _download_instance_file(
        store, inst,
        api_path="/api/v1/report?download=1&hours=24",
        default_ext="md",
        default_ct="text/markdown; charset=utf-8",
        timeout=timeout,
    )


def fetch_instance_rooms(
    store: SuperadminStore,
    inst: dict[str, Any],
    *,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    base_url = str(inst.get("internal_url") or "").rstrip("/")
    hdrs = build_controller_auth_headers(store, inst)
    if not hdrs:
        return {"ok": False, "status": 401, "error": "Инстанс не привязан доверенным ключом."}
    status, data, _raw, err = http_json_request(
        f"{base_url}/api/v1/rooms",
        headers=hdrs,
        timeout=timeout,
    )
    if status != 200 or not isinstance(data, dict) or not data.get("ok"):
        err_code = str(data.get("error") or "") if isinstance(data, dict) else ""
        detail = err_code or err or f"HTTP {status}"
        if handle_controller_auth_error(store, inst, status, err_code):
            return {
                "ok": False,
                "status": 401,
                "revoked": True,
                "error": f"Ключ контроллера отозван на инстансе ({detail}) — привяжите заново.",
            }
        return {"ok": False, "status": status or 502, "error": f"Не удалось получить комнаты: {detail}"}
    return {
        "ok": True,
        "rooms": data.get("rooms") if isinstance(data.get("rooms"), list) else [],
        "rooms_catalog": data.get("rooms_catalog") if isinstance(data.get("rooms_catalog"), list) else [],
        "room_sensors": data.get("room_sensors") if isinstance(data.get("room_sensors"), list) else [],
        "weather": data.get("weather") if isinstance(data.get("weather"), dict) else None,
    }


def fetch_instance_logs(
    store: SuperadminStore,
    inst: dict[str, Any],
    *,
    tail: int = 100,
    level: str = "",
    since: str = "",
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    base_url = str(inst.get("internal_url") or "").rstrip("/")
    hdrs = build_controller_auth_headers(store, inst)
    if not hdrs:
        return {"ok": False, "status": 401, "error": "Инстанс не привязан доверенным ключом."}
    qs_params: dict[str, str] = {"tail": str(max(1, min(1000, int(tail))))}
    if str(level or "").strip():
        qs_params["level"] = str(level).strip()
    if str(since or "").strip():
        qs_params["since"] = str(since).strip()
    qs = urllib.parse.urlencode(qs_params)
    status, data, _raw, err = http_json_request(
        f"{base_url}/api/v1/logs?{qs}",
        headers=hdrs,
        timeout=timeout,
    )
    if status != 200 or not isinstance(data, dict) or not data.get("ok"):
        err_code = str(data.get("error") or "") if isinstance(data, dict) else ""
        detail = err_code or err or f"HTTP {status}"
        if handle_controller_auth_error(store, inst, status, err_code):
            return {
                "ok": False,
                "status": 401,
                "revoked": True,
                "error": f"Ключ контроллера отозван на инстансе ({detail}) — привяжите заново.",
            }
        return {"ok": False, "status": status or 502, "error": f"Не удалось получить журнал: {detail}"}
    entries = data.get("entries") if isinstance(data.get("entries"), list) else []
    return {"ok": True, "entries": entries, "count": len(entries)}


def poll_instance(
    inst: dict[str, Any],
    *,
    store: SuperadminStore | None = None,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    iid = str(inst.get("instance_id") or "")
    base_url = str(inst.get("internal_url") or "").rstrip("/")
    now_iso = _utc_iso()

    status, data, _raw, err = http_json_request(f"{base_url}/health", timeout=timeout)
    if status != 200 or not isinstance(data, dict):
        return {
            "instance_id": iid,
            "online": False,
            "http_status": status,
            "error_text": err or f"HTTP {status}",
            "health_state": "offline",
            "health_reason": err or f"Инстанс недоступен (HTTP {status})",
            "raw": {},
            "polled_at": now_iso,
        }

    db_ok = _extract_db_ok(data.get("db_ok"))
    ha_ok = data.get("ha_ok")
    last_cron_ok = data.get("last_cron_ok")
    sandbox = data.get("sandbox")
    app_type_raw = str(data.get("appliance_type") or data.get("addon_type") or "").strip().lower()
    stype = normalize_service_type(data.get("service_type") or app_type_raw or inst.get("service_type"))
    appliance_type = app_type_raw or ("recuperator" if stype == "ventilation" else "air_conditioner")
    uptime_sec = _extract_uptime_sec(data.get("uptime_sec"))

    health_state = "healthy"
    reasons: list[str] = []

    if db_ok is False:
        health_state = _worst_state(health_state, "error")
        reasons.append("Ошибка БД (db_ok=false)")
    if last_cron_ok is False:
        health_state = _worst_state(health_state, "error")
        reasons.append("Последний цикл cron завершился с ошибкой")

    inst_eff = dict(inst)
    if not inst_eff.get("instance_uuid") and data.get("instance_uuid"):
        inst_eff["instance_uuid"] = str(data.get("instance_uuid") or "")
    auth_hdrs = build_controller_auth_headers(store, inst_eff)

    explicit_hs = str(data.get("health_state") or "").strip().lower()
    if explicit_hs in ("healthy", "warn", "error"):
        health_state = _worst_state(health_state, explicit_hs)
        if explicit_hs in ("warn", "error") and data.get("health_reason"):
            reasons.append(str(data.get("health_reason")))
        if auth_hdrs:
            l_status, l_data, _l_raw, _l_err = http_json_request(
                f"{base_url}/api/v1/logs?tail=1",
                headers=auth_hdrs,
                timeout=timeout,
            )
            l_err_code = str(l_data.get("error") or "") if isinstance(l_data, dict) else ""
            handle_controller_auth_error(store, inst, l_status, l_err_code)
    else:
        l_status, l_data, _l_raw, _l_err = http_json_request(
            f"{base_url}/api/v1/logs?tail=200",
            headers=auth_hdrs,
            timeout=timeout,
        )
        l_err_code = str(l_data.get("error") or "") if isinstance(l_data, dict) else ""
        handle_controller_auth_error(store, inst, l_status, l_err_code)
        if l_status == 200 and isinstance(l_data, dict) and isinstance(l_data.get("entries"), list):
            log_st, log_reason = _compute_log_health_from_entries(l_data["entries"])
            health_state = _worst_state(health_state, log_st)
            if log_reason:
                reasons.append(log_reason)

    return {
        "instance_id": iid,
        "online": True,
        "http_status": status,
        "error_text": "",
        "version": str(data.get("version") or ""),
        "instance_name": str(data.get("instance_name") or ""),
        "ha_location_name": str(data.get("ha_location_name") or ""),
        "service_type": stype,
        "appliance_type": appliance_type,
        "uptime_sec": uptime_sec,
        "sandbox": None if sandbox is None else bool(sandbox),
        "db_ok": db_ok,
        "ha_ok": None if ha_ok is None else bool(ha_ok),
        "rooms_count": data.get("rooms"),
        "last_cron_at": str(data.get("last_cron_at") or ""),
        "last_cron_ok": None if last_cron_ok is None else bool(last_cron_ok),
        "health_state": health_state,
        "health_reason": "; ".join(reasons),
        "instance_uuid": str(data.get("instance_uuid") or ""),
        "host_id": str(data.get("host_id") or ""),
        "runtime_mode": str(data.get("runtime_mode") or ""),
        "listen_ports": _format_listen_ports(data),
        "raw": data,
        "polled_at": now_iso,
    }


def poll_all_instances(store: SuperadminStore, *, timeout: float = HTTP_TIMEOUT_SEC) -> list[dict[str, Any]]:
    instances = store.list_instances(only_enabled=True)
    results: list[dict[str, Any]] = []
    for inst in instances:
        snap = poll_instance(inst, store=store, timeout=timeout)
        store.save_poll_snapshot(snap)
        results.append(snap)
    return results
# BUILD_END: bld-20270102T1035Z-7b9d2e4a | src/poller.py | forward weather object in fetch_instance_rooms
