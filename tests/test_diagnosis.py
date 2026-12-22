"""Conservative status diagnosis and bounded ICMP statistics."""
import importlib.util
from pathlib import Path
import unittest
from datetime import datetime, timezone

path = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon/diagnosis.py"
spec = importlib.util.spec_from_file_location("diagnosis", path)
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


def data(**values):
    return {key: {"value": value} for key, value in values.items()}


def probe(ts, loss, ping=10, jitter=2):
    q = data(internet_packet_loss=loss, internet_reachable=loss < 100)
    q["internet_packet_loss"]["measured_at"] = datetime.fromtimestamp(ts, timezone.utc).isoformat()
    if loss < 100:
        q.update(data(internet_ping_avg=ping, internet_jitter=jitter))
    return q


class DiagnosisTests(unittest.TestCase):
    def code(self, router, quality, enabled=True):
        return d.classify(router, quality, enabled)[0]["diagnosis_status"]["code"]

    def test_no_assumption_on_missing_values(self):
        self.assertEqual(self.code({}, {}), "unknown")
        self.assertEqual(self.code({}, {}, False), "disabled")
        self.assertEqual(self.code({}, data(internet_quality_status="Gut")), "unknown")
        self.assertEqual(self.code(data(fiber_internet_status="aktiv", optical_signal_status="Normal"),
                                   data(internet_quality_status="Gut")), "good")

    def test_distinguishes_fiber_and_icmp(self):
        self.assertEqual(self.code(data(fiber_internet_status="inaktiv"),
                                   data(internet_quality_status="Keine Antwort")), "fiber_inactive")
        self.assertEqual(self.code(data(fiber_internet_status="aktiv"),
                                   data(internet_quality_status="Keine Antwort")), "target_down_fiber_active")
        self.assertEqual(self.code({}, data(internet_quality_status="Keine Antwort")), "target_down_fiber_unknown")
        self.assertEqual(self.code(data(optical_signal_warning=True), {}), "optical_warning")
        self.assertEqual(self.code(data(optical_signal_critical=True), {}), "optical_critical")

    def test_warnings_unknown_distinct_from_false(self):
        q = data(internet_ping_avg=50, internet_jitter=14, internet_packet_loss=20)
        result, _ = d.classify({}, q)
        self.assertIs(result["diagnosis_high_ping"]["value"], True)
        self.assertIs(result["diagnosis_high_jitter"]["value"], False)
        self.assertIs(result["diagnosis_packet_loss"]["value"], True)
        result, _ = d.classify({}, {}, True)
        self.assertNotIn("diagnosis_high_ping", result)
        result, _ = d.classify({}, q, False)
        self.assertNotIn("diagnosis_packet_loss", result)

    def test_sample_deduplicated_and_loss_weighted_by_round(self):
        state = {}
        ts = 1800000000
        prev = d.record_probe(state, probe(ts, 0), None, ts)
        prev = d.record_probe(state, probe(ts, 0), prev, ts+1)
        prev = d.record_probe(state, probe(ts+60, 100), prev, ts+60)
        prev = d.record_probe(state, probe(ts+120, 100), prev, ts+120)
        prev = d.record_probe(state, probe(ts+180, 20, 30, 8), prev, ts+180)
        stats = d.statistics(state, ts+180)
        for period in d.WINDOWS:
            prefix = "diagnosis_"+period+"_"
            expected = {"reachability":50, "packet_loss":55, "ping_avg":20,
                        "jitter_avg":5, "interruptions":1, "no_reply_seconds":60}
            for key, v in expected.items():
                self.assertEqual(stats[prefix+key]["value"], v)
                self.assertEqual(stats[prefix+key]["rounds"], 4)

    def test_gap_and_restart_never_count_unobserved_time(self):
        state = {}
        ts = 1800000000
        prev = d.record_probe(state, probe(ts, 100), None, ts)
        prev = d.record_probe(state, {}, prev, ts+60)
        prev = d.record_probe(state, probe(ts+120, 100), prev, ts+120)
        prev = d.record_probe(state, probe(ts+600, 100), prev, ts+600)
        stats = d.statistics(state, ts+600)
        self.assertEqual(stats["diagnosis_24h_no_reply_seconds"]["value"], 0)
        self.assertEqual(stats["diagnosis_24h_interruptions"]["value"], 3)
        self.assertNotIn("diagnosis_24h_ping_avg", stats)

    def test_stale_round_and_old_buckets_removed(self):
        state = {}
        ts = 1800000000
        self.assertIsNone(d.record_probe(state, probe(ts, 0), None, ts+181))
        self.assertEqual(d.statistics(state, ts), {})
        d.record_probe(state, probe(ts, 0), None, ts)
        d.prune(state, ts+31*86400)
        self.assertEqual(d.statistics(state, ts+31*86400), {})

    def test_events_bounded_and_no_raw_inputs(self):
        state = {}
        ts = 1800000000
        prev = None
        for i in range(25):
            _, evidence = d.classify(data(fiber_internet_status="aktiv" if i%2 else "inaktiv"), {})
            prev = d.record_events(state, prev, evidence, ts+i)
        d.prune(state, ts+25)
        self.assertEqual(len(state["events"]), 20)
        self.assertEqual(set(state["events"][-1]), {"time","kind","before","after"})
