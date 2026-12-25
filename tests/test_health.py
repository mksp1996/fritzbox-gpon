"""Synthetic health evidence; no network or Home Assistant required."""
import importlib.util
from pathlib import Path
from datetime import datetime, timezone
import unittest

spec = importlib.util.spec_from_file_location("health", Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon/health.py")
health = importlib.util.module_from_spec(spec)
spec.loader.exec_module(health)
NOW = 1_800_000_000
CURRENT = datetime.fromtimestamp(NOW, timezone.utc).isoformat()
OLD = datetime.fromtimestamp(NOW-90000, timezone.utc).isoformat()


def values(**kwargs):
    return {k: {"value": v} for k,v in kwargs.items()}


def good_router():
    return values(optical_signal_status="Normal", fiber_internet_status="aktiv")


def good_quality():
    return {**values(internet_ping_avg=10, internet_jitter=2),
            "internet_packet_loss": {"value": 0, "measured_at": CURRENT}}


def good_speed():
    return values(speedtest_status="success", speedtest_measured_at=CURRENT,
                  speedtest_download_pct=100, speedtest_upload_pct=100)


class HealthTests(unittest.TestCase):
    def test_complete_good(self):
        r=health.calculate(good_router(), good_quality(), good_speed(), 0, NOW)
        self.assertEqual((r["score"], r["coverage"], r["alert"]), (100,100,"Normal"))
        self.assertEqual(sum(v["weight"] for v in r["components"].values()),100)

    def test_missing_does_not_make_fake_zero_or_full_health(self):
        r=health.calculate({}, {}, {}, None, NOW)
        self.assertIsNone(r["score"])
        self.assertEqual(r["coverage"],0)
        r=health.calculate(good_router(), {}, {}, None, NOW)
        self.assertEqual((r["score"], r["coverage"], r["alert"]), (100,55,"Unvollständig"))
        self.assertIsNone(r["components"]["errors"]["score"])

    def test_optical_boundary_and_fiber_inactive_override(self):
        r=health.calculate(values(optical_signal_critical=True), {}, {}, None, NOW)
        self.assertEqual((r["score"],r["alert"]), (0,"Kritisch"))
        r=health.calculate({**good_router(), **values(fiber_internet_status="inaktiv")}, good_quality(),good_speed(),0,NOW)
        self.assertEqual((r["score"],r["alert"]), (0,"Kritisch"))
        r=health.calculate(values(optical_signal_status="Kritisch",fiber_internet_status="aktiv"),good_quality(),good_speed(),0,NOW)
        self.assertEqual(r["score"],24)

    def test_stale_and_failed_speedtest_excluded(self):
        stale=values(speedtest_status="success", speedtest_measured_at=OLD, speedtest_download_pct=99, speedtest_upload_pct=99)
        r=health.calculate(good_router(), {}, stale, None, NOW)
        self.assertEqual(r["coverage"],55)
        speed=good_speed();speed["speedtest_status"]["value"]="error"
        self.assertIsNone(health.calculate(good_router(),{},speed,None,NOW)["components"]["speed"]["score"])
        quality=good_quality();quality["internet_packet_loss"]["measured_at"]=OLD
        self.assertIsNone(health.calculate(good_router(),quality,{},None,NOW)["components"]["quality"]["score"])

    def test_no_reply_is_target_observation_not_fiber_failure(self):
        quality={"internet_packet_loss":{"value":100,"measured_at":CURRENT}}
        r=health.calculate(good_router(),quality,{},None,NOW)
        self.assertEqual(r["components"]["quality"]["score"],0)
        self.assertGreater(r["score"],0)
        self.assertIn("kein Beweis",r["components"]["quality"]["reason"])

    def test_packet_counter_reset_missing_or_no_traffic(self):
        sample=(100,100,10,10)
        self.assertIsNone(health.error_ratio(sample,sample))
        self.assertIsNone(health.error_ratio(sample,(1,1,1,1)))
        self.assertIsNone(health.error_ratio(None,sample))
        self.assertAlmostEqual(health.error_ratio(sample,(198,100,12,10)),2)
        self.assertIsNone(health.counter_sample(values(packets_sent=10)))

    def test_reconnects_are_observations(self):
        router=good_router()
        router["_connection_events"]=[{"timestamp":CURRENT,"type":"reconnected"},{"timestamp":OLD,"type":"reconnected"},{"timestamp":CURRENT,"type":"recovered"}]
        r=health.calculate(router, {}, {}, None, NOW)
        self.assertEqual(r["components"]["stability"]["score"],80)

    def test_thresholds_and_speed_cap(self):
        speed=good_speed();speed["speedtest_download_pct"]["value"]=120
        self.assertEqual(health.calculate(good_router(),good_quality(),speed,0,NOW)["score"],100)
        r=health.calculate(good_router(),good_quality(),good_speed(),2,NOW,warning=99,critical=98)
        self.assertEqual(r["alert"],"Kritisch")

    def test_history_bounded_with_missing_gaps(self):
        history=[]
        for i in range(160):
            history=health.append_history(history,{"score":90,"coverage":100},NOW+i*600)
        self.assertEqual(len(history),144)
        history=health.append_history(history,{"score":None,"coverage":0},NOW+159*600)
        self.assertEqual(len(history),144)
        self.assertIsNone(history[-1][1])
