"""Regression tests using synthetic, non-identifying FRITZ!OS data."""
import importlib.util
from pathlib import Path
import unittest

# Load the pure parser without requiring a running Home Assistant installation.
path = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon/inetov.py"
spec = importlib.util.spec_from_file_location("inetov", path)
inetov = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inetov)


def row(text, value):
    return {"text": text, "value": value}


def response(connection):
    return {"pid": "inetOv", "data": {"connectionData": connection}}


class TestInetOv(unittest.TestCase):
    def test_observed_structure(self):
        data = inetov.parse_inetov(response({
            "infoLeft": {
                "details": [
                    row("Modem-Software-Version:", "1.2.3_test"),
                    row("Hersteller/Modell:", "SFP example"),
                ],
                "moreDetails": {
                    "title": "SFP-Modul: FRITZ!SFP GPON",
                    "details": {
                        "2": row("PON-Seriennummer:", "TEST-SERIAL"),
                        "3": row("Steckverbinder:", "LC/APC"),
                        "4": row("Lasertemperatur:", "45.2°C"),
                        "5": row("Versorgungsspannung des Lasers:", "3,3 V"),
                    },
                },
            },
            "infoMiddle": {
                "details": [
                    row("Glasfaser-Internet:", "aktiv"),
                    row("Verbindungsdauer:", "4 Tage, 13 Stunden, 13 Minuten"),
                    row("Verbindungstyp:", "GPON (ITU G.984)"),
                ],
                "chartData": {"max": 1000, "values": [1, 2, 3]},
                "upDownInfos": {"details": [
                    {"text": "Wellenlänge:", "usValue": "1310 nm", "dsValue": "1490 nm"},
                    {"text": "Sendeleistung:", "usValue": "2.5 dBm",
                     "textDs": "Empfangsleistung:", "dsValue": "-11,6 dBm"},
                ]},
            },
            "infoRight": {
                "details": [row("Hersteller/Modell:", "Example OLT"), row("Versionsnummer:", "10")],
                "moreDetails": {"details": [row("PonID:", "TEST-PON")]},
            },
            "line": [{"state": "ready", "trainState": "aktiv",
                      "trainStatePrefix": "Glasfaser-Internet:"}],
            "dsRate": "2,50 Gbit/s",
            "usRate": "1,25 Gbit/s",
        }))
        values = {key: item["value"] for key, item in data.items()}
        self.assertEqual(values, {
            "olt_manufacturer": "Example OLT", "olt_version": "10", "pon_id": "TEST-PON",
            "modem_software_version": "1.2.3_test", "module_type": "FRITZ!SFP GPON",
            "gpon_serial": "TEST-SERIAL", "sfp_connector": "LC/APC",
            "sfp_temperature": 45.2, "sfp_voltage": 3.3, "fiber_internet_status": "aktiv",
            "fiber_connection_uptime": 393180, "fiber_mode": "GPON (ITU G.984)",
            "fiber_line_state": "ready", "tx_wavelength": 1310, "rx_wavelength": 1490,
            "tx_power": 2.5, "rx_power": -11.6, "connection_rate_down": 2.5,
            "connection_rate_up": 1.25,
        })
        self.assertEqual(data["fiber_connection_uptime"]["unit"], "s")
        self.assertEqual(data["connection_rate_down"]["unit"], "Gbit/s")
        self.assertIn("infoRight", data["olt_manufacturer"]["source"])
        self.assertIn("infoLeft", data["modem_software_version"]["source"])
        self.assertNotIn("module_manufacturer", data)

    def test_olt_never_from_sfp(self):
        data = inetov.parse_inetov(response({
            "infoLeft": {"details": [row("Hersteller/Modell:", "SFP"), row("Versionsnummer:", "9")]},
            "infoRight": {"details": None},
        }))
        self.assertNotIn("olt_manufacturer", data)
        self.assertNotIn("olt_version", data)

    def test_missing_and_malformed(self):
        for invalid in [None, [], {}, {"data": []}, response({
            "infoLeft": {"details": 1, "moreDetails": []},
            "infoMiddle": {"details": [None, row("Verbindungsdauer:", "unknown")],
                           "upDownInfos": {"details": [{"text": "Wellenlänge:", "usValue": "bad nm"}]}},
            "infoRight": {"details": [row("Hersteller/Modell:", {}), row("Versionsnummer:", " ")]},
            "line": [{"state": None}, {"state": "ready"}], "dsRate": "not a rate",
        })]:
            self.assertEqual(inetov.parse_inetov(invalid), {})

    def test_duration(self):
        for value, seconds in [
            ("0 Sekunden", 0), ("1 Tag, 1 Stunde, 1 Minute, 1 Sekunde", 90061),
            ("2 Stunden und 3 Minuten", 7380), ("4 Tage, 13 Stunden, 13 Minuten", 393180),
            ("1 Minute, 2 Minuten", None), ("nicht verfügbar", None), ("3 Minuten?", None),
        ]:
            with self.subTest(value=value):
                self.assertEqual(inetov.parse_duration(value), seconds)

    def test_explicit_binary_status(self):
        for value, expected in [("aktiv", True), ("inaktiv", False), (" AKTIV ", True),
                                ("ready", None), ("unbekannt", None), (None, None)]:
            self.assertIs(inetov.internet_active(value), expected)

    def test_line_fallback_not_counted_as_internet_status_without_label(self):
        self.assertEqual(inetov.parse_inetov(response({"line": [{"state": "ready", "trainState": "aktiv"}]}))
                         ["fiber_line_state"]["value"], "ready")
        self.assertNotIn("fiber_internet_status", inetov.parse_inetov(response(
            {"line": [{"state": "ready", "trainState": "aktiv"}]})))
        data = inetov.parse_inetov(response({
            "line": [{"state": "ready", "trainState": "inaktiv", "trainStatePrefix": "Glasfaser-Internet:",
                      "time": "0 Sekunden", "timePrefix": "Verbindungsdauer:"}],
        }))
        self.assertEqual(data["fiber_internet_status"]["value"], "inaktiv")
        self.assertEqual(data["fiber_connection_uptime"]["value"], 0)

    def test_merge_keeps_existing_sources_and_accepts_zero(self):
        overview = inetov.parse_inetov(response({
            "infoMiddle": {"upDownInfos": {"details": [
                {"text": "Sendeleistung:", "usValue": "0 dBm",
                 "textDs": "Empfangsleistung:", "dsValue": "-10 dBm"},
            ]}},
            "infoRight": {"details": [row("Hersteller/Modell:", "Example OLT")]},
            "dsRate": "2,50 Gbit/s",
        }))
        data = {"rx_power": {"value": -12, "source": "fiberFiber"},
                "tx_power": {"value": None, "source": "TR-064"},
                "connection_rate_down": {"value": 2500000, "source": "TR-064"}}
        inetov.merge_inetov(data, overview)
        self.assertEqual(data["rx_power"], {"value": -12, "source": "fiberFiber"})
        self.assertEqual(data["tx_power"]["value"], 0)
        self.assertEqual(data["connection_rate_down"]["value"], 2500000)
        self.assertEqual(data["olt_manufacturer"]["value"], "Example OLT")


if __name__ == "__main__":
    unittest.main()
