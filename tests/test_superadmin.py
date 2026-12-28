# FILE_BUILD: bld-20261227T1529Z-845399cd | tests/test_superadmin.py
import json
import re
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import cloner
import poller
import runner
from storage import SuperadminStore


class ClimateSuperadminTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmpdir.name) / "superadmin.db")
        self.store = SuperadminStore(self.db_path)

    def tearDown(self) -> None:
        self.store.close()
        self.tmpdir.cleanup()

    def test_file_build_tags_paired(self) -> None:
        root = Path(__file__).resolve().parent.parent
        re_fb = re.compile(r"^# FILE_BUILD:\s*(bld-\d{8}T\d{4}Z-[0-9a-f]+)\s*\|\s*(.+)$")
        re_be = re.compile(r"^# BUILD_END:\s*(bld-\d{8}T\d{4}Z-[0-9a-f]+)\s*\|\s*([^|]+?)\s*\|\s*(.+)$")
        checked = 0
        for p in root.rglob("*"):
            if not p.is_file():
                continue
            if p.suffix not in (".py", ".yml", ".yaml") and p.name != "Dockerfile":
                continue
            rel = p.relative_to(root).as_posix()
            lines = p.read_text(encoding="utf-8").splitlines()
            self.assertGreaterEqual(len(lines), 2, rel)
            m1 = re_fb.match(lines[0])
            m2 = re_be.match(lines[-1])
            self.assertIsNotNone(m1, f"Missing FILE_BUILD in {rel}")
            self.assertIsNotNone(m2, f"Missing BUILD_END in {rel}")
            self.assertEqual(m1.group(1), m2.group(1), rel)
            self.assertEqual(m1.group(2).strip(), rel)
            self.assertEqual(m2.group(2).strip(), rel)
            checked += 1
        self.assertGreaterEqual(checked, 8)

    def test_wal_mode_seed_and_poll_interval(self) -> None:
        mode = self.store._conn.execute("PRAGMA journal_mode;").fetchone()[0]
        self.assertEqual(str(mode).lower(), "wal")
        self.assertEqual(self.store.get_poll_interval_sec(), 300)
        self.assertEqual(self.store.set_poll_interval_sec(120), 120)
        self.assertEqual(self.store.get_poll_interval_sec(), 120)

        raw_seed = json.dumps(
            [
                {
                    "id": "smart-ic-1",
                    "name": "Smart-IC #1",
                    "service_type": "ac",
                    "internal_url": "http://smart-ic-1:8098",
                    "external_url": "http://smart-ic-1:8098",
                },
                {
                    "id": "prana-1",
                    "name": "Prana #1",
                    "service_type": "ventilation",
                    "internal_url": "http://prana-1:8099",
                    "external_url": "http://prana-1:8099",
                },
            ]
        )
        added = self.store.seed_instances_from_env(raw_seed)
        self.assertEqual(added, 2)
        self.assertEqual(self.store.seed_instances_from_env(raw_seed), 0)

    def test_poll_instance_health_state_and_log_fallback(self) -> None:
        self.store.upsert_instance(
            instance_id="smart-ic-1",
            display_name="Smart-IC #1",
            service_type="ac",
            internal_url="http://smart-ic-1:8098",
            external_url="http://smart-ic-1:8098",
        )
        today_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

        def _fake_http(url: str, **_kw: object) -> tuple[int, object, str, str]:
            if url.endswith("/health"):
                return (
                    200,
                    {
                        "ok": True,
                        "db_ok": True,
                        "ha_ok": True,
                        "service_type": "smart_ic",
                        "appliance_type": "air_conditioner",
                        "uptime_sec": 3725,
                        "version": "2.0.48",
                        "instance_name": "Villa Budva",
                        "ha_location_name": "Home",
                        "sandbox": True,
                        "rooms": 3,
                        "last_cron_at": today_iso,
                        "last_cron_ok": True,
                    },
                    "{}",
                    "",
                )
            if "/api/v1/logs" in url:
                return (
                    200,
                    {
                        "ok": True,
                        "entries": [
                            {"ts": today_iso, "level": "info", "event": "cron_ok"},
                            {"ts": today_iso, "level": "warn", "event": "ic_command_no_reaction"},
                        ],
                    },
                    "{}",
                    "",
                )
            return 404, None, "", "HTTP 404"

        with mock.patch.object(poller, "http_json_request", side_effect=_fake_http):
            res = poller.poll_all_instances(self.store)

        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["health_state"], "warn")
        self.assertEqual(res[0]["appliance_type"], "air_conditioner")
        self.assertEqual(res[0]["uptime_sec"], 3725)
        self.assertIn("ic_command_no_reaction", res[0]["health_reason"])

        rows = self.store.list_instances_with_snapshots()
        self.assertEqual(rows[0]["effective_name"], "Villa Budva")
        self.assertEqual(rows[0]["uptime_sec"], 3725)
        self.assertEqual(rows[0]["ha_ok"], 1)
        self.assertEqual(rows[0]["sandbox"], 1)

    def test_prana_db_ok_dict_error_and_recuperator_type(self) -> None:
        self.store.upsert_instance(
            instance_id="prana-ha",
            display_name="Prana HA",
            service_type="ventilation",
            internal_url="http://ha-host:8099",
        )

        def _fake_prana_fail(url: str, **_kw: object) -> tuple[int, object, str, str]:
            if url.endswith("/health"):
                return (
                    200,
                    {
                        "ok": True,
                        "db_ok": {"ok": False, "journal_mode": "wal", "db_path": "/data/prana_local.db"},
                        "ha_ok": True,
                        "service_type": "prana",
                        "appliance_type": "recuperator",
                        "uptime_sec": 910,
                        "version": "2.0.24",
                        "instance_name": "MURKOHOME Prana",
                        "sandbox": False,
                        "last_cron_ok": True,
                    },
                    "{}",
                    "",
                )
            if "/api/v1/logs" in url:
                return 200, {"ok": True, "entries": []}, "{}", ""
            return 404, None, "", "HTTP 404"

        with mock.patch.object(poller, "http_json_request", side_effect=_fake_prana_fail):
            snap = poller.poll_instance(self.store.get_instance("prana-ha") or {})
            self.store.save_poll_snapshot(snap)

        self.assertFalse(snap["db_ok"])
        self.assertEqual(snap["health_state"], "error")
        self.assertIn("db_ok=false", snap["health_reason"])
        self.assertEqual(snap["appliance_type"], "recuperator")
        self.assertEqual(snap["uptime_sec"], 910)

        page = runner.dispatch_http_request(self.store, "GET", "/")
        self.assertEqual(page["statusCode"], 200)
        self.assertIn("Рекуператор", page["body"])
        self.assertIn("аптайм 15м", page["body"])

    def test_clone_full_settings_and_type_guard(self) -> None:
        self.store.upsert_instance(
            instance_id="smart-ic-1",
            display_name="S1",
            service_type="ac",
            internal_url="http://smart-ic-1:8098",
        )
        self.store.upsert_instance(
            instance_id="smart-ic-2",
            display_name="S2",
            service_type="ac",
            internal_url="http://smart-ic-2:8098",
        )
        self.store.upsert_instance(
            instance_id="prana-1",
            display_name="P1",
            service_type="ventilation",
            internal_url="http://prana-1:8099",
        )

        s1 = self.store.get_instance("smart-ic-1")
        s2 = self.store.get_instance("smart-ic-2")
        p1 = self.store.get_instance("prana-1")

        bad = cloner.preview_clone(s1, p1)
        self.assertFalse(bad["ok"])

        backup_payload = {
            "schema": "smart-ic-settings-v1",
            "devices": [{"device_id": "ac_1"}],
            "remotes": [{"remote_alias": "r1"}],
            "air_conditioners": [{"ac_alias": "lg1"}],
            "room_profiles": [{"profile_id": "p1"}],
            "regulation_rules": [{"device_id": "ac_1"}],
            "rooms": [{"room_alias": "cab"}],
            "room_sensors": [],
        }
        calls: list[tuple[str, str]] = []

        def _fake_clone_http(url: str, *, method: str = "GET", body_text: str | None = None, **_kw: object) -> tuple[int, object, str, str]:
            calls.append((method, url))
            if url == "http://smart-ic-1:8098/api/v1/settings/backup":
                return 200, backup_payload, json.dumps(backup_payload), ""
            if url == "http://smart-ic-2:8098/api/v1/settings/restore?preserve_instance_name=1" and method == "POST":
                self.assertIsNotNone(body_text)
                return 200, {"ok": True, "counts": {"devices": 1, "remotes": 1, "air_conditioners": 1, "profiles": 1, "rules": 1, "rooms": 1}}, "{}", ""
            return 404, None, "", "HTTP 404"

        with mock.patch.object(cloner, "http_json_request", side_effect=_fake_clone_http):
            res = cloner.apply_clone(self.store, s1, s2)

        self.assertTrue(res["ok"])
        self.assertIn(("POST", "http://smart-ic-2:8098/api/v1/settings/restore?preserve_instance_name=1"), calls)
        self.assertEqual(len(self.store.list_clone_history()), 1)

    def test_probe_instance_and_auto_save_by_ip_port(self) -> None:
        def _fake_probe_http(url: str, **_kw: object) -> tuple[int, object, str, str]:
            if url == "http://ha-host:8099/health":
                return (
                    200,
                    {
                        "ok": True,
                        "db_ok": {"ok": True, "journal_mode": "wal"},
                        "ha_ok": True,
                        "service_type": "prana",
                        "appliance_type": "recuperator",
                        "uptime_sec": 7300,
                        "version": "2.0.24",
                        "instance_name": "Prana HAOS",
                        "sandbox": False,
                    },
                    "{}",
                    "",
                )
            if "/api/v1/logs" in url:
                return 200, {"ok": True, "entries": []}, "{}", ""
            return 404, None, "", "HTTP 404"

        with mock.patch.object(poller, "http_json_request", side_effect=_fake_probe_http):
            r_probe = runner.dispatch_http_request(
                self.store,
                "POST",
                "/api/v1/instances/probe",
                body_text=json.dumps({"host": "ha-host", "port": 8099}),
            )
        self.assertEqual(r_probe["statusCode"], 200)
        pdata = json.loads(r_probe["body"])
        self.assertTrue(pdata["ok"])
        self.assertEqual(pdata["internal_url"], "http://ha-host:8099")
        self.assertEqual(pdata["service_type"], "ventilation")
        self.assertEqual(pdata["appliance_type"], "recuperator")
        self.assertEqual(pdata["uptime_sec"], 7300)
        self.assertTrue(pdata["db_ok"])

        with mock.patch.object(poller, "http_json_request", side_effect=_fake_probe_http):
            r_save = runner.dispatch_http_request(
                self.store,
                "POST",
                "/action",
                body_text="action=save_instance&internal_url=ha-host%3A8099",
            )
        self.assertEqual(r_save["statusCode"], 303)
        snaps = self.store.list_instances_with_snapshots()
        self.assertEqual(len(snaps), 1)
        p1 = snaps[0]
        self.assertEqual(p1["effective_type"], "ventilation")
        self.assertEqual(p1["effective_name"], "Prana HAOS")
        self.assertEqual(p1["online"], 1)
        self.assertEqual(p1["health_state"], "healthy")
        self.assertEqual(p1["uptime_sec"], 7300)

    def test_should_run_poll_handles_sleep_and_initial_tick(self) -> None:
        self.assertTrue(runner.should_run_poll(0.0, 0.0, 300, 10.0, 1000.0))
        self.assertFalse(runner.should_run_poll(100.0, 1000.0, 300, 150.0, 1050.0))
        self.assertTrue(runner.should_run_poll(100.0, 1000.0, 300, 401.0, 1050.0))
        # Host slept: monotonic clock barely moved, wall clock jumped past interval
        self.assertTrue(runner.should_run_poll(100.0, 1000.0, 300, 110.0, 1305.0))

    def test_http_dashboard_and_actions(self) -> None:
        r_h = runner.dispatch_http_request(self.store, "GET", "/health")
        self.assertEqual(r_h["statusCode"], 200)
        self.assertTrue(json.loads(r_h["body"])["ok"])

        with mock.patch.object(poller, "http_json_request", return_value=(0, None, "", "Connection refused")):
            r_add = runner.dispatch_http_request(
                self.store,
                "POST",
                "/action",
                body_text="action=save_instance&instance_id=smart-ic-1&display_name=Stand+1&service_type=ac&internal_url=http%3A%2F%2Fsmart-ic-1%3A8098&external_url=http%3A%2F%2Fsmart-ic-1%3A8098&enabled=1",
            )
        self.assertEqual(r_add["statusCode"], 303)

        r_page = runner.dispatch_http_request(self.store, "GET", "/")
        self.assertEqual(r_page["statusCode"], 200)
        self.assertIn("Climate Superadmin", r_page["body"])
        self.assertIn("Stand 1", r_page["body"])
        self.assertIn("Кондиционер", r_page["body"])
        self.assertIn("+ Добавить инстанс", r_page["body"])
        self.assertIn("/api/v1/instances/probe", r_page["body"])
        self.assertNotIn("localhost:18098", r_page["body"])



    def test_v023_browser_url_override_not_duplicated_and_label(self) -> None:
        r_ui = runner.dispatch_http_request(self.store, "GET", "/")
        self.assertEqual(r_ui["statusCode"], 200)
        self.assertIn("Подмена URL для браузера", r_ui["body"])
        self.assertNotIn("Внешний URL (для браузера)", r_ui["body"])

        def _fake_probe_http(url: str, **kwargs):
            if "/health" in url:
                return (
                    200,
                    {
                        "ok": True,
                        "db_ok": True,
                        "ha_ok": True,
                        "service_type": "smart_ic",
                        "appliance_type": "air_conditioner",
                        "uptime_sec": 42,
                        "version": "2.0.53",
                        "instance_name": "HAOS Live",
                        "sandbox": False,
                    },
                    "{}",
                    "",
                )
            return 404, None, "", "HTTP 404"

        with mock.patch.object(poller, "http_json_request", side_effect=_fake_probe_http):
            r_save = runner.dispatch_http_request(
                self.store,
                "POST",
                "/action",
                body_text="action=save_instance&internal_url=192.168.1.105%3A8098",
            )
        self.assertEqual(r_save["statusCode"], 303)
        inst = self.store.list_instances()[0]
        self.assertEqual(inst["internal_url"], "http://192.168.1.105:8098")
        self.assertEqual(inst["external_url"], "")

        r_ui2 = runner.dispatch_http_request(self.store, "GET", "/")
        self.assertIn('href="http://192.168.1.105:8098"', r_ui2["body"])


    def test_v024_auto_port_probe_icon_actions_and_modal_ux(self) -> None:
        def _fake_multi_http(url: str, **kwargs):
            if url == "http://ha-host:8098/health":
                return (200, {"ok": True, "db_ok": True, "ha_ok": True, "service_type": "smart_ic", "appliance_type": "air_conditioner", "version": "2.0.54", "instance_name": "Smart-IC Live", "sandbox": False}, "{}", "")
            if url == "http://ha-host:8099/health":
                return (200, {"ok": True, "db_ok": True, "ha_ok": True, "service_type": "prana", "appliance_type": "recuperator", "version": "2.0.25", "instance_name": "Prana Live", "sandbox": False}, "{}", "")
            return 404, None, "", "HTTP 404"

        with mock.patch.object(poller, "http_json_request", side_effect=_fake_multi_http):
            r_probe = runner.dispatch_http_request(self.store, "POST", "/api/v1/instances/probe", body_text=json.dumps({"host": "ha-host", "auto_port": True}))
        self.assertEqual(r_probe["statusCode"], 200)
        pdata = json.loads(r_probe["body"])
        self.assertTrue(pdata["ok"])
        self.assertTrue(pdata.get("multiple"))
        self.assertEqual(len(pdata.get("candidates") or []), 2)
        self.assertEqual(pdata["port"], 8098)

        with mock.patch.object(poller, "http_json_request", side_effect=_fake_multi_http):
            r_save = runner.dispatch_http_request(self.store, "POST", "/action", body_text="action=save_instance&host=ha-host&auto_port=1&browser_url_mode=1&display_name_mode=1")
        self.assertEqual(r_save["statusCode"], 303)
        inst = self.store.list_instances()[0]
        self.assertEqual(inst["internal_url"], "http://ha-host:8098")
        self.assertEqual(inst["external_url"], "")

        r_ui = runner.dispatch_http_request(self.store, "GET", "/")
        body = r_ui["body"]
        self.assertEqual(r_ui["statusCode"], 200)
        for attr in ("Открыть", "Опросить", "Редактировать", "Удалить"):
            self.assertIn(f"title=\x22{attr}\x22", body)
        self.assertIn("value=\x22delete_instance\x22", body)
        self.assertIn("Удалить инстанс", body)
        self.assertNotIn("instDeleteBtn", body)
        self.assertNotIn("instDeleteForm", body)
        for fid in ("fHost", "fPort", "fAutoPort"):
            self.assertIn(f"id=\x22{fid}\x22", body)
        self.assertIn("Информация", body)
        self.assertNotIn("Справка", body)
        self.assertIn("Подмена URL для браузера", body)
        self.assertIn("Подмена отображаемого имени", body)


    def test_v025_url_port_preservation_validator_and_layout(self) -> None:
        self.assertEqual(
            poller.normalize_instance_url("", host="http://localhost", port="10098"),
            "http://localhost:10098",
        )
        self.assertEqual(
            poller.normalize_instance_url("", host="http://ha-host", port="18099"),
            "http://ha-host:18099",
        )

        ok, _err, nh, np = poller.validate_host_port("http://localhost", "10098", auto_port=False)
        self.assertTrue(ok)
        self.assertEqual(nh, "http://localhost")
        self.assertEqual(np, 10098)

        for bad_host, bad_port, auto_p in [
            ("256.1.1.1", "8098", False),
            ("bad host", "8098", False),
            ("http://localhost/path", "8098", False),
            ("localhost", "70000", False),
            ("localhost", "abc", False),
            ("localhost", "", False),
        ]:
            ok_b, err_b, _, _ = poller.validate_host_port(bad_host, bad_port, auto_port=auto_p)
            self.assertFalse(ok_b, f"Expected invalid for {(bad_host, bad_port, auto_p)}")
            self.assertTrue(bool(err_b))

        self.store.upsert_instance(
            instance_id="stand-1",
            display_name="Stand 1",
            service_type="ac",
            internal_url="http://localhost:10098",
        )
        with mock.patch.object(poller, "http_json_request", return_value=(0, None, "", "refused")):
            r_save = runner.dispatch_http_request(
                self.store,
                "POST",
                "/action",
                body_text=(
                    "action=save_instance&instance_id=stand-1&service_type=ac"
                    "&host=http%3A%2F%2Flocalhost&port=10098&enabled=1"
                    "&browser_url_mode=1&display_name_mode=1"
                ),
            )
        self.assertEqual(r_save["statusCode"], 303)
        saved = self.store.get_instance("stand-1")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["internal_url"], "http://localhost:10098")

        r_probe_bad = runner.dispatch_http_request(
            self.store,
            "POST",
            "/api/v1/instances/probe",
            body_text=json.dumps({"host": "256.1.1.1", "port": "8098", "auto_port": False}),
        )
        self.assertEqual(r_probe_bad["statusCode"], 400)
        self.assertFalse(json.loads(r_probe_bad["body"])["ok"])

        r_ui = runner.dispatch_http_request(self.store, "GET", "/")
        self.assertEqual(r_ui["statusCode"], 200)
        self.assertIn('.field input:not([type="checkbox"])', r_ui["body"])
        self.assertIn("grid-template-columns: minmax(0, 1fr) auto;", r_ui["body"])
        self.assertIn("validateHostAndPortJs", r_ui["body"])

if __name__ == "__main__":
    unittest.main()
# BUILD_END: bld-20261227T1529Z-845399cd | tests/test_superadmin.py | add v0.2.5 tests for port preservation, host/port validator and modal layout
