"""ICMP measurements with synthetic round-trip times."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("internet_quality", Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon/internet_quality.py")
quality = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quality)


class QualityTests(unittest.TestCase):
    def measure(self, rtts, sent=5):
        return quality.summarize_probe("1.1.1.1", sent, rtts, "2026-01-01T00:00:00+00:00")

    def test_normal(self):
        data = self.measure([10, 12, 14, 11, 13])
        for key, value in {"internet_ping": 13, "internet_ping_avg": 12,
                           "internet_ping_min": 10, "internet_ping_max": 14,
                           "internet_jitter": 2.25, "internet_packet_loss": 0,
                           "internet_reachable": True, "internet_quality_status": "Gut"}.items():
            self.assertEqual(data[key]["value"], value)
            self.assertEqual(data[key]["target"], "1.1.1.1")

    def test_loss(self):
        self.assertEqual(self.measure([10]*4)["internet_quality_status"]["value"], "Warnung")
        self.assertEqual(self.measure([10]*3)["internet_quality_status"]["value"], "Kritisch")
        self.assertEqual(self.measure([10]*3)["internet_packet_loss"]["value"], 40)

    def test_no_response(self):
        data = self.measure([])
        self.assertEqual(data["internet_packet_loss"]["value"], 100)
        self.assertIs(data["internet_reachable"]["value"], False)
        self.assertEqual(data["internet_quality_status"]["value"], "Keine Antwort")
        self.assertNotIn("internet_ping", data)
        self.assertNotIn("internet_jitter", data)

    def test_one_response(self):
        data = self.measure([8])
        self.assertNotIn("internet_jitter", data)
        self.assertEqual(data["internet_ping"]["value"], 8)

    def test_thresholds(self):
        self.assertEqual(self.measure([50]*5)["internet_quality_status"]["value"], "Warnung")
        self.assertEqual(self.measure([100]*5)["internet_quality_status"]["value"], "Kritisch")
        self.assertEqual(self.measure([1, 31, 1, 31, 1])["internet_quality_status"]["value"], "Kritisch")

    def test_invalid_or_local_send_error(self):
        for rtts, sent in [([], 0), ([10], 4), ([10]*6, 5), ([-1], 5), ([float("nan")], 5), ([True], 5)]:
            self.assertEqual(self.measure(rtts, sent), {})

    def test_target(self):
        self.assertEqual(quality.validate_target(" 1.1.1.1 "), "1.1.1.1")
        self.assertEqual(quality.validate_target("2606:4700:4700::1111"), "2606:4700:4700::1111")
        for value in ["example.com", "0.0.0.0", "127.0.0.1", "224.0.0.1", "::", "1.1.1.1; ls"]:
            with self.assertRaises(ValueError):
                quality.validate_target(value)


if __name__ == "__main__":
    unittest.main()
