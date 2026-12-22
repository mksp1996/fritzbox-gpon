"""Incident confirmation, redaction, refusal to reroute, delivery and retry."""
import asyncio
import importlib
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

# Import pure modules without requiring a Home Assistant installation.
package = types.ModuleType("fault_test_package")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon")]
sys.modules[package.__name__] = package
f = importlib.import_module("fault_test_package.fault_report")


def observation(code="fiber_inactive", fiber="inaktiv", optical="Normal", icmp="Gut"):
    return {"diagnosis_status": {"code": code, "fiber": fiber, "optical": optical, "icmp": icmp}}


class FaultTests(unittest.TestCase):
    def test_requires_fresh_matching_observations(self):
        state = {}
        tracker = f.IncidentTracker(state, 300)
        bad = observation()
        self.assertIsNone(tracker.observe(bad, 1000, "router", 150))
        for t in (1060, 1120, 1180, 1240, 1300):
            self.assertIsNone(tracker.observe(bad, t, "icmp", 150))
        self.assertIsNone(tracker.observe(bad, 1300, "router", 150))  # gap resets
        for t in (1360, 1420, 1480, 1540):
            self.assertIsNone(tracker.observe(bad, t, "router", 150))
        report = tracker.observe(bad, 1600, "router", 150)
        self.assertEqual(report["observed_since"], 1300)
        self.assertEqual(state["latched"], "fiber_inactive")
        self.assertIsNone(tracker.observe(bad, 1660, "router", 150))

    def test_restart_unknown_does_not_clear_latch(self):
        state = {"latched": "fiber_inactive"}
        tracker = f.IncidentTracker(state, 60)
        tracker.observe(observation("unknown", "Unbekannt"), 1000, "router", 150)
        self.assertIn("latched", state)
        tracker.observe(observation("good", "aktiv"), 1060, "icmp", 150)
        self.assertIn("latched", state)
        tracker.observe(observation("good", "aktiv"), 1120, "router", 150)
        self.assertNotIn("latched", state)
        tracker.observe(observation(), 1180, "router", 150)
        self.assertIsNotNone(tracker.observe(observation(), 1240, "router", 150))

    def test_warning_opt_in_and_no_unknown_alert(self):
        bad = observation("quality_warning", "aktiv", "Normal", "Warnung")
        for enabled in (False, True):
            tracker = f.IncidentTracker({}, 60, enabled)
            tracker.observe(bad, 1000, "icmp", 150)
            self.assertEqual(tracker.observe(bad, 1060, "icmp", 150) is not None, enabled)
        tracker = f.IncidentTracker({}, 60, True)
        for t in (1000, 1060, 1120):
            self.assertIsNone(tracker.observe(observation("unknown", "Unbekannt"), t, "router", 150))

    def test_report_allowlist(self):
        data = observation()
        data["diagnosis_status"].update({"ip": "PRIVATE_IP", "password": "SECRET", "events": [
            {"time": 900, "kind": "fiber", "before": "aktiv", "after": "inaktiv", "sid": "SECRET"},
            {"time": 900, "kind": "fiber", "before": "PRIVATE_IP", "after": "inaktiv"}]})
        data["diagnosis_24h_packet_loss"] = {"value": 20, "rounds": 5, "target": "PRIVATE_IP"}
        report = f.make_report(data, 1000, 900)
        self.assertEqual(report["statistics"]["24h"], {"packet_loss": 20, "rounds": 5})
        self.assertEqual(len(report["events"]), 1)
        self.assertNotIn("PRIVATE_IP", str(report))
        self.assertNotIn("SECRET", str(report))

    def test_queue_consent_and_expiry(self):
        state = {}
        report = f.make_report(observation(), 1000)
        self.assertFalse(f.enqueue(state, report, "", True))
        self.assertTrue(f.enqueue(state, report, "script.test", True))
        self.assertEqual(f.prune_queue(state, "script.test", True, 1100)[0]["report"], report)
        self.assertEqual(f.prune_queue(state, "script.other", True, 1100), [])
        f.enqueue(state, report, "script.test", True)
        self.assertEqual(f.prune_queue(state, "script.test", False, 1100), [])
        f.enqueue(state, report, "script.test", False)
        self.assertEqual(len(f.prune_queue(state, "script.test", False, 1100)), 1)
        self.assertEqual(f.prune_queue(state, "script.test", False, 1000+86401), [])

    def test_queue_bounded(self):
        state = {}
        for _ in range(f.MAX_QUEUE):
            self.assertTrue(f.enqueue(state, f.make_report(observation(), 1000), "script.test", True))
        self.assertFalse(f.enqueue(state, f.make_report(observation(), 1000), "script.test", True))
        self.assertEqual(state["status"], "queue_full")

    def test_script_validation(self):
        self.assertEqual(f.validate_script(" script.gpon_report "), "script.gpon_report")
        for value in ("notify.email", "http://example.org", "script.foo,script.bar", "script.reload"):
            with self.assertRaises(ValueError):
                f.validate_script(value)


class FakeStore:
    def __init__(self, *args):
        self.saved = None
    async def async_load(self):
        return self.saved
    async def async_save(self, state):
        self.saved = state
    def async_delay_save(self, fn, delay):
        self.saved = fn()


class FakeServices:
    def __init__(self):
        self.calls = []
        self.fail = False
    def has_service(self, domain, service):
        return True
    async def async_call(self, domain, service, data, blocking):
        self.calls.append((domain, service, data, blocking))
        if self.fail:
            raise OSError("offline")


class DeliveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        mocks = {"homeassistant.exceptions": types.SimpleNamespace(HomeAssistantError=RuntimeError),
                 "homeassistant.helpers.storage": types.SimpleNamespace(Store=FakeStore)}
        with patch.dict(sys.modules, mocks):
            self.module = importlib.import_module("fault_test_package.fault_report_coordinator")
        self.services = FakeServices()
        self.events = []
        self.hass = types.SimpleNamespace(services=self.services, async_create_task=asyncio.create_task,
                                         bus=types.SimpleNamespace(async_fire=lambda *args: self.events.append(args)))

    async def create(self, **options):
        entry = types.SimpleNamespace(entry_id="private-device-id", options=options)
        manager = self.module.FaultReporter(self.hass, entry, lambda: None)
        await manager.async_start()
        return manager

    async def test_default_local_only(self):
        manager = await self.create(fault_report_delay_minutes=1)
        with patch.object(self.module, "timestamp", side_effect=[1000, 1060]):
            manager.observe(observation(), "router")
            manager.observe(observation(), "router")
        self.assertEqual(len(self.events), 1)
        self.assertEqual(manager.snapshot()["status"], "local")
        self.assertEqual(self.services.calls, [])
        self.assertNotIn("private-device-id", str(self.events))
        await manager.async_stop()

    async def test_retry_and_handoff(self):
        manager = await self.create(fault_report_script="script.gpon", fault_report_auto=True,
                                    fault_report_delay_minutes=1)
        self.services.fail = True
        with patch.object(self.module, "timestamp", return_value=1000):
            manager.observe(observation(), "router")
        with patch.object(self.module, "timestamp", return_value=1060):
            manager.observe(observation(), "router")
            with self.assertLogs(self.module._LOGGER, "WARNING"):
                await manager.task
        self.assertEqual(manager.snapshot()["pending"], 1)
        self.assertEqual(manager.snapshot()["status"], "retry")
        with patch.object(self.module, "timestamp", return_value=1100):
            manager.observe(observation(), "router")
        self.assertEqual(len(self.services.calls), 1)
        self.services.fail = False
        with patch.object(self.module, "timestamp", return_value=1360):
            manager.observe(observation(), "router")
            await manager.task
        self.assertEqual(manager.snapshot()["pending"], 0)
        self.assertEqual(manager.snapshot()["status"], "handed_off")
        self.assertEqual(self.services.calls[0][2]["report_id"], self.services.calls[1][2]["report_id"])
        self.assertEqual(manager.store.saved["queue"], [])
        await manager.async_stop()

    async def test_manual_local_and_cooldown(self):
        manager = await self.create()
        with patch.object(self.module, "timestamp", return_value=1000):
            await manager.async_manual(observation())
            with self.assertRaises(RuntimeError):
                await manager.async_manual(observation())
        self.assertEqual(len(self.events), 1)
        self.assertFalse(self.services.calls)
        await manager.async_stop()
