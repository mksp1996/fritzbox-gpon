"""Speedtest coordinator tests with local Home Assistant test doubles."""
import asyncio
from datetime import datetime, timezone
import importlib
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch


class HomeAssistantError(Exception):
    pass


class FakeCoordinator:
    def __init__(self, hass, *_args, **_kwargs):
        self.hass = hass
        self.data = None

    def async_set_updated_data(self, data):
        self.data = data


def module(name, **kwargs):
    obj = types.ModuleType(name)
    obj.__dict__.update(kwargs)
    return obj


class SpeedtestCoordinatorTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        package = module("speedtest_coordinator_test_package", __path__=[
            str(Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon")])
        self.store = types.SimpleNamespace(async_load=AsyncMock(return_value=[]), async_save=AsyncMock())
        self.track = Mock(return_value=Mock())
        dependencies = {
            package.__name__: package,
            "homeassistant": module("homeassistant"),
            "homeassistant.exceptions": module("homeassistant.exceptions", HomeAssistantError=HomeAssistantError),
            "homeassistant.helpers": module("homeassistant.helpers"),
            "homeassistant.helpers.event": module("homeassistant.helpers.event", async_track_time_interval=self.track),
            "homeassistant.helpers.storage": module("homeassistant.helpers.storage", Store=Mock(return_value=self.store)),
            "homeassistant.helpers.update_coordinator": module("homeassistant.helpers.update_coordinator", DataUpdateCoordinator=FakeCoordinator),
        }
        with patch.dict(sys.modules, dependencies):
            self.mod = importlib.import_module(package.__name__ + ".speedtest_coordinator")
        # Imported module is unique to this test suite. Rebind test doubles between tests.
        self.mod.Store = Mock(return_value=self.store)
        self.mod.async_track_time_interval = self.track
        self.hass = types.SimpleNamespace(data={}, async_create_task=asyncio.create_task)
        self.entry = types.SimpleNamespace(entry_id="entry", options={})
        self.router = types.SimpleNamespace(last_update_success=True, data={
            "internet_bandwidth_download": {"value": 1000},
            "internet_bandwidth_upload": {"value": 500},
        })

    def coordinator(self):
        return self.mod.SpeedtestCoordinator(self.hass, self.entry, self.router)

    async def test_default_does_not_run_on_start_or_refresh(self):
        coordinator = self.coordinator()
        with patch.object(self.mod, "measure", AsyncMock()) as measure:
            await coordinator.async_start()
            await coordinator._async_update_data()
            measure.assert_not_awaited()
        self.track.assert_not_called()
        self.assertEqual(coordinator.profile, "standard")

    async def test_schedule_uses_opt_in_profile_and_saves_references(self):
        self.entry.options = {"speedtest_auto": True, "speedtest_profile": "gigabit_5",
                              "speedtest_server_mode": "cloudflare", "speedtest_interval_hours": 12}
        coordinator = self.coordinator()
        await coordinator.async_start()
        self.track.assert_called_once()
        self.assertEqual(self.track.call_args.args[2].total_seconds(), 12 * 3600)

        async def measured(_servers, mode, profile, progress):
            self.assertEqual(mode, "cloudflare")
            self.assertEqual(profile, "gigabit_5")
            progress("download", 900)
            self.assertEqual(coordinator.data["speedtest_status"]["progress"]["rate"], 900)
            return {"download": 900, "upload": 400, "profile": profile,
                    "measured_at": datetime.now(timezone.utc).isoformat()}
        with patch.object(self.mod, "measure", AsyncMock(side_effect=measured)) as measure:
            await coordinator._scheduled(None)
            self.assertEqual(measure.await_count, 1)
            await coordinator._scheduled(None)  # cooldown, no queued retry
            self.assertEqual(measure.await_count, 1)
        self.assertEqual(coordinator.history[-1]["download_reference"], 1000)
        self.assertEqual(coordinator.history[-1]["upload_pct"], 80)
        self.assertEqual(coordinator.data["speedtest_status"]["progress"], {})
        self.store.async_save.assert_awaited_once()
        await coordinator.async_stop()
        self.assertIsNone(coordinator.unsubscribe)
        self.track.return_value.assert_called_once()

    async def test_failure_retains_history_and_clears_live_progress(self):
        coordinator = self.coordinator()
        await coordinator.async_start()
        coordinator.history = [{"download": 800}]
        with patch.object(self.mod, "measure", AsyncMock(side_effect=ValueError("test"))):
            with self.assertRaises(HomeAssistantError):
                await coordinator.async_run(profile="gigabit_10")
        self.assertEqual(coordinator.data["speedtest_status"]["value"], "error")
        self.assertEqual(coordinator.data["speedtest_status"]["progress"], {})
        self.assertEqual(coordinator.data["speedtest_download"]["value"], 800)
        self.assertFalse(coordinator.gate["running"])
        self.store.async_save.assert_not_awaited()

    async def test_cancel_releases_gate_and_does_not_store_partial_test(self):
        coordinator = self.coordinator()
        await coordinator.async_start()
        started = asyncio.Event()
        async def measured(*_args):
            started.set()
            await asyncio.sleep(100)
        with patch.object(self.mod, "measure", AsyncMock(side_effect=measured)):
            task = asyncio.create_task(coordinator.async_run(profile="gigabit_3"))
            await started.wait()
            with self.assertRaises(HomeAssistantError):
                await coordinator.async_run()
            await coordinator.async_stop()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertFalse(coordinator.gate["running"])
        self.assertEqual(coordinator.data["speedtest_status"]["progress"], {})
        self.store.async_save.assert_not_awaited()

    async def test_invalid_profile_rejected_before_network(self):
        coordinator = self.coordinator()
        with patch.object(self.mod, "measure", AsyncMock()) as measure:
            with self.assertRaises(HomeAssistantError):
                await coordinator.async_run(profile="bad")
            measure.assert_not_awaited()
        self.assertFalse(coordinator.gate.get("running", False))
