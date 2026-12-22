"""Tests for linking to the actual GPON device, not the config entry."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location(
    "panel_device",
    Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon/panel_device.py",
)
panel_device = importlib.util.module_from_spec(spec)
spec.loader.exec_module(panel_device)


class PanelDeviceTests(unittest.TestCase):
    def test_selects_matching_device_id(self):
        actual = SimpleNamespace(id="device-123", identifiers={("fritzbox_gpon", "entry-123")})
        other = SimpleNamespace(id="other", identifiers={("other", "entry-123")})
        self.assertEqual(
            panel_device.select_panel_device_id([other, actual], "fritzbox_gpon", "entry-123"),
            "device-123",
        )

    def test_missing_or_unrelated_devices(self):
        other = SimpleNamespace(id="entry-123", identifiers={("fritzbox_gpon", "entry-456")})
        self.assertIsNone(panel_device.select_panel_device_id([], "fritzbox_gpon", "entry-123"))
        self.assertIsNone(panel_device.select_panel_device_id([other], "fritzbox_gpon", "entry-123"))

    def test_ambiguous_match_returns_none(self):
        devices = [
            SimpleNamespace(id=device_id, identifiers={("fritzbox_gpon", "entry-123")})
            for device_id in ["one", "two"]
        ]
        self.assertIsNone(panel_device.select_panel_device_id(devices, "fritzbox_gpon", "entry-123"))
