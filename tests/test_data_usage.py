"""Calendar usage tests with artificial 64-bit totals (no router information)."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon/data_usage.py"
spec = importlib.util.spec_from_file_location("data_usage", path)
usage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(usage)


def stamp(text):
    return datetime.fromisoformat(text).astimezone(timezone.utc)


def advance(state, down, up, when, zone="Europe/Berlin"):
    return usage.update_usage(state, {"download": down, "upload": up}, stamp(when), zone)


class DataUsageTests(unittest.TestCase):
    def test_explicit_64_bit_fields_only(self):
        counters = usage.parse_consumption_counters({
            "NewX_AVM_DE_TotalBytesReceived64": "12345678901234",
            "NewX_AVM_DE_TotalBytesSent64": "9876543210",
            "NewTotalBytesReceived": "12",
            "NewTotalBytesSent": "34",
            "NewDNSServer1": "192.0.2.53",
        })
        self.assertEqual(counters, {"download": 12345678901234, "upload": 9876543210})
        self.assertEqual(usage.parse_consumption_counters({"NewTotalBytesReceived": "10",
            "NewBytesSent": "100"}), {})
        for invalid in [True, -1, "1.5", "nan", 1.0, {}, None, str(2**64)]:
            self.assertEqual(usage.parse_consumption_counters({
                "NewX_AVM_DE_TotalBytesReceived64": invalid}), {})
        self.assertEqual(usage.parse_consumption_counters({
            "NewX_AVM_DE_TotalBytesSent64": "0"}), {"upload": 0})

    def test_first_sample_is_baseline_and_exact_large_integer_delta(self):
        initial = 2**60
        state, result = advance({}, initial, initial, "2026-12-21T11:00:00+01:00")
        self.assertEqual(len(result), 12)
        self.assertTrue(all(item["value"] == 0 and item["partial"] for item in result.values()))
        state, result = advance(state, initial + 12345, initial + 23456, "2026-12-21T11:01:00+01:00")
        for period in usage.PERIODS:
            self.assertEqual(result[f"data_usage_{period}_download"]["value"], 12345)
            self.assertEqual(result[f"data_usage_{period}_upload"]["value"], 23456)
            self.assertEqual(result[f"data_usage_{period}_total"]["value"], 35801)
        self.assertIn("TotalBytesReceived64", result["data_usage_day_download"]["source"])

    def test_restart_recovers_delta_with_serialized_state(self):
        state, _ = advance({}, 100000, 200000, "2026-12-21T11:00:00+01:00")
        state, _ = advance(state, 105000, 204000, "2026-12-21T11:01:00+01:00")
        state = json.loads(json.dumps(state))
        _, values = advance(state, 110000, 214000, "2026-12-21T13:00:00+01:00")
        self.assertEqual(values["data_usage_day_total"]["value"], 24000)
        self.assertEqual(values["data_usage_year_total"]["value"], 24000)

    def test_counter_drop_retains_sum_and_skips_unobservable_interval(self):
        state, _ = advance({}, 1000, 1000, "2026-12-21T11:00:00+01:00")
        state, _ = advance(state, 2000, 2000, "2026-12-21T11:01:00+01:00")
        state, result = advance(state, 30, 2500, "2026-12-21T11:02:00+01:00")
        self.assertEqual(result["data_usage_day_download"]["value"], 1000)
        self.assertTrue(result["data_usage_day_download"]["partial"])
        self.assertEqual(result["data_usage_day_upload"]["value"], 1500)
        _, result = advance(state, 230, 2700, "2026-12-21T11:03:00+01:00")
        self.assertEqual(result["data_usage_day_total"]["value"], 2900)

    def test_unavailable_direction_recovers_without_fake_combined_total(self):
        state, _ = advance({}, 100, 200, "2026-12-21T11:00:00+01:00")
        state, result = advance(state, 150, None, "2026-12-21T11:01:00+01:00")
        self.assertEqual(set(result), {f"data_usage_{p}_download" for p in usage.PERIODS})
        self.assertEqual(state["directions"]["upload"]["last_counter"], 200)
        _, result = advance(state, 200, 400, "2026-12-21T11:02:00+01:00")
        self.assertEqual(result["data_usage_day_total"]["value"], 300)

    def test_midnight_and_monday_split_at_local_boundary(self):
        state, _ = advance({}, 10000, 20000, "2026-12-20T23:58:00+01:00")
        state, result = advance(state, 14000, 24000, "2026-12-21T00:02:00+01:00")
        for period in ("day", "week"):
            self.assertEqual(result[f"data_usage_{period}_total"]["value"], 4000)
            self.assertFalse(result[f"data_usage_{period}_total"]["partial"])
            self.assertTrue(result[f"data_usage_{period}_total"]["estimated"])
            self.assertEqual(result[f"data_usage_{period}_total"]["period_start"], "2026-12-21T00:00:00+01:00")
        for period in ("month", "year"):
            self.assertEqual(result[f"data_usage_{period}_total"]["value"], 8000)
        _, result = advance(state, 15000, 25000, "2026-12-21T00:03:00+01:00")
        self.assertEqual(result["data_usage_day_total"]["value"], 6000)

    def test_month_and_year_rollover(self):
        state, _ = advance({}, 100, 100, "2026-12-31T23:59:00+01:00")
        _, result = advance(state, 300, 500, "2027-01-01T00:01:00+01:00")
        for period in ("day", "month", "year"):
            self.assertEqual(result[f"data_usage_{period}_total"]["value"], 300)
            self.assertEqual(result[f"data_usage_{period}_total"]["period_start"], "2027-01-01T00:00:00+01:00")
            self.assertTrue(result[f"data_usage_{period}_total"]["estimated"])
        self.assertEqual(result["data_usage_week_total"]["value"], 600)
        self.assertEqual(result["data_usage_week_total"]["period_start"], "2026-12-28T00:00:00+01:00")

    def test_dst_spring_change_uses_actual_elapsed_time(self):
        # Berlin advances from 02:00 to 03:00 on 29 March 2026.
        state, _ = advance({}, 100, 100, "2026-03-28T23:00:00+01:00")
        _, result = advance(state, 400, 400, "2026-03-29T03:00:00+02:00")
        # Of the three elapsed hours, two were in the new local day.
        self.assertEqual(result["data_usage_day_total"]["value"], 400)
        self.assertTrue(result["data_usage_day_total"]["estimated"])

    def test_reset_after_boundary_marks_new_period_partial(self):
        state, _ = advance({}, 1000, 1000, "2026-12-20T23:59:00+01:00")
        _, values = advance(state, 50, 50, "2026-12-21T00:01:00+01:00")
        self.assertEqual(values["data_usage_day_total"]["value"], 0)
        self.assertTrue(values["data_usage_day_total"]["partial"])

    def test_duplicate_and_backward_clock_samples_do_not_move_baseline(self):
        state, _ = advance({}, 100, 200, "2026-12-21T11:00:00+01:00")
        for when in ["2026-12-21T11:00:00+01:00", "2026-12-21T10:59:00+01:00"]:
            new, result = advance(state, 200, 300, when)
            self.assertEqual(new, state)
            self.assertEqual(result, {})
        _, values = advance(state, 200, 300, "2026-12-21T11:01:00+01:00")
        self.assertEqual(values["data_usage_day_total"]["value"], 200)

    def test_timezone_changed_rebaselines_without_double_count(self):
        state, _ = advance({}, 100, 100, "2026-12-21T11:00:00+01:00")
        _, values = advance(state, 200, 200, "2026-12-21T11:01:00+01:00", zone="UTC")
        self.assertEqual(values["data_usage_day_total"]["value"], 0)
        self.assertTrue(values["data_usage_day_total"]["partial"])
        self.assertEqual(values["data_usage_day_total"]["period_start"], "2026-12-21T00:00:00+00:00")


if __name__ == "__main__":
    unittest.main()
