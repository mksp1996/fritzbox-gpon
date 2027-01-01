"""Synthetic tests for bounded observations, persistence and history authorization."""
import ast
import importlib
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon"
PACKAGE = "metric_history_test_package"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
with patch.dict(sys.modules, {PACKAGE: package}):
    mh = importlib.import_module(PACKAGE + ".metric_history")

NOW = 1_800_000_000  # aligned to a minute and an hour


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.history = mh.MetricHistory(None, "test-target", NOW)

    def test_duplicates_missing_and_nonfinite_are_not_observations(self):
        self.assertTrue(self.history.add("rx_power", -12.0, NOW))
        for value in (None, float("nan"), float("inf"), True, "12"):
            self.assertFalse(self.history.add("rx_power", value, NOW + 60))
        self.assertFalse(self.history.add("rx_power", -9, NOW + 30))
        self.assertFalse(self.history.add("rx_power", -9, NOW - 60))
        self.assertFalse(self.history.add("password", 10, NOW))
        self.assertTrue(self.history.add("rx_power", -15, NOW + 120))
        result = self.history.query("rx_power", "1h", NOW + 180)
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["mean"], -13.5)
        self.assertEqual(result["min"], -15)
        self.assertEqual(result["max"], -12)
        self.assertEqual(result["points"][1][0] - result["points"][0][0], 120000)

    def test_24_hour_chart_reduces_points_without_losing_extrema(self):
        for offset, value in [(0, 10), (60, 20), (600, 100)]:
            self.history.add("tx_power", value, NOW + offset)
        data = self.history.query("tx_power", "24h", NOW + 700)
        self.assertEqual(data["step_ms"], 300000)
        self.assertEqual(data["points"][0][1:], [15, 10, 20, 2])
        self.assertEqual(data["count"], 3)
        self.assertEqual(data["points"][1][0] - data["points"][0][0], 600000)

    def test_hour_and_day_aggregates_use_observation_count(self):
        for offset, value in [(0, 10), (60, 20), (3600, 100)]:
            self.history.add("internet_ping", value, NOW + offset)
        hourly = self.history.query("internet_ping", "7d", NOW + 3700)
        self.assertEqual(hourly["points"][0][1:], [15, 10, 20, 2])
        self.assertEqual(hourly["count"], 3)
        self.assertAlmostEqual(hourly["mean"], 130 / 3)
        daily = self.history.query("internet_ping", "365d", NOW + 3700)
        self.assertEqual(daily["count"], 3)
        self.assertEqual(daily["step_ms"], 86400000)

    def test_restart_roundtrip_and_target_change(self):
        for key in ("internet_ping", "rx_power"):
            self.history.add(key, 0.1, NOW)
            self.history.add(key, 0.1, NOW + 60)
            self.history.add(key, 0.1, NOW + 120)
        stored = json.loads(json.dumps(self.history.snapshot()))
        restored = mh.MetricHistory(stored, "test-target", NOW + 150)
        self.assertFalse(restored.add("rx_power", 0.11, NOW + 130))
        self.assertEqual(restored.query("rx_power", "7d", NOW + 180)["count"], 3)
        changed = mh.MetricHistory(stored, "different-target", NOW + 180)
        self.assertEqual(changed.query("internet_ping", "365d", NOW + 180)["count"], 0)
        self.assertEqual(changed.query("rx_power", "365d", NOW + 180)["count"], 3)

    def test_retention_and_bucket_limits(self):
        for day in range(400):
            self.history.add("tx_power", day / 100, NOW + day * mh.DAY)
        end = NOW + 399 * mh.DAY
        tiers = self.history.series["tx_power"]
        for tier, (step, retention) in mh.TIERS.items():
            self.assertLessEqual(len(tiers[tier]), retention // step + 1)
        self.assertEqual(self.history.query("tx_power", "24h", end)["count"], 2)
        self.assertEqual(self.history.query("tx_power", "365d", end)["count"], 366)
        self.assertEqual(self.history.query("tx_power", "24h", end + 2 * mh.DAY)["count"], 0)

    def test_corrupt_storage_is_filtered(self):
        stored = {"target": "test-target", "series": {"rx_power": {
            "minute": [[NOW, 1, -12, -12, -12], [NOW + 60, 1, 0, 0, 0],
                       [NOW - 60, 0, 0, 0, 0], ["invalid"], [NOW - 120, 1, 4, 10, 20]],
            "day": "invalid"}, "password": {"minute": [[NOW, 1, 1, 1, 1]]}}}
        loaded = mh.MetricHistory(stored, "test-target", NOW)
        self.assertEqual(loaded.query("rx_power", "24h", NOW)["count"], 1)
        self.assertNotIn("password", loaded.snapshot()["series"])

    def test_native_rate_conversion(self):
        values = dict(mh.router_values({"connection_rate_down": {"value": 2_500_000, "unit": "bit/s"},
            "connection_rate_up": {"value": 1.25, "unit": "Gbit/s"},
            "internet_bandwidth_download": {"value": 1100, "unit": "Mbit/s"},
            "rx_power": {"value": -12}, "sfp_temperature": {"value": 45.2}}))
        self.assertEqual(values["connection_rate_down"], 2.5)
        self.assertEqual(values["connection_rate_up"], 1.25)
        self.assertEqual(values["internet_bandwidth_download"], 1100)
        self.assertEqual(values["sfp_temperature"], 45.2)


class AuthorizationTests(unittest.TestCase):
    def test_websocket_permissions_and_entry_scope(self):
        # Exercise the actual handler body with mocked HA registration/permissions.
        tree = ast.parse((ROOT / "__init__.py").read_text())
        fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                  and node.name == "websocket_metric_history")
        fn.decorator_list = []
        ns = {"DOMAIN": "fritzbox_gpon", "POLICY_READ": "read",
              "websocket_api": types.SimpleNamespace(ERR_UNAUTHORIZED="unauthorized"),
              "_get_panel_entities": lambda hass, entry: {"rx_power": "sensor.actual_rx"}}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "<handler>", "exec"), ns)
        handler = ns[fn.name]
        route = MagicMock()
        entry = types.SimpleNamespace(entry_id="entry", domain="fritzbox_gpon")
        hass = types.SimpleNamespace(config_entries=MagicMock(), data={"fritzbox_gpon": {"entry": route}})
        hass.config_entries.async_get_entry.return_value = entry
        connection = MagicMock()
        message = {"id": 1, "entry_id": "entry", "key": "rx_power", "period": "365d"}
        connection.user.permissions.check_entity.return_value = False
        handler(hass, connection, message)
        connection.send_error.assert_called_once_with(1, "unauthorized", "Not authorized")
        route.history.query.assert_not_called()
        connection.user.permissions.check_entity.assert_called_once_with("sensor.actual_rx", "read")
        connection.user.permissions.check_entity.return_value = True
        handler(hass, connection, message)
        route.history.query.assert_called_once_with("rx_power", "365d")
        connection.send_result.assert_called_once_with(1, route.history.query.return_value)
        connection.reset_mock()
        entry.domain = "other"
        handler(hass, connection, message)
        connection.send_error.assert_called_once()
        connection.send_result.assert_not_called()


class CoordinatorTests(unittest.IsolatedAsyncioTestCase):
    async def test_listeners_save_and_invalid_observations(self):
        from datetime import datetime, timezone
        store = MagicMock()
        store.async_load = AsyncMock(return_value=None)
        store.async_save = AsyncMock()
        fake_storage = types.ModuleType("homeassistant.helpers.storage")
        fake_storage.Store = MagicMock(return_value=store)
        class DataUpdateCoordinator:
            def __init__(self, *args, **kwargs):
                self.data = {}
            def async_set_updated_data(self, data):
                self.data = data
        fake_coordinator = types.ModuleType("homeassistant.helpers.update_coordinator")
        fake_coordinator.DataUpdateCoordinator = DataUpdateCoordinator
        modules = {PACKAGE: package, PACKAGE + ".metric_history": mh,
                   "homeassistant.helpers.update_coordinator": fake_coordinator,
                   "homeassistant.helpers.storage": fake_storage}
        with patch.dict(sys.modules, modules):
            hc = importlib.import_module(PACKAGE + ".history_coordinator")
        quality = MagicMock(enabled=True, target="test-target", last_update_success=True,
            data={"internet_ping": {"value": 5, "target": "test-target",
                 "measured_at": datetime.fromtimestamp(NOW, timezone.utc).isoformat()}})
        health = MagicMock(last_update_success=True, data={"health_index":{"value": 90, "coverage": 90}})
        router = MagicMock(last_update_success=True, data={"rx_power": {"value": -11},
            "rx_signal_margin": {"value": 4, "unit": "dB", "measured_power_dbm": -9,
            "lower_threshold_dbm": -13, "upper_threshold_dbm": -5,
            "measurement_source": "NewOpticalSignalLevel"}},
                           quality=quality, health=health)
        with patch.object(hc, "time", return_value=NOW):
            coordinator = hc.HistoryCoordinator(None, types.SimpleNamespace(entry_id="entry"), router)
            await coordinator.async_start()
            self.assertEqual(coordinator.query("rx_power", "24h")["count"], 1)
            self.assertEqual(coordinator.query("rx_signal_margin", "24h")["count"], 1)
            self.assertEqual(coordinator.data["rx_trend_status"]["value"], "Lernphase")
            self.assertEqual(coordinator.query("internet_ping", "24h")["count"], 1)
            self.assertEqual(coordinator.query("health_index", "24h")["count"], 0)
            coordinator._quality_updated()
            self.assertEqual(coordinator.query("internet_ping", "24h")["count"], 1)
        with patch.object(hc, "time", return_value=NOW+120):
            router.last_update_success = False
            coordinator._router_updated()
            self.assertEqual(coordinator.data["rx_trend_status"]["value"], "Nicht verfügbar")
            self.assertNotIn("optical_trend_warning", coordinator.data)
            quality.data["internet_ping"]["target"] = "other"
            coordinator._quality_updated()
            health.data["health_index"]["coverage"] = 100
            coordinator._health_updated()
            self.assertEqual(coordinator.query("health_index", "24h")["count"], 1)
            self.assertEqual(coordinator.query("rx_power", "24h")["count"], 1)
            self.assertEqual(coordinator.query("internet_ping", "24h")["count"], 1)
        self.assertEqual(store.async_delay_save.call_count, 1)
        await coordinator.async_stop()
        store.async_save.assert_awaited_once()
        for source in (router, quality, health):
            source.async_add_listener.return_value.assert_called_once()
