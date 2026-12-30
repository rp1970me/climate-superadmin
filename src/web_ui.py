# FILE_BUILD: bld-20261230T1025Z-c3d4e5f6 | src/web_ui.py
import html
import json
import urllib.parse
from datetime import datetime, timezone
from typing import Any

from config import APP_VERSION, TZ
from poller import resolve_instance_browser_url
from storage import SuperadminStore

_ICON_OPEN = (
    '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M6 3H3v10h10v-3"/><path d="M9 3h4v4"/><path d="M13 3L7 9"/></svg>'
)
_ICON_POLL = (
    '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M13.5 8a5.5 5.5 0 1 1-1.4-3.7"/><path d="M13.5 2.5v3h-3"/></svg>'
)
_ICON_EDIT = (
    '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M11.5 2.5l2 2L5.5 12.5H3.5v-2z"/></svg>'
)
_ICON_LOGS = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>'
    '<polyline points="14 2 14 8 20 8"></polyline>'
    '<line x1="8" y1="13" x2="16" y2="13"></line>'
    '<line x1="8" y1="17" x2="13" y2="17"></line></svg>'
)
_ICON_TELEMETRY = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline></svg>'
)
_ICON_DELETE = (
    '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
    'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M2.5 4.5h11"/><path d="M6 2.5h4"/><path d="M4.5 4.5l.7 9h5.6l.7-9"/>'
    '<path d="M6.8 7v4"/><path d="M9.2 7v4"/></svg>'
)
_ICON_SCAN = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/><path d="M11 8v6M8 11h6"/></svg>'


def _fmt_ts(iso_str: Any) -> str:
    s = str(iso_str or "").strip()
    if not s:
        return "—"
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(TZ).strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return s


def _fmt_uptime(val: Any) -> str:
    if val is None or isinstance(val, bool):
        return ""
    try:
        sec = max(0, int(val))
    except (TypeError, ValueError):
        return ""
    if sec < 60:
        return f"{sec}с"
    mins = sec // 60
    if mins < 60:
        return f"{mins}м"
    hours, rem_m = divmod(mins, 60)
    if hours < 24:
        return f"{hours}ч {rem_m}м"
    days, rem_h = divmod(hours, 24)
    return f"{days}д {rem_h}ч"


def _type_badge(stype: str, appliance_type: str = "") -> str:
    app = str(appliance_type or "").strip().lower()
    if app == "recuperator" or stype == "ventilation":
        return '<span class="badge info">Рекуператор</span>'
    return '<span class="badge neutral">Кондиционер</span>'


def _mode_badge(sandbox: Any, online: Any) -> str:
    if not online or sandbox is None:
        return '<span class="badge muted">—</span>'
    if sandbox:
        return '<span class="badge warn">Песочница</span>'
    return '<span class="badge on">Боевой</span>'


def _ha_badge(ha_ok: Any, online: Any) -> str:
    if not online or ha_ok is None:
        return '<span class="badge muted">—</span>'
    if ha_ok:
        return '<span class="badge on">Подключён</span>'
    return '<span class="badge err">Нет связи</span>'


def _health_badge(state: Any, reason: str = "") -> str:
    st = str(state or "offline").strip().lower()
    if st == "healthy":
        lbl, cls = "ОК", "on"
    elif st == "warn":
        lbl, cls = "Предупреждение", "warn"
    elif st == "error":
        lbl, cls = "Ошибка", "err"
    else:
        lbl, cls = "Недоступен", "muted"
    title_attr = f' title="{html.escape(reason, quote=True)}"' if reason else ""
    reason_html = f'<div class="sub-reason">{html.escape(reason)}</div>' if reason else ""
    return f'<span class="badge {cls}"{title_attr}>{lbl}</span>{reason_html}'


_ICON_KEY = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"></path></svg>'
)
_ICON_KEY_OFF = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"></path>'
    '<line x1="2" y1="2" x2="22" y2="22"></line></svg>'
)


def _inst_to_modal_dict(inst: dict[str, Any]) -> dict[str, Any]:
    return {
        "instance_id": str(inst.get("instance_id") or ""),
        "display_name": str(inst.get("display_name") or ""),
        "snap_instance_name": str(inst.get("snap_instance_name") or ""),
        "effective_name": str(inst.get("effective_name") or ""),
        "service_type": str(inst.get("service_type") or "ac"),
        "effective_type": str(inst.get("effective_type") or inst.get("service_type") or "ac"),
        "appliance_type": str(inst.get("appliance_type") or ""),
        "internal_url": str(inst.get("internal_url") or ""),
        "external_url": str(inst.get("external_url") or ""),
        "enabled": bool(inst.get("enabled", 1)),
        "version": str(inst.get("version") or ""),
        "sandbox": inst.get("sandbox"),
        "ha_ok": inst.get("ha_ok"),
        "online": bool(inst.get("online")),
        "ha_id": str(inst.get("ha_id") or ""),
        "instance_uuid": str(inst.get("instance_uuid") or ""),
        "host_id": str(inst.get("host_id") or ""),
        "runtime_mode": str(inst.get("runtime_mode") or ""),
        "trusted_kid": str(inst.get("trusted_kid") or ""),
        "listen_ports": str(inst.get("listen_ports") or ""),
    }


def render_dashboard_page(
    store: SuperadminStore,
    *,
    active_tab: str = "main",
    flash_msg: str = "",
    flash_level: str = "ok",
    clone_preview: dict[str, Any] | None = None,
    clone_src: str = "",
    clone_tgt: str = "",
    edit_inst: dict[str, Any] | None = None,
    discover_ha_id: str = "",
    filter_ha_id: str = "",
    filter_service_type: str = "",
    filter_auth: str = "",
    host_address: str = "",
) -> str:
    instances = store.list_instances_with_snapshots()
    ha_hosts = store.list_ha_hosts()
    ha_hosts_by_id = {str(h.get("ha_id") or ""): h for h in ha_hosts}
    poll_sec = store.get_poll_interval_sec()
    probe_ports = store.get_probe_ports()
    probe_ports_str = ", ".join(str(p) for p in probe_ports)
    history = store.list_clone_history(limit=10)
    active_key = store.get_active_controller_key()
    cidrs = store.get_controller_cidrs()

    flash_html = (
        f'<div class="alert {html.escape(flash_level, quote=True)}">{html.escape(flash_msg)}</div>'
        if flash_msg
        else ""
    )

    inst_count_by_ha: dict[str, int] = {}
    has_unassigned_inst = False
    for inst in instances:
        h_ref = str(inst.get("ha_id") or "").strip()
        if h_ref:
            inst_count_by_ha[h_ref] = inst_count_by_ha.get(h_ref, 0) + 1
        else:
            has_unassigned_inst = True

    def _inst_sort_key(item: dict[str, Any]) -> tuple[int, str, str, str]:
        hid = str(item.get("ha_id") or "").strip()
        hobj = ha_hosts_by_id.get(hid)
        hname = str((hobj.get("name") if hobj else "") or hid).strip().lower()
        eff = str(item.get("effective_name") or item.get("instance_id") or "").strip().lower()
        iid_s = str(item.get("instance_id") or "").strip().lower()
        return (0 if hid else 1, hname, eff, iid_s)

    sorted_instances = sorted(instances, key=_inst_sort_key)

    clean_filter_ha = str(filter_ha_id or "").strip()
    clean_filter_type = str(filter_service_type or "").strip().lower()
    if clean_filter_type not in ("ac", "ventilation"):
        clean_filter_type = ""
    clean_filter_auth = str(filter_auth or "").strip().lower()
    if clean_filter_auth not in ("paired", "unpaired"):
        clean_filter_auth = ""

    filtered_instances = list(sorted_instances)
    if clean_filter_ha == "__none__":
        filtered_instances = [i for i in filtered_instances if not str(i.get("ha_id") or "").strip()]
    elif clean_filter_ha:
        filtered_instances = [i for i in filtered_instances if str(i.get("ha_id") or "").strip() == clean_filter_ha]
    if clean_filter_type:
        filtered_instances = [
            i for i in filtered_instances
            if str(i.get("effective_type") or i.get("service_type") or "ac").strip().lower() == clean_filter_type
        ]
    if clean_filter_auth == "paired":
        filtered_instances = [i for i in filtered_instances if str(i.get("trusted_kid") or "").strip()]
    elif clean_filter_auth == "unpaired":
        filtered_instances = [i for i in filtered_instances if not str(i.get("trusted_kid") or "").strip()]

    rows_html = ""
    if not filtered_instances:
        empty_msg = (
            'По выбранным фильтрам инстансов нет. <a href="/?tab=main">Показать все</a>'
            if (clean_filter_ha or clean_filter_type or clean_filter_auth) and instances
            else 'Инстансы не настроены. Нажмите <b>+ Добавить инстанс</b>.'
        )
        rows_html = (
            f'<tr><td colspan="8" class="muted" style="text-align:center;padding:24px;">'
            f'{empty_msg}'
            "</td></tr>"
        )
    else:
        for inst in filtered_instances:
            iid = str(inst.get("instance_id") or "")
            eff_name = str(inst.get("effective_name") or iid)
            ha_loc = str(inst.get("ha_location_name") or "")
            ver = str(inst.get("version") or "")
            host_obj = ha_hosts_by_id.get(str(inst.get("ha_id") or ""))
            ext_url = resolve_instance_browser_url(inst, host_obj)
            int_url = str(inst.get("internal_url") or "")
            online = bool(inst.get("online"))
            disabled = not bool(inst.get("enabled", 1))
            up_str = _fmt_uptime(inst.get("uptime_sec")) if online else ""

            meta_parts = [f"<code>{html.escape(iid)}</code>"]
            if ver:
                meta_parts.append(f"v{html.escape(ver)}")
            if up_str:
                meta_parts.append(f"аптайм {html.escape(up_str)}")
            lports = str(inst.get("listen_ports") or "").strip()
            if lports:
                meta_parts.append(f"порты: {html.escape(lports)}")
            if ha_loc and ha_loc != eff_name:
                meta_parts.append(f"HA: {html.escape(ha_loc)}")
            if disabled:
                meta_parts.append("отключён")

            trusted_kid = str(inst.get("trusted_kid") or "").strip()
            open_href = f"/handoff?instance_id={urllib.parse.quote(iid)}" if trusted_kid else ext_url
            pair_onclick = f"openPairModal({html.escape(json.dumps(iid, ensure_ascii=False), quote=True)}, {html.escape(json.dumps(eff_name, ensure_ascii=False), quote=True)})"
            if trusted_kid:
                pair_badge = (
                    f' <button type="button" class="badge on" style="border:0;cursor:pointer;vertical-align:middle;display:inline-flex;align-items:center;" '
                    f'onclick="{pair_onclick}" title="Авторизован — нажмите для перепривязки" aria-label="Авторизован">{_ICON_KEY}</button>'
                )
            else:
                pair_badge = (
                    f' <button type="button" class="badge neutral" style="border:0;cursor:pointer;vertical-align:middle;display:inline-flex;align-items:center;" '
                    f'onclick="{pair_onclick}" title="Не авторизован — нажмите для привязки" aria-label="Не авторизован">{_ICON_KEY_OFF}</button>'
                )
            name_cell = (
                f'<div class="inst-title"><a href="{html.escape(open_href, quote=True)}" target="_blank" rel="noopener"{" data-instance-id=\"" + html.escape(iid, quote=True) + "\" onclick=\"return openInstanceHandoff(this, event);\"" if trusted_kid else ""}>{html.escape(eff_name)}</a>{pair_badge}</div>'
                f'<div class="sub-meta">{" · ".join(meta_parts)}</div>'
                f'<div class="sub-meta" style="opacity:0.75;">{html.escape(int_url)}</div>'
            )

            edit_payload = json.dumps(_inst_to_modal_dict(inst), ensure_ascii=False)
            del_confirm = json.dumps(f"Удалить инстанс {eff_name} ({iid}) из суперадминки?", ensure_ascii=False)

            dl_btns = ""
            if trusted_kid:
                iid_js = html.escape(json.dumps(iid, ensure_ascii=False), quote=True)
                dl_btns = (
                    f'<button type="button" class="btn sm icon-btn" onclick="downloadInstFile(\'logs\', {iid_js})" title="Скачать логи (.jsonl)" aria-label="Скачать логи">{_ICON_LOGS}</button>'
                    f'<button type="button" class="btn sm icon-btn" onclick="downloadInstFile(\'telemetry\', {iid_js})" title="Скачать телеметрию (.md)" aria-label="Скачать телеметрию">{_ICON_TELEMETRY}</button>'
                )

            actions_cell = (
                f'<div class="row-actions">'
                f'<form method="post" action="/action" style="margin:0;">'
                f'<input type="hidden" name="action" value="poll_one">'
                f'<input type="hidden" name="instance_id" value="{html.escape(iid, quote=True)}">'
                f'<button type="submit" class="btn sm icon-btn" title="Опросить" aria-label="Опросить">{_ICON_POLL}</button>'
                f"</form>"
                f"{dl_btns}"
                f'<button type="button" class="btn sm icon-btn" onclick="openInstModal(this)" data-inst="{html.escape(edit_payload, quote=True)}" title="Редактировать" aria-label="Редактировать">{_ICON_EDIT}</button>'
                f'<form method="post" action="/action" style="margin:0;" onsubmit="return confirm({html.escape(del_confirm, quote=True)});">'
                f'<input type="hidden" name="action" value="delete_instance">'
                f'<input type="hidden" name="instance_id" value="{html.escape(iid, quote=True)}">'
                f'<button type="submit" class="btn sm icon-btn danger-ghost" title="Удалить" aria-label="Удалить">{_ICON_DELETE}</button>'
                f"</form>"
                f"</div>"
            )

            inst_ha_id = str(inst.get("ha_id") or "").strip()
            if host_obj:
                host_cell = f'<a class="badge neutral" style="text-decoration:none;" href="/?tab=main&ha_id={html.escape(urllib.parse.quote(inst_ha_id), quote=True)}" title="Фильтр по хосту">{html.escape(str(host_obj.get("name") or inst_ha_id))}</a>'
            elif inst_ha_id:
                host_cell = f'<span class="badge muted">{html.escape(inst_ha_id)}</span>'
            else:
                host_cell = '<span class="badge muted">Без хоста</span>'

            rows_html += (
                f"<tr>"
                f"<td>{name_cell}</td>"
                f"<td>{host_cell}</td>"
                f"<td>{_type_badge(str(inst.get('effective_type') or 'ac'), str(inst.get('appliance_type') or ''))}</td>"
                f"<td>{_mode_badge(inst.get('sandbox'), online)}</td>"
                f"<td>{_ha_badge(inst.get('ha_ok'), online)}</td>"
                f"<td>{_health_badge(inst.get('health_state'), str(inst.get('health_reason') or ''))}</td>"
                f'<td class="mono">{html.escape(_fmt_ts(inst.get("polled_at")))}</td>'
                f"<td>{actions_cell}</td>"
                f"</tr>"
            )

    def _fmt_inst_host(inst_item: dict[str, Any] | None, fallback_id: str = "") -> str:
        if not inst_item:
            return fallback_id or "—"
        iname = str(inst_item.get("effective_name") or inst_item.get("instance_id") or fallback_id).strip()
        hid = str(inst_item.get("ha_id") or "").strip()
        if hid:
            hobj = ha_hosts_by_id.get(hid)
            hname = str((hobj.get("name") if hobj else "") or hid).strip()
            if hname:
                return f"{iname}({hname})"
        return iname

    inst_by_id = {str(i.get("instance_id") or ""): i for i in instances}
    src_opts = "".join(
        f'<option value="{html.escape(str(i["instance_id"]), quote=True)}" {"selected" if i["instance_id"] == clone_src else ""}>'
        f'{html.escape(_fmt_inst_host(i, str(i["instance_id"])))} · { "Рек." if i["effective_type"] == "ventilation" else "Конд." }'
        f"</option>"
        for i in sorted_instances
    )
    tgt_opts = "".join(
        f'<option value="{html.escape(str(i["instance_id"]), quote=True)}" {"selected" if i["instance_id"] == clone_tgt else ""}>'
        f'{html.escape(_fmt_inst_host(i, str(i["instance_id"])))} · { "Рек." if i["effective_type"] == "ventilation" else "Конд." }'
        f"</option>"
        for i in sorted_instances
    )

    preview_html = ""
    if isinstance(clone_preview, dict):
        if clone_preview.get("ok"):
            c = clone_preview.get("counts") or {}
            preview_html = f"""
            <div class="preview-box">
              <div><strong>Предпросмотр переноса:</strong> <code>{html.escape(_fmt_inst_host(inst_by_id.get(clone_src), clone_src))}</code> &rarr; <code>{html.escape(_fmt_inst_host(inst_by_id.get(clone_tgt), clone_tgt))}</code></div>
              <div class="sub-meta" style="margin-top:6px;">
                Пар: <b>{c.get('devices', 0)}</b> · Пультов: <b>{c.get('remotes', 0)}</b> ·
                Кондиционеров: <b>{c.get('air_conditioners', 0)}</b> · Профилей: <b>{c.get('room_profiles', 0)}</b> ·
                Правил: <b>{c.get('regulation_rules', 0)}</b> · Комнат: <b>{c.get('rooms', 0)}</b> ·
                Датчиков: <b>{c.get('room_sensors', 0)}</b>
              </div>
              <div class="sub-meta" style="margin-top:4px;color:#6f4f00;">
                Внимание: все настройки целевого инстанса будут перезаписаны, но его <b>имя (instance_name)</b> сохранится.
              </div>
              <form method="post" action="/action" style="margin-top:10px;" onsubmit="return confirm('Перезаписать все настройки целевого инстанса?');">
                <input type="hidden" name="action" value="clone_apply">
                <input type="hidden" name="source_id" value="{html.escape(clone_src, quote=True)}">
                <input type="hidden" name="target_id" value="{html.escape(clone_tgt, quote=True)}">
                <button type="submit" class="btn danger">Подтвердить и перенести целиком</button>
              </form>
            </div>
            """
        else:
            preview_html = f'<div class="alert err" style="margin-top:10px;">{html.escape(str(clone_preview.get("error") or "Ошибка"))}</div>'

    def _fmt_hist_summary(h_row: dict[str, Any]) -> str:
        raw_sum = str(h_row.get("summary") or "")
        s_lbl = _fmt_inst_host(inst_by_id.get(str(h_row.get("source_id") or "")), str(h_row.get("source_id") or ""))
        t_lbl = _fmt_inst_host(inst_by_id.get(str(h_row.get("target_id") or "")), str(h_row.get("target_id") or ""))
        if raw_sum.startswith("Перенесено целиком (") and "): " in raw_sum:
            tail = raw_sum.split("): ", 1)[1]
            return f"Перенесено целиком ({s_lbl} -> {t_lbl}): {tail}"
        return raw_sum

    hist_html = ""
    if history:
        items_h = "".join(
            f'<div class="hist-item"><span class="badge {"on" if h["ok"] else "err"}">{"ОК" if h["ok"] else "Ошибка"}</span> '
            f'<span class="mono">{html.escape(_fmt_ts(h["created_at"]))}</span> — {html.escape(_fmt_hist_summary(h))}</div>'
            for h in history
        )
        hist_html = f'<div style="margin-top:14px;"><div class="sub-meta" style="margin-bottom:6px;"><b>Последние переносы:</b></div>{items_h}</div>'

    init_edit_json = json.dumps(_inst_to_modal_dict(edit_inst), ensure_ascii=False) if edit_inst else "null"
    if ha_hosts:
        ha_host_opts = "".join(
            f'<option value="{html.escape(str(h["ha_id"]), quote=True)}">{html.escape(str(h.get("name") or h["ha_id"]))} ({html.escape(str(h.get("internal_host") or h.get("ha_url") or ""))})</option>'
            for h in ha_hosts
        )
    else:
        ha_host_opts = '<option value="">Сначала добавьте хост</option>'
    ha_hosts_rows = "".join(
        f"""<tr>
          <td><strong>{html.escape(str(h.get("name") or h["ha_id"]))}</strong> <div class="sub-meta"><code>{html.escape(str(h["ha_id"]))}</code></div></td>
          <td class="mono">{html.escape(str(h.get("internal_host") or h.get("ha_url") or ""))}</td>
          <td class="mono">{html.escape(str(h.get("browser_url") or "—"))}</td>
          <td class="mono">{f'<a href="{html.escape(str(h.get("ha_url") or ""), quote=True)}" target="_blank" rel="noopener" style="color:var(--primary);text-decoration:none;">{html.escape(str(h.get("ha_url") or ""))}</a>' if str(h.get("ha_url") or "").strip() else "—"}</td>
          <td>
            <div class="row-actions">
              <a class="btn sm" href="/?tab=main&ha_id={html.escape(urllib.parse.quote(str(h["ha_id"])), quote=True)}" title="Показать инстансы этого хоста">Инстансы ({inst_count_by_ha.get(str(h["ha_id"]), 0)})</a>
              <button type="button" class="btn sm primary" onclick="openHostDiscoverModal(this)" data-ha-id="{html.escape(str(h["ha_id"]), quote=True)}" data-ha-name="{html.escape(str(h.get("name") or h["ha_id"]), quote=True)}">Найти инстансы</button>
              <button type="button" class="btn sm icon-btn" onclick="openHaHostModal(this)" data-host="{html.escape(json.dumps({"ha_id": h["ha_id"], "name": h.get("name") or "", "internal_host": h.get("internal_host") or h.get("ha_url") or "", "browser_url": h.get("browser_url") or "", "ha_url": h.get("ha_url") or ""}, ensure_ascii=False), quote=True)}" title="Редактировать хост" aria-label="Редактировать хост">{_ICON_EDIT}</button>
              <form method="post" action="/action" style="margin:0;" onsubmit="return confirm('Удалить хост и все привязанные к нему инстансы?');">
                <input type="hidden" name="action" value="delete_ha_host">
                <input type="hidden" name="tab" value="hosts">
                <input type="hidden" name="ha_id" value="{html.escape(str(h["ha_id"]), quote=True)}">
                <button type="submit" class="btn sm icon-btn danger-ghost" title="Удалить хост" aria-label="Удалить хост">{_ICON_DELETE}</button>
              </form>
            </div>
          </td>
        </tr>"""
        for h in ha_hosts
    )
    if not ha_hosts_rows:
        ha_hosts_rows = (
            '<tr><td colspan="5" class="muted" style="text-align:center;padding:24px;">'
            'Хосты не добавлены. Нажмите <b>+ Добавить хост</b>.'
            '</td></tr>'
        )

    hosts_tab_html = f"""
    <div class="card">
      <div class="card-head">
        <h2>Хосты ({len(ha_hosts)})</h2>
        <div class="inline-row">
          <button type="button" class="btn primary sm" onclick="openHaHostModal(null)">+ Добавить хост</button>
        </div>
      </div>
      <table>
        <thead><tr><th>Название</th><th>Внутренний адрес</th><th>URL для браузера</th><th>URL Home Assistant</th><th>Действия</th></tr></thead>
        <tbody>{ha_hosts_rows}</tbody>
      </table>
    </div>
    """

    ha_filter_opts = '<option value="">Все хосты</option>' + "".join(
        f'<option value="{html.escape(str(h["ha_id"]), quote=True)}" {"selected" if clean_filter_ha == str(h["ha_id"]) else ""}>'
        f'{html.escape(str(h.get("name") or h["ha_id"]))} ({inst_count_by_ha.get(str(h["ha_id"]), 0)})'
        f'</option>'
        for h in ha_hosts
    )
    if has_unassigned_inst or clean_filter_ha == "__none__":
        ha_filter_opts += f'<option value="__none__" {"selected" if clean_filter_ha == "__none__" else ""}>Без хоста</option>'

    type_filter_opts = "".join([
        f'<option value="" {"selected" if not clean_filter_type else ""}>Все типы</option>',
        f'<option value="ac" {"selected" if clean_filter_type == "ac" else ""}>Кондиционер</option>',
        f'<option value="ventilation" {"selected" if clean_filter_type == "ventilation" else ""}>Рекуператор</option>',
    ])

    auth_filter_opts = (
        f'<option value="" {"selected" if not clean_filter_auth else ""}>Все</option>'
        f'<option value="paired" {"selected" if clean_filter_auth == "paired" else ""}>Авторизован</option>'
        f'<option value="unpaired" {"selected" if clean_filter_auth == "unpaired" else ""}>Не авторизован</option>'
    )
    inst_count_label = (
        f"{len(filtered_instances)} из {len(instances)}"
        if (clean_filter_ha or clean_filter_type or clean_filter_auth)
        else f"{len(instances)}"
    )

    cidr_rows_html = "".join(
        f"""<tr>
          <td><input type="text" name="cidr_val_{html.escape(str(c['cidr']), quote=True)}" value="{html.escape(str(c['cidr']), quote=True)}" style="width:100%;min-width:155px;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;"></td>
          <td><input type="text" name="cidr_label_{html.escape(str(c['cidr']), quote=True)}" value="{html.escape(str(c.get('label') or ''), quote=True)}" placeholder="Название сети" style="width:100%;min-width:160px;"></td>
          <td><label class="auto-chk"><input type="checkbox" name="cidr_enabled" value="{html.escape(str(c['cidr']), quote=True)}" {"checked" if c.get("enabled") else ""}> Активна</label></td>
          <td>
            <div class="row-actions">
              <button type="button" class="btn sm icon-btn" onclick="openNetscanModal(this)" data-cidr="{html.escape(str(c['cidr']), quote=True)}" title="Сканировать подсеть на Home Assistant" aria-label="Сканировать подсеть">{_ICON_SCAN}</button>
              <button type="submit" name="del_cidr" value="{html.escape(str(c['cidr']), quote=True)}" class="btn sm icon-btn danger-ghost" title="Удалить сеть" aria-label="Удалить сеть">{_ICON_DELETE}</button>
            </div>
          </td>
        </tr>"""
        for c in cidrs
    )
    active_cidrs = [c for c in cidrs if c.get("enabled")]
    active_cidrs_str = ", ".join(str(c["cidr"]) for c in active_cidrs) if active_cidrs else "нет активных сетей (включите в Настройках)"

    main_tab_html = f"""
    <div class="card">
      <div class="card-head">
        <div class="inline-row">
          <h2>Инстансы ({inst_count_label})</h2>
          <label class="sub-meta" for="fFilterHaId" style="margin-left:6px;">Хост:</label>
          <select id="fFilterHaId" onchange="applyInstFilters()">{ha_filter_opts}</select>
          <label class="sub-meta" for="fFilterServiceType" style="margin-left:6px;">Тип:</label>
          <select id="fFilterServiceType" onchange="applyInstFilters()">{type_filter_opts}</select>
          <label class="sub-meta" for="fFilterAuth" style="margin-left:6px;">Авторизация:</label>
          <select id="fFilterAuth" onchange="applyInstFilters()">{auth_filter_opts}</select>
        </div>
        <div class="inline-row">
          <span class="sub-meta">Автоопрос каждые <b>{poll_sec}</b> с</span>
          <button type="button" class="btn primary sm" onclick="openInstModal(null)">+ Добавить инстанс</button>
        </div>
      </div>
      <table>
        <thead>
          <tr>
            <th>Инстанс</th>
            <th>Хост</th>
            <th>Тип</th>
            <th>Режим</th>
            <th>Home Assistant</th>
            <th>Health state</th>
            <th>Опрошен</th>
            <th>Действия</th>
          </tr>
        </thead>
        <tbody>
          {rows_html}
        </tbody>
      </table>
    </div>

    <div class="card">
      <div class="card-head">
        <h3>Перенос настроек с инстанса на инстанс (целиком)</h3>
      </div>
      <form method="post" action="/action" class="inline-row">
        <input type="hidden" name="action" value="clone_preview">
        <label class="sub-meta">Источник:</label>
        <select name="source_id" required>{src_opts}</select>
        <label class="sub-meta">Цель:</label>
        <select name="target_id" required>{tgt_opts}</select>
        <button type="submit" class="btn primary">Предпросмотр переноса</button>
      </form>
      {preview_html}
      {hist_html}
    </div>
    """

    settings_tab_html = f"""
    <div class="card">
      <div class="card-head">
        <h2>Настройки fastprobe</h2>
      </div>
      <form method="post" action="/action" class="inline-row" style="gap:10px;flex-wrap:wrap;">
        <input type="hidden" name="action" value="save_probe_ports">
        <input type="hidden" name="tab" value="settings">
        <label class="sub-meta" for="fProbePorts">Порты и диапазоны для fastprobe:</label>
        <input id="fProbePorts" type="text" name="probe_ports" value="{html.escape(probe_ports_str, quote=True)}" placeholder="8098, 8099, 18098-18100" style="min-width:260px;">
        <button type="submit" class="btn primary">Сохранить</button>
      </form>
      <p class="sub-meta" style="margin-top:8px;">Можно указывать отдельные порты и диапазоны через дефис (например, <code>8098, 8099, 18098-18100</code>, максимум 64 порта).</p>
    </div>

    <div class="card">
      <div class="card-head">
        <h2>Ключ контроллера (Ed25519)</h2>
        <form method="post" action="/action" style="margin:0;" onsubmit="return confirm('Выпустить новый ключ? Привязанные инстансы потребуют повторной привязки новым ключом.');">
          <input type="hidden" name="action" value="rotate_key">
          <input type="hidden" name="tab" value="settings">
          <button type="submit" class="btn">Выпустить новый ключ (ротация)</button>
        </form>
      </div>
      <div class="sub-meta" style="line-height:1.6;">
        <div>Активный <code>kid</code>: <strong><code>{html.escape(str(active_key.get("kid") or ""))}</code></strong></div>
        <div>Публичный ключ (base64url): <code>{html.escape(str(active_key.get("pubkey_b64") or ""))}</code></div>
        <div>Создан: {html.escape(_fmt_ts(active_key.get("created_at")))}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <h2>Доверенные сети (CIDR)</h2>
      </div>
      <p class="sub-meta" style="margin-bottom:10px;">Активные сети передаются инстансу в <code>allowed_cidrs</code> при привязке и участвуют в общем сканировании Home Assistant. Иконка сканирования проверяет выбранную подсеть.</p>
      <form method="post" action="/action">
        <input type="hidden" name="action" value="save_system_cidrs">
        <input type="hidden" name="tab" value="settings">
        <table>
          <thead><tr><th>Подсеть (CIDR)</th><th>Название</th><th>Статус</th><th>Действия</th></tr></thead>
          <tbody>{cidr_rows_html}</tbody>
        </table>
        <div class="inline-row" style="margin-top:12px;">
          <input type="text" name="new_cidr" placeholder="Новый CIDR (например 192.168.10.0/24)" style="min-width:230px;">
          <input type="text" name="new_label" placeholder="Название сети" style="min-width:170px;">
          <button type="submit" class="btn primary">Сохранить сети</button>
        </div>
      </form>
    </div>
    """

    if active_tab in ("settings", "system"):
        tab_body_html = settings_tab_html
    elif active_tab == "hosts":
        tab_body_html = hosts_tab_html
    else:
        tab_body_html = main_tab_html

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Climate Superadmin</title>
<style>
  :root {{
    --bg: #f4f6f8;
    --card: #ffffff;
    --border: #d8dee4;
    --text: #1f2328;
    --muted: #656d76;
    --primary: #1f6feb;
    --danger: #cf222e;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); font-size: 14px; }}
  .wrap {{ max-width: 1180px; margin: 0 auto; padding: 18px 16px 40px; }}
  header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 16px; }}
  .brand {{ font-size: 18px; font-weight: 700; display: flex; align-items: center; gap: 8px; }}
  .ver {{ font-size: 12px; font-weight: 500; color: var(--muted); background: #eaeef2; padding: 2px 7px; border-radius: 10px; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px; margin-bottom: 16px; }}
  .card-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px; }}
  h2, h3 {{ margin: 0; font-size: 16px; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ text-align: left; padding: 10px 8px; border-bottom: 1px solid #eaeef2; vertical-align: top; }}
  th {{ font-size: 12px; text-transform: uppercase; letter-spacing: 0.03em; color: var(--muted); font-weight: 600; }}
  .inst-title a {{ font-weight: 600; color: var(--primary); text-decoration: none; }}
  .inst-title a:hover {{ text-decoration: underline; }}
  .sub-meta {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}
  .sub-reason {{ font-size: 12px; color: #9a6700; margin-top: 4px; max-width: 240px; }}
  .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; white-space: nowrap; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 12px; font-weight: 600; white-space: nowrap; }}
  .badge.on {{ background: #dafbe1; color: #116329; }}
  .badge.warn {{ background: #fff8c5; color: #9a6700; }}
  .badge.err {{ background: #ffebe9; color: #a40e26; }}
  .badge.info {{ background: #ddf4ff; color: #0969da; }}
  .badge.neutral {{ background: #eaeef2; color: #24292f; }}
  .badge.muted {{ background: #f6f8fa; color: var(--muted); }}
  .btn {{ display: inline-flex; align-items: center; justify-content: center; gap: 5px; padding: 6px 12px; border-radius: 6px; border: 1px solid var(--border); background: #f6f8fa; color: var(--text); font-size: 13px; font-weight: 500; cursor: pointer; text-decoration: none; }}
  .btn:hover {{ background: #eaeef2; }}
  .btn.sm {{ padding: 4px 8px; font-size: 12px; }}
  .btn.icon-btn {{ width: 30px; height: 28px; padding: 0; color: #24292f; }}
  .btn.icon-btn.danger-ghost {{ color: var(--danger); }}
  .btn.icon-btn.danger-ghost:hover {{ background: #ffebe9; border-color: #ffcecb; }}
  .btn.primary {{ background: var(--primary); border-color: var(--primary); color: #fff; }}
  .btn.primary:hover {{ filter: brightness(0.95); }}
  .btn.danger {{ background: var(--danger); border-color: var(--danger); color: #fff; }}
  .inline-row {{ display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }}
  .row-actions {{ display: flex; flex-wrap: nowrap; gap: 5px; align-items: center; }}
  input[type="text"], input[type="number"], select {{ padding: 6px 9px; border: 1px solid var(--border); border-radius: 6px; font-size: 13px; background: #fff; color: var(--text); }}
  input.readonly-port {{ background: #f6f8fa; color: var(--muted); cursor: not-allowed; }}
  .alert {{ padding: 10px 14px; border-radius: 8px; margin-bottom: 14px; font-size: 13px; border: 1px solid transparent; }}
  .alert.ok {{ background: #dafbe1; border-color: #aceebb; color: #116329; }}
  .alert.warn {{ background: #fff8c5; border-color: #d4a72c; color: #6f4f00; }}
  .alert.err {{ background: #ffebe9; border-color: #ffcecb; color: #a40e26; }}
  .preview-box {{ margin-top: 12px; padding: 12px; background: #fff8c5; border: 1px solid #d4a72c; border-radius: 8px; }}
  .hist-item {{ font-size: 12px; margin-bottom: 6px; }}
  .field label {{ display: block; font-size: 12px; color: var(--muted); margin-bottom: 4px; }}
  .field input:not([type="checkbox"]), .field select {{ width: 100%; }}
  .field input.invalid {{ border-color: var(--danger); box-shadow: 0 0 0 2px rgba(207, 34, 46, 0.12); }}
  .modal-backdrop {{ position: fixed; inset: 0; background: rgba(15, 23, 42, 0.45); display: none; align-items: center; justify-content: center; padding: 16px; z-index: 1000; }}
  .modal-backdrop.open {{ display: flex; }}
  .modal-box {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; width: 100%; max-width: 580px; padding: 18px; box-shadow: 0 18px 40px rgba(0,0,0,0.18); max-height: 92vh; overflow-y: auto; }}
  .probe-box {{ background: #f6f8fa; border: 1px solid var(--border); border-radius: 8px; padding: 12px; margin-bottom: 12px; }}
  .host-port-row {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 10px; align-items: end; }}
  .port-auto-wrap {{ display: flex; align-items: center; gap: 8px; flex-wrap: nowrap; }}
  .port-auto-wrap input[type="number"] {{ width: 92px; flex: 0 0 92px; }}
  .auto-chk {{ display: inline-flex; align-items: center; gap: 5px; font-size: 13px; color: var(--text); cursor: pointer; white-space: nowrap; user-select: none; margin: 0; }}
  .auto-chk input[type="checkbox"] {{ width: auto; flex: 0 0 auto; margin: 0; }}
  .probe-status {{ font-size: 12px; margin-top: 8px; padding: 7px 10px; border-radius: 6px; display: none; }}
  .probe-status.ok {{ display: block; background: #dafbe1; color: #116329; }}
  .probe-status.err {{ display: block; background: #ffebe9; color: #a40e26; }}
  .probe-status.info {{ display: block; background: #ddf4ff; color: #0969da; }}
  .cand-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .info-box {{ border: 1px solid #eaeef2; border-radius: 8px; padding: 10px 12px; background: #fafbfc; margin-bottom: 12px; display: none; }}
  .info-box.visible {{ display: block; }}
  .info-title {{ font-size: 12px; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; margin-bottom: 8px; }}
  .info-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px 12px; font-size: 12px; }}
  .info-item span.k {{ color: var(--muted); }}
  .info-item span.v {{ font-weight: 600; color: var(--text); }}
  .override-group {{ display: flex; flex-direction: column; gap: 8px; margin-bottom: 12px; }}
  .override-chk {{ display: flex; align-items: center; gap: 7px; font-size: 13px; cursor: pointer; user-select: none; }}
  .override-input-wrap {{ padding-left: 22px; display: none; }}
  .override-input-wrap.open {{ display: block; }}
  @media (max-width: 820px) {{
    table, thead, tbody, th, td, tr {{ display: block; }}
    thead {{ display: none; }}
    tr {{ border-bottom: 2px solid #eaeef2; padding: 8px 0; }}
    td {{ border: none; padding: 4px 0; }}
    .host-port-row {{ grid-template-columns: 1fr; }}
    .info-grid {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
  <div class="wrap">
    <header>
      <div class="inline-row">
        <div class="brand">Climate Superadmin <span class="ver">v{html.escape(APP_VERSION)}</span>{f' <span class="ver" title="Адрес суперадминки">{html.escape(host_address)}</span>' if host_address else ""}</div>
        <nav class="inline-row" style="gap:6px;">
          <a class="btn sm {"primary" if active_tab == "main" else ""}" href="/?tab=main">Инстансы</a>
          <a class="btn sm {"primary" if active_tab == "hosts" else ""}" href="/?tab=hosts">Хосты</a>
          <a class="btn sm {"primary" if active_tab in ("settings", "system") else ""}" href="/?tab=settings">Настройки</a>
        </nav>
      </div>
      <div class="inline-row">
        <form method="post" action="/action" class="inline-row" style="margin:0;">
          <input type="hidden" name="action" value="save_poll_interval">
          <label class="sub-meta" for="poll_sec">Опрос (сек):</label>
          <input id="poll_sec" type="number" name="poll_interval_sec" min="15" max="86400" value="{poll_sec}" style="width:90px;">
          <button type="submit" class="btn">Сохранить</button>
        </form>
        <form method="post" action="/action" style="margin:0;">
          <input type="hidden" name="action" value="poll_all">
          <button type="submit" class="btn primary">Опросить сейчас</button>
        </form>
      </div>
    </header>

    {flash_html}
    {tab_body_html}
  </div>

  <div id="instModal" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="instModalTitle">
    <div class="modal-box">
      <div class="card-head" style="margin-bottom:10px;">
        <h3 id="instModalTitle">Добавить инстанс</h3>
        <button type="button" class="btn sm" onclick="closeInstModal()" aria-label="Закрыть">&times;</button>
      </div>

      <form method="post" action="/action" id="instSaveForm">
        <input type="hidden" name="action" value="save_instance">
        <input type="hidden" id="fInstId" name="instance_id" value="">
        <input type="hidden" id="fServiceType" name="service_type" value="">
        <input type="hidden" name="browser_url_mode" value="1">
        <input type="hidden" name="display_name_mode" value="1">

        <div class="probe-box">
          <div class="host-port-row">
            <div class="field">
              <label for="fHaId">Хост</label>
              <select id="fHaId" name="ha_id" required onchange="clearFieldErrors()">{ha_host_opts}</select>
            </div>
            <div class="field">
              <label for="fPort">Порт</label>
              <div class="port-auto-wrap">
                <input type="number" id="fPort" name="port" min="1" max="65535" placeholder="Авто" oninput="clearFieldErrors()">
                <label class="auto-chk">
                  <input type="checkbox" id="fAutoPort" name="auto_port" value="1" checked onchange="syncAutoPortUi()"> Авто
                </label>
              </div>
            </div>
          </div>
          <div class="inline-row" style="margin-top:10px;justify-content:space-between;">
            <span class="sub-meta" style="margin:0;">При включённом «Авто» проверяются порты {html.escape(probe_ports_str)}</span>
            <button type="button" id="probeBtn" class="btn" onclick="probeInstanceUrl()">Проверить /health</button>
          </div>
          <div id="probeStatus" class="probe-status"></div>
        </div>

        <div id="instInfoBox" class="info-box">
          <div class="info-title">Информация</div>
          <div class="info-grid" id="instInfoGrid"></div>
        </div>

        <div class="override-group">
          <label class="override-chk">
            <input type="checkbox" id="fUseBrowserUrl" name="use_browser_url" value="1" onchange="syncOverridesUi()">
            Подмена URL для браузера
          </label>
          <div id="wrapBrowserUrl" class="override-input-wrap field">
            <input type="text" id="fExternalUrl" name="external_url" placeholder="Например: http://stand-host:18098">
          </div>

          <label class="override-chk">
            <input type="checkbox" id="fUseDisplayName" name="use_display_name" value="1" onchange="syncOverridesUi()">
            Подмена отображаемого имени
          </label>
          <div id="wrapDisplayName" class="override-input-wrap field">
            <input type="text" id="fDisplayName" name="display_name" placeholder="Своё название в списке">
          </div>

          <label class="override-chk" style="margin-top:2px;">
            <input type="checkbox" id="fEnabled" name="enabled" value="1" checked>
            Включён в опрос
          </label>
        </div>

        <div class="inline-row" style="margin-top:14px;justify-content:flex-end;">
          <button type="button" class="btn" onclick="closeInstModal()">Отмена</button>
          <button type="submit" class="btn primary">Сохранить инстанс</button>
        </div>
      </form>
    </div>
  </div>

  <div id="haHostModal" class="modal-backdrop" role="dialog" aria-modal="true">
    <div class="modal-box" style="max-width:620px;">
      <div class="card-head" style="margin-bottom:10px;">
        <h3 id="haHostModalTitle">Добавить хост</h3>
        <button type="button" class="btn sm" onclick="closeHaHostModal()" aria-label="Закрыть">&times;</button>
      </div>
      <div id="haHostScanBlock" class="probe-box">
        <div class="inline-row" style="justify-content:space-between;">
          <span class="sub-meta">Активные сети: <code>{html.escape(active_cidrs_str)}</code></span>
          <div class="inline-row" style="gap:6px;">
            <label class="sub-meta" for="fHaScanPort">Порт HA:</label>
            <input type="number" id="fHaScanPort" value="8123" min="1" max="65535" style="width:82px;">
            <button type="button" id="haHostScanBtn" class="btn primary sm" onclick="runHaHostModalScan()">Сканировать</button>
          </div>
        </div>
        <div id="haHostScanStatus" class="probe-status"></div>
        <form method="post" action="/action" id="haHostScanForm" style="margin-top:8px;display:none;">
          <input type="hidden" name="action" value="attach_netscan_hosts">
          <input type="hidden" name="tab" value="hosts">
          <input type="hidden" id="fHaScanSelectedJson" name="selected_ha_hosts_json" value="[]">
          <div id="haHostScanList" style="display:flex;flex-direction:column;gap:8px;max-height:220px;overflow-y:auto;"></div>
          <div class="inline-row" style="margin-top:10px;justify-content:flex-end;">
            <button type="submit" id="haHostScanAttachBtn" class="btn primary sm" disabled>Добавить отмеченные</button>
          </div>
        </form>
      </div>
      <form method="post" action="/action">
        <input type="hidden" name="action" value="save_ha_host">
        <input type="hidden" name="tab" value="hosts">
        <input type="hidden" id="fHaHostId" name="ha_id" value="">
        <div class="field" style="margin-bottom:10px;">
          <label for="fHaName">Название хоста</label>
          <input type="text" id="fHaName" name="name" placeholder="Песочница / Вилла #1" required>
        </div>
        <div class="field" style="margin-bottom:10px;">
          <label for="fHaInternalHost">Внутренний адрес хоста</label>
          <input type="text" id="fHaInternalHost" name="internal_host" placeholder="http://host.docker.internal или 192.168.1.50" required>
        </div>
        <div class="field" style="margin-bottom:10px;">
          <label for="fHaBrowserUrl">URL для браузера (опционально)</label>
          <input type="text" id="fHaBrowserUrl" name="browser_url" placeholder="http://localhost:$port">
        </div>
        <div class="field" style="margin-bottom:10px;">
          <label for="fHaUrl">URL Home Assistant (опционально)</label>
          <input type="text" id="fHaUrl" name="ha_url" placeholder="http://homeassistant.local:8123">
        </div>
        <div class="inline-row" style="justify-content:flex-end;">
          <button type="button" class="btn" onclick="closeHaHostModal()">Отмена</button>
          <button type="submit" class="btn primary">Сохранить хост</button>
        </div>
      </form>
    </div>
  </div>

  <div id="hostDiscoverModal" class="modal-backdrop" role="dialog" aria-modal="true">
    <div class="modal-box" style="max-width:640px;">
      <div class="card-head" style="margin-bottom:10px;">
        <h3 id="hostDiscoverTitle">Поиск инстансов на хосте</h3>
        <button type="button" class="btn sm" onclick="closeHostDiscoverModal()" aria-label="Закрыть">&times;</button>
      </div>
      <div id="hostDiscoverStatus" class="probe-status info" style="display:block;">Сканирование портов...</div>
      <form method="post" action="/action" id="hostDiscoverForm" style="margin-top:12px;">
        <input type="hidden" name="action" value="attach_host_instances">
        <input type="hidden" id="fDiscoverHaId" name="ha_id" value="">
        <input type="hidden" id="fSelectedCandidatesJson" name="selected_candidates_json" value="[]">
        <div id="hostDiscoverList" style="display:flex;flex-direction:column;gap:8px;max-height:340px;overflow-y:auto;"></div>
        <div class="inline-row" style="margin-top:14px;justify-content:flex-end;">
          <button type="button" class="btn" onclick="closeHostDiscoverModal()">Отмена</button>
          <button type="submit" id="hostAttachBtn" class="btn primary" disabled>Присоединить выбранные</button>
        </div>
      </form>
    </div>
  </div>

  <div id="netscanModal" class="modal-backdrop" role="dialog" aria-modal="true">
    <div class="modal-box" style="max-width:640px;">
      <div class="card-head" style="margin-bottom:10px;">
        <h3>Поиск Home Assistant в сети (Netscan)</h3>
        <button type="button" class="btn sm" onclick="closeNetscanModal()" aria-label="Закрыть">&times;</button>
      </div>
      <div class="inline-row" style="justify-content:space-between;margin-bottom:10px;">
        <span class="sub-meta">Подсеть: <code id="netscanTargetLabel">—</code></span>
        <div class="inline-row" style="gap:6px;">
          <label class="sub-meta" for="fNetscanPort">Порт HA:</label>
          <input type="number" id="fNetscanPort" value="8123" min="1" max="65535" style="width:86px;">
          <button type="button" id="netscanRunBtn" class="btn primary sm" onclick="runHaNetscan()">Сканировать</button>
        </div>
      </div>
      <div id="netscanStatus" class="probe-status"></div>
      <form method="post" action="/action" id="netscanForm" style="margin-top:10px;">
        <input type="hidden" name="action" value="attach_netscan_hosts">
        <input type="hidden" name="tab" value="settings">
        <input type="hidden" id="fSelectedHaHostsJson" name="selected_ha_hosts_json" value="[]">
        <div id="netscanList" style="display:flex;flex-direction:column;gap:8px;max-height:320px;overflow-y:auto;"></div>
        <div class="inline-row" style="margin-top:14px;justify-content:flex-end;">
          <button type="button" class="btn" onclick="closeNetscanModal()">Отмена</button>
          <button type="submit" id="netscanAttachBtn" class="btn primary" disabled>Добавить выбранные хосты</button>
        </div>
      </form>
    </div>
  </div>

  <div id="pairModal" class="modal-backdrop" role="dialog" aria-modal="true">
    <div class="modal-box">
      <div class="card-head" style="margin-bottom:10px;">
        <h3 id="pairModalTitle">Привязать контроллер</h3>
        <button type="button" class="btn sm" onclick="closePairModal()" aria-label="Закрыть">&times;</button>
      </div>
      <form method="post" action="/action">
        <input type="hidden" name="action" value="pair_instance">
        <input type="hidden" id="fPairInstId" name="instance_id" value="">
        <p class="sub-meta" style="margin-bottom:10px;">Сгенерируйте одноразовый код в HA Ingress инстанса (Настройки &rarr; Система и сезон) и введите его ниже.</p>
        <div class="field" style="margin-bottom:12px;">
          <label for="fPairCode">Одноразовый код привязки</label>
          <input type="text" id="fPairCode" name="pair_code" placeholder="123456" required>
        </div>
        <div class="inline-row" style="justify-content:flex-end;">
          <button type="button" class="btn" onclick="closePairModal()">Отмена</button>
          <button type="submit" class="btn primary">Привязать</button>
        </div>
      </form>
    </div>
  </div>

  <script>
    var _isEditMode = false;
    function showInlineFlash(msg) {{
      var wrap = document.querySelector('.wrap');
      if (!wrap) return;
      var old = document.getElementById('inlineFlashBanner');
      if (old && old.parentNode) old.parentNode.removeChild(old);
      var div = document.createElement('div');
      div.id = 'inlineFlashBanner';
      div.className = 'flash err';
      div.textContent = String(msg || '');
      var hdr = wrap.querySelector('header');
      if (hdr && hdr.nextSibling) wrap.insertBefore(div, hdr.nextSibling);
      else wrap.appendChild(div);
    }}
    async function openInstanceHandoff(el, ev) {{
      var iid = el && el.getAttribute ? (el.getAttribute('data-instance-id') || '') : '';
      if (!iid || !window.fetch) return true;
      if (ev && ev.preventDefault) ev.preventDefault();
      try {{
        var resp = await fetch('/api/v1/handoff?instance_id=' + encodeURIComponent(iid));
        var data = await resp.json();
        if (data && data.ok && data.redirect_url) {{
          window.open(data.redirect_url, '_blank', 'noopener');
        }} else {{
          showInlineFlash((data && data.error) || ('Ошибка handoff (HTTP ' + resp.status + ')'));
          if (data && data.revoked) {{
            setTimeout(function() {{ window.location.reload(); }}, 1200);
          }}
        }}
      }} catch (err) {{
        showInlineFlash('Ошибка перехода в инстанс: ' + (err && err.message ? err.message : err));
      }}
      return false;
    }}

    async function downloadInstFile(kind, iid) {{
      var url = (kind === 'telemetry' ? '/download/telemetry?instance_id=' : '/download/logs?instance_id=') + encodeURIComponent(iid);
      try {{
        var resp = await fetch(url);
        if (!resp.ok) {{
          var msg = 'Ошибка скачивания (HTTP ' + resp.status + ')';
          var revoked = false;
          try {{
            var j = await resp.json();
            if (j && j.error) msg = j.error;
            if (j && j.revoked) revoked = true;
          }} catch (e) {{}}
          showInlineFlash(msg);
          if (revoked) {{
            setTimeout(function() {{ window.location.reload(); }}, 1200);
          }}
          return;
        }}
        var blob = await resp.blob();
        var disp = resp.headers.get('Content-Disposition') || '';
        var fn = (kind === 'telemetry' ? iid + '_telemetry.md' : iid + '_logs.jsonl');
        var m = /filename="?([^";]+)"?/i.exec(disp);
        if (m && m[1]) fn = m[1].trim();
        var a = document.createElement('a');
        var objUrl = URL.createObjectURL(blob);
        a.href = objUrl;
        a.download = fn;
        document.body.appendChild(a);
        a.click();
        setTimeout(function() {{
          URL.revokeObjectURL(objUrl);
          if (a.parentNode) a.parentNode.removeChild(a);
        }}, 1000);
      }} catch (e) {{
        showInlineFlash('Ошибка сети при скачивании файла.');
      }}
    }}
    function applyInstFilters() {{
      var hEl = document.getElementById('fFilterHaId');
      var tEl = document.getElementById('fFilterServiceType');
      var aEl = document.getElementById('fFilterAuth');
      var hVal = hEl ? String(hEl.value || '').trim() : '';
      var tVal = tEl ? String(tEl.value || '').trim() : '';
      var aVal = aEl ? String(aEl.value || '').trim() : '';
      var qs = ['tab=main'];
      if (hVal) qs.push('ha_id=' + encodeURIComponent(hVal));
      if (tVal) qs.push('service_type=' + encodeURIComponent(tVal));
      if (aVal) qs.push('auth=' + encodeURIComponent(aVal));
      window.location.href = '/?' + qs.join('&');
    }}
    var _haHostScanCandidates = [];
    function openHaHostModal(btn) {{
      var data = null;
      if (btn && btn.getAttribute) {{
        try {{ data = JSON.parse(btn.getAttribute('data-host') || 'null'); }} catch (e) {{ data = null; }}
      }}
      var isEdit = !!(data && data.ha_id);
      document.getElementById('haHostModalTitle').textContent = isEdit ? ('Редактировать хост: ' + (data.name || data.ha_id)) : 'Добавить хост';
      document.getElementById('fHaHostId').value = isEdit ? data.ha_id : '';
      document.getElementById('fHaName').value = isEdit ? (data.name || '') : '';
      document.getElementById('fHaInternalHost').value = isEdit ? (data.internal_host || '') : '';
      document.getElementById('fHaBrowserUrl').value = isEdit ? (data.browser_url || '') : '';
      document.getElementById('fHaUrl').value = isEdit ? (data.ha_url || '') : '';
      document.getElementById('haHostScanBlock').style.display = isEdit ? 'none' : 'block';
      _haHostScanCandidates = [];
      document.getElementById('haHostScanList').innerHTML = '';
      document.getElementById('haHostScanForm').style.display = 'none';
      document.getElementById('haHostScanAttachBtn').disabled = true;
      var st = document.getElementById('haHostScanStatus');
      st.className = 'probe-status';
      st.textContent = '';
      document.getElementById('haHostModal').classList.add('open');
    }}
    function closeHaHostModal() {{
      document.getElementById('haHostModal').classList.remove('open');
    }}
    function openPairModal(iid, name) {{
      document.getElementById('fPairInstId').value = iid || '';
      document.getElementById('pairModalTitle').textContent = 'Привязать контроллер: ' + (name || iid || '');
      document.getElementById('fPairCode').value = '';
      document.getElementById('pairModal').classList.add('open');
    }}
    function closePairModal() {{
      document.getElementById('pairModal').classList.remove('open');
    }}

    function splitHostPort(rawUrl) {{
      var s = String(rawUrl || '').trim().replace(/\\/+$/, '');
      if (!s) return {{ host: '', port: '' }};
      var hasScheme = s.indexOf('://') !== -1;
      try {{
        var u = new URL(hasScheme ? s : ('http://' + s));
        var h = hasScheme ? (u.protocol + '//' + u.hostname) : u.hostname;
        return {{ host: h, port: u.port || '' }};
      }} catch (e) {{
        return {{ host: s, port: '' }};
      }}
    }}

    function clearFieldErrors() {{
      document.getElementById('fHaId').classList.remove('invalid');
      document.getElementById('fPort').classList.remove('invalid');
    }}

    function validateHostAndPortJs(haIdVal, portVal, autoPort) {{
      var hid = String(haIdVal || '').trim();
      var p = String(portVal || '').trim();
      if (!hid) return {{ ok: false, field: 'fHaId', msg: 'Выберите хост (или сначала создайте его).' }};
      if (p) {{
        if (!/^\\d+$/.test(p) || Number(p) < 1 || Number(p) > 65535) {{
          return {{ ok: false, field: 'fPort', msg: 'Порт должен быть целым числом от 1 до 65535.' }};
        }}
      }} else if (!autoPort) {{
        return {{ ok: false, field: 'fPort', msg: 'Укажите порт (1–65535) или включите галку «Авто».' }};
      }}
      return {{ ok: true }};
    }}

    function syncAutoPortUi() {{
      var autoChk = document.getElementById('fAutoPort');
      var portEl = document.getElementById('fPort');
      portEl.readOnly = !!autoChk.checked;
      portEl.classList.toggle('readonly-port', !!autoChk.checked);
      if (autoChk.checked) {{
        portEl.placeholder = 'Авто';
      }} else {{
        portEl.placeholder = '8098';
      }}
    }}

    function syncOverridesUi() {{
      var useUrl = document.getElementById('fUseBrowserUrl').checked;
      var useName = document.getElementById('fUseDisplayName').checked;
      document.getElementById('wrapBrowserUrl').classList.toggle('open', useUrl);
      document.getElementById('wrapDisplayName').classList.toggle('open', useName);
      if (!useUrl) document.getElementById('fExternalUrl').value = '';
      if (!useName) document.getElementById('fDisplayName').value = '';
    }}

    function setProbeStatus(cls, text, candidates) {{
      var el = document.getElementById('probeStatus');
      el.className = 'probe-status' + (cls ? ' ' + cls : '');
      el.innerHTML = '';
      if (text) {{
        var span = document.createElement('div');
        span.textContent = text;
        el.appendChild(span);
      }}
      if (candidates && candidates.length > 1) {{
        var row = document.createElement('div');
        row.className = 'cand-row';
        candidates.forEach(function(cand) {{
          var b = document.createElement('button');
          b.type = 'button';
          b.className = 'btn sm';
          var label = (cand.appliance_type === 'recuperator' || cand.service_type === 'ventilation') ? 'Prana' : 'Smart-IC';
          b.textContent = label + ' :' + cand.port + (cand.display_name ? (' (' + cand.display_name + ')') : '');
          b.onclick = function() {{
            applyProbeCandidate(cand);
            setProbeStatus('ok', 'Выбран: ' + b.textContent);
          }};
          row.appendChild(b);
        }});
        el.appendChild(row);
      }}
    }}

    function renderInfoBox(info) {{
      var box = document.getElementById('instInfoBox');
      var grid = document.getElementById('instInfoGrid');
      if (!info) {{
        box.classList.remove('visible');
        grid.innerHTML = '';
        return;
      }}
      var items = [];
      if (info.instance_id) items.push(['ID', info.instance_id]);
      if (info.service_type || info.appliance_type) {{
        var isRec = info.appliance_type === 'recuperator' || info.service_type === 'ventilation';
        items.push(['Тип', isRec ? 'Рекуператор (prana)' : 'Кондиционер (smart-ic)']);
      }}
      if (info.version) items.push(['Версия', 'v' + info.version]);
      if (info.sandbox === true || info.sandbox === 1) items.push(['Режим', 'Песочница']);
      else if (info.sandbox === false || info.sandbox === 0) items.push(['Режим', 'Боевой']);
      if (info.ha_ok === true || info.ha_ok === 1) items.push(['Home Assistant', 'Подключён']);
      else if (info.ha_ok === false || info.ha_ok === 0) items.push(['Home Assistant', 'Нет связи']);
      if (info.instance_name) items.push(['Имя из /health', info.instance_name]);
      if (info.host_id) items.push(['Host ID', info.host_id]);
      if (info.instance_uuid) items.push(['Instance UUID', info.instance_uuid]);
      if (info.runtime_mode) items.push(['Режим запуска', info.runtime_mode]);
      if (info.listen_ports) items.push(['Порты', info.listen_ports]);

      if (!items.length) {{
        box.classList.remove('visible');
        grid.innerHTML = '';
        return;
      }}
      grid.innerHTML = '';
      items.forEach(function(pair) {{
        var div = document.createElement('div');
        div.className = 'info-item';
        var k = document.createElement('span');
        k.className = 'k';
        k.textContent = pair[0] + ': ';
        var v = document.createElement('span');
        v.className = 'v';
        v.textContent = pair[1];
        div.appendChild(k);
        div.appendChild(v);
        grid.appendChild(div);
      }});
      box.classList.add('visible');
    }}

    function applyProbeCandidate(data) {{
      if (!data) return;
      if (!_isEditMode && data.suggested_id) {{
        document.getElementById('fInstId').value = data.suggested_id;
      }}
      if (data.service_type) {{
        document.getElementById('fServiceType').value = data.service_type;
      }}
      if (data.port) {{
        document.getElementById('fPort').value = data.port;
      }}
      renderInfoBox({{
        instance_id: _isEditMode ? document.getElementById('fInstId').value : (data.suggested_id || ''),
        service_type: data.service_type,
        appliance_type: data.appliance_type,
        version: data.version,
        sandbox: data.sandbox,
        ha_ok: data.ha_ok,
        instance_name: data.instance_name || data.display_name || '',
        host_id: data.host_id || '',
        instance_uuid: data.instance_uuid || '',
        listen_ports: data.listen_ports || ''
      }});
    }}

    function openInstModal(btnOrData) {{
      var data = null;
      if (btnOrData && btnOrData.getAttribute) {{
        try {{ data = JSON.parse(btnOrData.getAttribute('data-inst') || 'null'); }} catch (e) {{ data = null; }}
      }} else if (btnOrData && typeof btnOrData === 'object') {{
        data = btnOrData;
      }}
      _isEditMode = !!(data && data.instance_id);
      document.getElementById('instModalTitle').textContent = _isEditMode ? ('Редактирование: ' + data.instance_id) : 'Добавить инстанс';
      document.getElementById('fInstId').value = _isEditMode ? data.instance_id : '';
      document.getElementById('fServiceType').value = _isEditMode ? (data.effective_type || data.service_type || 'ac') : '';

      var hp = _isEditMode ? splitHostPort(data.internal_url || '') : {{ host: '', port: '' }};
      var haSel = document.getElementById('fHaId');
      if (_isEditMode && data.ha_id) {{
        haSel.value = data.ha_id;
      }} else if (haSel.options.length > 0) {{
        haSel.selectedIndex = 0;
      }}
      document.getElementById('fPort').value = hp.port;
      document.getElementById('fAutoPort').checked = !_isEditMode;
      syncAutoPortUi();

      var extUrl = _isEditMode ? (data.external_url || '') : '';
      document.getElementById('fUseBrowserUrl').checked = !!extUrl;
      document.getElementById('fExternalUrl').value = extUrl;

      var customName = '';
      if (_isEditMode) {{
        var dName = String(data.display_name || '').trim();
        var sName = String(data.snap_instance_name || '').trim();
        if (dName && dName !== data.instance_id && dName !== sName) {{
          customName = dName;
        }}
      }}
      document.getElementById('fUseDisplayName').checked = !!customName;
      document.getElementById('fDisplayName').value = customName;
      syncOverridesUi();

      document.getElementById('fEnabled').checked = _isEditMode ? !!data.enabled : true;

      if (_isEditMode) {{
        renderInfoBox({{
          instance_id: data.instance_id,
          service_type: data.effective_type || data.service_type,
          appliance_type: data.appliance_type,
          version: data.version,
          sandbox: data.online ? data.sandbox : null,
          ha_ok: data.online ? data.ha_ok : null,
          instance_name: data.snap_instance_name || data.effective_name || '',
          listen_ports: data.listen_ports || ''
        }});
      }} else {{
        renderInfoBox(null);
      }}

      clearFieldErrors();
      setProbeStatus('', '');
      document.getElementById('instModal').classList.add('open');
      setTimeout(function() {{
        document.getElementById('fHaId').focus();
      }}, 30);
    }}

    function closeInstModal() {{
      document.getElementById('instModal').classList.remove('open');
    }}

    async function probeInstanceUrl() {{
      clearFieldErrors();
      var haIdVal = (document.getElementById('fHaId').value || '').trim();
      var portVal = (document.getElementById('fPort').value || '').trim();
      var autoPort = !!document.getElementById('fAutoPort').checked;
      var v = validateHostAndPortJs(haIdVal, portVal, autoPort);
      if (!v.ok) {{
        document.getElementById(v.field).classList.add('invalid');
        document.getElementById(v.field).focus();
        setProbeStatus('err', v.msg);
        return;
      }}
      var btn = document.getElementById('probeBtn');
      btn.disabled = true;
      setProbeStatus('info', autoPort ? 'Поиск инстанса на портах fastprobe...' : 'Проверка соединения...');
      try {{
        var resp = await fetch('/api/v1/instances/probe', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ ha_id: haIdVal, port: portVal, auto_port: autoPort }})
        }});
        var data = await resp.json();
        if (!data || !data.ok) {{
          setProbeStatus('err', (data && data.error) ? data.error : 'Инстанс не ответил на /health.');
          return;
        }}
        applyProbeCandidate(data);
        if (data.multiple && data.candidates && data.candidates.length > 1) {{
          setProbeStatus('ok', 'Найдено несколько контуров на одном хосте — выберите нужный:', data.candidates);
        }} else {{
          var parts = ['Найден: ' + (data.display_name || data.suggested_id)];
          if (data.port) parts.push('порт ' + data.port);
          if (data.version) parts.push('v' + data.version);
          setProbeStatus('ok', parts.join(' · '));
        }}
      }} catch (err) {{
        setProbeStatus('err', 'Ошибка запроса проверки: ' + err);
      }} finally {{
        btn.disabled = false;
      }}
    }}

    document.getElementById('instSaveForm').addEventListener('submit', function(ev) {{
      clearFieldErrors();
      var haIdVal = (document.getElementById('fHaId').value || '').trim();
      var portVal = (document.getElementById('fPort').value || '').trim();
      var autoPort = !!document.getElementById('fAutoPort').checked;
      var v = validateHostAndPortJs(haIdVal, portVal, autoPort);
      if (!v.ok) {{
        ev.preventDefault();
        document.getElementById(v.field).classList.add('invalid');
        document.getElementById(v.field).focus();
        setProbeStatus('err', v.msg);
      }}
    }});
    document.getElementById('instModal').addEventListener('click', function(ev) {{
      if (ev.target === this) closeInstModal();
    }});
    document.addEventListener('keydown', function(ev) {{
      if (ev.key === 'Escape') closeInstModal();
    }});

    var _discoveredCandidates = [];

    function closeHostDiscoverModal() {{
      document.getElementById('hostDiscoverModal').classList.remove('open');
    }}

    function syncDiscoverAttachBtn() {{
      var chks = document.querySelectorAll('.discover-cand-chk:not(:disabled):checked');
      document.getElementById('hostAttachBtn').disabled = (chks.length === 0);
    }}

    async function openHostDiscoverModal(btnOrId, optName) {{
      var haId = '';
      var haName = '';
      if (btnOrId && btnOrId.getAttribute) {{
        haId = btnOrId.getAttribute('data-ha-id') || '';
        haName = btnOrId.getAttribute('data-ha-name') || haId;
      }} else {{
        haId = String(btnOrId || '');
        haName = String(optName || haId);
      }}
      if (!haId) return;
      document.getElementById('fDiscoverHaId').value = haId;
      document.getElementById('hostDiscoverTitle').textContent = 'Поиск инстансов: ' + haName;
      var st = document.getElementById('hostDiscoverStatus');
      var listEl = document.getElementById('hostDiscoverList');
      st.className = 'probe-status info';
      st.style.display = 'block';
      st.textContent = 'Сканирование портов fastprobe...';
      listEl.innerHTML = '';
      _discoveredCandidates = [];
      document.getElementById('hostAttachBtn').disabled = true;
      document.getElementById('hostDiscoverModal').classList.add('open');

      try {{
        var resp = await fetch('/api/v1/ha_hosts/discover', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ ha_id: haId }})
        }});
        var data = await resp.json();
        if (!data || !data.ok) {{
          st.className = 'probe-status err';
          st.textContent = (data && data.error) ? data.error : 'Ошибка сканирования хоста.';
          return;
        }}
        var portsStr = (data.ports_checked || []).join(', ');
        _discoveredCandidates = data.found || [];
        if (!_discoveredCandidates.length) {{
          st.className = 'probe-status err';
          st.textContent = 'На хосте ' + (data.host_base || '') + ' не найдено ни одного инстанса (порты: ' + portsStr + ').';
          return;
        }}
        st.className = 'probe-status ok';
        st.textContent = 'Найдено инстансов: ' + _discoveredCandidates.length + ' (порты: ' + portsStr + ')';

        _discoveredCandidates.forEach(function(c, idx) {{
          var row = document.createElement('label');
          row.style.cssText = 'display:flex;align-items:flex-start;gap:10px;padding:10px;border:1px solid #d8dee4;border-radius:8px;background:#fafbfc;cursor:pointer;';
          var chk = document.createElement('input');
          chk.type = 'checkbox';
          chk.className = 'discover-cand-chk';
          chk.value = String(idx);
          chk.style.marginTop = '3px';
          if (c.already_added) {{
            chk.disabled = true;
            chk.checked = false;
          }} else {{
            chk.checked = true;
          }}
          chk.onchange = syncDiscoverAttachBtn;

          var info = document.createElement('div');
          info.style.flex = '1';
          var title = document.createElement('div');
          title.style.fontWeight = '600';
          var isRec = (c.appliance_type === 'recuperator' || c.service_type === 'ventilation');
          var typeLbl = isRec ? 'Prana' : 'Smart-IC';
          title.textContent = (c.display_name || c.instance_name || typeLbl) + ' · ' + typeLbl + ' :' + (c.port || '');
          if (c.version) title.textContent += ' · v' + c.version;
          if (c.already_added) {{
            var badge = document.createElement('span');
            badge.className = 'badge muted';
            badge.style.marginLeft = '8px';
            badge.textContent = 'Уже добавлен (' + (c.existing_instance_id || '') + ')';
            title.appendChild(badge);
          }}

          var meta = document.createElement('div');
          meta.className = 'sub-meta';
          var mParts = [c.internal_url || ''];
          if (c.suggested_external_url) mParts.push('браузер: ' + c.suggested_external_url);
          if (c.instance_uuid) mParts.push('UUID: ' + c.instance_uuid.slice(0, 8) + '...');
          meta.textContent = mParts.join(' · ');

          info.appendChild(title);
          info.appendChild(meta);
          row.appendChild(chk);
          row.appendChild(info);
          listEl.appendChild(row);
        }});
        syncDiscoverAttachBtn();
      }} catch (err) {{
        st.className = 'probe-status err';
        st.textContent = 'Ошибка запроса сканирования: ' + err;
      }}
    }}

    document.getElementById('hostDiscoverForm').addEventListener('submit', function(ev) {{
      var chks = document.querySelectorAll('.discover-cand-chk:not(:disabled):checked');
      var picked = [];
      chks.forEach(function(ch) {{
        var idx = Number(ch.value);
        if (_discoveredCandidates[idx]) picked.push(_discoveredCandidates[idx]);
      }});
      if (!picked.length) {{
        ev.preventDefault();
        return;
      }}
      document.getElementById('fSelectedCandidatesJson').value = JSON.stringify(picked);
    }});

    var _netscanCandidates = [];
    var _netscanTargetCidr = '';
    function renderHaCandidatesList(listEl, candidates, chkClass, onToggle) {{
      listEl.innerHTML = '';
      candidates.forEach(function(c, idx) {{
        var row = document.createElement('label');
        row.style.cssText = 'display:flex;align-items:flex-start;gap:10px;padding:10px;border:1px solid #d8dee4;border-radius:8px;background:' + (c.already_added ? '#f6f8fa' : '#fafbfc') + ';cursor:' + (c.already_added ? 'default' : 'pointer') + ';';
        var chk = document.createElement('input');
        chk.type = 'checkbox';
        chk.className = chkClass;
        chk.value = String(idx);
        chk.style.marginTop = '3px';
        if (c.already_added) {{
          chk.disabled = true;
          chk.checked = false;
        }} else {{
          chk.checked = true;
        }}
        chk.onchange = onToggle;
        var info = document.createElement('div');
        info.style.flex = '1';
        var title = document.createElement('div');
        title.style.fontWeight = '600';
        title.textContent = (c.name || c.ip) + ' (' + (c.ha_url || '') + ')';
        if (c.already_added) {{
          var badge = document.createElement('span');
          badge.className = 'badge on';
          badge.style.marginLeft = '8px';
          badge.textContent = 'Уже добавлен (' + (c.existing_ha_id || '') + ')';
          title.appendChild(badge);
        }}
        var meta = document.createElement('div');
        meta.className = 'sub-meta';
        meta.textContent = 'Внутр.: ' + (c.internal_host || '') + ' · Браузер: ' + (c.browser_url || '');
        info.appendChild(title);
        info.appendChild(meta);
        row.appendChild(chk);
        row.appendChild(info);
        listEl.appendChild(row);
      }});
    }}
    function syncHaHostScanAttachBtn() {{
      var chks = document.querySelectorAll('.ha-scan-cand-chk:not(:disabled):checked');
      document.getElementById('haHostScanAttachBtn').disabled = (chks.length === 0);
    }}
    async function runHaHostModalScan() {{
      var st = document.getElementById('haHostScanStatus');
      var listEl = document.getElementById('haHostScanList');
      var formEl = document.getElementById('haHostScanForm');
      var btn = document.getElementById('haHostScanBtn');
      var portVal = Number(document.getElementById('fHaScanPort').value || 8123);
      _haHostScanCandidates = [];
      listEl.innerHTML = '';
      formEl.style.display = 'none';
      document.getElementById('haHostScanAttachBtn').disabled = true;
      btn.disabled = true;
      st.className = 'probe-status info';
      st.textContent = 'Сканирование активных сетей на наличие Home Assistant...';
      try {{
        var resp = await fetch('/api/v1/hosts/netscan', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ ha_port: portVal }})
        }});
        var data = await resp.json();
        if (!data || !data.ok) {{
          st.className = 'probe-status err';
          st.textContent = (data && data.error) ? data.error : 'Ошибка сканирования.';
          return;
        }}
        _haHostScanCandidates = data.found || [];
        if (!_haHostScanCandidates.length) {{
          st.className = 'probe-status err';
          st.textContent = 'Home Assistant не найден (проверено IP: ' + (data.ips_checked || 0) + ').';
          return;
        }}
        st.className = 'probe-status ok';
        st.textContent = 'Найдено HA-хостов: ' + _haHostScanCandidates.length + ' (проверено IP: ' + (data.ips_checked || 0) + ')';
        renderHaCandidatesList(listEl, _haHostScanCandidates, 'ha-scan-cand-chk', syncHaHostScanAttachBtn);
        formEl.style.display = 'block';
        syncHaHostScanAttachBtn();
      }} catch (err) {{
        st.className = 'probe-status err';
        st.textContent = 'Ошибка запроса сканирования: ' + err;
      }} finally {{
        btn.disabled = false;
      }}
    }}
    document.getElementById('haHostScanForm').addEventListener('submit', function(ev) {{
      var chks = document.querySelectorAll('.ha-scan-cand-chk:not(:disabled):checked');
      var picked = [];
      chks.forEach(function(ch) {{
        var idx = Number(ch.value);
        if (_haHostScanCandidates[idx]) picked.push(_haHostScanCandidates[idx]);
      }});
      if (!picked.length) {{
        ev.preventDefault();
        return;
      }}
      document.getElementById('fHaScanSelectedJson').value = JSON.stringify(picked);
    }});

    function openNetscanModal(btnOrCidr) {{
      var cidrVal = '';
      if (typeof btnOrCidr === 'string') {{
        cidrVal = btnOrCidr;
      }} else if (btnOrCidr && btnOrCidr.getAttribute) {{
        cidrVal = btnOrCidr.getAttribute('data-cidr') || '';
      }}
      _netscanTargetCidr = cidrVal;
      document.getElementById('netscanTargetLabel').textContent = cidrVal || 'все активные';
      _netscanCandidates = [];
      document.getElementById('netscanList').innerHTML = '';
      document.getElementById('netscanAttachBtn').disabled = true;
      var st = document.getElementById('netscanStatus');
      st.className = 'probe-status';
      st.textContent = '';
      document.getElementById('netscanModal').classList.add('open');
      if (cidrVal) {{
        runHaNetscan();
      }}
    }}
    function closeNetscanModal() {{
      document.getElementById('netscanModal').classList.remove('open');
    }}
    function syncNetscanAttachBtn() {{
      var chks = document.querySelectorAll('.netscan-cand-chk:not(:disabled):checked');
      document.getElementById('netscanAttachBtn').disabled = (chks.length === 0);
    }}
    async function runHaNetscan() {{
      var st = document.getElementById('netscanStatus');
      var listEl = document.getElementById('netscanList');
      var btn = document.getElementById('netscanRunBtn');
      var portVal = Number(document.getElementById('fNetscanPort').value || 8123);
      _netscanCandidates = [];
      listEl.innerHTML = '';
      document.getElementById('netscanAttachBtn').disabled = true;
      btn.disabled = true;
      st.className = 'probe-status info';
      st.textContent = 'Сканирование подсети ' + (_netscanTargetCidr || '') + ' на наличие Home Assistant...';
      try {{
        var bodyObj = {{ ha_port: portVal }};
        if (_netscanTargetCidr) bodyObj.cidrs = [_netscanTargetCidr];
        var resp = await fetch('/api/v1/hosts/netscan', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify(bodyObj)
        }});
        var data = await resp.json();
        if (!data || !data.ok) {{
          st.className = 'probe-status err';
          st.textContent = (data && data.error) ? data.error : 'Ошибка Netscan.';
          return;
        }}
        _netscanCandidates = data.found || [];
        if (!_netscanCandidates.length) {{
          st.className = 'probe-status err';
          st.textContent = 'Home Assistant не найден (проверено IP: ' + (data.ips_checked || 0) + ').';
          return;
        }}
        st.className = 'probe-status ok';
        st.textContent = 'Найдено HA-хостов: ' + _netscanCandidates.length + ' (проверено IP: ' + (data.ips_checked || 0) + ')';
        renderHaCandidatesList(listEl, _netscanCandidates, 'netscan-cand-chk', syncNetscanAttachBtn);
        syncNetscanAttachBtn();
      }} catch (err) {{
        st.className = 'probe-status err';
        st.textContent = 'Ошибка запроса Netscan: ' + err;
      }} finally {{
        btn.disabled = false;
      }}
    }}
    document.getElementById('netscanForm').addEventListener('submit', function(ev) {{
      var chks = document.querySelectorAll('.netscan-cand-chk:not(:disabled):checked');
      var picked = [];
      chks.forEach(function(ch) {{
        var idx = Number(ch.value);
        if (_netscanCandidates[idx]) picked.push(_netscanCandidates[idx]);
      }});
      if (!picked.length) {{
        ev.preventDefault();
        return;
      }}
      document.getElementById('fSelectedHaHostsJson').value = JSON.stringify(picked);
    }});

    var _initEdit = {init_edit_json};
    if (_initEdit && _initEdit.instance_id) {{
      openInstModal(_initEdit);
    }}
    var _initDiscoverHaId = {json.dumps(str(discover_ha_id or ""), ensure_ascii=False)};
    if (_initDiscoverHaId) {{
      openHostDiscoverModal(_initDiscoverHaId, _initDiscoverHaId);
    }}
  </script>
</body>
</html>
"""
# BUILD_END: bld-20261230T1025Z-c3d4e5f6 | src/web_ui.py | logs/telemetry download buttons and revoked key reload
