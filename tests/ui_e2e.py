# FILE_BUILD: bld-20270102T1000Z-4c8e2a1f | tests/ui_e2e.py
"""Headless browser UI E2E smoke tests for Climate Superadmin."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

os.environ.setdefault("DEBUG", "false")
os.environ.setdefault("TZ", "Europe/Podgorica")

from playwright.sync_api import expect, sync_playwright  # noqa: E402

import runner  # noqa: E402
from storage import SuperadminStore  # noqa: E402


def run_e2e() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        store = SuperadminStore(Path(tmpdir) / "superadmin_e2e.db")
        store.upsert_ha_host(
            ha_id="ha-1",
            name="Stand HA",
            internal_host="http://ha.local",
            ha_url="http://ha.local:8123",
            browser_url="http://localhost:$port",
        )
        store.upsert_instance(
            instance_id="prana-1",
            display_name="Кабинет Prana",
            service_type="ventilation",
            internal_url="http://localhost:59999",
            external_url="",
            enabled=True,
            ha_id="ha-1",
            trusted_kid="sa-e2e",
            paired_at="2026-12-30T12:00:00Z",
        )

        server = ThreadingHTTPServer(("localhost", 0), runner._make_handler(store))
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            base_url = f"http://localhost:{port}"
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                ctx = browser.new_context()
                page = ctx.new_page()
                page_errors: list[str] = []
                console_errors: list[str] = []
                bad_responses: list[str] = []
                recent_requests: list[str] = []
                allow_http_console_err = False

                def _on_console(msg: Any) -> None:
                    if msg.type != "error":
                        return
                    txt = msg.text
                    if allow_http_console_err and "Failed to load resource: the server responded with a status of" in txt:
                        return
                    console_errors.append(txt)

                page.on("pageerror", lambda err: page_errors.append(str(err)))
                page.on("console", _on_console)

                def _on_response(resp: Any) -> None:
                    u = resp.url
                    recent_requests.append(f"{resp.request.method} {resp.status} {u}")
                    if len(recent_requests) > 15:
                        recent_requests.pop(0)
                    if "/api/v1/handoff" in u or "/download/logs" in u:
                        return
                    if resp.status >= 400 and not u.endswith("/favicon.ico"):
                        bad_responses.append(f"{resp.status} {u}")

                page.on("response", _on_response)
                try:
                    page.goto(f"{base_url}/?tab=main", wait_until="networkidle")
                    page.locator("a[data-instance-id='prana-1']").wait_for(state="visible", timeout=3000)

                    with page.expect_navigation(wait_until="networkidle"):
                        page.select_option("#fFilterAuth", "paired")
                    page.locator("a[data-instance-id='prana-1']").wait_for(state="visible", timeout=3000)
                    with page.expect_navigation(wait_until="networkidle"):
                        page.select_option("#fFilterAuth", "")
                    page.locator("a[data-instance-id='prana-1']").wait_for(state="visible", timeout=3000)

                    page.locator("button:has-text('+ Добавить инстанс')").click()
                    page.locator("#instModal.open").wait_for(state="visible", timeout=3000)
                    page.locator("#fAutoPort").uncheck()
                    assert not page.locator("#fPort").is_disabled()
                    page.locator("#fUseBrowserUrl").check()
                    assert page.locator("#wrapBrowserUrl.open").is_visible()
                    page.locator("#fUseDisplayName").check()
                    assert page.locator("#wrapDisplayName.open").is_visible()
                    page.locator("#instModal button:has-text('Отмена')").click()
                    assert page.locator("#instModal.open").count() == 0

                    page.locator("button[aria-label='Авторизован']").first.click()
                    page.locator("#pairModal.open").wait_for(state="visible", timeout=3000)
                    page.locator("#pairModal button:has-text('Отмена')").click()
                    assert page.locator("#pairModal.open").count() == 0

                    allow_http_console_err = True
                    with page.expect_response(lambda r: "/api/v1/handoff" in r.url, timeout=5000):
                        page.locator("a[data-instance-id='prana-1']").click()
                    page.locator("#inlineFlashBanner").wait_for(state="visible", timeout=5000)
                    assert len(ctx.pages) == 1, "Handoff error must not open a new tab"

                    page.evaluate("() => { const b = document.getElementById('inlineFlashBanner'); if (b && b.parentNode) b.parentNode.removeChild(b); }")
                    with page.expect_response(lambda r: "/download/logs" in r.url, timeout=5000):
                        page.locator("button[aria-label='Скачать логи']").first.click()
                    page.locator("#inlineFlashBanner").wait_for(state="visible", timeout=5000)
                    page.wait_for_timeout(100)
                    allow_http_console_err = False

                    # Verify tab order: Хосты -> Инстансы -> Подробно -> Настройки
                    nav_texts = page.locator("nav a").all_inner_texts()
                    assert [t.strip() for t in nav_texts] == ["Хосты", "Инстансы", "Подробно", "Настройки"], f"Unexpected nav order: {nav_texts}"

                    # Mock rooms/logs/poll on details tab to test 3-level accordion, pair popover, health modal and log filters
                    today_iso = page.evaluate("() => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); }")
                    page.route(
                        "**/api/v1/instances/*/rooms",
                        lambda route: route.fulfill(
                            status=200,
                            content_type="application/json",
                            body=json.dumps({
                                "ok": True,
                                "rooms_catalog": [{"room_alias": "bed", "room_name": "Спальня", "area_m2": 18, "height_m": 2.7}],
                                "rooms": [{
                                    "device_id": "AC_Bedroom",
                                    "device_name": "Кондиционер Спальня",
                                    "room_alias": "bed",
                                    "assumed_is_on": True,
                                    "temperature_c": 19.5,
                                    "target_temp_c": 20.0,
                                    "control_state": {"fsm_state": "ACTIVE_ON"},
                                    "rule": {"window_start": "22:00", "window_end": "10:00", "auto_enabled": True},
                                    "log_health": {
                                        "status": "warn",
                                        "event": {"ts": f"{today_iso}T01:01:00Z", "level": "warn", "event": "ic_unconfirmed_forced_off", "data": {"device_id": "AC_Bedroom"}},
                                    },
                                    "components": {"remote_name": "Пульт Спальня", "ac_name": "LG ThinQ", "temperature_sensor": "sensor.bed_t"},
                                }],
                                "room_sensors": [],
                            }),
                        ),
                    )
                    page.route(
                        "**/api/v1/instances/*/logs*",
                        lambda route: route.fulfill(
                            status=200,
                            content_type="application/json",
                            body=json.dumps({
                                "ok": True,
                                "entries": [
                                    {"ts": f"{today_iso}T01:00:00Z", "level": "warn", "event": "ha_registry_fetch_failed", "data": {"error": "timeout"}},
                                    {"ts": f"{today_iso}T01:01:00Z", "level": "warn", "event": "ic_unconfirmed_forced_off", "data": {"device_id": "AC_Bedroom"}},
                                ],
                            }),
                        ),
                    )
                    page.route(
                        "**/api/v1/instances/*/poll",
                        lambda route: route.fulfill(
                            status=200,
                            content_type="application/json",
                            body=json.dumps({
                                "ok": True,
                                "snapshot": {"online": True, "http_status": 200, "version": "2.0.78", "ha_ok": True, "health_state": "healthy", "polled_at": f"{today_iso}T01:02:00Z"},
                            }),
                        ),
                    )

                    with page.expect_navigation(wait_until="networkidle"):
                        page.locator(".inst-title a").first.click()
                    expect(page.locator("#detailsInstSelect")).to_be_visible()
                    expect(page.locator("#detailsRoomsAccordion .room-acc")).to_be_visible()
                    # Room collapsed by default and shows aggregated warning badge
                    assert page.locator("#detailsRoomsAccordion .room-acc[open]").count() == 0
                    expect(page.locator("#detailsRoomsAccordion .room-acc summary .badge.warn")).to_be_visible()
                    # Click room -> expand pair level; click pair log badge -> popover opens even with collapsed pair
                    page.locator("#detailsRoomsAccordion .room-acc > summary").first.click()
                    expect(page.locator("#detailsRoomsAccordion .pair-acc")).to_be_visible()
                    page.locator("#detailsRoomsAccordion .pair-acc button.badge.warn").first.click()
                    expect(page.locator("#detailsRoomsAccordion .pair-log-pop.open")).to_be_visible()
                    # Click pair -> expand components level
                    page.locator("#detailsRoomsAccordion .pair-acc > summary").first.click()
                    expect(page.locator("#detailsRoomsAccordion .pair-comp-list")).to_be_visible()
                    # Log filters: default system shows ha_registry_fetch_failed, switch to device shows ic_unconfirmed_forced_off
                    expect(page.locator("#detailsLogsBox")).to_contain_text("ha_registry_fetch_failed")
                    page.select_option("#fLogScope", "device")
                    expect(page.locator("#detailsLogsBox")).to_contain_text("ic_unconfirmed_forced_off")
                    # Check health button opens modal
                    page.locator("button:has-text('Проверить health')").click()
                    expect(page.locator("#healthResultModal.open")).to_be_visible()
                    page.locator("#healthResultModal button:has-text('✕')").click()

                    page.unroute("**/api/v1/instances/*/rooms")
                    page.unroute("**/api/v1/instances/*/logs*")
                    page.unroute("**/api/v1/instances/*/poll")
                    with page.expect_navigation(wait_until="networkidle"):
                        page.locator("nav a[href*='tab=hosts']").click()
                    page.locator("button:has-text('+ Добавить хост')").click()
                    page.locator("#haHostModal.open").wait_for(state="visible", timeout=3000)
                    page.locator("#haHostModal button:has-text('Отмена')").click()
                    assert page.locator("#haHostModal.open").count() == 0

                    with page.expect_navigation(wait_until="networkidle"):
                        page.locator("nav a[href*='tab=settings']").click()
                    page.locator("#fProbePorts").wait_for(state="visible", timeout=3000)

                    assert not page_errors, f"Uncaught page errors: {page_errors}"
                    assert not console_errors, f"Console errors: {console_errors}"
                    assert not bad_responses, f"HTTP >= 400 responses: {bad_responses}"
                except Exception:
                    try:
                        loc_href = page.evaluate('() => window.location.href')
                        body_txt = page.evaluate("() => (document.body?.innerText || '').slice(0, 400)")
                    except Exception as diag_exc:
                        loc_href, body_txt = f'<eval err: {diag_exc}>', ''
                    print('=== SUPERADMIN E2E FAILURE DIAGNOSTICS ===', flush=True)
                    print(f'page.url={page.url} window.location.href={loc_href}', flush=True)
                    print(f'page_errors={page_errors}', flush=True)
                    print(f'console_errors={console_errors}', flush=True)
                    print(f'bad_responses={bad_responses}', flush=True)
                    print(f'recent_requests={recent_requests}', flush=True)
                    print(f'body_snippet={body_txt!r}', flush=True)
                    raise
                finally:
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()
            store.close()
    print("Climate Superadmin UI E2E checks passed.")


if __name__ == "__main__":
    run_e2e()
# BUILD_END: bld-20270102T1000Z-4c8e2a1f | tests/ui_e2e.py | add v0.3.14 E2E checks for tab order, 3-level accordion, pair popover, log filters, and health modal
