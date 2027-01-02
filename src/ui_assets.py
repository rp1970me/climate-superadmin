# FILE_BUILD: bld-20270102T1026Z-6f1c3a9e | src/ui_assets.py
DASHBOARD_CSS = r"""  :root {
    --bg: #f4f6f8;
    --card: #ffffff;
    --border: #d8dee4;
    --text: #1f2328;
    --muted: #656d76;
    --primary: #1f6feb;
    --danger: #cf222e;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); font-size: 14px; }
  .wrap { max-width: 1180px; margin: 0 auto; padding: 10px 14px 32px; }
  header { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 12px; }
  .brand { font-size: 16px; font-weight: 700; display: flex; align-items: center; gap: 6px; }
  .ver { font-size: 12px; font-weight: 500; color: var(--muted); background: #eaeef2; padding: 2px 7px; border-radius: 10px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px; margin-bottom: 16px; }
  .card-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px; }
  h2, h3 { margin: 0; font-size: 16px; }
  table { width: 100%; border-collapse: collapse; }
  th, td { text-align: left; padding: 10px 8px; border-bottom: 1px solid #eaeef2; vertical-align: top; }
  th { font-size: 12px; text-transform: uppercase; letter-spacing: 0.03em; color: var(--muted); font-weight: 600; }
  .inst-title a { font-weight: 600; color: var(--primary); text-decoration: none; }
  .inst-title a:hover { text-decoration: underline; }
  .sub-meta { font-size: 12px; color: var(--muted); margin-top: 2px; }
  .sub-reason { font-size: 12px; color: #9a6700; margin-top: 4px; max-width: 240px; }
  .sub-reason.err { color: #a40e26; }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; white-space: nowrap; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 12px; font-weight: 600; white-space: nowrap; }
  .badge.on { background: #dafbe1; color: #116329; }
  .badge.warn { background: #fff8c5; color: #9a6700; }
  .badge.err { background: #ffebe9; color: #a40e26; }
  .badge.info { background: #ddf4ff; color: #0969da; }
  .badge.neutral { background: #eaeef2; color: #24292f; }
  .badge.muted { background: #f6f8fa; color: var(--muted); }
  .btn { display: inline-flex; align-items: center; justify-content: center; gap: 5px; padding: 6px 12px; border-radius: 6px; border: 1px solid var(--border); background: #f6f8fa; color: var(--text); font-size: 13px; font-weight: 500; cursor: pointer; text-decoration: none; }
  .btn:hover { background: #eaeef2; }
  .btn.sm { padding: 4px 8px; font-size: 12px; }
  .btn.icon-btn { width: 30px; height: 28px; padding: 0; color: #24292f; }
  .btn.icon-btn.danger-ghost { color: var(--danger); }
  .btn.icon-btn.danger-ghost:hover { background: #ffebe9; border-color: #ffcecb; }
  .btn.primary { background: var(--primary); border-color: var(--primary); color: #fff; }
  .btn.primary:hover { filter: brightness(0.95); }
  .btn.danger { background: var(--danger); border-color: var(--danger); color: #fff; }
  .inline-row { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
  .row-actions-stack { display: flex; flex-direction: column; gap: 4px; align-items: flex-start; }
  .row-actions { display: flex; flex-wrap: nowrap; gap: 5px; align-items: center; }
  input[type="text"], input[type="number"], select { padding: 6px 9px; border: 1px solid var(--border); border-radius: 6px; font-size: 13px; background: #fff; color: var(--text); }
  input.readonly-port { background: #f6f8fa; color: var(--muted); cursor: not-allowed; }
  .alert { padding: 10px 14px; border-radius: 8px; margin-bottom: 14px; font-size: 13px; border: 1px solid transparent; }
  .alert.ok { background: #dafbe1; border-color: #aceebb; color: #116329; }
  .alert.warn { background: #fff8c5; border-color: #d4a72c; color: #6f4f00; }
  .alert.err { background: #ffebe9; border-color: #ffcecb; color: #a40e26; }
  .preview-box { margin-top: 12px; padding: 12px; background: #fff8c5; border: 1px solid #d4a72c; border-radius: 8px; }
  .hist-item { font-size: 12px; margin-bottom: 6px; }
  .field label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 4px; }
  .field input:not([type="checkbox"]), .field select { width: 100%; }
  .field input.invalid { border-color: var(--danger); box-shadow: 0 0 0 2px rgba(207, 34, 46, 0.12); }
  .modal-backdrop { position: fixed; inset: 0; background: rgba(15, 23, 42, 0.45); display: none; align-items: center; justify-content: center; padding: 16px; z-index: 1000; }
  .modal-backdrop.open { display: flex; }
  .modal-box { background: var(--card); border: 1px solid var(--border); border-radius: 12px; width: 100%; max-width: 580px; padding: 18px; box-shadow: 0 18px 40px rgba(0,0,0,0.18); max-height: 92vh; overflow-y: auto; }
  .probe-box { background: #f6f8fa; border: 1px solid var(--border); border-radius: 8px; padding: 12px; margin-bottom: 12px; }
  .host-port-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 10px; align-items: end; }
  .port-auto-wrap { display: flex; align-items: center; gap: 8px; flex-wrap: nowrap; }
  .port-auto-wrap input[type="number"] { width: 92px; flex: 0 0 92px; }
  .auto-chk { display: inline-flex; align-items: center; gap: 5px; font-size: 13px; color: var(--text); cursor: pointer; white-space: nowrap; user-select: none; margin: 0; }
  .auto-chk input[type="checkbox"] { width: auto; flex: 0 0 auto; margin: 0; }
  .probe-status { font-size: 12px; margin-top: 8px; padding: 7px 10px; border-radius: 6px; display: none; }
  .probe-status.ok { display: block; background: #dafbe1; color: #116329; }
  .probe-status.err { display: block; background: #ffebe9; color: #a40e26; }
  .probe-status.info { display: block; background: #ddf4ff; color: #0969da; }
  .cand-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
  .info-box { border: 1px solid #eaeef2; border-radius: 8px; padding: 10px 12px; background: #fafbfc; margin-bottom: 12px; display: none; }
  .info-box.visible { display: block; }
  .info-title { font-size: 12px; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; margin-bottom: 8px; }
  .info-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px 12px; font-size: 12px; }
  .info-item span.k { color: var(--muted); }
  .info-item span.v { font-weight: 600; color: var(--text); }
  .override-group { display: flex; flex-direction: column; gap: 8px; margin-bottom: 12px; }
  .override-chk { display: flex; align-items: center; gap: 7px; font-size: 13px; cursor: pointer; user-select: none; }
  .override-input-wrap { padding-left: 22px; display: none; }
  .override-input-wrap.open { display: block; }
  .details-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 8px 14px; font-size: 13px; }
  .details-kv { display: flex; flex-direction: column; gap: 1px; }
  .details-k { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }
  .details-v { font-weight: 600; color: var(--text); word-break: break-word; }
  .room-acc { border-bottom: 1px solid #eaeef2; }
  .room-acc:last-child { border-bottom: 0; }
  .room-acc > summary { padding: 10px 4px; cursor: pointer; font-weight: 700; font-size: 15.5px; color: var(--text); display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; list-style: none; }
  .room-title-wrap { display: inline-flex; align-items: center; gap: 7px; }
  .log-filter-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
  .log-filter-bar input[type="date"], .log-filter-bar select { padding: 4px 7px; font-size: 12px; }
  .room-acc > summary::-webkit-details-marker { display: none; }
  .room-acc > summary:hover { background: #fafbfc; }
  .room-acc-body { padding: 4px 0 10px 14px; display: flex; flex-direction: column; gap: 4px; }
  .pair-acc { border-top: 1px solid #f0f2f5; padding: 6px 0; }
  .pair-acc:first-child { border-top: 0; }
  .pair-acc > summary { cursor: pointer; list-style: none; display: flex; flex-direction: column; gap: 4px; padding: 4px 2px; }
  .pair-acc > summary::-webkit-details-marker { display: none; }
  .pair-acc > summary:hover { background: #fafbfc; }
  .pair-acc-head { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; font-size: 13px; }
  .pair-acc-meta { font-size: 12px; color: var(--muted); }
  .pair-comp-list { padding: 6px 0 2px 14px; display: flex; flex-direction: column; gap: 3px; font-size: 12px; color: var(--muted); }
  .pair-log-pop { display: none; margin: 4px 0 2px 14px; padding: 6px 10px; border-left: 3px solid #d4a72c; background: #fffdf2; font-size: 12px; }
  .pair-log-pop.err { border-left-color: #cf222e; background: #fff5f5; }
  .pair-log-pop.open { display: block; }
  .sensor-row { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px; padding: 6px 2px; border-top: 1px solid #f0f2f5; font-size: 12.5px; }
  .log-warn-list { display: flex; flex-direction: column; max-height: 300px; overflow-y: auto; }
  .log-warn-row { font-size: 12px; padding: 6px 2px; border-top: 1px solid #f0f2f5; }
  .log-warn-row:first-child { border-top: 0; }
  @media (max-width: 820px) {
    table, thead, tbody, th, td, tr { display: block; }
    thead { display: none; }
    tr { border-bottom: 2px solid #eaeef2; padding: 8px 0; }
    td { border: none; padding: 4px 0; }
    .host-port-row { grid-template-columns: 1fr; }
    .info-grid { grid-template-columns: 1fr; }
  }"""

_DASHBOARD_JS_TMPL = r"""
    function escHtml(s) {
      return String(s == null ? '' : s)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }

    function onDetailsInstanceChange(sel) {
      if (!sel || !sel.value) return;
      window.location.href = '/?tab=details&instance_id=' + encodeURIComponent(sel.value);
    }

    var _healthModalReload = false;
    function closeHealthResultModal(reloadAfter) {
      var m = document.getElementById('healthResultModal');
      if (m) m.classList.remove('open');
      if (reloadAfter && _healthModalReload) {
        window.location.reload();
      }
    }

    async function checkInstanceHealth(iid) {
      if (!iid || !window.fetch) return;
      var modal = document.getElementById('healthResultModal');
      var body = document.getElementById('healthModalBody');
      _healthModalReload = false;
      if (body) body.innerHTML = '<div class="sub-meta">Выполняется опрос /health и логов инстанса...</div>';
      if (modal) modal.classList.add('open');
      try {
        var resp = await fetch('/api/v1/instances/' + encodeURIComponent(iid) + '/poll', { method: 'POST' });
        var data = await resp.json();
        if (!resp.ok || !data || !data.ok || !data.snapshot) {
          if (body) body.innerHTML = '<div class="alert err" style="margin:0;">' + escHtml((data && data.error) || ('HTTP ' + resp.status)) + '</div>';
          return;
        }
        _healthModalReload = true;
        var s = data.snapshot;
        var onlineBadge = s.online ? '<span class="badge on">Онлайн</span>' : '<span class="badge err">Офлайн</span>';
        var haTxt = s.ha_ok === true ? '<span class="badge on">Подключён</span>' : (s.ha_ok === false ? '<span class="badge err">Нет связи</span>' : '<span class="badge neutral">Не настроен</span>');
        var hCls = s.health_state === 'healthy' ? 'on' : (s.health_state === 'warn' ? 'warn' : 'err');
        var rows = [
          '<div><b>Связь:</b> ' + onlineBadge + ' (HTTP ' + escHtml(s.http_status || '—') + ')</div>',
          '<div><b>Версия:</b> ' + escHtml(s.version || '—') + (s.sandbox ? ' <span class="badge warn">Песочница</span>' : '') + '</div>',
          '<div><b>Home Assistant:</b> ' + haTxt + (s.ha_target ? (' <code>' + escHtml(s.ha_target) + '</code>') : '') + '</div>',
          (s.ha_error ? ('<div style="color:#a40e26;"><b>Ошибка HA:</b> ' + escHtml(s.ha_error) + '</div>') : ''),
          '<div><b>Состояние здоровья:</b> <span class="badge ' + hCls + '">' + escHtml(s.health_state || '—') + '</span></div>',
          (s.health_reason ? ('<div><b>Причина:</b> ' + escHtml(s.health_reason) + '</div>') : ''),
          (s.error_text ? ('<div style="color:#a40e26;"><b>Ошибка:</b> ' + escHtml(s.error_text) + '</div>') : ''),
          '<div class="sub-meta" style="margin-top:4px;">Проверено: ' + escHtml(String(s.polled_at || '').replace('T', ' ').slice(0, 19)) + '</div>'
        ];
        if (body) body.innerHTML = '<div style="display:flex;flex-direction:column;gap:6px;font-size:13px;color:var(--text);">' + rows.join('') + '</div>';
      } catch (err) {
        if (body) body.innerHTML = '<div class="alert err" style="margin:0;">Ошибка проверки: ' + escHtml(err && err.message ? err.message : err) + '</div>';
      }
    }

    function togglePairLogPop(btn, ev) {
      if (ev) {
        ev.preventDefault();
        ev.stopPropagation();
      }
      var popId = btn && btn.getAttribute ? btn.getAttribute('data-pop-id') : '';
      var pop = popId ? document.getElementById(popId) : null;
      if (!pop) return;
      pop.classList.toggle('open');
    }

    var _FSM_LABELS = {
      IDLE_OFF: 'Ожидание (выключен)',
      ACTIVE_ON: 'Работает (включён)',
      ACTIVE_HOLD_ON: 'Работает (пауза после включения)',
      HOLD_OFF: 'Пауза (после выключения)',
      CUTOFF_HOLD_OFF: 'Аварийная отсечка (пауза)',
      OUT_OF_WINDOW: 'Вне расписания',
      VACATION: 'Режим «Отпуск»'
    };

    function _fmtRoomRuleWindow(rule) {
      if (!rule) return '24/7';
      var ws = String(rule.window_start || '').trim();
      var we = String(rule.window_end || '').trim();
      if (rule.manual_run && we) return 'вручную до ' + we;
      if (ws && we) return ws + '–' + we;
      return '24/7';
    }

    function _renderPairBadges(p, isVent) {
      var badges = [];
      var st = (p.state && typeof p.state === 'object') ? p.state : {};
      var isOn = p.assumed_is_on != null ? !!p.assumed_is_on : (st.is_on != null ? !!st.is_on : !!p.is_on);
      badges.push(isOn ? '<span class="badge on">ВКЛ</span>' : '<span class="badge neutral">ВЫКЛ</span>');
      var rule = p.rule || {};
      if (isVent) {
        var autoC = rule.auto_co2 != null ? !!rule.auto_co2 : (p.auto_co2 != null ? !!p.auto_co2 : true);
        badges.push(autoC ? '<span class="badge on">Авто CO₂: ВКЛ</span>' : '<span class="badge warn">Авто CO₂: ВЫКЛ</span>');
      } else {
        var autoE = rule.auto_enabled != null ? !!rule.auto_enabled : true;
        badges.push(autoE ? '<span class="badge on">Авто: ВКЛ</span>' : '<span class="badge warn">Авто: ВЫКЛ</span>');
      }
      var vac = !!p.vacation_mode;
      badges.push(vac ? '<span class="badge warn">Отпуск: ВКЛ</span>' : '<span class="badge muted">Отпуск</span>');
      if (isVent) {
        if (p.mini_heater != null ? !!p.mini_heater : !!st.mini_heater) {
          badges.push('<span class="badge warn">Догрев</span>');
        }
        if (p.defrost != null ? !!p.defrost : !!st.defrost) {
          badges.push('<span class="badge info">Разморозка</span>');
        }
      } else {
        var cs = String(p.cal_season || '').toLowerCase();
        if (cs === 'winter') badges.push('<span class="badge on">Сезон: Зима</span>');
        else if (cs === 'summer') badges.push('<span class="badge on">Сезон: Лето</span>');
        else badges.push('<span class="badge muted">Сезон: не задан</span>');
      }
      if (p.override_label) {
        badges.push('<span class="badge warn">' + escHtml(p.override_label) + '</span>');
      }
      return badges;
    }

    function _renderPairLogBadgeAndPop(p, idx) {
      var lh = p.log_health;
      if (!lh || (lh.status !== 'warn' && lh.status !== 'error') || !lh.event) {
        return { badge: '', pop: '' };
      }
      var isErr = lh.status === 'error';
      var bCls = isErr ? 'err' : 'warn';
      var bLbl = isErr ? 'Лог: Ошибки' : 'Лог: Предупреждения';
      var popId = 'pairLogPop_' + idx + '_' + escHtml(String(p.device_id || p.id || idx).replace(/[^a-zA-Z0-9_-]/g, '_'));
      var ev = lh.event || {};
      var det = ev.data || ev.details || null;
      var detHtml = det ? ('<div>Детали: <code>' + escHtml(JSON.stringify(det)) + '</code></div>') : '';
      var badge = '<button type="button" class="badge ' + bCls + '" style="border:0;cursor:pointer;" data-pop-id="' + popId + '" onclick="togglePairLogPop(this, event)">' + bLbl + ' &#9662;</button>';
      var pop = '<div id="' + popId + '" class="pair-log-pop' + (isErr ? ' err' : '') + '">' +
        '<div><b>' + escHtml(String(ev.level || lh.status).toUpperCase()) + '</b> · ' + escHtml(String(ev.ts || '').replace('T', ' ').slice(0, 19)) + ' · <code>' + escHtml(ev.event || 'log') + '</code></div>' +
        detHtml + '</div>';
      return { badge: badge, pop: pop };
    }

    function _renderPairComponentsHtml(p, isVent) {
      var c = p.components || {};
      var em = p.entity_mapping || {};
      var lines = [];
      if (isVent) {
        var sup = c.supply_fan || em.supply_fan || '';
        var ext = c.extract_fan || em.extract_fan || '';
        var co2 = c.co2_sensor || em.co2_sensor || '';
        var tS = c.temperature_sensor || em.temperature_sensor || '';
        var hS = c.humidity_sensor || em.humidity_sensor || '';
        lines.push('<div><b>Приток:</b> ' + (sup ? '<code>' + escHtml(sup) + '</code>' : '—') + ' · <b>Вытяжка:</b> ' + (ext ? '<code>' + escHtml(ext) + '</code>' : '—') + '</div>');
        lines.push('<div><b>Датчик CO₂:</b> ' + (co2 ? '<code>' + escHtml(co2) + '</code>' : '—') +
          (tS ? (' · <b>Датчик T:</b> <code>' + escHtml(tS) + '</code>') : '') +
          (hS ? (' · <b>Влажность:</b> <code>' + escHtml(hS) + '</code>') : '') + '</div>');
        var optSw = [];
        if (c.heater_switch || em.heater_switch) optSw.push('догрев: <code>' + escHtml(c.heater_switch || em.heater_switch) + '</code>');
        if (c.winter_switch || em.winter_switch) optSw.push('зима: <code>' + escHtml(c.winter_switch || em.winter_switch) + '</code>');
        if (c.defrost_switch || em.defrost_switch) optSw.push('разморозка: <code>' + escHtml(c.defrost_switch || em.defrost_switch) + '</code>');
        if (c.bound_switch || em.bound_switch) optSw.push('связка: <code>' + escHtml(c.bound_switch || em.bound_switch) + '</code>');
        if (optSw.length) lines.push('<div><b>Переключатели:</b> ' + optSw.join(' · ') + '</div>');
      } else {
        var rName = c.remote_name || c.remote_alias || p.remote_alias || '—';
        var rEnt = c.remote_entity || em.remote_entity || '';
        var acName = c.ac_name || c.ac_alias || p.ac_alias || '—';
        var acVend = c.ir_vendor || p.ir_vendor || '';
        var tSens = c.temperature_sensor || em.temperature_sensor || '';
        var hSens = c.humidity_sensor || em.humidity_sensor || '';
        lines.push('<div><b>Пульт:</b> ' + escHtml(rName) + (rEnt ? (' (<code>' + escHtml(rEnt) + '</code>)') : '') + '</div>');
        lines.push('<div><b>Кондиционер:</b> ' + escHtml(acName) + (acVend ? (' (' + escHtml(acVend) + ')') : '') + '</div>');
        lines.push('<div><b>Датчик T:</b> ' + (tSens ? '<code>' + escHtml(tSens) + '</code>' : '—') + ' · <b>Влажность:</b> ' + (hSens ? '<code>' + escHtml(hSens) + '</code>' : '—') + '</div>');
      }
      return '<div class="pair-comp-list">' + lines.join('') + '</div>';
    }

    function _renderRoomsAccordionHtml(data, serviceType) {
      var pairs = Array.isArray(data && data.rooms) ? data.rooms : [];
      var catalog = Array.isArray(data && data.rooms_catalog) ? data.rooms_catalog : [];
      var sensors = Array.isArray(data && data.room_sensors) ? data.room_sensors : [];

      var byRoom = {};
      var order = [];
      catalog.forEach(function(rm) {
        var al = String(rm.room_alias || '').trim();
        if (!al || byRoom[al]) return;
        byRoom[al] = { meta: rm, pairs: [], sensors: [] };
        order.push(al);
      });
      pairs.forEach(function(p) {
        var al = String(p.room_alias || '').trim();
        if (!byRoom[al]) {
          byRoom[al] = { meta: { room_alias: al, room_name: al ? al : 'Без комнаты' }, pairs: [], sensors: [] };
          order.push(al);
        }
        byRoom[al].pairs.push(p);
      });
      sensors.forEach(function(s) {
        var al = String(s.room_alias || '').trim();
        if (!byRoom[al]) {
          byRoom[al] = { meta: { room_alias: al, room_name: al ? al : 'Без комнаты' }, pairs: [], sensors: [] };
          order.push(al);
        }
        byRoom[al].sensors.push(s);
      });

      if (!order.length) {
        return '<div class="sub-meta">Комнат, пар и датчиков пока нет.</div>';
      }

      order.sort(function(a, b) {
        if (a === '' && b !== '') return 1;
        if (a !== '' && b === '') return -1;
        var na = String((byRoom[a].meta && byRoom[a].meta.room_name) || a);
        var nb = String((byRoom[b].meta && byRoom[b].meta.room_name) || b);
        return na.localeCompare(nb, 'ru');
      });

      var pairCounter = 0;
      return order.map(function(al) {
        var grp = byRoom[al];
        var rname = (grp.meta && grp.meta.room_name) ? grp.meta.room_name : (al || 'Без комнаты');
        var dims = [];
        if (grp.meta && grp.meta.area_m2 != null) dims.push(grp.meta.area_m2 + ' м²');
        if (grp.meta && grp.meta.height_m != null) dims.push('h=' + grp.meta.height_m + ' м');
        var dimStr = dims.length ? (' <span class="sub-meta">(' + escHtml(dims.join(', ')) + ')</span>') : '';
        var roomLogWorst = '';
        grp.pairs.forEach(function(p) {
          var st = p && p.log_health ? String(p.log_health.status || '') : '';
          if (st === 'error') roomLogWorst = 'error';
          else if (st === 'warn' && roomLogWorst !== 'error') roomLogWorst = 'warn';
        });
        var roomLogBadge = '';
        if (roomLogWorst === 'error') roomLogBadge = '<span class="badge err">Лог: Ошибки</span>';
        else if (roomLogWorst === 'warn') roomLogBadge = '<span class="badge warn">Лог: Предупреждения</span>';
        var cntBadges = '<span class="inline-row" style="gap:6px;">' +
          roomLogBadge +
          '<span class="badge info">Пар: ' + grp.pairs.length + '</span>' +
          (grp.sensors.length ? '<span class="badge neutral">Датчиков: ' + grp.sensors.length + '</span>' : '') +
          '</span>';

        var bodyParts = [];
        grp.pairs.forEach(function(p) {
          pairCounter += 1;
          var stObj = (p.state && typeof p.state === 'object') ? p.state : {};
          var lsObj = (p.last_sensor && typeof p.last_sensor === 'object') ? p.last_sensor : {};
          var isVent = (serviceType === 'ventilation' || p.co2_ppm != null || p.speed != null || p.state != null || p.last_sensor != null);
          var pname = p.device_name || p.name || p.device_id || p.id || '—';
          var badges = _renderPairBadges(p, isVent);
          var logUi = _renderPairLogBadgeAndPop(p, pairCounter);
          if (logUi.badge) badges.push(logUi.badge);

          var metrics = [];
          if (isVent) {
            var co2Val = (p.co2_ppm != null) ? p.co2_ppm : lsObj.co2_ppm;
            var tVal = (p.temperature != null) ? p.temperature : lsObj.temperature;
            var hVal = (p.humidity != null) ? p.humidity : lsObj.humidity;
            var spVal = p.speed || stObj.speed || '';
            if (co2Val != null) metrics.push('CO₂: <b>' + Math.round(Number(co2Val)) + ' ppm</b>');
            if (tVal != null) metrics.push('T: <b>' + Number(tVal).toFixed(1) + ' °C</b>');
            if (hVal != null) metrics.push('Вл.: ' + Math.round(Number(hVal)) + '%');
            if (spVal) metrics.push('Скорость: <code>' + escHtml(spVal) + '</code>');
            var lh = p.lookahead_state || {};
            if (lh.last_target_speed) metrics.push('Цель: <code>' + escHtml(lh.last_target_speed) + '</code>');
          } else {
            if (p.temperature_c != null) metrics.push('T: <b>' + Number(p.temperature_c).toFixed(1) + ' °C</b>');
            if (p.humidity_pct != null) metrics.push('Вл.: ' + Math.round(Number(p.humidity_pct)) + '%');
            if (p.target_temp_c != null) metrics.push('Уставка: <b>' + Number(p.target_temp_c).toFixed(1) + ' °C</b>');
            var cs = p.control_state || {};
            if (cs.fsm_state) metrics.push('Контур: <b>' + escHtml(_FSM_LABELS[cs.fsm_state] || cs.fsm_state) + '</b>');
          }
          metrics.push('Окно: ' + escHtml(_fmtRoomRuleWindow(p.rule)));

          bodyParts.push(
            '<details class="pair-acc">' +
              '<summary>' +
                '<div class="pair-acc-head"><strong>' + escHtml(pname) + '</strong> ' + badges.join(' ') + '</div>' +
                '<div class="pair-acc-meta">' + metrics.join(' · ') + '</div>' +
              '</summary>' +
              _renderPairComponentsHtml(p, isVent) +
            '</details>' +
            logUi.pop
          );
        });

        grp.sensors.forEach(function(s) {
          var sname = s.ha_name || s.entity_id || s.sensor_id || '—';
          var valStr = '—';
          if (s.last_value_num != null) {
            valStr = Number(s.last_value_num).toFixed(1).replace(/\.0$/, '') + (s.unit ? (' ' + s.unit) : '');
          } else if (s.last_value_text) {
            valStr = String(s.last_value_text);
          }
          var stBadge = s.enabled ? '<span class="badge neutral">' + escHtml(s.type_label || s.sensor_type || 'датчик') + '</span>' : '<span class="badge muted">выкл</span>';
          bodyParts.push(
            '<div class="sensor-row">' +
            '<div>' + stBadge + ' <span>' + escHtml(sname) + '</span> <code style="font-size:11px;">' + escHtml(s.entity_id || '') + '</code></div>' +
            '<div class="sub-meta"><b>' + escHtml(valStr) + '</b>' + (s.last_status ? (' · ' + escHtml(s.last_status)) : '') + '</div>' +
            '</div>'
          );
        });

        if (!bodyParts.length) {
          bodyParts.push('<div class="sub-meta">В этой комнате нет привязанных пар и датчиков.</div>');
        }

        var roomIco = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" style="flex:0 0 auto;" aria-hidden="true"><polygon points="12,3 3,7.5 3,16.5 12,12" fill="#e6f2ff"/><polygon points="12,3 21,7.5 21,16.5 12,12" fill="#ffffff"/><polygon points="12,12 21,16.5 12,21 3,16.5" fill="#bfe0ff"/><polygon points="5.2,9.2 9.2,7.2 9.2,11.2 5.2,13.2" fill="#99ccff" stroke="#1f6feb" stroke-width="1.2" stroke-linejoin="round"/><polygon points="14.5,8.2 18.8,10.3 18.8,15.4 14.5,13.3" fill="#99ccff" stroke="#1f6feb" stroke-width="1.2" stroke-linejoin="round"/><polygon points="12,3 21,7.5 21,16.5 12,21 3,16.5 3,7.5" stroke="#1f6feb" stroke-width="1.6" stroke-linejoin="round"/></svg>';
        return '<details class="room-acc">' +
          '<summary><span class="room-title-wrap">&#9656; ' + roomIco + '<span>' + escHtml(rname) + dimStr + '</span></span>' + cntBadges + '</summary>' +
          '<div class="room-acc-body">' + bodyParts.join('') + '</div>' +
          '</details>';
      }).join('');
    }

    function _isScopedLogItem(e) {
      if (!e || typeof e !== 'object') return false;
      var sub = e.data || e.details;
      if (sub && typeof sub === 'object') {
        if (String(sub.device_id || '').trim() || String(sub.room_alias || '').trim()) return true;
      }
      return false;
    }

    var _detailsLogsEntries = [];
    var _detailsLogsIid = '';

    function _localDateIso(d) {
      var dt = d || new Date();
      var y = dt.getFullYear();
      var m = String(dt.getMonth() + 1).padStart(2, '0');
      var day = String(dt.getDate()).padStart(2, '0');
      return y + '-' + m + '-' + day;
    }

    function _entryLocalDateIso(tsStr) {
      var s = String(tsStr || '').trim();
      if (!s) return '';
      var dt = new Date(s);
      if (isNaN(dt.getTime())) return s.slice(0, 10);
      return _localDateIso(dt);
    }

    function renderFilteredDetailsLogs() {
      var logsBox = document.getElementById('detailsLogsBox');
      if (!logsBox) return;
      var fromEl = document.getElementById('fLogDateFrom');
      var toEl = document.getElementById('fLogDateTo');
      var sevEl = document.getElementById('fLogSeverity');
      var scopeEl = document.getElementById('fLogScope');
      var fromVal = fromEl ? String(fromEl.value || '').trim() : '';
      var toVal = toEl ? String(toEl.value || '').trim() : '';
      var sevVal = sevEl ? String(sevEl.value || 'warning').trim() : 'warning';
      var scopeVal = scopeEl ? String(scopeEl.value || 'system').trim() : 'system';

      var filtered = _detailsLogsEntries.filter(function(e) {
        if (!e || typeof e !== 'object') return false;
        var dStr = _entryLocalDateIso(e.ts);
        if (fromVal && dStr && dStr < fromVal) return false;
        if (toVal && dStr && dStr > toVal) return false;
        var lvl = String(e.level || 'info').toLowerCase();
        var isErr = (lvl === 'error' || lvl === 'err' || lvl === 'critical' || lvl === 'fatal');
        var isWarn = (lvl === 'warn' || lvl === 'warning');
        if (sevVal === 'error' && !isErr) return false;
        if (sevVal === 'warning' && !(isErr || isWarn)) return false;
        var scoped = _isScopedLogItem(e);
        if (scopeVal === 'system' && scoped) return false;
        if (scopeVal === 'device' && !scoped) return false;
        return true;
      });

      if (!filtered.length) {
        logsBox.innerHTML = '<div class="sub-meta">Записей журнала по выбранным фильтрам не найдено.</div>';
        return;
      }
      logsBox.innerHTML = '<div class="log-warn-list">' + filtered.slice(-50).reverse().map(function(e) {
        var lvl = String(e.level || 'info').toLowerCase();
        var bCls = (lvl === 'error' || lvl === 'err' || lvl === 'critical' || lvl === 'fatal') ? 'err' : ((lvl === 'warn' || lvl === 'warning') ? 'warn' : 'info');
        var det = '';
        if (e.data && typeof e.data === 'object') det = JSON.stringify(e.data);
        else if (e.details && typeof e.details === 'object') det = JSON.stringify(e.details);
        return '<div class="log-warn-row"><span class="badge ' + bCls + '">' + escHtml(lvl.toUpperCase()) + '</span> ' +
          '<span class="mono">' + escHtml(String(e.ts || '').replace('T', ' ').slice(0, 19)) + '</span> ' +
          '<code>' + escHtml(e.event || '') + '</code>' +
          (det ? (' <span class="sub-meta">' + escHtml(det.slice(0, 180)) + '</span>') : '') +
          '</div>';
      }).join('') + '</div>';
    }

    async function reloadDetailsLogs(iid) {
      var targetIid = iid || _detailsLogsIid;
      var logsBox = document.getElementById('detailsLogsBox');
      if (!targetIid || !window.fetch) return Promise.resolve();
      _detailsLogsIid = targetIid;
      if (logsBox) logsBox.innerHTML = '<div class="sub-meta">Загрузка журнала...</div>';
      var todayStr = _localDateIso(new Date());
      var fromEl = document.getElementById('fLogDateFrom');
      var toEl = document.getElementById('fLogDateTo');
      if (fromEl && !fromEl.value) fromEl.value = todayStr;
      if (toEl && !toEl.value) toEl.value = todayStr;
      var sevEl = document.getElementById('fLogSeverity');
      var sevVal = sevEl ? String(sevEl.value || 'warning').trim() : 'warning';
      var qs = ['tail=500'];
      if (sevVal === 'error') qs.push('level=error');
      else if (sevVal === 'warning') qs.push('level=warn,error');
      if (fromEl && fromEl.value) {
        var dParts = fromEl.value.split('-');
        if (dParts.length === 3) {
          var prevD = new Date(Date.UTC(Number(dParts[0]), Number(dParts[1]) - 1, Number(dParts[2]) - 1));
          qs.push('since=' + encodeURIComponent(prevD.toISOString().slice(0, 10) + 'T00:00:00Z'));
        }
      }
      try {
        var lResp = await fetch('/api/v1/instances/' + encodeURIComponent(targetIid) + '/logs?' + qs.join('&'));
        var lData = await lResp.json();
        if (!logsBox) return;
        if (lResp.ok && lData && lData.ok) {
          _detailsLogsEntries = Array.isArray(lData.entries) ? lData.entries : [];
          renderFilteredDetailsLogs();
        } else {
          logsBox.innerHTML = '<div class="alert err" style="margin:0;">' + escHtml((lData && lData.error) || ('HTTP ' + lResp.status)) + '</div>';
        }
      } catch (err) {
        if (logsBox) logsBox.innerHTML = '<div class="alert err" style="margin:0;">Ошибка загрузки журнала: ' + escHtml(err && err.message ? err.message : err) + '</div>';
      }
    }

    async function loadDetailsData(iid, serviceType) {
      var acc = document.getElementById('detailsRoomsAccordion');
      if (!iid || !window.fetch) return;
      _detailsLogsIid = iid;
      var todayStr = _localDateIso(new Date());
      var fromEl = document.getElementById('fLogDateFrom');
      var toEl = document.getElementById('fLogDateTo');
      if (fromEl && !fromEl.value) fromEl.value = todayStr;
      if (toEl && !toEl.value) toEl.value = todayStr;
      if (acc) acc.innerHTML = '<div class="sub-meta">Загрузка комнат и устройств...</div>';

      var roomsPromise = fetch('/api/v1/instances/' + encodeURIComponent(iid) + '/rooms')
        .then(function(rResp) {
          return rResp.json().then(function(rData) {
            var wKv = document.getElementById('detailsWeatherKv');
            var wValEl = document.getElementById('detailsWeatherVal');
            if (wKv && wValEl) {
              var wObj = (rData && rData.weather && typeof rData.weather === 'object') ? rData.weather : null;
              if (rResp.ok && wObj && wObj.source && wObj.source !== 'none') {
                var wParts = [];
                if (wObj.outdoor_temp_c != null) wParts.push('<b>' + Number(wObj.outdoor_temp_c).toFixed(1) + ' °C</b>');
                if (wObj.weather_state) wParts.push(escHtml(wObj.weather_state));
                wParts.push('<span class="sub-meta">(' + escHtml(wObj.entity_id || wObj.source) + ')</span>');
                if (wObj.safety_blocked) wParts.push('<span class="badge err">Блок компрессора</span>');
                wValEl.innerHTML = wParts.join(' ');
                wKv.style.display = '';
              } else {
                wKv.style.display = 'none';
              }
            }
            if (!acc) return;
            if (rResp.ok && rData && rData.ok) {
              acc.innerHTML = _renderRoomsAccordionHtml(rData, serviceType);
            } else {
              acc.innerHTML = '<div class="alert err" style="margin:0;">' + escHtml((rData && rData.error) || ('HTTP ' + rResp.status)) + '</div>';
            }
          });
        })
        .catch(function(err) {
          if (acc) acc.innerHTML = '<div class="alert err" style="margin:0;">Ошибка загрузки комнат: ' + escHtml(err && err.message ? err.message : err) + '</div>';
        });

      await Promise.allSettled([roomsPromise, reloadDetailsLogs(iid)]);
    }

    var _isEditMode = false;
    function showInlineFlash(msg) {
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
    }
    async function openInstanceHandoff(el, ev) {
      var iid = el && el.getAttribute ? (el.getAttribute('data-instance-id') || '') : '';
      if (!iid || !window.fetch) return true;
      if (ev && ev.preventDefault) ev.preventDefault();
      try {
        var resp = await fetch('/api/v1/handoff?instance_id=' + encodeURIComponent(iid));
        var data = await resp.json();
        if (data && data.ok && data.redirect_url) {
          window.open(data.redirect_url, '_blank', 'noopener');
        } else {
          showInlineFlash((data && data.error) || ('Ошибка handoff (HTTP ' + resp.status + ')'));
          if (data && data.revoked) {
            setTimeout(function() { window.location.reload(); }, 1200);
          }
        }
      } catch (err) {
        showInlineFlash('Ошибка перехода в инстанс: ' + (err && err.message ? err.message : err));
      }
      return false;
    }

    async function downloadInstFile(kind, iid) {
      var url = (kind === 'telemetry' ? '/download/telemetry?instance_id=' : '/download/logs?instance_id=') + encodeURIComponent(iid);
      try {
        var resp = await fetch(url);
        if (!resp.ok) {
          var msg = 'Ошибка скачивания (HTTP ' + resp.status + ')';
          var revoked = false;
          try {
            var j = await resp.json();
            if (j && j.error) msg = j.error;
            if (j && j.revoked) revoked = true;
          } catch (e) {}
          showInlineFlash(msg);
          if (revoked) {
            setTimeout(function() { window.location.reload(); }, 1200);
          }
          return;
        }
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
        setTimeout(function() {
          URL.revokeObjectURL(objUrl);
          if (a.parentNode) a.parentNode.removeChild(a);
        }, 1000);
      } catch (e) {
        showInlineFlash('Ошибка сети при скачивании файла.');
      }
    }
    function applyInstFilters() {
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
    }
    var _haHostScanCandidates = [];
    function openHaHostModal(btn) {
      var data = null;
      if (btn && btn.getAttribute) {
        try { data = JSON.parse(btn.getAttribute('data-host') || 'null'); } catch (e) { data = null; }
      }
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
    }
    function closeHaHostModal() {
      document.getElementById('haHostModal').classList.remove('open');
    }
    function openPairModal(iid, name) {
      document.getElementById('fPairInstId').value = iid || '';
      document.getElementById('pairModalTitle').textContent = 'Привязать контроллер: ' + (name || iid || '');
      document.getElementById('fPairCode').value = '';
      document.getElementById('pairModal').classList.add('open');
    }
    function closePairModal() {
      document.getElementById('pairModal').classList.remove('open');
    }

    function splitHostPort(rawUrl) {
      var s = String(rawUrl || '').trim().replace(/\/+$/, '');
      if (!s) return { host: '', port: '' };
      var hasScheme = s.indexOf('://') !== -1;
      try {
        var u = new URL(hasScheme ? s : ('http://' + s));
        var h = hasScheme ? (u.protocol + '//' + u.hostname) : u.hostname;
        return { host: h, port: u.port || '' };
      } catch (e) {
        return { host: s, port: '' };
      }
    }

    function clearFieldErrors() {
      document.getElementById('fHaId').classList.remove('invalid');
      document.getElementById('fPort').classList.remove('invalid');
    }

    function validateHostAndPortJs(haIdVal, portVal, autoPort) {
      var hid = String(haIdVal || '').trim();
      var p = String(portVal || '').trim();
      if (!hid) return { ok: false, field: 'fHaId', msg: 'Выберите хост (или сначала создайте его).' };
      if (p) {
        if (!/^\d+$/.test(p) || Number(p) < 1 || Number(p) > 65535) {
          return { ok: false, field: 'fPort', msg: 'Порт должен быть целым числом от 1 до 65535.' };
        }
      } else if (!autoPort) {
        return { ok: false, field: 'fPort', msg: 'Укажите порт (1–65535) или включите галку «Авто».' };
      }
      return { ok: true };
    }

    function syncAutoPortUi() {
      var autoChk = document.getElementById('fAutoPort');
      var portEl = document.getElementById('fPort');
      portEl.readOnly = !!autoChk.checked;
      portEl.classList.toggle('readonly-port', !!autoChk.checked);
      if (autoChk.checked) {
        portEl.placeholder = 'Авто';
      } else {
        portEl.placeholder = '8098';
      }
    }

    function syncOverridesUi() {
      var useUrl = document.getElementById('fUseBrowserUrl').checked;
      var useName = document.getElementById('fUseDisplayName').checked;
      document.getElementById('wrapBrowserUrl').classList.toggle('open', useUrl);
      document.getElementById('wrapDisplayName').classList.toggle('open', useName);
      if (!useUrl) document.getElementById('fExternalUrl').value = '';
      if (!useName) document.getElementById('fDisplayName').value = '';
    }

    function setProbeStatus(cls, text, candidates) {
      var el = document.getElementById('probeStatus');
      el.className = 'probe-status' + (cls ? ' ' + cls : '');
      el.innerHTML = '';
      if (text) {
        var span = document.createElement('div');
        span.textContent = text;
        el.appendChild(span);
      }
      if (candidates && candidates.length > 1) {
        var row = document.createElement('div');
        row.className = 'cand-row';
        candidates.forEach(function(cand) {
          var b = document.createElement('button');
          b.type = 'button';
          b.className = 'btn sm';
          var label = (cand.appliance_type === 'recuperator' || cand.service_type === 'ventilation') ? 'Prana' : 'Smart-IC';
          b.textContent = label + ' :' + cand.port + (cand.display_name ? (' (' + cand.display_name + ')') : '');
          b.onclick = function() {
            applyProbeCandidate(cand);
            setProbeStatus('ok', 'Выбран: ' + b.textContent);
          };
          row.appendChild(b);
        });
        el.appendChild(row);
      }
    }

    function renderInfoBox(info) {
      var box = document.getElementById('instInfoBox');
      var grid = document.getElementById('instInfoGrid');
      if (!info) {
        box.classList.remove('visible');
        grid.innerHTML = '';
        return;
      }
      var items = [];
      if (info.instance_id) items.push(['ID', info.instance_id]);
      if (info.service_type || info.appliance_type) {
        var isRec = info.appliance_type === 'recuperator' || info.service_type === 'ventilation';
        items.push(['Тип', isRec ? 'Рекуператор (prana)' : 'Кондиционер (smart-ic)']);
      }
      if (info.version) items.push(['Версия', 'v' + info.version]);
      if (info.sandbox === true || info.sandbox === 1) items.push(['Режим', 'Песочница']);
      else if (info.sandbox === false || info.sandbox === 0) items.push(['Режим', 'Боевой']);
      if (info.ha_ok === true || info.ha_ok === 1) items.push(['Home Assistant', 'Подключён']);
      else if (info.ha_ok === false || info.ha_ok === 0) {
        items.push(['Home Assistant', info.ha_error ? ('Нет связи (' + info.ha_error + ')') : 'Нет связи']);
        if (info.ha_target) items.push(['Адрес HA', info.ha_target]);
      }
      if (info.instance_name) items.push(['Имя из /health', info.instance_name]);
      if (info.host_id) items.push(['Host ID', info.host_id]);
      if (info.instance_uuid) items.push(['Instance UUID', info.instance_uuid]);
      if (info.runtime_mode) items.push(['Режим запуска', info.runtime_mode]);
      if (info.listen_ports) items.push(['Порты', info.listen_ports]);

      if (!items.length) {
        box.classList.remove('visible');
        grid.innerHTML = '';
        return;
      }
      grid.innerHTML = '';
      items.forEach(function(pair) {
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
      });
      box.classList.add('visible');
    }

    function applyProbeCandidate(data) {
      if (!data) return;
      if (!_isEditMode && data.suggested_id) {
        document.getElementById('fInstId').value = data.suggested_id;
      }
      if (data.service_type) {
        document.getElementById('fServiceType').value = data.service_type;
      }
      if (data.port) {
        document.getElementById('fPort').value = data.port;
      }
      renderInfoBox({
        instance_id: _isEditMode ? document.getElementById('fInstId').value : (data.suggested_id || ''),
        service_type: data.service_type,
        appliance_type: data.appliance_type,
        version: data.version,
        sandbox: data.sandbox,
        ha_ok: data.ha_ok,
        ha_error: data.ha_error || '',
        ha_target: data.ha_target || '',
        instance_name: data.instance_name || data.display_name || '',
        host_id: data.host_id || '',
        instance_uuid: data.instance_uuid || '',
        listen_ports: data.listen_ports || ''
      });
    }

    function openInstModal(btnOrData) {
      var data = null;
      if (btnOrData && btnOrData.getAttribute) {
        try { data = JSON.parse(btnOrData.getAttribute('data-inst') || 'null'); } catch (e) { data = null; }
      } else if (btnOrData && typeof btnOrData === 'object') {
        data = btnOrData;
      }
      _isEditMode = !!(data && data.instance_id);
      document.getElementById('instModalTitle').textContent = _isEditMode ? ('Редактирование: ' + data.instance_id) : 'Добавить инстанс';
      document.getElementById('fInstId').value = _isEditMode ? data.instance_id : '';
      document.getElementById('fServiceType').value = _isEditMode ? (data.effective_type || data.service_type || 'ac') : '';

      var hp = _isEditMode ? splitHostPort(data.internal_url || '') : { host: '', port: '' };
      var haSel = document.getElementById('fHaId');
      if (_isEditMode && data.ha_id) {
        haSel.value = data.ha_id;
      } else if (haSel.options.length > 0) {
        haSel.selectedIndex = 0;
      }
      document.getElementById('fPort').value = hp.port;
      document.getElementById('fAutoPort').checked = !_isEditMode;
      syncAutoPortUi();

      var extUrl = _isEditMode ? (data.external_url || '') : '';
      document.getElementById('fUseBrowserUrl').checked = !!extUrl;
      document.getElementById('fExternalUrl').value = extUrl;

      var customName = '';
      if (_isEditMode) {
        var dName = String(data.display_name || '').trim();
        var sName = String(data.snap_instance_name || '').trim();
        if (dName && dName !== data.instance_id && dName !== sName) {
          customName = dName;
        }
      }
      document.getElementById('fUseDisplayName').checked = !!customName;
      document.getElementById('fDisplayName').value = customName;
      syncOverridesUi();

      document.getElementById('fEnabled').checked = _isEditMode ? !!data.enabled : true;

      if (_isEditMode) {
        renderInfoBox({
          instance_id: data.instance_id,
          service_type: data.effective_type || data.service_type,
          appliance_type: data.appliance_type,
          version: data.version,
          sandbox: data.online ? data.sandbox : null,
          ha_ok: data.online ? data.ha_ok : null,
          ha_error: data.online ? (data.ha_error || '') : '',
          ha_target: data.online ? (data.ha_target || '') : '',
          instance_name: data.snap_instance_name || data.effective_name || '',
          listen_ports: data.listen_ports || ''
        });
      } else {
        renderInfoBox(null);
      }

      clearFieldErrors();
      setProbeStatus('', '');
      document.getElementById('instModal').classList.add('open');
      setTimeout(function() {
        document.getElementById('fHaId').focus();
      }, 30);
    }

    function closeInstModal() {
      document.getElementById('instModal').classList.remove('open');
    }

    async function probeInstanceUrl() {
      clearFieldErrors();
      var haIdVal = (document.getElementById('fHaId').value || '').trim();
      var portVal = (document.getElementById('fPort').value || '').trim();
      var autoPort = !!document.getElementById('fAutoPort').checked;
      var v = validateHostAndPortJs(haIdVal, portVal, autoPort);
      if (!v.ok) {
        document.getElementById(v.field).classList.add('invalid');
        document.getElementById(v.field).focus();
        setProbeStatus('err', v.msg);
        return;
      }
      var btn = document.getElementById('probeBtn');
      btn.disabled = true;
      setProbeStatus('info', autoPort ? 'Поиск инстанса на портах fastprobe...' : 'Проверка соединения...');
      try {
        var resp = await fetch('/api/v1/instances/probe', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ha_id: haIdVal, port: portVal, auto_port: autoPort })
        });
        var data = await resp.json();
        if (!data || !data.ok) {
          setProbeStatus('err', (data && data.error) ? data.error : 'Инстанс не ответил на /health.');
          return;
        }
        applyProbeCandidate(data);
        if (data.multiple && data.candidates && data.candidates.length > 1) {
          setProbeStatus('ok', 'Найдено несколько контуров на одном хосте — выберите нужный:', data.candidates);
        } else {
          var parts = ['Найден: ' + (data.display_name || data.suggested_id)];
          if (data.port) parts.push('порт ' + data.port);
          if (data.version) parts.push('v' + data.version);
          setProbeStatus('ok', parts.join(' · '));
        }
      } catch (err) {
        setProbeStatus('err', 'Ошибка запроса проверки: ' + err);
      } finally {
        btn.disabled = false;
      }
    }

    document.getElementById('instSaveForm').addEventListener('submit', function(ev) {
      clearFieldErrors();
      var haIdVal = (document.getElementById('fHaId').value || '').trim();
      var portVal = (document.getElementById('fPort').value || '').trim();
      var autoPort = !!document.getElementById('fAutoPort').checked;
      var v = validateHostAndPortJs(haIdVal, portVal, autoPort);
      if (!v.ok) {
        ev.preventDefault();
        document.getElementById(v.field).classList.add('invalid');
        document.getElementById(v.field).focus();
        setProbeStatus('err', v.msg);
      }
    });
    document.getElementById('instModal').addEventListener('click', function(ev) {
      if (ev.target === this) closeInstModal();
    });
    document.addEventListener('keydown', function(ev) {
      if (ev.key === 'Escape') closeInstModal();
    });

    var _discoveredCandidates = [];

    function closeHostDiscoverModal() {
      document.getElementById('hostDiscoverModal').classList.remove('open');
    }

    function syncDiscoverAttachBtn() {
      var chks = document.querySelectorAll('.discover-cand-chk:not(:disabled):checked');
      document.getElementById('hostAttachBtn').disabled = (chks.length === 0);
    }

    async function openHostDiscoverModal(btnOrId, optName) {
      var haId = '';
      var haName = '';
      if (btnOrId && btnOrId.getAttribute) {
        haId = btnOrId.getAttribute('data-ha-id') || '';
        haName = btnOrId.getAttribute('data-ha-name') || haId;
      } else {
        haId = String(btnOrId || '');
        haName = String(optName || haId);
      }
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

      try {
        var resp = await fetch('/api/v1/ha_hosts/discover', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ha_id: haId })
        });
        var data = await resp.json();
        if (!data || !data.ok) {
          st.className = 'probe-status err';
          st.textContent = (data && data.error) ? data.error : 'Ошибка сканирования хоста.';
          return;
        }
        var portsStr = (data.ports_checked || []).join(', ');
        _discoveredCandidates = data.found || [];
        if (!_discoveredCandidates.length) {
          st.className = 'probe-status err';
          st.textContent = 'На хосте ' + (data.host_base || '') + ' не найдено ни одного инстанса (порты: ' + portsStr + ').';
          return;
        }
        st.className = 'probe-status ok';
        st.textContent = 'Найдено инстансов: ' + _discoveredCandidates.length + ' (порты: ' + portsStr + ')';

        _discoveredCandidates.forEach(function(c, idx) {
          var row = document.createElement('label');
          row.style.cssText = 'display:flex;align-items:flex-start;gap:10px;padding:10px;border:1px solid #d8dee4;border-radius:8px;background:#fafbfc;cursor:pointer;';
          var chk = document.createElement('input');
          chk.type = 'checkbox';
          chk.className = 'discover-cand-chk';
          chk.value = String(idx);
          chk.style.marginTop = '3px';
          if (c.already_added) {
            chk.disabled = true;
            chk.checked = false;
          } else {
            chk.checked = true;
          }
          chk.onchange = syncDiscoverAttachBtn;

          var info = document.createElement('div');
          info.style.flex = '1';
          var title = document.createElement('div');
          title.style.fontWeight = '600';
          var isRec = (c.appliance_type === 'recuperator' || c.service_type === 'ventilation');
          var typeLbl = isRec ? 'Prana' : 'Smart-IC';
          title.textContent = (c.display_name || c.instance_name || typeLbl) + ' · ' + typeLbl + ' :' + (c.port || '');
          if (c.version) title.textContent += ' · v' + c.version;
          if (c.already_added) {
            var badge = document.createElement('span');
            badge.className = 'badge muted';
            badge.style.marginLeft = '8px';
            badge.textContent = 'Уже добавлен (' + (c.existing_instance_id || '') + ')';
            title.appendChild(badge);
          }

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
        });
        syncDiscoverAttachBtn();
      } catch (err) {
        st.className = 'probe-status err';
        st.textContent = 'Ошибка запроса сканирования: ' + err;
      }
    }

    document.getElementById('hostDiscoverForm').addEventListener('submit', function(ev) {
      var chks = document.querySelectorAll('.discover-cand-chk:not(:disabled):checked');
      var picked = [];
      chks.forEach(function(ch) {
        var idx = Number(ch.value);
        if (_discoveredCandidates[idx]) picked.push(_discoveredCandidates[idx]);
      });
      if (!picked.length) {
        ev.preventDefault();
        return;
      }
      document.getElementById('fSelectedCandidatesJson').value = JSON.stringify(picked);
    });

    var _netscanCandidates = [];
    var _netscanTargetCidr = '';
    function renderHaCandidatesList(listEl, candidates, chkClass, onToggle) {
      listEl.innerHTML = '';
      candidates.forEach(function(c, idx) {
        var row = document.createElement('label');
        row.style.cssText = 'display:flex;align-items:flex-start;gap:10px;padding:10px;border:1px solid #d8dee4;border-radius:8px;background:' + (c.already_added ? '#f6f8fa' : '#fafbfc') + ';cursor:' + (c.already_added ? 'default' : 'pointer') + ';';
        var chk = document.createElement('input');
        chk.type = 'checkbox';
        chk.className = chkClass;
        chk.value = String(idx);
        chk.style.marginTop = '3px';
        if (c.already_added) {
          chk.disabled = true;
          chk.checked = false;
        } else {
          chk.checked = true;
        }
        chk.onchange = onToggle;
        var info = document.createElement('div');
        info.style.flex = '1';
        var title = document.createElement('div');
        title.style.fontWeight = '600';
        title.textContent = (c.name || c.ip) + ' (' + (c.ha_url || '') + ')';
        if (c.already_added) {
          var badge = document.createElement('span');
          badge.className = 'badge on';
          badge.style.marginLeft = '8px';
          badge.textContent = 'Уже добавлен (' + (c.existing_ha_id || '') + ')';
          title.appendChild(badge);
        }
        var meta = document.createElement('div');
        meta.className = 'sub-meta';
        meta.textContent = 'Внутр.: ' + (c.internal_host || '') + ' · Браузер: ' + (c.browser_url || '');
        info.appendChild(title);
        info.appendChild(meta);
        row.appendChild(chk);
        row.appendChild(info);
        listEl.appendChild(row);
      });
    }
    function syncHaHostScanAttachBtn() {
      var chks = document.querySelectorAll('.ha-scan-cand-chk:not(:disabled):checked');
      document.getElementById('haHostScanAttachBtn').disabled = (chks.length === 0);
    }
    async function runHaHostModalScan() {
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
      try {
        var resp = await fetch('/api/v1/hosts/netscan', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ha_port: portVal })
        });
        var data = await resp.json();
        if (!data || !data.ok) {
          st.className = 'probe-status err';
          st.textContent = (data && data.error) ? data.error : 'Ошибка сканирования.';
          return;
        }
        _haHostScanCandidates = data.found || [];
        if (!_haHostScanCandidates.length) {
          st.className = 'probe-status err';
          st.textContent = 'Home Assistant не найден (проверено IP: ' + (data.ips_checked || 0) + ').';
          return;
        }
        st.className = 'probe-status ok';
        st.textContent = 'Найдено HA-хостов: ' + _haHostScanCandidates.length + ' (проверено IP: ' + (data.ips_checked || 0) + ')';
        renderHaCandidatesList(listEl, _haHostScanCandidates, 'ha-scan-cand-chk', syncHaHostScanAttachBtn);
        formEl.style.display = 'block';
        syncHaHostScanAttachBtn();
      } catch (err) {
        st.className = 'probe-status err';
        st.textContent = 'Ошибка запроса сканирования: ' + err;
      } finally {
        btn.disabled = false;
      }
    }
    document.getElementById('haHostScanForm').addEventListener('submit', function(ev) {
      var chks = document.querySelectorAll('.ha-scan-cand-chk:not(:disabled):checked');
      var picked = [];
      chks.forEach(function(ch) {
        var idx = Number(ch.value);
        if (_haHostScanCandidates[idx]) picked.push(_haHostScanCandidates[idx]);
      });
      if (!picked.length) {
        ev.preventDefault();
        return;
      }
      document.getElementById('fHaScanSelectedJson').value = JSON.stringify(picked);
    });

    function openNetscanModal(btnOrCidr) {
      var cidrVal = '';
      if (typeof btnOrCidr === 'string') {
        cidrVal = btnOrCidr;
      } else if (btnOrCidr && btnOrCidr.getAttribute) {
        cidrVal = btnOrCidr.getAttribute('data-cidr') || '';
      }
      _netscanTargetCidr = cidrVal;
      document.getElementById('netscanTargetLabel').textContent = cidrVal || 'все активные';
      _netscanCandidates = [];
      document.getElementById('netscanList').innerHTML = '';
      document.getElementById('netscanAttachBtn').disabled = true;
      var st = document.getElementById('netscanStatus');
      st.className = 'probe-status';
      st.textContent = '';
      document.getElementById('netscanModal').classList.add('open');
      if (cidrVal) {
        runHaNetscan();
      }
    }
    function closeNetscanModal() {
      document.getElementById('netscanModal').classList.remove('open');
    }
    function syncNetscanAttachBtn() {
      var chks = document.querySelectorAll('.netscan-cand-chk:not(:disabled):checked');
      document.getElementById('netscanAttachBtn').disabled = (chks.length === 0);
    }
    async function runHaNetscan() {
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
      try {
        var bodyObj = { ha_port: portVal };
        if (_netscanTargetCidr) bodyObj.cidrs = [_netscanTargetCidr];
        var resp = await fetch('/api/v1/hosts/netscan', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(bodyObj)
        });
        var data = await resp.json();
        if (!data || !data.ok) {
          st.className = 'probe-status err';
          st.textContent = (data && data.error) ? data.error : 'Ошибка Netscan.';
          return;
        }
        _netscanCandidates = data.found || [];
        if (!_netscanCandidates.length) {
          st.className = 'probe-status err';
          st.textContent = 'Home Assistant не найден (проверено IP: ' + (data.ips_checked || 0) + ').';
          return;
        }
        st.className = 'probe-status ok';
        st.textContent = 'Найдено HA-хостов: ' + _netscanCandidates.length + ' (проверено IP: ' + (data.ips_checked || 0) + ')';
        renderHaCandidatesList(listEl, _netscanCandidates, 'netscan-cand-chk', syncNetscanAttachBtn);
        syncNetscanAttachBtn();
      } catch (err) {
        st.className = 'probe-status err';
        st.textContent = 'Ошибка запроса Netscan: ' + err;
      } finally {
        btn.disabled = false;
      }
    }
    document.getElementById('netscanForm').addEventListener('submit', function(ev) {
      var chks = document.querySelectorAll('.netscan-cand-chk:not(:disabled):checked');
      var picked = [];
      chks.forEach(function(ch) {
        var idx = Number(ch.value);
        if (_netscanCandidates[idx]) picked.push(_netscanCandidates[idx]);
      });
      if (!picked.length) {
        ev.preventDefault();
        return;
      }
      document.getElementById('fSelectedHaHostsJson').value = JSON.stringify(picked);
    });

    var _initEdit = __INIT_EDIT_JSON__;
    if (_initEdit && _initEdit.instance_id) {
      openInstModal(_initEdit);
    }
    var _initDiscoverHaId = __DISCOVER_HA_ID_JSON__;
    if (_initDiscoverHaId) {
      openHostDiscoverModal(_initDiscoverHaId, _initDiscoverHaId);
    }
    var _initDetails = __INIT_DETAILS_JSON__;
    if (_initDetails && _initDetails.iid) {
      loadDetailsData(_initDetails.iid, _initDetails.service_type || 'ac');
    }"""


def render_dashboard_script(init_edit_json: str, discover_ha_id_json: str, init_details_json: str = "null") -> str:
    return (
        _DASHBOARD_JS_TMPL
        .replace("__INIT_EDIT_JSON__", init_edit_json)
        .replace("__DISCOVER_HA_ID_JSON__", discover_ha_id_json)
        .replace("__INIT_DETAILS_JSON__", init_details_json)
    )
# BUILD_END: bld-20270102T1026Z-6f1c3a9e | src/ui_assets.py | fix prana nested state/last_sensor rendering, weather display, room isometric icon, and log date range
