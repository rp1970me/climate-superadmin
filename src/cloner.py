# FILE_BUILD: bld-20261230T1025Z-c3d4e5f6 | src/cloner.py
import json
from typing import Any

from config import HTTP_TIMEOUT_SEC
from poller import build_controller_auth_headers, handle_controller_auth_error, http_json_request
from storage import SuperadminStore, normalize_service_type


def _count_backup_items(parsed: dict[str, Any]) -> dict[str, int]:
    return {
        "devices": len(parsed.get("devices") or []) if isinstance(parsed.get("devices"), list) else 0,
        "remotes": len(parsed.get("remotes") or []) if isinstance(parsed.get("remotes"), list) else 0,
        "air_conditioners": len(parsed.get("air_conditioners") or []) if isinstance(parsed.get("air_conditioners"), list) else 0,
        "room_profiles": len(parsed.get("room_profiles") or []) if isinstance(parsed.get("room_profiles"), list) else 0,
        "regulation_rules": len(parsed.get("regulation_rules") or []) if isinstance(parsed.get("regulation_rules"), list) else 0,
        "rooms": len(parsed.get("rooms") or []) if isinstance(parsed.get("rooms"), list) else 0,
        "room_sensors": len(parsed.get("room_sensors") or []) if isinstance(parsed.get("room_sensors"), list) else 0,
    }


def _fmt_inst_with_host(inst: dict[str, Any] | None, ha_hosts_by_id: dict[str, dict[str, Any]]) -> str:
    if not inst:
        return "—"
    iname = str(inst.get("effective_name") or inst.get("display_name") or inst.get("instance_id") or "").strip()
    hid = str(inst.get("ha_id") or "").strip()
    if hid:
        hobj = ha_hosts_by_id.get(hid)
        hname = str((hobj.get("name") if hobj else "") or hid).strip()
        if hname:
            return f"{iname}({hname})"
    return iname


def _validate_pair(source_inst: dict[str, Any] | None, target_inst: dict[str, Any] | None) -> str | None:
    if not source_inst or not target_inst:
        return "Источник или целевой инстанс не найден."
    if source_inst.get("instance_id") == target_inst.get("instance_id"):
        return "Источник и цель должны быть разными инстансами."
    s_type = normalize_service_type(source_inst.get("effective_type") or source_inst.get("service_type"))
    t_type = normalize_service_type(target_inst.get("effective_type") or target_inst.get("service_type"))
    if s_type != t_type:
        return f"Нельзя переносить настройки между разными типами инстансов ({s_type} -> {t_type})."
    return None


def preview_clone(
    source_inst: dict[str, Any] | None,
    target_inst: dict[str, Any] | None,
    *,
    store: SuperadminStore | None = None,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    err_msg = _validate_pair(source_inst, target_inst)
    if err_msg:
        return {"ok": False, "error": err_msg}
    assert source_inst is not None
    src_url = str(source_inst.get("internal_url") or "").rstrip("/")
    hdrs = build_controller_auth_headers(store, source_inst)
    status, data, raw, err = http_json_request(f"{src_url}/api/v1/settings/backup", headers=hdrs, timeout=timeout)
    if status != 200 or not isinstance(data, dict):
        err_code = str(data.get("error") or "") if isinstance(data, dict) else ""
        handle_controller_auth_error(store, source_inst, status, err_code)
        detail = err_code or err or f"HTTP {status}"
        if status == 401 and not str(source_inst.get("trusted_kid") or "").strip():
            detail = f"{detail} (инстанс не авторизован ключом — нажмите на иконку перечёркнутого ключа)"
        return {"ok": False, "error": f"Не удалось получить бэкап с источника: {detail}"}
    return {
        "ok": True,
        "schema": str(data.get("schema") or ""),
        "exported_at": str(data.get("exported_at") or ""),
        "counts": _count_backup_items(data),
        "backup_json": raw if raw.strip() else json.dumps(data, ensure_ascii=False),
    }


def apply_clone(
    store: SuperadminStore,
    source_inst: dict[str, Any] | None,
    target_inst: dict[str, Any] | None,
    *,
    timeout: float = HTTP_TIMEOUT_SEC,
) -> dict[str, Any]:
    prev = preview_clone(source_inst, target_inst, store=store, timeout=timeout)
    if not prev.get("ok"):
        return prev
    assert source_inst is not None and target_inst is not None
    src_id = str(source_inst["instance_id"])
    tgt_id = str(target_inst["instance_id"])
    ha_hosts_by_id = {str(h.get("ha_id") or ""): h for h in store.list_ha_hosts()}
    src_lbl = _fmt_inst_with_host(source_inst, ha_hosts_by_id)
    tgt_lbl = _fmt_inst_with_host(target_inst, ha_hosts_by_id)
    tgt_url = str(target_inst.get("internal_url") or "").rstrip("/")

    tgt_hdrs = build_controller_auth_headers(store, target_inst)
    status, data, _raw, err = http_json_request(
        f"{tgt_url}/api/v1/settings/restore?preserve_instance_name=1",
        method="POST",
        body_text=str(prev["backup_json"]),
        headers=tgt_hdrs,
        timeout=timeout,
    )
    if status != 200 or not isinstance(data, dict) or not data.get("ok"):
        err_code = str(data.get("error") or "") if isinstance(data, dict) else ""
        handle_controller_auth_error(store, target_inst, status, err_code)
        detail = err_code or err or f"HTTP {status}"
        if status == 401 and not str(target_inst.get("trusted_kid") or "").strip():
            detail = f"{detail} (целевой инстанс не авторизован ключом)"
        msg = f"Ошибка применения настроек на {tgt_lbl}: {detail}"
        store.add_clone_history(source_id=src_id, target_id=tgt_id, mode="full", ok=False, summary=msg)
        return {"ok": False, "error": msg}

    counts = data.get("counts") or prev.get("counts") or {}
    summary = (
        f"Перенесено целиком ({src_lbl} -> {tgt_lbl}): "
        f"пар {counts.get('devices', 0)}, пультов {counts.get('remotes', 0)}, "
        f"кондиционеров {counts.get('air_conditioners', 0)}, профилей {counts.get('room_profiles', counts.get('profiles', 0))}, "
        f"правил {counts.get('regulation_rules', counts.get('rules', 0))}, комнат {counts.get('rooms', 0)}."
    )
    store.add_clone_history(source_id=src_id, target_id=tgt_id, mode="full", ok=True, summary=summary)
    return {"ok": True, "counts": counts, "summary": summary}
# BUILD_END: bld-20261230T1025Z-c3d4e5f6 | src/cloner.py | clear trusted_kid on 401 revoked token during clone
