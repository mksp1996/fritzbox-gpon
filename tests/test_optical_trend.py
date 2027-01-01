"""Trend tests: only comparable, validated observations and explicit coverage."""
import importlib
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon"
PACKAGE = "optical_trend_test_package"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
with patch.dict(sys.modules, {PACKAGE: package}):
    trend = importlib.import_module(PACKAGE + ".optical_trend")
    mh = importlib.import_module(PACKAGE + ".metric_history")

END = 1_800_000_000
H = 3600


def margin(direction, value, low=-25, high=-5, source=None):
    if source is None:
        source = "NewOpticalSignalLevel" if direction == "rx" else "NewTransmitOpticalLevel"
    return {f"{direction}_signal_margin": {"value": value, "unit": "dB",
            "measured_power_dbm": low + value, "lower_threshold_dbm": low,
            "upper_threshold_dbm": high, "measurement_source": source}}


def rows(start, stop, value):
    return [[t, 1, value(t) if callable(value) else value,
             value(t) if callable(value) else value, value(t) if callable(value) else value]
            for t in range(start, stop, H)]


class TrendTests(unittest.TestCase):
    def short(self, recent, base=5):
        return rows(END-96*H, END-24*H, base) + rows(END-24*H, END, recent)

    def test_stable_and_improved(self):
        for value in (5, 6, 4.2):
            r = trend.evaluate_direction(self.short(value), END, True)
            self.assertEqual(r["status"], "Unauffällig")
            self.assertIs(r["warning"], False)
            self.assertEqual(r["baseline_hours"], 72)
            self.assertEqual(r["recent_hours"], 24)

    def test_persistent_degradation_and_exact_boundary(self):
        r = trend.evaluate_direction(self.short(4), END, True)
        self.assertEqual(r["status"], "Verschlechterung")
        self.assertIs(r["warning"], True)
        self.assertEqual(r["change_db"], -1)
        self.assertEqual(r["affected_periods"], 4)

    def test_transient_disturbance_and_median_not_a_sustained_drop(self):
        r = trend.evaluate_direction(self.short(lambda t: 1 if t < END-18*H else 5), END, True)
        self.assertEqual(r["status"], "Beobachten")
        self.assertIs(r["warning"], False)
        self.assertEqual(r["affected_periods"], 1)

    def test_sparse_recent_and_baseline_do_not_clear_warning(self):
        for incomplete in (
            self.short(4)[:-5],  # last six-hour section largely missing
            self.short(4)[13:],  # first baseline day has only 11 observations
        ):
            r = trend.evaluate_direction(incomplete, END, True)
            self.assertEqual(r["status"], "Lernphase")
            self.assertIsNone(r["warning"])
            self.assertIsNone(r["change_db"])

    def test_partial_hour_not_used_and_current_invalid_is_unknown(self):
        complete = self.short(5) + rows(END, END+H, 0)
        self.assertEqual(trend.evaluate_direction(complete, END+100, True)["change_db"], 0)
        self.assertEqual(trend.evaluate_direction(self.short(3), END, False)["status"], "Nicht verfügbar")

    def test_slow_trend_older_reference(self):
        long = rows(END-15*24*H, END-8*24*H, 6) + self.short(4.5, 4.8)
        r = trend.evaluate_direction(long, END, True)
        self.assertEqual(r["reference_period"], "older_7d")
        self.assertEqual(r["change_db"], -1.5)
        self.assertTrue(r["warning"])
        self.assertEqual(r["baseline_hours"], 168)

    def test_long_reference_needs_five_observed_days(self):
        short = self.short(4.5, 4.8)
        long = rows(END-15*24*H, END-11*24*H, 6) + short
        r = trend.evaluate_direction(long, END, True)
        self.assertEqual(r["reference_period"], "72h")
        self.assertFalse(r["warning"])

    def test_reference_change_resets_only_comparable_series(self):
        h = mh.MetricHistory(None, "test-target", END)
        h.add("rx_power", -12, END-H)
        h.record_margins(margin("rx", 5), END-H)
        h.record_margins(margin("tx", 5), END-H)
        h.record_margins(margin("rx", 4, low=-26), END)
        self.assertEqual(h.query("rx_signal_margin", "7d", END)["count"], 1)
        self.assertEqual(h.query("tx_signal_margin", "7d", END)["count"], 1)
        self.assertEqual(h.query("rx_power", "7d", END)["count"], 1)
        h.record_margins(margin("rx", 4, low=-26, source="data.lua?page=fiberFiber (data.sfpProperties)"), END+H)
        self.assertEqual(h.query("rx_signal_margin", "7d", END+H)["count"], 1)

    def test_restart_preserves_reference_but_old_raw_power_not_imported(self):
        h = mh.MetricHistory(None, "test-target", END)
        h.add("rx_power", -12, END-H)
        h.record_margins(margin("rx", 5), END-H)
        stored = json.loads(json.dumps(h.snapshot()))
        restored = mh.MetricHistory(stored, "test-target", END)
        self.assertEqual(restored.query("rx_signal_margin", "7d", END)["count"], 1)
        self.assertFalse(restored.record_margins(margin("rx", 5), END-H))
        stored.pop("margin_references")
        old = mh.MetricHistory(stored, "test-target", END)
        self.assertEqual(old.query("rx_signal_margin", "7d", END)["count"], 0)
        self.assertEqual(old.query("rx_power", "7d", END)["count"], 1)

    def test_invalid_fallback_and_invalid_reserve_are_not_recorded(self):
        h = mh.MetricHistory(None, "test-target", END)
        for data in (margin("rx", 5, source="data.lua?page=fiberStats (opt_ds)"),
                     margin("rx", 5, low=-5, high=-25),
                     margin("rx", float("nan")), {"rx_signal_margin": {"value": 5}}):
            self.assertFalse(h.record_margins(data, END))
        data = margin("rx", 5)
        data["rx_signal_margin"]["value"] = 4
        self.assertFalse(h.record_margins(data, END))
        self.assertEqual(h.query("rx_signal_margin", "7d", END)["count"], 0)

    def test_overall_warning_three_valued(self):
        h = mh.MetricHistory(None, "test-target", END)
        data = margin("rx", 4)
        h.record_margins(data, END)
        h.series["rx_signal_margin"]["hour"] = self.short(4)
        result = trend.sensor_data(h, data, END)
        self.assertEqual(result["optical_trend_warning"]["value"], True)
        self.assertNotIn("tx_trend_warning", result)
        h.series["rx_signal_margin"]["hour"] = self.short(5)
        result = trend.sensor_data(h, data, END)
        self.assertNotIn("optical_trend_warning", result)
        self.assertNotIn("optical_trend_warning", trend.sensor_data(h, {}, END))
        data.update(margin("tx", 5))
        h.record_margins(data, END)
        h.series["tx_signal_margin"]["hour"] = self.short(5)
        result = trend.sensor_data(h, data, END)
        self.assertIs(result["optical_trend_warning"]["value"], False)
