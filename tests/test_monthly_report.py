"""Calendar reports use observed values, never original sensitive payloads."""
import ast
from datetime import datetime, timedelta, timezone
import importlib
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon"
PACKAGE = "monthly_report_test_package"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
with patch.dict(sys.modules, {PACKAGE: package}):
    mh = importlib.import_module(PACKAGE + ".metric_history")
    mr = importlib.import_module(PACKAGE + ".monthly_report")

UTC = timezone.utc
DEC = datetime(2026, 12, 1, tzinfo=UTC)
JAN = datetime(2027, 1, 1, tzinfo=UTC)
NOW = JAN + timedelta(days=1, hours=12)


def new_history():
    return mh.MetricHistory(None, "private-icmp-target", NOW.timestamp())


def sample(stamp, **data):
    return {"measured_at": stamp.isoformat(), "download": 1000, "upload": 500,
            "server": "private-server.example", "profile": "gigabit_5", **data}


class MonthlyReportTests(unittest.TestCase):
    def test_calendar_boundaries_observed_weighted_values(self):
        history = new_history()
        for stamp, value in ((DEC-timedelta(minutes=1), -99),
                             (DEC, -10), (DEC+timedelta(minutes=1), -12),
                             (JAN-timedelta(minutes=1), -20), (JAN, -80)):
            history.add("rx_power", value, stamp.timestamp())
        report = mr.build_report(history, [], DEC, NOW)
        self.assertEqual(report["calendar_days"], 31)
        self.assertEqual(report["month"], "2026-12")
        self.assertTrue(report["complete_month"])
        self.assertEqual(report["metrics"]["rx_power"],
                         {"unit": "dBm", "count": 3, "days": 2,
                          "mean": -14, "min": -20, "max": -10})
        self.assertEqual(report["metrics"]["tx_power"],
                         {"unit": "dBm", "count": 0, "days": 0,
                          "mean": None, "min": None, "max": None})

    def test_utc_leap_month_and_rollover_from_local_time(self):
        now = datetime.fromisoformat("2028-03-01T00:15:00+01:00")
        self.assertEqual(mr.month_start(now), datetime(2028, 2, 1, tzinfo=UTC))
        report = mr.build_report(new_history(), [], mr.month_start(now), now)
        self.assertEqual(report["calendar_days"], 29)
        self.assertFalse(report["complete_month"])
        self.assertEqual(mr.completed_months(NOW)[-1], DEC)
        self.assertEqual(len(mr.completed_months(NOW)), 12)

    def test_speedtest_filter_and_no_sensitive_data(self):
        history = new_history()
        tests = [sample(DEC-timedelta(seconds=1), download=99),
                 sample(DEC, download=700, download_pct=70, latency=10),
                 sample(JAN-timedelta(seconds=1), download=900, latency=20, password="secret"),
                 sample(JAN, download=100), sample(DEC, download=None),
                 {"measured_at": DEC.isoformat(), "download": 500},
                 sample(DEC, upload=float("nan")), {"measured_at": "bad"}]
        report = mr.build_report(history, tests, DEC, NOW)
        self.assertEqual(report["speedtest"]["count"], 2)
        self.assertEqual(report["speedtest"]["metrics"]["download"]["mean"], 800)
        self.assertEqual(report["speedtest"]["metrics"]["download_pct"]["count"], 1)
        self.assertEqual(report["speedtest"]["metrics"]["latency"]["mean"], 15)
        serialized = json.dumps(report)
        for forbidden in ("private-server", "private-icmp-target", "password", "secret"):
            self.assertNotIn(forbidden, serialized)

    def test_month_preview_includes_current_observations_only(self):
        history = new_history()
        history.add("health_index", 97, JAN.timestamp())
        report = mr.build_report(history, [sample(NOW), sample(NOW+timedelta(hours=1))], JAN, NOW)
        self.assertFalse(report["complete_month"])
        self.assertEqual(report["speedtest"]["count"], 1)
        self.assertEqual(report["metrics"]["health_index"]["mean"], 97)
        self.assertEqual(report["metrics"]["health_index"]["days"], 1)

    def test_observed_fiber_status_never_assumes_unknown_is_down(self):
        for value, expected in (("aktiv", 100), ("inaktiv", 0), ("unknown", None), (None, None)):
            values = dict(mh.router_values({"fiber_internet_status": {"value": value}}))
            self.assertEqual(values.get("fiber_active_sample"), expected)

    def test_archive_empty_months_omitted_and_saved_month_immutable(self):
        history = new_history()
        history.add("rx_power", -11, DEC.timestamp())
        archive = mr.update_archive({}, history, [], NOW)
        self.assertEqual(list(archive), ["2026-12"])
        self.assertEqual(archive, mr.load_archive(json.loads(json.dumps(archive)), NOW))
        history.add("rx_power", -20, (DEC+timedelta(days=1)).timestamp())
        self.assertEqual(mr.update_archive(archive, history, [], NOW+timedelta(hours=1)), archive)
        # Later reset or pruning of source data does not alter the archived snapshot.
        self.assertEqual(mr.update_archive(archive, new_history(), [], NOW+timedelta(days=1)), archive)
        self.assertEqual(mr.load_archive(archive, NOW+timedelta(days=370)), {})

    def test_invalid_archive_rejected_and_unknown_fields_stripped(self):
        archive = mr.update_archive({}, new_history(), [sample(DEC)], NOW)
        row = archive["2026-12"]
        row["password"] = "secret"
        row["metrics"]["rx_power"]["raw"] = "secret"
        cleaned = mr.load_archive(archive, NOW)
        self.assertNotIn("secret", json.dumps(cleaned))
        row["speedtest"]["metrics"]["download"]["mean"] = float("inf")
        self.assertEqual(mr.load_archive(archive, NOW), {})

    def test_backfill_only_observed_completed_months(self):
        history = new_history()
        for dt in (DEC-timedelta(days=1), DEC, JAN):
            history.add("tx_power", 2, dt.timestamp())
        archive = mr.update_archive({}, history, [], NOW)
        self.assertEqual(set(archive), {"2026-11", "2026-12"})
        self.assertNotIn("2027-01", archive)

    def test_websocket_admin_entry_and_availability_checks(self):
        tree = ast.parse((ROOT / "__init__.py").read_text())
        fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                  and node.name == "websocket_monthly_reports")
        fn.decorator_list = []
        ns = {"DOMAIN": "fritzbox_gpon", "websocket_api": types.SimpleNamespace(ERR_UNAUTHORIZED="unauthorized")}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "<handler>", "exec"), ns)
        handler = ns[fn.name]
        route = MagicMock()
        entry = types.SimpleNamespace(entry_id="entry", domain="fritzbox_gpon")
        hass = types.SimpleNamespace(config_entries=MagicMock(), data={"fritzbox_gpon": {"entry": route}})
        hass.config_entries.async_get_entry.return_value = entry
        connection = MagicMock()
        message = {"id": 1, "entry_id": "entry"}
        connection.user.is_admin = False
        handler(hass, connection, message)
        connection.send_error.assert_called_once_with(1, "unauthorized", "Not authorized")
        route.monthly_reports.query.assert_not_called()
        connection.user.is_admin = True
        handler(hass, connection, message)
        route.monthly_reports.query.assert_called_once()
        connection.send_result.assert_called_once_with(1, route.monthly_reports.query.return_value)
        connection.reset_mock()
        entry.domain = "other"
        handler(hass, connection, message)
        connection.send_error.assert_called_once()
        connection.send_result.assert_not_called()


class MonthlyCoordinatorTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.store = MagicMock(async_load=AsyncMock(return_value=None), async_save=AsyncMock())
        self.track = MagicMock()
        storage = types.ModuleType("homeassistant.helpers.storage")
        storage.Store = MagicMock(return_value=self.store)
        event = types.ModuleType("homeassistant.helpers.event")
        event.async_track_time_interval = self.track
        with patch.dict(sys.modules, {PACKAGE: package, PACKAGE+".metric_history": mh,
                                      PACKAGE+".monthly_report": mr,
                                      "homeassistant.helpers.storage": storage,
                                      "homeassistant.helpers.event": event}):
            self.mod = importlib.import_module(PACKAGE+".monthly_report_coordinator")
        self.mod.Store = storage.Store
        self.mod.async_track_time_interval = self.track
        self.history = new_history()
        self.history.add("rx_power", -11, DEC.timestamp())
        self.router = types.SimpleNamespace(history=types.SimpleNamespace(history=self.history),
                                            speedtest=types.SimpleNamespace(history=[]))
        self.reports = self.mod.MonthlyReports(None, types.SimpleNamespace(entry_id="entry"), self.router)

    async def test_start_creates_and_schedules_report_without_polling(self):
        with patch.object(self.mod, "datetime", MagicMock(now=lambda *_: NOW)):
            await self.reports.async_start()
            self.assertEqual(self.reports.query()["archive"][0]["month"], "2026-12")
        self.store.async_save.assert_awaited_once()
        self.assertEqual(self.track.call_args.args[2].total_seconds(), 3600)
        await self.reports._refresh(NOW+timedelta(hours=1))
        self.store.async_save.assert_awaited_once()
        await self.reports.async_stop()
        self.track.return_value.assert_called_once()

    async def test_save_failure_retries_without_publishing_unsaved_report(self):
        self.store.async_save.side_effect = [OSError, None]
        await self.reports._refresh(NOW)
        self.assertEqual(self.reports.archive, {})
        await self.reports._refresh(NOW+timedelta(hours=1))
        self.assertIn("2026-12", self.reports.archive)
        await self.reports.async_stop()
        await self.reports._refresh(NOW+timedelta(days=40))
        self.assertEqual(self.store.async_save.await_count, 2)
