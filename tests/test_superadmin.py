# FILE_BUILD: bld-20270102T1035Z-7b9d2e4a | tests/test_superadmin.py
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
        for attr in ("Опросить", "Редактировать", "Удалить"):
            self.assertIn(f"title=\x22{attr}\x22", body)
        self.assertIn("value=\x22delete_instance\x22", body)
        self.assertIn("Удалить инстанс", body)
        self.assertNotIn("instDeleteBtn", body)
        self.assertNotIn("instDeleteForm", body)
        for fid in ("fHaId", "fPort", "fAutoPort"):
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


    def test_v030_stage2_settings_system_keys_cidrs_ha_hosts_and_handoff(self) -> None:
        import base64
        import urllib.parse
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        self.assertEqual(self.store.get_probe_ports(), [8098, 8099])
        r_set = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "settings"})
        self.assertEqual(r_set["statusCode"], 200)
        self.assertIn("Порты и диапазоны для fastprobe", r_set["body"])

        r_save_p = runner.dispatch_http_request(
            self.store,
            "POST",
            "/action",
            body_text=urllib.parse.urlencode({"action": "save_probe_ports", "probe_ports": "8098, 18098"}),
        )
        self.assertEqual(r_save_p["statusCode"], 303)
        self.assertEqual(self.store.get_probe_ports(), [8098, 18098])

        probed_urls = []
        def _fake_probe(url, **_kw):
            probed_urls.append(url)
            if url.endswith(":18098"):
                return {"ok": True, "internal_url": url, "port": 18098, "service_type": "ac", "suggested_id": "ic-1", "display_name": "IC"}
            return {"ok": False, "internal_url": url}

        with mock.patch.object(poller, "probe_instance", side_effect=_fake_probe):
            res_p = runner.dispatch_http_request(
                self.store,
                "POST",
                "/api/v1/instances/probe",
                body_text=json.dumps({"host": "smart-ic-1", "auto_port": True}),
            )
        self.assertEqual(res_p["statusCode"], 200)
        self.assertEqual(probed_urls, ["http://smart-ic-1:8098", "http://smart-ic-1:18098"])

        cidrs0 = self.store.get_controller_cidrs()
        self.assertEqual(cidrs0[0]["cidr"], "192.168.1.0/24")
        self.assertFalse(cidrs0[0]["enabled"])
        k1 = self.store.get_active_controller_key()

        r_sys = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "system"})
        self.assertEqual(r_sys["statusCode"], 200)
        self.assertIn(k1["kid"], r_sys["body"])
        self.assertIn("192.168.1.0/24", r_sys["body"])

        runner.dispatch_http_request(self.store, "POST", "/action", body_text="action=rotate_key")
        k2 = self.store.get_active_controller_key()
        self.assertNotEqual(k1["kid"], k2["kid"])

        runner.dispatch_http_request(
            self.store,
            "POST",
            "/action",
            body_text=urllib.parse.urlencode({"action": "save_system_cidrs", "new_cidr": "172.18.0.0/16"}),
        )
        cidrs1 = [{"cidr": x["cidr"], "enabled": x["enabled"]} for x in self.store.get_controller_cidrs()]
        self.assertEqual(
            cidrs1,
            [
                {"cidr": "192.168.1.0/24", "enabled": False},
                {"cidr": "172.18.0.0/16", "enabled": True},
            ],
        )

        runner.dispatch_http_request(
            self.store,
            "POST",
            "/action",
            body_text=urllib.parse.urlencode({"action": "save_ha_host", "ha_id": "ha-1", "name": "Villa", "ha_url": "http://ha-1:8123"}),
        )
        self.assertEqual(len(self.store.list_ha_hosts()), 1)
        self.store.upsert_instance(
            instance_id="ic-1",
            display_name="IC",
            service_type="ac",
            internal_url="http://smart-ic-1:8098",
            external_url="http://smart-ic-1:18098",
            ha_id="ha-1",
        )
        self.assertEqual(self.store.get_instance("ic-1")["ha_id"], "ha-1")

        def _fake_http(url, *, method="GET", body_text=None, headers=None, timeout=8.0):
            if url.endswith("/api/v1/auth/pair"):
                p_obj = json.loads(body_text)
                self.assertEqual(p_obj["code"], "654321")
                self.assertEqual(p_obj["kid"], k2["kid"])
                return 200, {"ok": True, "instance_uuid": "uuid-ic-1", "host_id": "host-1", "runtime_mode": "ha_addon"}, "{}", ""
            if url.endswith("/api/v1/auth/handoff"):
                auth = (headers or {}).get("Authorization", "")
                self.assertTrue(auth.startswith("Bearer "))
                tok = auth[7:]
                h_b64, p_b64, s_b64 = tok.split(".")
                pub_raw = base64.urlsafe_b64decode(k2["pubkey_b64"] + "=" * (-len(k2["pubkey_b64"]) % 4))
                sig_raw = base64.urlsafe_b64decode(s_b64 + "=" * (-len(s_b64) % 4))
                Ed25519PublicKey.from_public_bytes(pub_raw).verify(sig_raw, f"{h_b64}.{p_b64}".encode("ascii"))
                return 200, {"ok": True, "ticket": "tkt-xyz", "ttl_sec": 30}, "{}", ""
            return 404, None, "", "not found"

        with mock.patch.object(poller, "http_json_request", side_effect=_fake_http):
            r_pair = runner.dispatch_http_request(
                self.store,
                "POST",
                "/action",
                body_text=urllib.parse.urlencode({"action": "pair_instance", "instance_id": "ic-1", "pair_code": "654321"}),
            )
            self.assertEqual(r_pair["statusCode"], 303)
            self.assertEqual(self.store.get_instance("ic-1")["trusted_kid"], k2["kid"])

            r_ho = runner.dispatch_http_request(self.store, "GET", "/handoff", query_params={"instance_id": "ic-1"})
            self.assertEqual(r_ho["statusCode"], 302)
            self.assertEqual(r_ho["headers"]["Location"], "http://smart-ic-1:18098/auth/handoff?ticket=tkt-xyz")

        runner.dispatch_http_request(self.store, "POST", "/action", body_text="action=delete_ha_host&ha_id=ha-1")
        self.assertIsNone(self.store.get_instance("ic-1"))


    def test_v031_host_discover_and_attach_instances(self) -> None:
        import urllib.parse
        import poller
        import runner

        with tempfile.TemporaryDirectory() as tmp:
            store = SuperadminStore(str(Path(tmp) / "sa.db"))
            try:
                store.upsert_ha_host(
                    ha_id="sandbox-host",
                    name="Песочница",
                    ha_url="http://host.docker.internal:8123",
                    browser_url="http://localhost:8123",
                )
                store.set_probe_ports("8098, 18098, 8099")
                # Already added instance on 8098
                store.upsert_instance(
                    instance_id="smart-ic-existing",
                    display_name="Existing",
                    service_type="ac",
                    internal_url="http://host.docker.internal:8098",
                    instance_uuid="uuid-existing-8098",
                )

                def _fake_probe(url, *, existing_ids=None, timeout=5.0):
                    if url.endswith(":8098"):
                        return {
                            "ok": True,
                            "internal_url": "http://host.docker.internal:8098",
                            "port": 8098,
                            "service_type": "ac",
                            "appliance_type": "air_conditioner",
                            "display_name": "Smart-IC 1",
                            "instance_uuid": "uuid-existing-8098",
                            "host_id": "h-1",
                            "version": "2.0.56",
                        }
                    if url.endswith(":18098"):
                        return {
                            "ok": True,
                            "internal_url": "http://host.docker.internal:18098",
                            "port": 18098,
                            "service_type": "ac",
                            "appliance_type": "air_conditioner",
                            "display_name": "Smart-IC 2",
                            "instance_uuid": "uuid-new-18098",
                            "host_id": "h-1",
                            "version": "2.0.56",
                        }
                    return {"ok": False, "error": "refused"}

                with unittest.mock.patch.object(poller, "probe_instance", side_effect=_fake_probe):
                    res_disc = runner.dispatch_http_request(
                        store,
                        "POST",
                        "/api/v1/ha_hosts/discover",
                        body_text=json.dumps({"ha_id": "sandbox-host"}),
                    )
                self.assertEqual(res_disc["statusCode"], 200)
                disc_data = json.loads(res_disc["body"])
                self.assertTrue(disc_data["ok"])
                self.assertEqual(len(disc_data["found"]), 2)
                by_port = {c["port"]: c for c in disc_data["found"]}
                self.assertTrue(by_port[8098]["already_added"])
                self.assertEqual(by_port[8098]["existing_instance_id"], "smart-ic-existing")
                self.assertFalse(by_port[18098]["already_added"])
                self.assertEqual(by_port[18098]["suggested_external_url"], "http://localhost:18098")

                # Attach the new instance via form action
                cand_payload = json.dumps([by_port[18098]])
                form_body = urllib.parse.urlencode({
                    "action": "attach_host_instances",
                    "ha_id": "sandbox-host",
                    "selected_candidates_json": cand_payload,
                })
                with unittest.mock.patch.object(runner, "probe_instance", side_effect=_fake_probe):
                    with unittest.mock.patch.object(runner, "poll_instance", return_value={"instance_id": "x", "online": True, "health_state": "healthy"}):
                        res_att = runner.dispatch_http_request(store, "POST", "/action", body_text=form_body)
                self.assertEqual(res_att["statusCode"], 303)
                all_insts = store.list_instances()
                self.assertEqual(len(all_insts), 2)
                new_inst = next(i for i in all_insts if i["instance_id"] != "smart-ic-existing")
                self.assertEqual(new_inst["ha_id"], "sandbox-host")
                self.assertEqual(new_inst["internal_url"], "http://host.docker.internal:18098")
                self.assertEqual(new_inst["external_url"], "")
                self.assertEqual(poller.resolve_instance_browser_url(new_inst, store.get_ha_host("sandbox-host")), "http://localhost:18098")
                self.assertEqual(new_inst["instance_uuid"], "uuid-new-18098")
            finally:
                store.close()


    def test_v032_host_model_browser_url_inherit_override_and_cascade_update(self) -> None:
        import os
        from poller import resolve_instance_browser_url
        from web_ui import render_dashboard_page
        with tempfile.TemporaryDirectory() as tmp:
            store = SuperadminStore(os.path.join(tmp, "sa.db"))
            try:
                h = store.upsert_ha_host(
                    ha_id="stand",
                    name="Stand",
                    internal_host="http://host.docker.internal",
                    browser_url="http://localhost:$port",
                )
                self.assertEqual(h["internal_host"], "http://host.docker.internal")
                self.assertEqual(h["ha_url"], "")

                inst = store.upsert_instance(
                    instance_id="smart-ic-1",
                    display_name="Smart-IC #1",
                    service_type="ac",
                    internal_url="http://host.docker.internal:18098",
                    external_url="",
                    ha_id="stand",
                )
                self.assertEqual(resolve_instance_browser_url(inst, h), "http://localhost:18098")

                inst_ovr = dict(inst, external_url="http://stand-override:18888")
                self.assertEqual(resolve_instance_browser_url(inst_ovr, h), "http://stand-override:18888")

                h2 = store.upsert_ha_host(
                    ha_id="stand",
                    name="Stand",
                    internal_host="http://stand-v2.local",
                    browser_url="http://stand.local",
                )
                inst_after = store.get_instance("smart-ic-1")
                self.assertIsNotNone(inst_after)
                self.assertEqual(inst_after["internal_url"], "http://stand-v2.local:18098")
                self.assertEqual(resolve_instance_browser_url(inst_after, h2), "http://stand.local:18098")

                page_hosts = render_dashboard_page(store, active_tab="hosts")
                self.assertIn("Хосты (1)", page_hosts)
                page = render_dashboard_page(store)
                self.assertIn("http://stand.local:18098", page)
                self.assertNotIn('id="fHost"', page)

                self.assertTrue(store.delete_ha_host("stand", delete_instances=True))
                self.assertIsNone(store.get_instance("smart-ic-1"))
            finally:
                store.close()


    def test_v034_listen_ports_netscan_unique_ha_id_and_discover_internal_host(self) -> None:
        import urllib.parse
        import poller
        import runner
        from web_ui import render_dashboard_page

        self.store.upsert_ha_host(
            ha_id="h1",
            name="Stand",
            internal_host="http://host.docker.internal",
            browser_url="http://localhost:$port",
        )
        inst = self.store.upsert_instance(
            instance_id="ic-ports",
            display_name="IC Ports",
            service_type="ac",
            internal_url="http://host.docker.internal:18098",
            ha_id="h1",
        )
        with unittest.mock.patch.object(
            poller,
            "http_json_request",
            return_value=(
                200,
                {
                    "ok": True,
                    "db_ok": True,
                    "ha_ok": True,
                    "service_type": "smart_ic",
                    "version": "2.0.56",
                    "listen_port": 8098,
                    "listen_ports": ["8098", "8098:18098"],
                    "health_state": "healthy",
                },
                "",
                "",
            ),
        ):
            snap = poller.poll_instance(inst, store=self.store)
        self.assertEqual(snap["listen_ports"], "8098, 8098:18098")
        self.store.save_poll_snapshot(snap)
        page = render_dashboard_page(self.store)
        self.assertIn("порты: 8098, 8098:18098", page)

        self.store.upsert_ha_host(
            ha_id="ha-node-1",
            name="Existing HA",
            internal_host="http://ha-node-1",
        )
        payload = json.dumps([
            {
                "ip": "ha-node-1",
                "internal_host": "http://ha-node-1",
                "ha_url": "http://ha-node-1:8123",
                "browser_url": "http://ha-node-1:$port",
                "name": "HA Node",
            }
        ])
        r_att = runner.dispatch_http_request(
            self.store,
            "POST",
            "/action",
            body_text=urllib.parse.urlencode({"action": "attach_netscan_hosts", "selected_ha_hosts_json": payload}),
        )
        self.assertEqual(r_att["statusCode"], 303)
        self.assertEqual(self.store.get_ha_host("ha-node-1")["name"], "Existing HA")
        self.assertIsNotNone(self.store.get_ha_host("ha-node-1-2"))

        with unittest.mock.patch.object(
            poller,
            "probe_ha_host",
            side_effect=lambda ip, ha_port=8123, timeout=0.8: (
                {"ip": ip, "internal_host": f"http://{ip}", "ha_url": f"http://{ip}:{ha_port}", "browser_url": f"http://{ip}:$port", "name": f"HA ({ip})"}
                if ip == "192.168.10.2"
                else None
            ),
        ):
            r_ns = runner.dispatch_http_request(
                self.store,
                "POST",
                "/api/v1/hosts/netscan",
                body_text=json.dumps({"cidrs": ["192.168.10.0/30"], "ha_port": 8123}),
            )
            self.assertEqual(r_ns["statusCode"], 200)
            ns_data = json.loads(r_ns["body"])
            self.assertTrue(ns_data["ok"])
            self.assertEqual(len(ns_data["found"]), 1)
            self.assertEqual(ns_data["found"][0]["ip"], "192.168.10.2")

        with unittest.mock.patch.object(
            runner,
            "discover_host_instances",
            return_value={"ok": True, "found": []},
        ) as m_disc:
            r_disc = runner.dispatch_http_request(
                self.store,
                "POST",
                "/api/v1/ha_hosts/discover",
                body_text=json.dumps({"internal_host": "http://ha-node-2"}),
            )
            self.assertEqual(r_disc["statusCode"], 200)
            self.assertEqual(m_disc.call_args[0][0]["internal_host"], "http://ha-node-2")



    def test_v035_host_sort_type_filter_badge_clickable_ha_url_and_no_seed(self) -> None:
        import urllib.parse
        import poller
        import runner
        from web_ui import render_dashboard_page

        self.store.upsert_ha_host(
            ha_id="h-alpha",
            name="Alpha",
            internal_host="http://alpha-int.local",
            browser_url="http://alpha.local:$port",
            ha_url="http://alpha.local:8123",
        )
        self.store.upsert_ha_host(
            ha_id="h-beta",
            name="Beta",
            internal_host="http://beta-int.local",
            browser_url="http://beta.local:$port",
        )
        r_hosts = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "hosts"})
        self.assertEqual(r_hosts["statusCode"], 200)
        self.assertIn('href="http://alpha.local:8123"', r_hosts["body"])
        self.assertNotIn("fHaAutoDiscover", r_hosts["body"])

        cand_json = json.dumps([
            {
                "internal_url": "http://alpha-int.local:18098",
                "external_url": "http://alpha-int.local:18098",
                "service_type": "ac",
                "display_name": "Alpha AC",
            }
        ])
        with unittest.mock.patch.object(
            runner,
            "probe_instance",
            return_value={
                "ok": True,
                "internal_url": "http://alpha-int.local:18098",
                "external_url": "http://alpha-int.local:18098",
                "service_type": "ac",
                "display_name": "Alpha AC",
                "instance_uuid": "uuid-alpha-1",
                "host_id": "host-alpha",
                "runtime_mode": "ha_addon",
            },
        ), unittest.mock.patch.object(
            runner,
            "poll_instance",
            return_value={"instance_id": "ac-1", "online": True, "health_state": "healthy", "raw": {}},
        ):
            r_att = runner.dispatch_http_request(
                self.store,
                "POST",
                "/action",
                body_text=urllib.parse.urlencode({
                    "action": "attach_host_instances",
                    "ha_id": "h-alpha",
                    "selected_candidates_json": cand_json,
                }),
            )
        self.assertEqual(r_att["statusCode"], 303)
        attached = self.store.list_instances()
        self.assertEqual(len(attached), 1)
        self.assertEqual(attached[0]["external_url"], "")
        self.assertEqual(
            poller.resolve_instance_browser_url(attached[0], self.store.get_ha_host("h-alpha")),
            "http://alpha.local:18098",
        )

        self.store.upsert_instance(
            instance_id="vent-beta-1",
            display_name="Beta Prana",
            service_type="ventilation",
            internal_url="http://beta-int.local:8099",
            ha_id="h-beta",
        )
        self.store.upsert_instance(
            instance_id="ac-unassigned",
            display_name="AAA Unassigned",
            service_type="ac",
            internal_url="http://unassigned.local:8098",
        )
        page_all = render_dashboard_page(self.store)
        self.assertIn('<a class="badge neutral"', page_all)
        self.assertIn('<span class="badge muted">Без хоста</span>', page_all)
        self.assertLess(page_all.index("Alpha AC"), page_all.index("Beta Prana"))
        self.assertLess(page_all.index("Beta Prana"), page_all.index("AAA Unassigned"))

        r_filt = runner.dispatch_http_request(
            self.store,
            "GET",
            "/",
            query_params={"tab": "main", "service_type": "ventilation"},
        )
        self.assertEqual(r_filt["statusCode"], 200)
        tbody = r_filt["body"].split("<tbody>", 1)[1].split("</tbody>", 1)[0]
        self.assertIn("Beta Prana", tbody)
        self.assertNotIn("Alpha AC", tbody)



    def test_v036_auth_filter_key_badges_and_clone_history_format(self) -> None:
        from cloner import apply_clone
        from storage import SuperadminStore

        store = SuperadminStore(":memory:")
        try:
            store.upsert_ha_host(
                ha_id="ha-prod",
                name="HAOS Prod",
                internal_host="http://ha-prod.local",
                ha_url="http://ha-prod.local:8123",
                browser_url="http://ha-prod.local:$port",
            )
            store.upsert_instance(
                instance_id="ac-paired",
                display_name="Living",
                service_type="ac",
                internal_url="http://ha-prod.local:8098",
                ha_id="ha-prod",
                trusted_kid="sa-111",
            )
            store.upsert_instance(
                instance_id="ac-unpaired",
                display_name="Bedroom",
                service_type="ac",
                internal_url="http://ha-prod.local:18098",
                ha_id="ha-prod",
                trusted_kid="",
            )

            r_all = runner.dispatch_http_request(store, "GET", "/")
            self.assertEqual(r_all["statusCode"], 200)
            self.assertIn('id="fFilterAuth"', r_all["body"])
            self.assertIn("Авторизован", r_all["body"])
            self.assertIn("Не авторизован", r_all["body"])
            self.assertNotIn("Ed25519", r_all["body"])

            r_p = runner.dispatch_http_request(store, "GET", "/", query_params={"tab": "main", "auth": "paired"})
            tbody_p = r_p["body"].split("<tbody>", 1)[1].split("</tbody>", 1)[0]
            self.assertIn("Living", tbody_p)
            self.assertNotIn("Bedroom", tbody_p)

            r_u = runner.dispatch_http_request(store, "GET", "/", query_params={"tab": "main", "auth": "unpaired"})
            tbody_u = r_u["body"].split("<tbody>", 1)[1].split("</tbody>", 1)[0]
            self.assertIn("Bedroom", tbody_u)
            self.assertNotIn("Living", tbody_u)

            def _fake_http(url, method="GET", body_text=None, headers=None, timeout=5.0):
                if "/backup" in url:
                    b = {"schema": "v1", "devices": [{"id": "d1"}]}
                    return 200, b, json.dumps(b), ""
                return 200, {"ok": True, "counts": {"devices": 1}}, "{}", ""

            src_i = store.get_instance("ac-paired")
            tgt_i = store.get_instance("ac-unpaired")
            with unittest.mock.patch("cloner.http_json_request", side_effect=_fake_http):
                res = apply_clone(store, src_i, tgt_i)
            self.assertTrue(res["ok"])
            self.assertIn("Living(HAOS Prod) -> Bedroom(HAOS Prod)", res["summary"])
            r_hist = runner.dispatch_http_request(store, "GET", "/")
            self.assertIn("Living(HAOS Prod) -&gt; Bedroom(HAOS Prod)", r_hist["body"])
        finally:
            store.close()


    def test_v037_header_host_badge_and_handoff_no_redirect(self) -> None:
        import runner

        r_page = runner.dispatch_http_request(self.store, "GET", "/", headers={"Host": "superadmin.local:8101"})
        self.assertEqual(r_page["statusCode"], 200)
        self.assertIn("superadmin.local:8101", r_page["body"])
        self.assertIn("openInstanceHandoff", r_page["body"])

        r_api = runner.dispatch_http_request(self.store, "GET", "/api/v1/handoff", query_params={"instance_id": "missing"})
        self.assertEqual(r_api["statusCode"], 404)
        self.assertFalse(json.loads(r_api["body"])["ok"])

        r_ho = runner.dispatch_http_request(self.store, "GET", "/handoff", query_params={"instance_id": "missing"})
        self.assertEqual(r_ho["statusCode"], 404)
        self.assertNotIn("Location", r_ho.get("headers") or {})


    def test_v038_revoke_clears_trust_preserve_offline_name_and_downloads(self) -> None:
        import urllib.parse
        import poller
        import runner

        self.store.upsert_instance(
            instance_id="pr-1",
            display_name="pr-1",
            service_type="ventilation",
            internal_url="http://prana-1:8099",
            instance_uuid="uuid-pr-1",
            trusted_kid="sa-old",
            paired_at="2026-12-30T00:00:00Z",
        )
        self.store.save_poll_snapshot({
            "instance_id": "pr-1",
            "online": True,
            "http_status": 200,
            "instance_name": "Гостиная Prana",
            "service_type": "ventilation",
            "appliance_type": "recuperator",
            "version": "2.0.35",
            "health_state": "healthy",
        })
        self.store.save_poll_snapshot({
            "instance_id": "pr-1",
            "online": False,
            "http_status": 0,
            "error_text": "timeout",
            "health_state": "offline",
        })
        row = next(i for i in self.store.list_instances_with_snapshots() if i["instance_id"] == "pr-1")
        self.assertEqual(row["effective_name"], "Гостиная Prana")
        self.assertEqual(row["version"], "2.0.35")

        r_save = runner.dispatch_http_request(
            self.store, "POST", "/action",
            body_text=urllib.parse.urlencode({
                "action": "save_instance",
                "instance_id": "pr-1",
                "service_type": "ventilation",
                "internal_url": "http://prana-1:8099",
                "display_name_mode": "1",
                "browser_url_mode": "1",
            }),
        )
        self.assertEqual(r_save["statusCode"], 303)
        self.assertEqual(self.store.get_instance("pr-1")["display_name"], "Гостиная Prana")

        r_ui = runner.dispatch_http_request(self.store, "GET", "/")
        self.assertIn("downloadInstFile('logs'", r_ui["body"])
        self.assertIn("downloadInstFile('telemetry'", r_ui["body"])

        def _fake_raw(url, *, method="GET", headers=None, timeout=8.0):
            if "/api/v1/logs" in url:
                return 200, {"content-type": "application/x-ndjson", "content-disposition": 'attachment; filename="prana.jsonl"'}, '{"event":"ok"}\n', ""
            if "/api/v1/report" in url:
                return 200, {"content-type": "text/markdown", "content-disposition": 'attachment; filename="prana_rep.md"'}, "# Report\n", ""
            return 404, {}, "", "not found"

        with mock.patch.object(poller, "http_raw_request", side_effect=_fake_raw):
            r_dl_l = runner.dispatch_http_request(self.store, "GET", "/download/logs", query_params={"instance_id": "pr-1"})
            self.assertEqual(r_dl_l["statusCode"], 200)
            self.assertIn("prana.jsonl", r_dl_l["headers"]["Content-Disposition"])
            self.assertIn('{"event":"ok"}', r_dl_l["body"])

            r_dl_t = runner.dispatch_http_request(self.store, "GET", "/download/telemetry", query_params={"instance_id": "pr-1"})
            self.assertEqual(r_dl_t["statusCode"], 200)
            self.assertIn("prana_rep.md", r_dl_t["headers"]["Content-Disposition"])
            self.assertIn("# Report", r_dl_t["body"])

        def _fake_revoked(url, *, method="GET", body_text=None, headers=None, timeout=8.0):
            return 401, {"ok": False, "error": "unknown_kid"}, '{"ok":false,"error":"unknown_kid"}', "HTTP 401"

        with mock.patch.object(poller, "http_json_request", side_effect=_fake_revoked):
            r_ho = runner.dispatch_http_request(self.store, "GET", "/api/v1/handoff", query_params={"instance_id": "pr-1"})
            self.assertEqual(r_ho["statusCode"], 401)
            self.assertTrue(json.loads(r_ho["body"]).get("revoked"))
            self.assertEqual(self.store.get_instance("pr-1")["trusted_kid"], "")



    def test_v0310_decomposed_ui_assets_and_clean_host_delete(self) -> None:
        import ui_assets
        self.store.upsert_ha_host(ha_id="ha-clean", name="Clean Host", internal_host="http://ha-clean")
        self.store.upsert_instance(
            instance_id="inst-clean",
            display_name="Clean Inst",
            service_type="ac",
            internal_url="http://ha-clean:8098",
            ha_id="ha-clean",
        )
        self.store.save_poll_snapshot({"instance_id": "inst-clean", "online": True, "instance_name": "Clean Inst", "health_state": "healthy"})
        self.assertTrue(self.store.delete_ha_host("ha-clean", delete_instances=True))
        orphan_cnt = self.store._conn.execute("SELECT COUNT(*) FROM poll_snapshots WHERE instance_id='inst-clean'").fetchone()[0]
        self.assertEqual(orphan_cnt, 0)

        js_txt = ui_assets.render_dashboard_script("null", '""')
        self.assertIn("openInstanceHandoff", js_txt)
        self.assertIn("downloadInstFile", js_txt)
        self.assertNotIn("{{", js_txt)

        r_unk = runner.dispatch_http_request(self.store, "POST", "/action", body_text="action=unknown_xyz")
        self.assertEqual(r_unk["statusCode"], 303)
        self.assertIn("lvl=warn", r_unk["headers"]["Location"])


    def test_v0311_dashboard_js_syntax_valid(self) -> None:
        import re
        import shutil
        import subprocess
        import tempfile
        from web_ui import render_dashboard_page
        html_out = render_dashboard_page(self.store)
        m = re.search(r"<script>(.*)</script>", html_out, re.DOTALL)
        self.assertIsNotNone(m)
        js_code = m.group(1) if m else ""
        self.assertIn("openInstModal", js_code)
        node_bin = shutil.which("node")
        if node_bin:
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as tf:
                tf.write(js_code)
                tf.flush()
                res = subprocess.run([node_bin, "--check", tf.name], capture_output=True, text=True)
                self.assertEqual(res.returncode, 0, msg=res.stderr)



    def test_v0311_ha_error_badge_two_row_actions_and_skip_superadmin_discover(self) -> None:
        from web_ui import render_dashboard_page

        # 1. /health exposes service_type=climate_superadmin
        r_h = runner.dispatch_http_request(self.store, "GET", "/health")
        self.assertEqual(r_h["statusCode"], 200)
        self.assertEqual(json.loads(r_h["body"]).get("service_type"), "climate_superadmin")

        # 2. discover_host_instances skips both new and legacy superadmin /health responses
        self.store.upsert_ha_host(ha_id="ha-d1", name="Main HA", internal_host="http://ha-d1")
        ha_obj = self.store.get_ha_host("ha-d1")

        def _fake_http(url, *, method="GET", body_text=None, headers=None, timeout=8.0):
            if url == "http://ha-d1:8101/health":
                return 200, {"ok": True, "db_ok": True, "service_type": "climate_superadmin", "version": "0.3.11"}, "{}", ""
            if url == "http://ha-d1:8102/health":
                return 200, {"ok": True, "db_ok": True, "version": "0.3.10", "instances_count": 2, "poll_interval_sec": 300}, "{}", ""
            if url == "http://ha-d1:8098/health":
                return 200, {"ok": True, "db_ok": True, "ha_ok": False, "ha_error": "HTTP 401", "ha_target": "http://ha:8123", "service_type": "smart_ic", "version": "2.0.75", "instance_name": "Smart-IC"}, "{}", ""
            return 0, None, "", "refused"

        with mock.patch.object(poller, "http_json_request", side_effect=_fake_http):
            disc = poller.discover_host_instances(ha_obj, probe_ports=[8098, 8101, 8102])
        self.assertTrue(disc["ok"])
        self.assertEqual(len(disc["found"]), 1)
        self.assertEqual(disc["found"][0]["port"], 8098)
        self.assertEqual(disc["found"][0]["ha_error"], "HTTP 401")

        # 3. Dashboard renders ha_error under HA badge and 2-row actions (edit/delete on top, poll/logs/telemetry below)
        self.store.upsert_instance(
            instance_id="ic-1",
            display_name="Smart-IC",
            service_type="ac",
            internal_url="http://ha-d1:8098",
            ha_id="ha-d1",
            trusted_kid="kid-1",
        )
        self.store.save_poll_snapshot({
            "instance_id": "ic-1",
            "online": True,
            "ha_ok": False,
            "health_state": "healthy",
            "raw": {"ok": True, "ha_ok": False, "ha_error": "DNS: не найден хост ha", "ha_target": "http://ha:8123"},
        })
        html_out = render_dashboard_page(self.store)
        self.assertIn("Нет связи", html_out)
        self.assertIn("DNS: не найден хост ha", html_out)
        self.assertIn("row-actions-top", html_out)
        self.assertIn("row-actions-bottom", html_out)
        top_idx = html_out.index("row-actions-top")
        bot_idx = html_out.index("row-actions-bottom")
        top_block = html_out[top_idx:bot_idx]
        self.assertIn("openInstModal(this)", top_block)
        self.assertIn("delete_instance", top_block)
        self.assertNotIn("poll_one", top_block)
        bot_block = html_out[bot_idx:bot_idx + 1200]
        self.assertIn("poll_one", bot_block)
        self.assertIn("downloadInstFile('logs'", bot_block)


    def test_v0312_details_tab_proxies_and_open_icon(self) -> None:
        self.store.upsert_instance(
            instance_id="ic-det",
            display_name="AC Details",
            service_type="ac",
            internal_url="http://smart-ic-det:8098",
            external_url="http://ext-ic-det:8098",
            enabled=True,
            trusted_kid="kid-det",
            instance_uuid="uuid-det-1",
            host_id="host-det-1",
        )
        self.store.upsert_instance(
            instance_id="pr-unp",
            display_name="Prana Unpaired",
            service_type="ventilation",
            internal_url="http://prana-unp:8099",
            enabled=True,
        )

        # 1. Main list: name links to details tab, top action has Open icon -> handoff
        r_main = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "main"})
        self.assertEqual(r_main["statusCode"], 200)
        self.assertIn('/?tab=details&amp;instance_id=ic-det', r_main["body"])
        self.assertIn('/handoff?instance_id=ic-det', r_main["body"])
        self.assertIn('title="Открыть интерфейс"', r_main["body"])

        # 2. Details tab: paired & unpaired rendering
        r_det = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "details", "instance_id": "ic-det"})
        self.assertEqual(r_det["statusCode"], 200)
        self.assertIn('id="detailsInstSelect"', r_det["body"])
        self.assertIn("Авторизован (kid-det)", r_det["body"])
        self.assertIn("checkInstanceHealth", r_det["body"])

        r_unp = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "details", "instance_id": "pr-unp"})
        self.assertEqual(r_unp["statusCode"], 200)
        self.assertIn("Инстанс не привязан доверенным ключом", r_unp["body"])

        # 3. Proxy /api/v1/instances/{id}/rooms and /logs (200 OK, 404, 401 revoke)
        r_404 = runner.dispatch_http_request(self.store, "GET", "/api/v1/instances/missing/rooms")
        self.assertEqual(r_404["statusCode"], 404)

        r_unp_api = runner.dispatch_http_request(self.store, "GET", "/api/v1/instances/pr-unp/rooms")
        self.assertEqual(r_unp_api["statusCode"], 401)

        def _fake_http(url, method="GET", body_text="", headers=None, timeout=5.0):
            if url.endswith("/api/v1/rooms"):
                return 200, {"ok": True, "rooms": [{"device_id": "ac1", "device_name": "Спальня", "room_alias": "bed"}], "rooms_catalog": [{"room_alias": "bed", "room_name": "Спальня"}], "room_sensors": []}, "", ""
            if "/api/v1/logs" in url:
                return 200, {"ok": True, "entries": [{"ts": "2027-01-02T09:00:00Z", "level": "warn", "event": "test_warn"}]}, "", ""
            return 404, None, "", "not_found"

        with unittest.mock.patch("poller.http_json_request", side_effect=_fake_http):
            r_rooms = runner.dispatch_http_request(self.store, "GET", "/api/v1/instances/ic-det/rooms")
            self.assertEqual(r_rooms["statusCode"], 200)
            d_rooms = json.loads(r_rooms["body"])
            self.assertEqual(d_rooms["rooms_catalog"][0]["room_name"], "Спальня")

            r_logs = runner.dispatch_http_request(self.store, "GET", "/api/v1/instances/ic-det/logs", query_params={"level": "warn", "tail": "10"})
            self.assertEqual(r_logs["statusCode"], 200)
            d_logs = json.loads(r_logs["body"])
            self.assertEqual(d_logs["entries"][0]["event"], "test_warn")

        # 401 clears trust
        with unittest.mock.patch("poller.http_json_request", return_value=(401, {"ok": False, "error": "unknown_kid"}, "", "")):
            r_rev = runner.dispatch_http_request(self.store, "GET", "/api/v1/instances/ic-det/rooms")
            self.assertEqual(r_rev["statusCode"], 401)
            self.assertTrue(json.loads(r_rev["body"])["revoked"])
            self.assertEqual(self.store.get_instance("ic-det")["trusted_kid"], "")


    def test_v0313_smart_poll_scoped_logs_health_modal_and_3level_accordion(self) -> None:
        from unittest.mock import patch

        self.store.upsert_ha_host(ha_id="ha-1", name="Main HA", internal_host="ha-1.local", ha_url="http://ha-1.local:8123")
        self.store.upsert_instance(
            instance_id="ic-1",
            display_name="Smart-IC",
            service_type="ac",
            internal_url="http://smart-ic-1:8098",
            ha_id="ha-1",
            trusted_kid="kid-1",
        )
        # 1. Scoped logs (with device_id/room_alias) do NOT pollute system log health
        st, reason = poller._compute_log_health_from_entries([
            {"ts": "2099-01-01T10:00:00Z", "level": "warn", "event": "out_of_window_pending_off", "data": {"device_id": "bed"}},
            {"ts": "2027-01-02T08:00:00Z", "level": "warn", "event": "out_of_window_pending_off", "data": {"device_id": "bed"}},
        ])
        self.assertEqual(st, "healthy")
        self.assertEqual(reason, "")

        # 2. Details tab: no UUID/Host ID row, has _initDetails auto-load, smart poll_one in header
        r_det = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "details", "instance_id": "ic-1"})
        self.assertEqual(r_det["statusCode"], 200)
        self.assertNotIn("UUID / Host ID", r_det["body"])
        self.assertIn('"iid": "ic-1"', r_det["body"])
        self.assertIn('name="action" value="poll_one"', r_det["body"])

        # 3. Hosts tab: header poll button uses poll_hosts
        r_hosts = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "hosts"})
        self.assertIn('name="action" value="poll_hosts"', r_hosts["body"])

        # 4. Settings tab: header poll button disabled
        r_set = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "settings"})
        self.assertIn('disabled', r_set["body"])

        # 5. POST /api/v1/instances/ic-1/poll returns JSON snapshot
        with patch("runner.poll_instance", return_value={"instance_id": "ic-1", "online": True, "http_status": 200, "version": "2.0.78", "health_state": "healthy", "polled_at": "2027-01-02T09:45:00Z"}):
            r_poll = runner.dispatch_http_request(self.store, "POST", "/api/v1/instances/ic-1/poll")
            self.assertEqual(r_poll["statusCode"], 200)
            d_poll = json.loads(r_poll["body"])
            self.assertTrue(d_poll["ok"])
            self.assertEqual(d_poll["snapshot"]["version"], "2.0.78")

    def test_v0314_tab_order_room_badges_popover_and_log_filters(self) -> None:
        self.store.upsert_instance(
            instance_id="ic-1",
            display_name="Smart-IC",
            service_type="ac",
            internal_url="http://ha-d1:8098",
            trusted_kid="kid-1",
        )
        r_det = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "details", "instance_id": "ic-1"})
        self.assertEqual(r_det["statusCode"], 200)
        body = r_det["body"]
        # Tab order: Хосты -> Инстансы -> Подробно -> Настройки
        idx_h = body.index('href="/?tab=hosts"')
        idx_m = body.index('href="/?tab=main"')
        idx_d = body.index('href="/?tab=details"')
        idx_s = body.index('href="/?tab=settings"')
        self.assertTrue(idx_h < idx_m < idx_d < idx_s)

        # Log filters present with expected defaults
        self.assertIn('id="fLogDateFrom"', body)
        self.assertIn('id="fLogSeverity"', body)
        self.assertIn('id="fLogScope"', body)
        self.assertIn('<option value="warning" selected>', body)
        self.assertIn('<option value="system" selected>', body)

        # Room title emphasis, room log badge aggregation, and pair popover outside </details>
        self.assertIn("room-title-wrap", body)
        self.assertIn("roomLogWorst", body)
        self.assertIn("'</details>' +\n            logUi.pop", body)
        self.assertIn("reloadDetailsLogs", body)

        # /api/v1/instances/{id}/logs forwards since param
        seen_urls = []
        def _fake_http(url, method="GET", body_text="", headers=None, timeout=8.0):
            seen_urls.append(url)
            return 200, {"ok": True, "entries": []}, "", ""
        with unittest.mock.patch("poller.http_json_request", side_effect=_fake_http), unittest.mock.patch("poller.build_controller_auth_headers", return_value={"Authorization": "Bearer t"}):
            r_logs = runner.dispatch_http_request(
                self.store, "GET", "/api/v1/instances/ic-1/logs",
                query_params={"level": "warn,error", "tail": "300", "since": "2027-01-01T00:00:00Z"},
            )
            self.assertEqual(r_logs["statusCode"], 200)
            self.assertTrue(any("since=2027-01-01T00%3A00%3A00Z" in u for u in seen_urls))


    def test_v0315_prana_nested_state_weather_date_range_and_room_icon(self) -> None:
        self.store.upsert_instance(
            instance_id="pr-det",
            display_name="Prana",
            service_type="ventilation",
            internal_url="http://ha-d1:8099",
            trusted_kid="kid-pr15",
        )
        r_det = runner.dispatch_http_request(self.store, "GET", "/", query_params={"tab": "details", "instance_id": "pr-det"})
        self.assertEqual(r_det["statusCode"], 200)
        body = r_det["body"]
        self.assertIn("detailsWeatherKv", body)
        self.assertIn("fLogDateFrom", body)
        self.assertIn("fLogDateTo", body)
        self.assertIn("p.last_sensor", body)
        self.assertIn("p.state", body)
        self.assertIn("border-top: 1px solid #f0f2f5", body)
        self.assertIn('polygon points="12,3 3,7.5 3,16.5 12,12"', body)


    def test_v0316_fetch_instance_rooms_forwards_weather(self) -> None:
        self.store.upsert_instance(
            instance_id="ic-w1",
            display_name="Smart-IC Weather",
            service_type="ac",
            internal_url="http://ha-d1:8098",
            trusted_kid="kid-w1",
        )
        weather_payload = {
            "source": "weather",
            "entity_id": "weather.forecast_home",
            "outdoor_temp_c": 11.4,
            "weather_state": "cloudy",
            "safety_enabled": True,
            "safety_blocked": False,
        }

        def _fake_http(url: str, **_kwargs):
            if url.endswith("/api/v1/rooms"):
                return 200, {"ok": True, "rooms": [], "rooms_catalog": [], "room_sensors": [], "weather": weather_payload}, "", ""
            return 404, {}, "", "not_found"

        with unittest.mock.patch("poller.http_json_request", side_effect=_fake_http), unittest.mock.patch(
            "poller.build_controller_auth_headers", return_value={"Authorization": "Bearer tok"}
        ):
            r = runner.dispatch_http_request(self.store, "GET", "/api/v1/instances/ic-w1/rooms")
        self.assertEqual(r["statusCode"], 200)
        body = json.loads(r["body"])
        self.assertTrue(body["ok"])
        self.assertEqual(body["weather"], weather_payload)


if __name__ == "__main__":
    unittest.main()
# BUILD_END: bld-20270102T1035Z-7b9d2e4a | tests/test_superadmin.py | test v0.3.16 weather forwarding in /api/v1/instances/{id}/rooms
