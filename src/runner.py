# FILE_BUILD: bld-20270102T1000Z-4c8e2a1f | src/runner.py
from dataclasses import dataclass
import ipaddress
import json
import signal
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable

from cloner import apply_clone, preview_clone
from config import APP_VERSION, DEFAULT_POLL_INTERVAL_SEC, SUPERADMIN_DB_PATH, SUPERADMIN_HOST, SUPERADMIN_PORT
from poller import (
    discover_host_instances,
    download_instance_logs,
    download_instance_telemetry,
    fetch_instance_logs,
    fetch_instance_rooms,
    netscan_ha_hosts,
    normalize_instance_url,
    pair_instance_controller,
    poll_all_instances,
    poll_instance,
    probe_instance,
    probe_instance_auto,
    request_instance_handoff,
    suggest_instance_id,
    validate_host_port,
)
from storage import SuperadminStore
from web_ui import render_dashboard_page


def _json_response(data: Any, status_code: int = 200) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json; charset=utf-8"},
        "body": json.dumps(data, ensure_ascii=False),
    }


def _html_response(body: str, status_code: int = 200) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"},
        "body": body,
    }


def _redirect(location: str) -> dict[str, Any]:
    return {
        "statusCode": 303,
        "headers": {"Location": location, "Content-Type": "text/plain; charset=utf-8"},
        "body": "",
    }


def _parse_form(body_text: str) -> dict[str, str]:
    parsed = urllib.parse.parse_qs(body_text or "", keep_blank_values=True)
    return {k: (v[0] if v else "") for k, v in parsed.items()}


def _parse_json_dict(body_text: str) -> dict[str, Any] | None:
    try:
        payload = json.loads(body_text) if body_text.strip() else {}
    except (json.JSONDecodeError, TypeError, ValueError):
        return None
    return payload if isinstance(payload, dict) else None


def _extract_host_badge(headers: dict[str, str] | None) -> str:
    if not headers:
        return ""
    lower = {str(k).lower(): str(v).strip() for k, v in headers.items() if k}
    raw = lower.get("x-forwarded-host") or lower.get("host") or ""
    if "," in raw:
        raw = raw.split(",", 1)[0].strip()
    return raw[:120]


def _handle_health(store: SuperadminStore) -> dict[str, Any]:
    db_ok = store.health_check()
    return _json_response(
        {
            "ok": bool(db_ok),
            "db_ok": db_ok,
            "service_type": "climate_superadmin",
            "version": APP_VERSION,
            "instances_count": len(store.list_instances()),
            "poll_interval_sec": store.get_poll_interval_sec(),
        },
        status_code=200 if db_ok else 503,
    )


def _handle_api_probe(store: SuperadminStore, body_text: str) -> dict[str, Any]:
    payload = _parse_json_dict(body_text)
    if payload is None:
        return _json_response({"ok": False, "error": "invalid_json"}, status_code=400)
    auto_port = bool(payload.get("auto_port"))
    raw_url = str(payload.get("url") or "").strip()
    host_val = str(payload.get("host") or "").strip()
    ha_id_val = str(payload.get("ha_id") or "").strip()
    if ha_id_val and not host_val:
        h_obj = store.get_ha_host(ha_id_val)
        if not h_obj:
            return _json_response({"ok": False, "error": f"Хост '{ha_id_val}' не найден."}, status_code=404)
        host_val = str(h_obj.get("internal_host") or h_obj.get("ha_url") or "").strip()
    port_val = str(payload.get("port") or "").strip()
    target_host = host_val or raw_url
    if not target_host:
        return _json_response({"ok": False, "error": "Выберите хост."}, status_code=400)
    ok_v, err_v, norm_h, norm_p = validate_host_port(target_host, port_val, auto_port=auto_port)
    if not ok_v:
        return _json_response({"ok": False, "error": err_v}, status_code=400)
    host_val = norm_h
    port_val = "" if (auto_port and norm_p is None) else (str(norm_p) if norm_p is not None else "")
    existing_ids = {str(i.get("instance_id") or "") for i in store.list_instances()}
    res = probe_instance_auto(
        raw_url,
        host=host_val,
        port=port_val,
        auto_port=auto_port,
        probe_ports=store.get_probe_ports(),
        existing_ids=existing_ids,
    )
    return _json_response(res, status_code=200)


def _handle_api_netscan(store: SuperadminStore, body_text: str) -> dict[str, Any]:
    payload = _parse_json_dict(body_text)
    if payload is None:
        return _json_response({"ok": False, "error": "invalid_json"}, status_code=400)
    explicit_cidrs = payload.get("cidrs")
    has_explicit = isinstance(explicit_cidrs, list) and len(explicit_cidrs) > 0
    req_cidrs = (
        [str(x or "").strip() for x in explicit_cidrs if str(x or "").strip()]
        if has_explicit
        else [str(c.get("cidr") or "") for c in store.get_controller_cidrs() if c.get("enabled")]
    )
    try:
        ha_port = int(payload.get("ha_port") or 8123)
    except (TypeError, ValueError):
        ha_port = 8123
    if ha_port < 1 or ha_port > 65535:
        return _json_response({"ok": False, "error": "Некорректный порт HA."}, status_code=400)
    res = netscan_ha_hosts(
        req_cidrs,
        ha_port=ha_port,
        existing_hosts=store.list_ha_hosts(),
        skip_invalid_cidrs=not has_explicit,
    )
    return _json_response(res, status_code=200 if res.get("ok") else 400)


def _handle_api_ha_discover(store: SuperadminStore, body_text: str) -> dict[str, Any]:
    payload = _parse_json_dict(body_text)
    if payload is None:
        return _json_response({"ok": False, "error": "invalid_json"}, status_code=400)
    ha_id = str(payload.get("ha_id") or "").strip()
    ha_host = store.get_ha_host(ha_id) if ha_id else None
    if ha_id and not ha_host:
        return _json_response({"ok": False, "error": f"HA-хост '{ha_id}' не найден."}, status_code=404)
    if ha_host is None:
        ha_host = {
            "ha_id": "",
            "internal_host": str(payload.get("internal_host") or "").strip(),
            "ha_url": str(payload.get("ha_url") or "").strip(),
            "browser_url": str(payload.get("browser_url") or "").strip(),
        }
    res = discover_host_instances(
        ha_host,
        probe_ports=store.get_probe_ports(),
        existing_instances=store.list_instances(),
    )
    return _json_response(res, status_code=200 if res.get("ok") else 400)


def _handle_api_clone(store: SuperadminStore, body_text: str) -> dict[str, Any]:
    payload = _parse_json_dict(body_text)
    if payload is None:
        return _json_response({"ok": False, "error": "invalid_json"}, status_code=400)
    src = store.get_instance(str(payload.get("source_id") or ""))
    tgt = store.get_instance(str(payload.get("target_id") or ""))
    if payload.get("preview"):
        res = preview_clone(src, tgt, store=store)
        return _json_response(res, status_code=200 if res.get("ok") else 400)
    res = apply_clone(store, src, tgt)
    return _json_response(res, status_code=200 if res.get("ok") else 400)


def _handle_download_file(store: SuperadminStore, clean_path: str, q: dict[str, str]) -> dict[str, Any]:
    iid = str(q.get("instance_id") or "").strip()
    inst = store.get_instance(iid)
    if not inst:
        return _json_response({"ok": False, "error": f"Инстанс '{iid}' не найден."}, status_code=404)
    res = download_instance_logs(store, inst) if clean_path == "/download/logs" else download_instance_telemetry(store, inst)
    if not res.get("ok"):
        sc = int(res.get("status") or 502)
        return _json_response({"ok": False, "error": str(res.get("error") or "Ошибка скачивания"), "revoked": bool(res.get("revoked"))}, status_code=sc)
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": str(res.get("content_type") or "text/plain; charset=utf-8"),
            "Content-Disposition": f'attachment; filename="{res.get("filename")}"',
            "Cache-Control": "no-store",
        },
        "body": str(res.get("body") or ""),
    }


def _handle_handoff(store: SuperadminStore, clean_path: str, q: dict[str, str]) -> dict[str, Any]:
    iid = str(q.get("instance_id") or "").strip()
    inst = store.get_instance(iid)
    if clean_path == "/api/v1/handoff":
        if not inst:
            return _json_response({"ok": False, "error": f"Инстанс '{iid}' не найден."}, status_code=404)
        res = request_instance_handoff(store, inst)
        if not res.get("ok"):
            sc = 401 if res.get("revoked") else 403
            return _json_response({"ok": False, "error": str(res.get("error") or "Ошибка handoff"), "revoked": bool(res.get("revoked"))}, status_code=sc)
        return _json_response({"ok": True, "redirect_url": str(res["redirect_url"])})
    if not inst:
        return {"statusCode": 404, "headers": {"Content-Type": "text/plain; charset=utf-8"}, "body": f"Инстанс '{iid}' не найден."}
    res = request_instance_handoff(store, inst)
    if not res.get("ok"):
        return {"statusCode": 403, "headers": {"Content-Type": "text/plain; charset=utf-8"}, "body": str(res.get("error") or "Ошибка handoff")}
    return {
        "statusCode": 302,
        "headers": {"Location": str(res["redirect_url"]), "Content-Type": "text/plain; charset=utf-8"},
        "body": "",
    }


def _handle_dashboard_get(store: SuperadminStore, q: dict[str, str], headers: dict[str, str] | None) -> dict[str, Any]:
    edit_id = str(q.get("edit_id") or "").strip()
    edit_inst = store.get_instance(edit_id) if edit_id else None
    tab = str(q.get("tab") or "main").strip().lower()
    if tab == "system":
        tab = "settings"
    if tab not in ("main", "details", "hosts", "settings"):
        tab = "main"
    details_iid = str(q.get("instance_id") or "").strip()
    filter_ha_id = str(q.get("ha_id") or "").strip()
    filter_service_type = str(q.get("service_type") or "").strip().lower()
    if filter_service_type not in ("ac", "ventilation"):
        filter_service_type = ""
    filter_auth = str(q.get("auth") or "").strip().lower()
    if filter_auth not in ("paired", "unpaired"):
        filter_auth = ""
    page = render_dashboard_page(
        store,
        active_tab=tab,
        flash_msg=str(q.get("msg") or ""),
        flash_level=str(q.get("lvl") or "ok"),
        edit_inst=edit_inst,
        discover_ha_id=str(q.get("discover_ha_id") or "").strip(),
        filter_ha_id=filter_ha_id,
        filter_service_type=filter_service_type,
        filter_auth=filter_auth,
        details_instance_id=details_iid,
        host_address=_extract_host_badge(headers),
    )
    return _html_response(page)


@dataclass
class _ActionCtx:
    store: SuperadminStore
    form: dict[str, str]
    redir_tab: str
    msg: str = ""
    lvl: str = "ok"


def _act_poll_all(ctx: _ActionCtx) -> dict[str, Any] | None:
    res = poll_all_instances(ctx.store)
    online_cnt = sum(1 for r in res if r.get("online"))
    ctx.msg = f"Опрошено инстансов: {len(res)} (в сети: {online_cnt})."
    return None


def _act_poll_hosts(ctx: _ActionCtx) -> dict[str, Any] | None:
    instances = [i for i in ctx.store.list_instances(only_enabled=True) if str(i.get("ha_id") or "").strip()]
    if not instances:
        ctx.msg, ctx.lvl = "Нет активных инстансов, привязанных к HA-хостам.", "warn"
        return None
    online_cnt = 0
    for inst in instances:
        snap = poll_instance(inst, store=ctx.store)
        ctx.store.save_poll_snapshot(snap)
        if snap.get("online"):
            online_cnt += 1
    ctx.msg = f"Опрошено хостовых инстансов: {len(instances)} (в сети: {online_cnt})."
    return None


def _act_poll_one(ctx: _ActionCtx) -> dict[str, Any] | None:
    iid = str(ctx.form.get("instance_id") or "").strip()
    inst = ctx.store.get_instance(iid)
    if not inst:
        ctx.msg, ctx.lvl = f"Инстанс '{iid}' не найден.", "err"
        return None
    snap = poll_instance(inst, store=ctx.store)
    ctx.store.save_poll_snapshot(snap)
    ctx.msg = f"Инстанс {iid} опрошен ({snap.get('health_state')})."
    if not snap.get("online"):
        ctx.lvl = "warn"
    return None


def _act_save_poll_interval(ctx: _ActionCtx) -> dict[str, Any] | None:
    try:
        sec = int(ctx.form.get("poll_interval_sec") or 300)
        eff = ctx.store.set_poll_interval_sec(sec)
        ctx.msg = f"Интервал опроса сохранён: {eff} с."
    except (TypeError, ValueError):
        ctx.msg, ctx.lvl = "Некорректный интервал опроса.", "err"
    return None


def _resolve_probe_for_save(
    store: SuperadminStore,
    form: dict[str, str],
    *,
    raw_int: str,
    host_in: str,
    port_in: str,
    auto_port_in: bool,
    int_url: str,
    iid: str,
    dname: str,
    stype: str,
) -> tuple[str, str, str, str, dict[str, Any] | None]:
    parsed_int = urllib.parse.urlparse(int_url)
    need_probe = (not iid) or (not parsed_int.port)
    pdata: dict[str, Any] | None = None
    if need_probe:
        existing_ids = {str(i.get("instance_id") or "") for i in store.list_instances()}
        pdata = probe_instance_auto(
            raw_int,
            host=host_in or (f"{parsed_int.scheme}://{parsed_int.hostname}" if parsed_int.hostname else ""),
            port=port_in,
            auto_port=auto_port_in and not port_in,
            probe_ports=store.get_probe_ports(),
            existing_ids=existing_ids,
        )
        if pdata.get("ok"):
            if pdata.get("internal_url"):
                int_url = str(pdata["internal_url"])
            if not iid:
                iid = str(pdata.get("suggested_id") or "")
            if not dname and form.get("display_name_mode") != "1":
                dname = str(pdata.get("display_name") or "")
            if not stype:
                stype = str(pdata.get("service_type") or "ac")
        else:
            if not urllib.parse.urlparse(int_url).port:
                raise ValueError(str(pdata.get("error") or "Не удалось определить порт инстанса"))
            if not stype:
                parsed_u = urllib.parse.urlparse(int_url)
                stype = "ventilation" if parsed_u.port in (8099, 18099) else "ac"
            if not iid:
                iid = suggest_instance_id(int_url, display_name=dname, service_type=stype, existing_ids=existing_ids)
    return int_url, iid, dname, stype, (pdata if (need_probe and pdata and pdata.get("ok")) else None)


def _act_save_instance(ctx: _ActionCtx) -> dict[str, Any] | None:
    form = ctx.form
    try:
        ha_id_val = str(form.get("ha_id") or "").strip()
        raw_int = str(form.get("internal_url") or form.get("address") or "").strip()
        host_in = str(form.get("host") or "").strip()
        if ha_id_val and not host_in and not raw_int:
            h_obj = ctx.store.get_ha_host(ha_id_val)
            if not h_obj:
                raise ValueError(f"Хост '{ha_id_val}' не найден")
            host_in = str(h_obj.get("internal_host") or h_obj.get("ha_url") or "").strip()
        port_in = str(form.get("port") or "").strip()
        auto_port_in = str(form.get("auto_port") or "") in ("1", "true", "on")
        if host_in:
            ok_v, err_v, norm_h, norm_p = validate_host_port(host_in, port_in, auto_port=auto_port_in)
            if not ok_v:
                raise ValueError(err_v)
            host_in = norm_h
            port_in = "" if (auto_port_in and norm_p is None) else (str(norm_p) if norm_p is not None else "")
        elif raw_int:
            ok_v, err_v, norm_h, norm_p = validate_host_port(raw_int, port_in, auto_port=auto_port_in)
            if not ok_v:
                raise ValueError(err_v)
            raw_int = f"{norm_h}:{norm_p}" if norm_p is not None else norm_h
        int_url = normalize_instance_url(
            raw_int,
            host=host_in,
            port="" if (auto_port_in and not port_in) else port_in,
        )
        if not int_url:
            raise ValueError("Укажите IP/хост инстанса")
        iid = str(form.get("instance_id") or "").strip()
        dname = str(form.get("display_name") or "").strip()
        if form.get("display_name_mode") == "1" and str(form.get("use_display_name") or "") not in ("1", "true", "on"):
            dname = ""
        stype = str(form.get("service_type") or "").strip()
        ext_raw = str(form.get("external_url") or "").strip()
        if form.get("browser_url_mode") == "1" and str(form.get("use_browser_url") or "") not in ("1", "true", "on"):
            ext_raw = ""
        ext_url = normalize_instance_url(ext_raw)

        int_url, iid, dname, stype, pdata_ok = _resolve_probe_for_save(
            ctx.store,
            form,
            raw_int=raw_int,
            host_in=host_in,
            port_in=port_in,
            auto_port_in=auto_port_in,
            int_url=int_url,
            iid=iid,
            dname=dname,
            stype=stype,
        )
        if not stype:
            stype = "ac"
        if not dname and iid and form.get("display_name_mode") == "1":
            existing_snap = next((i for i in ctx.store.list_instances_with_snapshots() if i.get("instance_id") == iid), None)
            if existing_snap:
                dname = str(existing_snap.get("snap_instance_name") or "").strip()

        enabled_val = True if "enabled" not in form and not str(form.get("instance_id") or "").strip() else str(form.get("enabled") or "") in ("1", "true", "on")
        saved = ctx.store.upsert_instance(
            instance_id=iid,
            display_name=dname or iid,
            service_type=stype,
            internal_url=int_url,
            external_url=ext_url,
            enabled=enabled_val,
            ha_id=ha_id_val,
            instance_uuid=str(pdata_ok.get("instance_uuid") or "") if pdata_ok else None,
            host_id=str(pdata_ok.get("host_id") or "") if pdata_ok else None,
            runtime_mode=str(pdata_ok.get("runtime_mode") or "") if pdata_ok else None,
        )
        if saved.get("enabled"):
            snap = poll_instance(saved, store=ctx.store)
            ctx.store.save_poll_snapshot(snap)
            status_lbl = "в сети" if snap.get("online") else "недоступен"
            ctx.msg = f"Инстанс '{saved['instance_id']}' сохранён и опрошен ({status_lbl})."
            if not snap.get("online"):
                ctx.lvl = "warn"
        else:
            ctx.msg = f"Инстанс '{saved['instance_id']}' сохранён (опрос отключён)."
    except Exception as exc:
        ctx.msg, ctx.lvl = f"Ошибка сохранения: {exc}", "err"
    return None


def _act_delete_instance(ctx: _ActionCtx) -> dict[str, Any] | None:
    iid = str(ctx.form.get("instance_id") or "").strip()
    if ctx.store.delete_instance(iid):
        ctx.msg = f"Инстанс '{iid}' удалён."
    else:
        ctx.msg, ctx.lvl = f"Инстанс '{iid}' не найден.", "err"
    return None


def _act_clone_preview(ctx: _ActionCtx) -> dict[str, Any] | None:
    src_id = str(ctx.form.get("source_id") or "").strip()
    tgt_id = str(ctx.form.get("target_id") or "").strip()
    all_inst = ctx.store.list_instances_with_snapshots()
    src = next((i for i in all_inst if i["instance_id"] == src_id), None)
    tgt = next((i for i in all_inst if i["instance_id"] == tgt_id), None)
    prev = preview_clone(src, tgt, store=ctx.store)
    page = render_dashboard_page(
        ctx.store,
        clone_preview=prev,
        clone_src=src_id,
        clone_tgt=tgt_id,
    )
    return _html_response(page)


def _act_clone_apply(ctx: _ActionCtx) -> dict[str, Any] | None:
    src_id = str(ctx.form.get("source_id") or "").strip()
    tgt_id = str(ctx.form.get("target_id") or "").strip()
    all_inst = ctx.store.list_instances_with_snapshots()
    src = next((i for i in all_inst if i["instance_id"] == src_id), None)
    tgt = next((i for i in all_inst if i["instance_id"] == tgt_id), None)
    res = apply_clone(ctx.store, src, tgt)
    if res.get("ok"):
        ctx.msg = str(res.get("summary") or "Настройки перенесены.")
    else:
        ctx.msg, ctx.lvl = str(res.get("error") or "Ошибка переноса."), "err"
    return None


def _act_save_probe_ports(ctx: _ActionCtx) -> dict[str, Any] | None:
    ctx.redir_tab = "settings"
    try:
        ports = ctx.store.set_probe_ports(ctx.form.get("probe_ports"))
        ctx.msg = f"Порты fastprobe сохранены: {', '.join(str(p) for p in ports)}."
    except ValueError as exc:
        ctx.msg, ctx.lvl = str(exc), "err"
    return None


def _act_rotate_key(ctx: _ActionCtx) -> dict[str, Any] | None:
    ctx.redir_tab = "settings"
    kp = ctx.store.rotate_controller_key()
    ctx.msg = f"Выпущен новый ключ контроллера: {kp['kid']}."
    return None


def _act_save_system_cidrs(ctx: _ActionCtx) -> dict[str, Any] | None:
    ctx.redir_tab = "settings"
    form = ctx.form
    del_cidr = str(form.get("del_cidr") or "").strip()
    raw_en = form.get("cidr_enabled")
    enabled_set = {str(x).strip() for x in raw_en} if isinstance(raw_en, list) else ({str(raw_en).strip()} if raw_en else set())
    cur_cidrs = ctx.store.get_controller_cidrs()
    updated = []
    try:
        for it in cur_cidrs:
            c_str = str(it.get("cidr") or "").strip()
            if not c_str or (del_cidr and c_str == del_cidr):
                continue
            new_val_raw = str(form.get(f"cidr_val_{c_str}") if f"cidr_val_{c_str}" in form else c_str).strip()
            norm_val = str(ipaddress.ip_network(new_val_raw, strict=False))
            lbl_val = str(form.get(f"cidr_label_{c_str}") if f"cidr_label_{c_str}" in form else (it.get("label") or "")).strip()
            updated.append({"cidr": norm_val, "label": lbl_val, "enabled": c_str in enabled_set})
        new_c = str(form.get("new_cidr") or "").strip()
        if new_c:
            norm = str(ipaddress.ip_network(new_c, strict=False))
            new_lbl = str(form.get("new_label") or "").strip()
            if not any(x["cidr"] == norm for x in updated):
                updated.append({"cidr": norm, "label": new_lbl, "enabled": True})
        ctx.store.set_controller_cidrs(updated)
        ctx.msg = "Таблица доверенных сетей обновлена."
    except ValueError as exc:
        ctx.msg, ctx.lvl = f"Ошибка сети: {exc}", "err"
    return None


def _act_attach_netscan_hosts(ctx: _ActionCtx) -> dict[str, Any] | None:
    if not str(ctx.form.get("tab") or "").strip():
        ctx.redir_tab = "hosts"
    raw_sel = str(ctx.form.get("selected_ha_hosts_json") or "").strip()
    try:
        items = json.loads(raw_sel) if raw_sel else []
    except (json.JSONDecodeError, TypeError, ValueError):
        items = []
    if not isinstance(items, list) or not items:
        ctx.msg, ctx.lvl = "Не выбрано ни одного HA-хоста.", "warn"
        return None
    existing_ha_ids = {str(h.get("ha_id") or "") for h in ctx.store.list_ha_hosts() if h.get("ha_id")}
    added_cnt = 0
    for it in items:
        if not isinstance(it, dict):
            continue
        ihost = str(it.get("internal_host") or "").strip()
        ha_u = str(it.get("ha_url") or "").strip()
        if not ihost and not ha_u:
            continue
        hid = suggest_instance_id(
            ihost or ha_u,
            display_name=str(it.get("name") or ""),
            service_type="ha",
            existing_ids=existing_ha_ids,
        )
        existing_ha_ids.add(hid)
        ctx.store.upsert_ha_host(
            ha_id=hid,
            name=str(it.get("name") or hid).strip(),
            internal_host=ihost,
            ha_url=ha_u,
            browser_url=str(it.get("browser_url") or "").strip(),
        )
        added_cnt += 1
    ctx.msg = f"Добавлено HA-хостов из Netscan: {added_cnt}."
    return None


def _act_pair_instance(ctx: _ActionCtx) -> dict[str, Any] | None:
    iid = str(ctx.form.get("instance_id") or "").strip()
    inst = ctx.store.get_instance(iid)
    if not inst:
        ctx.msg, ctx.lvl = f"Инстанс '{iid}' не найден.", "err"
        return None
    p_res = pair_instance_controller(ctx.store, inst, str(ctx.form.get("pair_code") or ""))
    if p_res.get("ok"):
        ctx.msg = f"Инстанс '{iid}' привязан к ключу {p_res.get('kid')}."
    else:
        ctx.msg, ctx.lvl = str(p_res.get("error") or "Ошибка привязки."), "err"
    return None


def _act_save_ha_host(ctx: _ActionCtx) -> dict[str, Any] | None:
    ctx.redir_tab = "hosts"
    try:
        raw_ih = str(ctx.form.get("internal_host") or "").strip()
        raw_ha_u = str(ctx.form.get("ha_url") or "").strip()
        base_for_id = raw_ih or raw_ha_u or "http://host"
        ha_id = str(ctx.form.get("ha_id") or "").strip() or suggest_instance_id(
            base_for_id, display_name=str(ctx.form.get("name") or ""), service_type="host"
        )
        saved_ha = ctx.store.upsert_ha_host(
            ha_id=ha_id,
            name=str(ctx.form.get("name") or ha_id).strip(),
            internal_host=raw_ih,
            ha_url=raw_ha_u,
            browser_url=str(ctx.form.get("browser_url") or "").strip(),
        )
        ctx.msg = f"Хост '{saved_ha['name']}' сохранён."
    except Exception as exc:
        ctx.msg, ctx.lvl = f"Ошибка сохранения хоста: {exc}", "err"
    return None


def _act_attach_host_instances(ctx: _ActionCtx) -> dict[str, Any] | None:
    ctx.redir_tab = "hosts"
    ha_id = str(ctx.form.get("ha_id") or "").strip()
    ha_host = ctx.store.get_ha_host(ha_id)
    if not ha_host:
        ctx.msg, ctx.lvl = f"HA-хост '{ha_id}' не найден.", "err"
        return None
    raw_sel = str(ctx.form.get("selected_candidates_json") or "").strip()
    try:
        candidates = json.loads(raw_sel) if raw_sel else []
    except (json.JSONDecodeError, TypeError, ValueError):
        candidates = []
    if not isinstance(candidates, list) or not candidates:
        ctx.msg, ctx.lvl = "Не выбрано ни одного инстанса для присоединения.", "warn"
        return None
    existing_list = ctx.store.list_instances()
    existing_ids = {str(i.get("instance_id") or "") for i in existing_list}
    existing_uuids = {str(i.get("instance_uuid") or "").strip() for i in existing_list if str(i.get("instance_uuid") or "").strip()}
    existing_urls = {str(i.get("internal_url") or "").strip().rstrip("/") for i in existing_list}
    added_cnt = 0
    skipped_cnt = 0
    for cand in candidates:
        if not isinstance(cand, dict):
            continue
        int_url = normalize_instance_url(str(cand.get("internal_url") or ""))
        if not int_url:
            continue
        pdata = probe_instance(int_url, existing_ids=existing_ids)
        if not pdata.get("ok"):
            pdata = cand
        uuid_val = str(pdata.get("instance_uuid") or cand.get("instance_uuid") or "").strip()
        if (uuid_val and uuid_val in existing_uuids) or (int_url.rstrip("/") in existing_urls):
            skipped_cnt += 1
            continue
        stype = str(pdata.get("service_type") or cand.get("service_type") or "ac")
        dname = str(pdata.get("display_name") or cand.get("display_name") or "").strip()
        iid = suggest_instance_id(int_url, display_name=dname, service_type=stype, existing_ids=existing_ids)
        saved_inst = ctx.store.upsert_instance(
            instance_id=iid,
            display_name=dname or iid,
            service_type=stype,
            internal_url=int_url,
            external_url="",
            enabled=True,
            ha_id=ha_id,
            instance_uuid=uuid_val,
            host_id=str(pdata.get("host_id") or cand.get("host_id") or ""),
            runtime_mode=str(pdata.get("runtime_mode") or cand.get("runtime_mode") or ""),
        )
        snap = poll_instance(saved_inst, store=ctx.store)
        ctx.store.save_poll_snapshot(snap)
        existing_ids.add(iid)
        existing_urls.add(int_url.rstrip("/"))
        if uuid_val:
            existing_uuids.add(uuid_val)
        added_cnt += 1
    ctx.msg = f"К хосту '{ha_id}' присоединено инстансов: {added_cnt}."
    if skipped_cnt:
        ctx.msg += f" Пропущено (уже добавлены): {skipped_cnt}."
    if added_cnt == 0 and skipped_cnt > 0:
        ctx.lvl = "warn"
    return None


def _act_delete_ha_host(ctx: _ActionCtx) -> dict[str, Any] | None:
    ctx.redir_tab = "hosts"
    ha_id = str(ctx.form.get("ha_id") or "").strip()
    if ctx.store.delete_ha_host(ha_id, delete_instances=True):
        ctx.msg = f"Хост '{ha_id}' и его инстансы удалены."
    else:
        ctx.msg, ctx.lvl = f"Хост '{ha_id}' не найден.", "err"
    return None


_ACTION_HANDLERS: dict[str, Callable[[_ActionCtx], dict[str, Any] | None]] = {
    "poll_all": _act_poll_all,
    "poll_hosts": _act_poll_hosts,
    "poll_one": _act_poll_one,
    "save_poll_interval": _act_save_poll_interval,
    "save_instance": _act_save_instance,
    "delete_instance": _act_delete_instance,
    "clone_preview": _act_clone_preview,
    "clone_apply": _act_clone_apply,
    "save_probe_ports": _act_save_probe_ports,
    "rotate_key": _act_rotate_key,
    "save_system_cidrs": _act_save_system_cidrs,
    "attach_netscan_hosts": _act_attach_netscan_hosts,
    "pair_instance": _act_pair_instance,
    "save_ha_host": _act_save_ha_host,
    "attach_host_instances": _act_attach_host_instances,
    "delete_ha_host": _act_delete_ha_host,
}


def _handle_api_instance_rooms(store: SuperadminStore, iid: str) -> dict[str, Any]:
    inst = store.get_instance(iid)
    if not inst:
        return _json_response({"ok": False, "error": f"Инстанс '{iid}' не найден."}, status_code=404)
    res = fetch_instance_rooms(store, inst)
    sc = 200 if res.get("ok") else int(res.get("status") or 502)
    return _json_response(res, status_code=sc)


def _handle_api_instance_logs(store: SuperadminStore, iid: str, q: dict[str, str]) -> dict[str, Any]:
    inst = store.get_instance(iid)
    if not inst:
        return _json_response({"ok": False, "error": f"Инстанс '{iid}' не найден."}, status_code=404)
    try:
        tail_n = int(q.get("tail") or 100)
    except (TypeError, ValueError):
        tail_n = 100
    lvl = str(q.get("level") or "").strip()
    since_s = str(q.get("since") or "").strip()
    res = fetch_instance_logs(store, inst, tail=tail_n, level=lvl, since=since_s)
    sc = 200 if res.get("ok") else int(res.get("status") or 502)
    return _json_response(res, status_code=sc)


def _handle_api_instance_poll(store: SuperadminStore, iid: str) -> dict[str, Any]:
    inst = store.get_instance(iid)
    if not inst:
        return _json_response({"ok": False, "error": f"Инстанс '{iid}' не найден."}, status_code=404)
    snap = poll_instance(inst, store=store)
    store.save_poll_snapshot(snap)
    return _json_response({"ok": True, "snapshot": snap})


def dispatch_http_request(
    store: SuperadminStore,
    method: str,
    path: str,
    query_params: dict[str, str] | None = None,
    body_text: str = "",
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    m = str(method or "GET").upper()
    clean_path = "/" + str(path or "/").strip().lstrip("/")
    q = query_params or {}

    if clean_path == "/health" and m == "GET":
        return _handle_health(store)
    if clean_path == "/api/v1/instances" and m == "GET":
        return _json_response({"ok": True, "instances": store.list_instances_with_snapshots()})
    if clean_path.startswith("/api/v1/instances/") and clean_path.endswith("/rooms") and m == "GET":
        parts = clean_path.split("/")
        if len(parts) == 6 and parts[4]:
            return _handle_api_instance_rooms(store, urllib.parse.unquote(parts[4]))
        return _json_response({"ok": False, "error": "invalid_instance_id"}, status_code=400)
    if clean_path.startswith("/api/v1/instances/") and clean_path.endswith("/logs") and m == "GET":
        parts = clean_path.split("/")
        if len(parts) == 6 and parts[4]:
            return _handle_api_instance_logs(store, urllib.parse.unquote(parts[4]), q)
        return _json_response({"ok": False, "error": "invalid_instance_id"}, status_code=400)
    if clean_path.startswith("/api/v1/instances/") and clean_path.endswith("/poll") and m == "POST":
        parts = clean_path.split("/")
        if len(parts) == 6 and parts[4]:
            return _handle_api_instance_poll(store, urllib.parse.unquote(parts[4]))
        return _json_response({"ok": False, "error": "invalid_instance_id"}, status_code=400)
    if clean_path == "/api/v1/instances/probe" and m == "POST":
        return _handle_api_probe(store, body_text)
    if clean_path == "/api/v1/hosts/netscan" and m == "POST":
        return _handle_api_netscan(store, body_text)
    if clean_path == "/api/v1/ha_hosts/discover" and m == "POST":
        return _handle_api_ha_discover(store, body_text)
    if clean_path == "/api/v1/poll" and m == "POST":
        res = poll_all_instances(store)
        return _json_response({"ok": True, "polled": len(res), "results": res})
    if clean_path == "/api/v1/clone" and m == "POST":
        return _handle_api_clone(store, body_text)
    if clean_path in ("/download/logs", "/download/telemetry") and m == "GET":
        return _handle_download_file(store, clean_path, q)
    if clean_path in ("/api/v1/handoff", "/handoff") and m == "GET":
        return _handle_handoff(store, clean_path, q)
    if clean_path == "/" and m == "GET":
        return _handle_dashboard_get(store, q, headers)

    if clean_path == "/action" and m == "POST":
        form = _parse_form(body_text)
        act = str(form.get("action") or "").strip()
        redir_tab = str(form.get("tab") or "main").strip().lower()
        if redir_tab == "system":
            redir_tab = "settings"
        if redir_tab not in ("main", "details", "hosts", "settings"):
            redir_tab = "main"
        ctx = _ActionCtx(store=store, form=form, redir_tab=redir_tab)
        handler = _ACTION_HANDLERS.get(act)
        if handler is not None:
            custom_resp = handler(ctx)
            if custom_resp is not None:
                return custom_resp
        else:
            ctx.msg, ctx.lvl = "Неизвестное действие.", "warn"
        qs_dict = {"tab": ctx.redir_tab, "msg": ctx.msg, "lvl": ctx.lvl}
        if ctx.redir_tab == "details" and str(form.get("instance_id") or "").strip():
            qs_dict["instance_id"] = str(form.get("instance_id") or "").strip()
        qs = urllib.parse.urlencode(qs_dict)
        return _redirect(f"/?{qs}")

    return _json_response({"ok": False, "error": "not_found"}, status_code=404)


def _make_handler(store: SuperadminStore) -> type[BaseHTTPRequestHandler]:
    class _Handler(BaseHTTPRequestHandler):
        def _handle(self, method: str) -> None:
            parsed = urllib.parse.urlparse(self.path)
            q = {k: (v[0] if v else "") for k, v in urllib.parse.parse_qs(parsed.query, keep_blank_values=True).items()}
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length).decode("utf-8", errors="replace") if length > 0 else ""
            hdrs = {k: v for k, v in self.headers.items()}
            resp = dispatch_http_request(store, method, parsed.path, query_params=q, body_text=body, headers=hdrs)
            status = int(resp.get("statusCode") or 200)
            self.send_response(status)
            for hk, hv in (resp.get("headers") or {}).items():
                self.send_header(str(hk), str(hv))
            raw_body = str(resp.get("body") or "").encode("utf-8")
            self.send_header("Content-Length", str(len(raw_body)))
            self.end_headers()
            if method != "HEAD" and raw_body:
                self.wfile.write(raw_body)

        def do_GET(self) -> None:
            self._handle("GET")

        def do_POST(self) -> None:
            self._handle("POST")

        def log_message(self, format: str, *args: Any) -> None:
            return

    return _Handler


def should_run_poll(
    last_poll_mono: float,
    last_poll_wall: float,
    interval: int,
    now_mono: float,
    now_wall: float,
) -> bool:
    if last_poll_mono <= 0.0 or last_poll_wall <= 0.0:
        return True
    if (now_mono - last_poll_mono) >= interval:
        return True
    if (now_wall - last_poll_wall) >= interval:
        return True
    return False


def main() -> None:
    store = SuperadminStore(SUPERADMIN_DB_PATH)
    stop_event = threading.Event()

    def _poller_loop() -> None:
        last_poll_mono = 0.0
        last_poll_wall = 0.0
        while not stop_event.is_set():
            try:
                interval = store.get_poll_interval_sec()
            except Exception as exc:
                print(f"[superadmin] poll interval read error: {exc}", flush=True)
                interval = DEFAULT_POLL_INTERVAL_SEC

            now_m = time.monotonic()
            now_w = time.time()
            if should_run_poll(last_poll_mono, last_poll_wall, interval, now_m, now_w):
                try:
                    res = poll_all_instances(store)
                    online_cnt = sum(1 for r in res if r.get("online"))
                    print(f"[superadmin] poll: {online_cnt}/{len(res)} online", flush=True)
                except Exception as exc:
                    print(f"[superadmin] poll error: {exc}", flush=True)
                last_poll_mono = time.monotonic()
                last_poll_wall = time.time()
            stop_event.wait(1.0)

    poller_thread = threading.Thread(target=_poller_loop, name="superadmin-poller", daemon=True)
    poller_thread.start()

    server = ThreadingHTTPServer((SUPERADMIN_HOST, SUPERADMIN_PORT), _make_handler(store))
    print(f"[superadmin] listening on http://{SUPERADMIN_HOST}:{SUPERADMIN_PORT} (v{APP_VERSION})", flush=True)

    def _shutdown(signum: int, _frame: Any) -> None:
        print(f"[superadmin] signal {signum}, shutting down...", flush=True)
        stop_event.set()
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    try:
        server.serve_forever()
    finally:
        stop_event.set()
        poller_thread.join(timeout=5.0)
        server.server_close()
        store.close()


if __name__ == "__main__":
    main()
# BUILD_END: bld-20270102T1000Z-4c8e2a1f | src/runner.py | forward since param in /api/v1/instances/{id}/logs
