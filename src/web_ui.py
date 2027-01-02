# FILE_BUILD: bld-20270102T1026Z-6f1c3a9e | src/web_ui.py
import html
import json
import urllib.parse
from datetime import datetime, timezone
from typing import Any

from config import APP_VERSION, TZ
from poller import resolve_instance_browser_url
from storage import SuperadminStore
from ui_assets import DASHBOARD_CSS, render_dashboard_script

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
_ICON_OPEN = '<svg viewBox="0 0 16 16" width="14" height="14" fill="currentColor" aria-hidden="true"><path d="M9.5 2a.75.75 0 0 0 0 1.5h2.19L6.97 8.22a.75.75 0 1 0 1.06 1.06l4.72-4.72V6.75a.75.75 0 0 0 1.5 0V2.75A.75.75 0 0 0 13.5 2h-4ZM3.75 3.5A1.75 1.75 0 0 0 2 5.25v7A1.75 1.75 0 0 0 3.75 14h7a1.75 1.75 0 0 0 1.75-1.75V9a.75.75 0 0 0-1.5 0v3.25a.25.25 0 0 1-.25.25h-7a.25.25 0 0 1-.25-.25v-7a.25.25 0 0 1 .25-.25H7a.75.75 0 0 0 0-1.5H3.75Z"/></svg>'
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


def _ha_badge(ha_ok: Any, online: Any, ha_error: str = "", ha_target: str = "") -> str:
    if not online or ha_ok is None:
        return '<span class="badge muted">—</span>'
    if ha_ok:
        return '<span class="badge on">Подключён</span>'
    err_s = str(ha_error or "").strip()
    tgt_s = str(ha_target or "").strip()
    tip = f"{err_s} ({tgt_s})" if (err_s and tgt_s) else (err_s or tgt_s)
    title_attr = f' title="{html.escape(tip, quote=True)}"' if tip else ""
    reason_html = f'<div class="sub-reason err">{html.escape(err_s)}</div>' if err_s else ""
    return f'<span class="badge err"{title_attr}>Нет связи</span>{reason_html}'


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
        "ha_error": str(inst.get("ha_error") or ""),
        "ha_target": str(inst.get("ha_target") or ""),
        "online": bool(inst.get("online")),
        "ha_id": str(inst.get("ha_id") or ""),
        "instance_uuid": str(inst.get("instance_uuid") or ""),
        "host_id": str(inst.get("host_id") or ""),
        "runtime_mode": str(inst.get("runtime_mode") or ""),
        "trusted_kid": str(inst.get("trusted_kid") or ""),
        "listen_ports": str(inst.get("listen_ports") or ""),
    }


def _filter_and_sort_instances(
    instances: list[dict[str, Any]],
    ha_hosts_by_id: dict[str, dict[str, Any]],
    filter_ha_id: str,
    filter_service_type: str,
    filter_auth: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str, str, str]:
    def _inst_sort_key(item: dict[str, Any]) -> tuple[int, str, str, str]:
        hid = str(item.get("ha_id") or "").strip()
        hobj = ha_hosts_by_id.get(hid)
        hname = str((hobj.get("name") if hobj else "") or hid).strip().lower()
        eff = str(item.get("effective_name") or item.get("instance_id") or "").strip().lower()
        iid_s = str(item.get("instance_id") or "").strip().lower()
        return (0 if hid else 1, hname, eff, iid_s)

    sorted_instances = sorted(instances, key=_inst_sort_key)
    clean_ha = str(filter_ha_id or "").strip()
    clean_type = str(filter_service_type or "").strip().lower()
    if clean_type not in ("ac", "ventilation"):
        clean_type = ""
    clean_auth = str(filter_auth or "").strip().lower()
    if clean_auth not in ("paired", "unpaired"):
        clean_auth = ""

    filtered = list(sorted_instances)
    if clean_ha == "__none__":
        filtered = [i for i in filtered if not str(i.get("ha_id") or "").strip()]
    elif clean_ha:
        filtered = [i for i in filtered if str(i.get("ha_id") or "").strip() == clean_ha]
    if clean_type:
        filtered = [
            i for i in filtered
            if str(i.get("effective_type") or i.get("service_type") or "ac").strip().lower() == clean_type
        ]
    if clean_auth == "paired":
        filtered = [i for i in filtered if str(i.get("trusted_kid") or "").strip()]
    elif clean_auth == "unpaired":
        filtered = [i for i in filtered if not str(i.get("trusted_kid") or "").strip()]
    return sorted_instances, filtered, clean_ha, clean_type, clean_auth


def _render_instance_row(inst: dict[str, Any], ha_hosts_by_id: dict[str, dict[str, Any]]) -> str:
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
    handoff_attr = f' data-instance-id="{html.escape(iid, quote=True)}" onclick="return openInstanceHandoff(this, event);"' if trusted_kid else ""
    details_href = f"/?tab=details&instance_id={urllib.parse.quote(iid)}"
    name_cell = (
        f'<div class="inst-title"><a href="{html.escape(details_href, quote=True)}">{html.escape(eff_name)}</a>{pair_badge}</div>'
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
        f'<div class="row-actions-stack">'
        f'<div class="row-actions row-actions-top">'
        f'<a class="btn sm icon-btn" href="{html.escape(open_href, quote=True)}" target="_blank" rel="noopener"{handoff_attr} title="Открыть интерфейс" aria-label="Открыть интерфейс">{_ICON_OPEN}</a>'
        f'<button type="button" class="btn sm icon-btn" onclick="openInstModal(this)" data-inst="{html.escape(edit_payload, quote=True)}" title="Редактировать" aria-label="Редактировать">{_ICON_EDIT}</button>'
        f'<form method="post" action="/action" style="margin:0;" onsubmit="return confirm({html.escape(del_confirm, quote=True)});">'
        f'<input type="hidden" name="action" value="delete_instance">'
        f'<input type="hidden" name="instance_id" value="{html.escape(iid, quote=True)}">'
        f'<button type="submit" class="btn sm icon-btn danger-ghost" title="Удалить" aria-label="Удалить">{_ICON_DELETE}</button>'
        f"</form>"
        f"</div>"
        f'<div class="row-actions row-actions-bottom">'
        f'<form method="post" action="/action" style="margin:0;">'
        f'<input type="hidden" name="action" value="poll_one">'
        f'<input type="hidden" name="instance_id" value="{html.escape(iid, quote=True)}">'
        f'<button type="submit" class="btn sm icon-btn" title="Опросить" aria-label="Опросить">{_ICON_POLL}</button>'
        f"</form>"
        f"{dl_btns}"
        f"</div>"
        f"</div>"
    )

    inst_ha_id = str(inst.get("ha_id") or "").strip()
    if host_obj:
        host_cell = f'<a class="badge neutral" style="text-decoration:none;" href="/?tab=main&ha_id={html.escape(urllib.parse.quote(inst_ha_id), quote=True)}" title="Фильтр по хосту">{html.escape(str(host_obj.get("name") or inst_ha_id))}</a>'
    elif inst_ha_id:
        host_cell = f'<span class="badge muted">{html.escape(inst_ha_id)}</span>'
    else:
        host_cell = '<span class="badge muted">Без хоста</span>'

    return (
        f"<tr>"
        f"<td>{name_cell}</td>"
        f"<td>{host_cell}</td>"
        f"<td>{_type_badge(str(inst.get('effective_type') or 'ac'), str(inst.get('appliance_type') or ''))}</td>"
        f"<td>{_mode_badge(inst.get('sandbox'), online)}</td>"
        f"<td>{_ha_badge(inst.get('ha_ok'), online, str(inst.get('ha_error') or ''), str(inst.get('ha_target') or ''))}</td>"
        f"<td>{_health_badge(inst.get('health_state'), str(inst.get('health_reason') or ''))}</td>"
        f'<td class="mono">{html.escape(_fmt_ts(inst.get("polled_at")))}</td>'
        f"<td>{actions_cell}</td>"
        f"</tr>"
    )


def _render_clone_section(
    instances: list[dict[str, Any]],
    sorted_instances: list[dict[str, Any]],
    ha_hosts_by_id: dict[str, dict[str, Any]],
    clone_preview: dict[str, Any] | None,
    clone_src: str,
    clone_tgt: str,
    history: list[dict[str, Any]],
) -> str:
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
        f'{html.escape(_fmt_inst_host(i, str(i["instance_id"])))} · {"Рек." if i["effective_type"] == "ventilation" else "Конд."}'
        f"</option>"
        for i in sorted_instances
    )
    tgt_opts = "".join(
        f'<option value="{html.escape(str(i["instance_id"]), quote=True)}" {"selected" if i["instance_id"] == clone_tgt else ""}>'
        f'{html.escape(_fmt_inst_host(i, str(i["instance_id"])))} · {"Рек." if i["effective_type"] == "ventilation" else "Конд."}'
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

    return f"""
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


def _render_main_tab(
    instances: list[dict[str, Any]],
    filtered_instances: list[dict[str, Any]],
    sorted_instances: list[dict[str, Any]],
    ha_hosts: list[dict[str, Any]],
    ha_hosts_by_id: dict[str, dict[str, Any]],
    inst_count_by_ha: dict[str, int],
    has_unassigned_inst: bool,
    *,
    clean_filter_ha: str,
    clean_filter_type: str,
    clean_filter_auth: str,
    poll_sec: int,
    clone_preview: dict[str, Any] | None,
    clone_src: str,
    clone_tgt: str,
    history: list[dict[str, Any]],
) -> str:
    if not filtered_instances:
        empty_msg = (
            'По выбранным фильтрам инстансов нет. <a href="/?tab=main">Показать все</a>'
            if (clean_filter_ha or clean_filter_type or clean_filter_auth) and instances
            else "Инстансы не настроены. Нажмите <b>+ Добавить инстанс</b>."
        )
        rows_html = f'<tr><td colspan="8" class="muted" style="text-align:center;padding:24px;">{empty_msg}</td></tr>'
    else:
        rows_html = "".join(_render_instance_row(inst, ha_hosts_by_id) for inst in filtered_instances)

    ha_filter_opts = '<option value="">Все хосты</option>' + "".join(
        f'<option value="{html.escape(str(h["ha_id"]), quote=True)}" {"selected" if clean_filter_ha == str(h["ha_id"]) else ""}>'
        f'{html.escape(str(h.get("name") or h["ha_id"]))} ({inst_count_by_ha.get(str(h["ha_id"]), 0)})'
        f"</option>"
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
    clone_html = _render_clone_section(instances, sorted_instances, ha_hosts_by_id, clone_preview, clone_src, clone_tgt, history)
    return f"""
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
    {clone_html}
    """


def _render_hosts_tab(ha_hosts: list[dict[str, Any]], inst_count_by_ha: dict[str, int]) -> str:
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
            "Хосты не добавлены. Нажмите <b>+ Добавить хост</b>."
            "</td></tr>"
        )
    return f"""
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


def _render_settings_tab(probe_ports_str: str, active_key: dict[str, Any], cidrs: list[dict[str, Any]]) -> str:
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
    return f"""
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


def _render_modals(ha_host_opts: str, probe_ports_str: str, active_cidrs_str: str) -> str:
    return f"""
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

  <div id="healthResultModal" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="healthModalTitle">
    <div class="modal-box" style="max-width:500px;">
      <div class="card-head" style="margin-bottom:10px;">
        <h3 id="healthModalTitle">Результаты проверки health</h3>
        <button type="button" class="btn sm" onclick="closeHealthResultModal(false)">✕</button>
      </div>
      <div id="healthModalBody" class="sub-meta">Выполняется проверка...</div>
      <div class="inline-row" style="justify-content:flex-end;margin-top:14px;">
        <button type="button" class="btn primary" onclick="closeHealthResultModal(true)">Закрыть и обновить</button>
      </div>
    </div>
  </div>
"""



def _render_details_tab(
    sorted_instances: list[dict[str, Any]],
    ha_hosts_by_id: dict[str, dict[str, Any]],
    selected_instance_id: str,
) -> tuple[str, dict[str, Any] | None]:
    if not sorted_instances:
        return """
        <div class="card">
          <div class="card-head"><h3>Подробно об инстансе</h3></div>
          <div class="sub-meta" style="padding:16px 0;">Инстансы пока не добавлены.</div>
        </div>
        """, None

    sel_inst = next((i for i in sorted_instances if str(i.get("instance_id") or "") == selected_instance_id), None)
    if sel_inst is None:
        sel_inst = sorted_instances[0]
    iid = str(sel_inst.get("instance_id") or "")
    eff_name = str(sel_inst.get("effective_name") or iid).strip()
    trusted_kid = str(sel_inst.get("trusted_kid") or "").strip()
    eff_type = str(sel_inst.get("effective_type") or "ac")
    online = bool(sel_inst.get("online"))
    int_url = str(sel_inst.get("internal_url") or "")
    ext_url = str(sel_inst.get("external_url") or int_url)
    open_href = f"/handoff?instance_id={urllib.parse.quote(iid)}" if trusted_kid else ext_url
    handoff_attr = f' data-instance-id="{html.escape(iid, quote=True)}" onclick="return openInstanceHandoff(this, event);"' if trusted_kid else ""
    pair_onclick = f"openPairModal({html.escape(json.dumps(iid, ensure_ascii=False), quote=True)}, {html.escape(json.dumps(eff_name, ensure_ascii=False), quote=True)})"

    sel_opts = "".join(
        f'<option value="{html.escape(str(i["instance_id"]), quote=True)}" {"selected" if str(i["instance_id"]) == iid else ""}>'
        f'{html.escape(str(i.get("effective_name") or i["instance_id"]))} ({html.escape(str(i["instance_id"]))})'
        f"</option>"
        for i in sorted_instances
    )

    inst_ha_id = str(sel_inst.get("ha_id") or "").strip()
    ha_obj = ha_hosts_by_id.get(inst_ha_id) if inst_ha_id else None
    ha_label = str((ha_obj or {}).get("name") or inst_ha_id or "Без хоста")
    ver = str(sel_inst.get("version") or "—")
    up_s = _fmt_uptime(sel_inst.get("uptime_sec")) if online else "—"
    polled_s = _fmt_ts(sel_inst.get("polled_at")) or "—"
    bind_badge = (
        f'<span class="badge on">Авторизован ({html.escape(trusted_kid)})</span>'
        if trusted_kid
        else '<span class="badge neutral">Не авторизован</span>'
    )
    pair_btn_label = "Перепривязать" if trusted_kid else "Привязать"

    iid_js = html.escape(json.dumps(iid, ensure_ascii=False), quote=True)
    stype_js = html.escape(json.dumps(eff_type, ensure_ascii=False), quote=True)
    disabled_attr = "" if trusted_kid else " disabled"

    unpaired_banner = (
        ""
        if trusted_kid
        else (
            '<div class="alert warn" style="margin-top:10px;margin-bottom:0;">'
            'Инстанс не привязан доверенным ключом — загрузка телеметрии, журнала и комнат недоступна. '
            f'<button type="button" class="btn sm primary" style="margin-left:8px;" onclick="{pair_onclick}">Привязать</button>'
            "</div>"
        )
    )

    acc_init = (
        '<div id="detailsRoomsAccordion"><div class="sub-meta">Загрузка комнат и устройств...</div></div>'
        if trusted_kid
        else '<div id="detailsRoomsAccordion"><div class="sub-meta">Доступно после привязки инстанса доверенным ключом.</div></div>'
    )
    logs_init = (
        '<div id="detailsLogsBox"><div class="sub-meta">Загрузка журнала...</div></div>'
        if trusted_kid
        else '<div id="detailsLogsBox"><div class="sub-meta">Доступно после привязки инстанса доверенным ключом.</div></div>'
    )

    init_details = {"iid": iid, "service_type": eff_type} if trusted_kid else None

    body_html = f"""
    <div class="card">
      <div class="card-head">
        <div class="inline-row">
          <h3 style="margin-right:4px;">Инстанс:</h3>
          <select id="detailsInstSelect" onchange="onDetailsInstanceChange(this)">{sel_opts}</select>
        </div>
        <div class="inline-row">
          <a class="btn sm" href="{html.escape(open_href, quote=True)}" target="_blank" rel="noopener"{handoff_attr}>{_ICON_OPEN} Открыть интерфейс</a>
          <button type="button" class="btn sm" onclick="{pair_onclick}">{pair_btn_label}</button>
        </div>
      </div>

      <div class="details-grid">
        <div class="details-kv"><span class="details-k">Название / ID</span><span class="details-v">{html.escape(eff_name)} (<code>{html.escape(iid)}</code>)</span></div>
        <div class="details-kv"><span class="details-k">Тип / Режим</span><span class="details-v">{_type_badge(eff_type, str(sel_inst.get('appliance_type') or ''))} {_mode_badge(sel_inst.get('sandbox'), online)}</span></div>
        <div class="details-kv"><span class="details-k">Привязка Ed25519</span><span class="details-v">{bind_badge}</span></div>
        <div class="details-kv"><span class="details-k">Версия / Аптайм</span><span class="details-v">{html.escape(ver)} · {html.escape(up_s)}</span></div>
        <div class="details-kv"><span class="details-k">Хост HA</span><span class="details-v">{html.escape(ha_label)}</span></div>
        <div class="details-kv"><span class="details-k">Статус HA / Здоровье</span><span class="details-v">{_ha_badge(sel_inst.get('ha_ok'), online, str(sel_inst.get('ha_error') or ''), str(sel_inst.get('ha_target') or ''))} {_health_badge(sel_inst.get('health_state'), str(sel_inst.get('health_reason') or ''))}</span></div>
        <div class="details-kv"><span class="details-k">Internal URL</span><span class="details-v mono">{html.escape(int_url)}</span></div>
        <div class="details-kv"><span class="details-k">Последний опрос</span><span class="details-v mono">{html.escape(polled_s)}</span></div>
        <div class="details-kv" id="detailsWeatherKv" style="display:none;"><span class="details-k">Погода</span><span class="details-v" id="detailsWeatherVal">—</span></div>
      </div>

      <div class="inline-row" style="margin-top:12px;padding-top:10px;border-top:1px solid #eaeef2;">
        <button type="button" class="btn sm"{disabled_attr} onclick="downloadInstFile('telemetry', {iid_js})">{_ICON_TELEMETRY} Загрузить телеметрию</button>
        <button type="button" class="btn sm"{disabled_attr} onclick="downloadInstFile('logs', {iid_js})">{_ICON_LOGS} Загрузить журнал</button>
        <button type="button" class="btn sm" onclick="checkInstanceHealth({iid_js})">{_ICON_POLL} Проверить health</button>
        <button type="button" class="btn sm primary"{disabled_attr} onclick="loadDetailsData({iid_js}, {stype_js})">Обновить</button>
      </div>
      {unpaired_banner}
    </div>

    <div class="card">
      <div class="card-head"><h3>Комнаты и пары</h3></div>
      {acc_init}
    </div>

    <div class="card">
      <div class="card-head">
        <h3>Журнал событий</h3>
        <div class="log-filter-bar">
          <label class="sub-meta" for="fLogDateFrom">С:</label>
          <input type="date" id="fLogDateFrom" onchange="reloadDetailsLogs({iid_js})">
          <label class="sub-meta" for="fLogDateTo">По:</label>
          <input type="date" id="fLogDateTo" onchange="renderFilteredDetailsLogs()">
          <label class="sub-meta" for="fLogSeverity">Уровень:</label>
          <select id="fLogSeverity" onchange="reloadDetailsLogs({iid_js})">
            <option value="warning" selected>Предупреждения (warning+)</option>
            <option value="error">Только ошибки (error)</option>
            <option value="all">Все (вкл. info)</option>
          </select>
          <label class="sub-meta" for="fLogScope">Объект:</label>
          <select id="fLogScope" onchange="renderFilteredDetailsLogs()">
            <option value="system" selected>System</option>
            <option value="device">User device</option>
            <option value="all">Все</option>
          </select>
        </div>
      </div>
      {logs_init}
    </div>
    """
    return body_html, init_details


def _render_page_shell(
    *,
    active_tab: str,
    host_address: str,
    poll_sec: int,
    flash_html: str,
    tab_body_html: str,
    modals_html: str,
    script_js: str,
    details_iid: str = "",
) -> str:
    host_badge = f' <span class="ver" title="Адрес суперадминки">{html.escape(host_address)}</span>' if host_address else ""
    if active_tab == "hosts":
        poll_btn_html = (
            '<form method="post" action="/action" style="margin:0;">'
            '<input type="hidden" name="action" value="poll_hosts">'
            '<input type="hidden" name="tab" value="hosts">'
            '<button type="submit" class="btn sm primary" title="Опросить инстансы на HA-хостах">Опросить сейчас</button>'
            '</form>'
        )
    elif active_tab == "details":
        if details_iid:
            poll_btn_html = (
                '<form method="post" action="/action" style="margin:0;">'
                '<input type="hidden" name="action" value="poll_one">'
                '<input type="hidden" name="tab" value="details">'
                f'<input type="hidden" name="instance_id" value="{html.escape(details_iid, quote=True)}">'
                '<button type="submit" class="btn sm primary" title="Опросить выбранный инстанс">Опросить сейчас</button>'
                '</form>'
            )
        else:
            poll_btn_html = '<button type="button" class="btn sm primary" disabled>Опросить сейчас</button>'
    elif active_tab in ("settings", "system"):
        poll_btn_html = '<button type="button" class="btn sm primary" disabled title="Недоступно на вкладке настроек">Опросить сейчас</button>'
    else:
        poll_btn_html = (
            '<form method="post" action="/action" style="margin:0;">'
            '<input type="hidden" name="action" value="poll_all">'
            '<input type="hidden" name="tab" value="main">'
            '<button type="submit" class="btn sm primary" title="Опросить все инстансы">Опросить сейчас</button>'
            '</form>'
        )
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Climate Superadmin</title>
<style>
{DASHBOARD_CSS}
</style>
</head>
<body>
  <div class="wrap">
    <header>
      <div class="inline-row" style="gap:8px;">
        <div class="brand">Climate Superadmin <span class="ver">v{html.escape(APP_VERSION)}</span>{host_badge}</div>
        <nav class="inline-row" style="gap:5px;">
          <a class="btn sm {"primary" if active_tab == "hosts" else ""}" href="/?tab=hosts">Хосты</a>
          <a class="btn sm {"primary" if active_tab == "main" else ""}" href="/?tab=main">Инстансы</a>
          <a class="btn sm {"primary" if active_tab == "details" else ""}" href="/?tab=details">Подробно</a>
          <a class="btn sm {"primary" if active_tab in ("settings", "system") else ""}" href="/?tab=settings">Настройки</a>
        </nav>
      </div>
      <div class="inline-row" style="gap:6px;">
        <form method="post" action="/action" class="inline-row" style="margin:0;gap:6px;">
          <input type="hidden" name="action" value="save_poll_interval">
          <input type="hidden" name="tab" value="{html.escape(active_tab, quote=True)}">
          <label class="sub-meta" for="poll_sec">Опрос:</label>
          <input id="poll_sec" type="number" name="poll_interval_sec" min="15" max="86400" value="{poll_sec}" style="width:66px;padding:4px 7px;font-size:12px;">
          <button type="submit" class="btn sm">Сохранить</button>
        </form>
        {poll_btn_html}
      </div>
    </header>

    {flash_html}
    {tab_body_html}
  </div>
{modals_html}
  <script>
{script_js}
  </script>
</body>
</html>
"""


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
    details_instance_id: str = "",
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

    sorted_instances, filtered_instances, clean_ha, clean_type, clean_auth = _filter_and_sort_instances(
        instances, ha_hosts_by_id, filter_ha_id, filter_service_type, filter_auth
    )

    init_details_obj = None
    active_details_iid = ""
    if active_tab in ("settings", "system"):
        tab_body_html = _render_settings_tab(probe_ports_str, active_key, cidrs)
    elif active_tab == "hosts":
        tab_body_html = _render_hosts_tab(ha_hosts, inst_count_by_ha)
    elif active_tab == "details":
        tab_body_html, init_details_obj = _render_details_tab(sorted_instances, ha_hosts_by_id, details_instance_id)
        if init_details_obj:
            active_details_iid = str(init_details_obj.get("iid") or "")
        elif sorted_instances:
            sel_i = next((i for i in sorted_instances if str(i.get("instance_id") or "") == details_instance_id), sorted_instances[0])
            active_details_iid = str(sel_i.get("instance_id") or "")
    else:
        tab_body_html = _render_main_tab(
            instances,
            filtered_instances,
            sorted_instances,
            ha_hosts,
            ha_hosts_by_id,
            inst_count_by_ha,
            has_unassigned_inst,
            clean_filter_ha=clean_ha,
            clean_filter_type=clean_type,
            clean_filter_auth=clean_auth,
            poll_sec=poll_sec,
            clone_preview=clone_preview,
            clone_src=clone_src,
            clone_tgt=clone_tgt,
            history=history,
        )

    ha_host_opts = (
        "".join(
            f'<option value="{html.escape(str(h["ha_id"]), quote=True)}">{html.escape(str(h.get("name") or h["ha_id"]))} ({html.escape(str(h.get("internal_host") or h.get("ha_url") or ""))})</option>'
            for h in ha_hosts
        )
        if ha_hosts
        else '<option value="">Сначала добавьте хост</option>'
    )
    active_cidrs = [c for c in cidrs if c.get("enabled")]
    active_cidrs_str = ", ".join(str(c["cidr"]) for c in active_cidrs) if active_cidrs else "нет активных сетей (включите в Настройках)"

    init_edit_json = json.dumps(_inst_to_modal_dict(edit_inst), ensure_ascii=False) if edit_inst else "null"
    discover_ha_json = json.dumps(str(discover_ha_id or ""), ensure_ascii=False)
    init_details_json = json.dumps(init_details_obj, ensure_ascii=False) if init_details_obj else "null"

    return _render_page_shell(
        active_tab=active_tab,
        host_address=host_address,
        poll_sec=poll_sec,
        flash_html=flash_html,
        tab_body_html=tab_body_html,
        modals_html=_render_modals(ha_host_opts, probe_ports_str, active_cidrs_str),
        script_js=render_dashboard_script(init_edit_json, discover_ha_json, init_details_json),
        details_iid=active_details_iid,
    )
# BUILD_END: bld-20270102T1026Z-6f1c3a9e | src/web_ui.py | add weather field and log date range inputs on details tab
