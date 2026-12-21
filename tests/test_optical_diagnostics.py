"""Optical reserve and warning tests with artificial FRITZ!Box measurements."""
import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon/optical_diagnostics.py"
spec = importlib.util.spec_from_file_location("optical_diagnostics", path)
diagnostics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diagnostics)


def item(value, source, unit="dBm"):
    return {"value": value, "unit": unit, "source": source}


def sample(rx=-12.0, tx=2.0, rx_min=-28.0, rx_max=-8.0, tx_min=0.0, tx_max=5.0):
    data = {}
    for direction, values in (("rx", (rx, rx_min, rx_max)), ("tx", (tx, tx_min, tx_max))):
        for suffix, value, source in zip(("_power", "_power_min", "_power_max"), values, diagnostics.FIELDS[direction]):
            data[direction + suffix] = item(value, source)
    return data


def overview_item(direction, power):
    field = "dsValue" if direction == "rx" else "usValue"
    return item(power, f"data.lua?page=inetOv (connectionData.infoMiddle.upDownInfos.details.{field})")


def value(result, key):
    return result[key]["value"]


class OpticalDiagnosticsTests(unittest.TestCase):
    def test_normal_margins_and_binary_flags(self):
        data = sample()
        result = diagnostics.evaluate_optical_diagnostics(data)
        self.assertEqual(value(result, "rx_signal_margin"), 4)
        self.assertEqual(value(result, "tx_signal_margin"), 2)
        self.assertEqual(result["rx_signal_margin"]["unit"], "dB")
        self.assertEqual(value(result, "optical_signal_status"), "Normal")
        for direction in ("rx", "tx", "optical"):
            self.assertFalse(value(result, direction + "_signal_warning"))
            self.assertFalse(value(result, direction + "_signal_critical"))
        self.assertEqual(result["tx_signal_margin"]["lower_threshold_dbm"], 0)
        self.assertEqual(result["rx_signal_margin"]["measurement_source"], "NewOpticalSignalLevel")
        self.assertNotIn("rx_signal_margin", data)  # pure, no changes to old sensors

    def test_margin_takes_both_boundaries_and_correct_dB_not_dBm(self):
        for rx, expected in [(-27.5, 0.5), (-8.5, 0.5), (-29, -1), (-7.5, -0.5)]:
            with self.subTest(rx=rx):
                result = diagnostics.evaluate_optical_diagnostics(sample(rx=rx))
                self.assertEqual(value(result, "rx_signal_margin"), expected)
                self.assertEqual(result["rx_signal_margin"]["unit"], "dB")

    def test_exact_warning_and_critical_boundaries(self):
        for rx, expected, warning, critical in [
            (-26.999, "Normal", False, False),
            (-27, "Warnung", True, False),
            (-27.999, "Warnung", True, False),
            (-28, "Kritisch", True, True),
            (-8, "Kritisch", True, True),
            (-7, "Kritisch", True, True),
        ]:
            with self.subTest(rx=rx):
                result = diagnostics.evaluate_optical_diagnostics(sample(rx=rx))
                self.assertEqual(value(result, "rx_signal_status"), expected)
                self.assertEqual(value(result, "optical_signal_status"), expected)
                self.assertIs(value(result, "rx_signal_warning"), warning)
                self.assertIs(value(result, "rx_signal_critical"), critical)
        result = diagnostics.evaluate_optical_diagnostics(sample(rx=-27, tx=5.1))
        self.assertEqual(value(result, "optical_signal_status"), "Kritisch")
        self.assertTrue(value(result, "tx_signal_critical"))
        self.assertFalse(value(result, "rx_signal_critical"))

    def test_missing_reversed_equal_and_malformed_limits_are_unknown(self):
        for lower, upper in [(None, -8), (-28, None), (0, 0), (-8, -28), (-28, -28),
                             ("-28", -8), (True, -8), (float("nan"), -8), (-28, float("inf"))]:
            with self.subTest(lower=lower, upper=upper):
                result = diagnostics.evaluate_optical_diagnostics(sample(rx_min=lower, rx_max=upper))
                for key in ("rx_signal_margin", "rx_signal_status", "rx_signal_warning", "rx_signal_critical",
                            "optical_signal_status", "optical_signal_warning", "optical_signal_critical"):
                    self.assertNotIn(key, result)
                self.assertEqual(value(result, "tx_signal_status"), "Normal")

    def test_partial_diagnosis_proven_warning_without_false_all_clear(self):
        result = diagnostics.evaluate_optical_diagnostics(sample(rx=None, tx=0.4))
        self.assertTrue(value(result, "tx_signal_warning"))
        self.assertTrue(value(result, "optical_signal_warning"))
        self.assertNotIn("optical_signal_status", result)
        self.assertNotIn("optical_signal_critical", result)
        result = diagnostics.evaluate_optical_diagnostics(sample(rx=-28.5, tx=None))
        self.assertTrue(value(result, "optical_signal_critical"))
        self.assertEqual(value(result, "optical_signal_status"), "Kritisch")

    def test_current_inetov_preferred_over_hourly_chart_only_for_new_diagnosis(self):
        data = sample()
        data["rx_power"] = item(-50, "data.lua?page=fiberStats (opt_ds)")
        result = diagnostics.evaluate_optical_diagnostics(data, {"rx_power": overview_item("rx", -12)})
        self.assertEqual(value(result, "rx_signal_status"), "Normal")
        self.assertEqual(result["rx_signal_margin"]["measured_power_dbm"], -12)
        self.assertEqual(data["rx_power"]["value"], -50)  # original reading untouched
        self.assertNotIn("rx_signal_status", diagnostics.evaluate_optical_diagnostics(data))

    def test_live_sfp_properties_preserve_existing_precedence(self):
        data = sample()
        data["rx_power"] = item(-27.5, "data.lua?page=fiberFiber (data.sfpProperties)")
        result = diagnostics.evaluate_optical_diagnostics(data, {"rx_power": overview_item("rx", -12)})
        self.assertEqual(value(result, "rx_signal_status"), "Warnung")
        self.assertEqual(value(result, "rx_signal_margin"), 0.5)
        self.assertEqual(result["rx_signal_margin"]["measurement_source"], "data.lua?page=fiberFiber (data.sfpProperties)")

    def test_valid_tr064_primary_and_explicit_web_zero(self):
        data = sample()
        result = diagnostics.evaluate_optical_diagnostics(data, {"rx_power": overview_item("rx", -50)})
        self.assertEqual(value(result, "rx_signal_status"), "Normal")
        data["tx_power"] = item(0, "NewTransmitOpticalLevel")
        self.assertNotIn("tx_signal_status", diagnostics.evaluate_optical_diagnostics(data))
        result = diagnostics.evaluate_optical_diagnostics(data, {"tx_power": overview_item("tx", 0)})
        self.assertEqual(value(result, "tx_signal_margin"), 0.0)
        self.assertEqual(value(result, "tx_signal_status"), "Kritisch")

    def test_wrong_units_sources_and_nonfinite_current_readings_are_rejected(self):
        for invalid in [item(-12, "unknown"), item(-12, "NewOpticalSignalLevel", "dB"),
                        item(float("inf"), "NewOpticalSignalLevel"), item(True, "NewOpticalSignalLevel"),
                        item("-12", "NewOpticalSignalLevel")]:
            data = sample()
            data["rx_power"] = invalid
            self.assertNotIn("rx_signal_status", diagnostics.evaluate_optical_diagnostics(data))
        data = sample()
        data["tx_power_min"] = item(0, "another_field")
        self.assertNotIn("tx_signal_margin", diagnostics.evaluate_optical_diagnostics(data))

    def test_empty_data_does_not_invent_diagnosis(self):
        for data in ({}, None, {"rx_power": item(-12, "NewOpticalSignalLevel")}):
            self.assertEqual(diagnostics.evaluate_optical_diagnostics(data), {})


if __name__ == "__main__":
    unittest.main()
