"""Privacy-preserving incident reports and bounded delivery queue."""
from math import isfinite
import re
from uuid import uuid4

from .diagnosis import EVENT_STATES, QUALITY_FIELDS, STATUS, WINDOWS

CRITICAL = {"fiber_inactive", "optical_critical", "target_down_fiber_active",
            "target_down_fiber_unknown", "quality_critical"}
WARNING = {"optical_warning", "quality_warning"}
RETRY_SECONDS = 300
MAX_QUEUE = 10
MAX_AGE = 86400


def validate_script(value):
    value = value.strip()
    if value and (not re.fullmatch(r"script\.[a-z0-9_]+", value)
                  or value in {"script.turn_on", "script.turn_off", "script.toggle", "script.reload"}):
        raise ValueError("Invalid script entity ID")
    return value


def numeric(value):
    return type(value) in (int, float) and isfinite(value)


def make_report(data, now, started=None):
    """Allowlist safe observations; never copy arbitrary attributes."""
    status = data.get("diagnosis_status", {})
    code = status.get("code")
    code = code if code in STATUS else "unknown"
    evidence = {k: status.get(k) if status.get(k) in allowed else "Unbekannt"
                for k, allowed in EVENT_STATES.items()}
    stats = {}
    for window in WINDOWS:
        values = {}
        for field in QUALITY_FIELDS:
            metric = data.get(f"diagnosis_{window}_{field}", {})
            v = metric.get("value")
            if numeric(v) and v >= 0:
                values[field] = v
            rounds = metric.get("rounds")
            if type(rounds) is int and rounds > 0:
                values["rounds"] = rounds
        stats[window] = values
    events = []
    for event in status.get("events", [])[-12:]:
        kind = event.get("kind")
        if kind in EVENT_STATES and numeric(event.get("time")) and 0 < event["time"] <= now:
            if event.get("before") in EVENT_STATES[kind] and event.get("after") in EVENT_STATES[kind]:
                events.append({k: event[k] for k in ("kind", "time", "before", "after")})
    measurements = {}
    for key in ("rx_power_dbm", "tx_power_dbm", "rx_margin_db", "tx_margin_db",
                "ping_avg_ms", "jitter_ms", "packet_loss_percent"):
        v = data.get("fault_measurements", {}).get(key)
        if numeric(v):
            measurements[key] = v
    return {"version": 1, "report_id": uuid4().hex, "created_at": now,
            "observed_since": started, "diagnosis": code, "evidence": evidence,
            "statistics": stats, "events": events, "measurements": measurements,
            "note": "ICMP-Prüfziel ohne Antwort ist kein Beweis für einen Internetausfall."}


def source_for(code):
    if code == "fiber_inactive" or code in {"optical_critical", "optical_warning"}:
        return "router"
    return "icmp"


def recovered(code, evidence, warnings):
    if code == "fiber_inactive":
        return evidence.get("fiber") == "aktiv"
    if code.startswith("optical_"):
        return evidence.get("optical") in ({"Normal"} if warnings else {"Normal", "Warnung"})
    return evidence.get("icmp") in ({"Gut"} if warnings else {"Gut", "Warnung"})


class IncidentTracker:
    """Require repeated independent observations, never a timer alone."""
    def __init__(self, state, delay, warnings=False):
        self.state = state
        self.delay = delay
        self.warnings = warnings
        self.candidate = None

    def observe(self, data, now, source, max_gap):
        status = data.get("diagnosis_status", {})
        code = status.get("code", "unknown")
        eligible = CRITICAL | WARNING if self.warnings else CRITICAL
        latched = self.state.get("latched")
        if latched:
            if recovered(latched, status, self.warnings) and source == source_for(latched):
                self.state.pop("latched", None)
            else:
                return None
        if code not in eligible:
            self.candidate = None
            return None
        if source != source_for(code):
            # A different source cannot confirm a repeated observation.
            if self.candidate and self.candidate[0] != code:
                self.candidate = None
            return None
        if (not self.candidate or self.candidate[0] != code
                or not 0 < now - self.candidate[2] <= max_gap):
            self.candidate = (code, now, now)
            return None
        _, start, _ = self.candidate
        self.candidate = (code, start, now)
        if now - start < self.delay:
            return None
        self.state["latched"] = code
        self.candidate = None
        return make_report(data, now, start)


def enqueue(state, report, script, automatic):
    if not script:
        return False
    queue = state.setdefault("queue", [])
    if len(queue) >= MAX_QUEUE:
        state["status"] = "queue_full"
        return False
    queue.append({"report": report, "script": script, "automatic": automatic, "retry_at": 0})
    state["status"] = "queued"
    return True


def prune_queue(state, script, automatic, now):
    """Never reroute reports to a new script or send removed consent."""
    old = state.get("queue", [])
    queue = [entry for entry in old if entry["script"] == script and script
             and (automatic or not entry["automatic"])
             and 0 <= now - entry["report"]["created_at"] <= MAX_AGE]
    state["queue"] = queue
    if len(queue) != len(old):
        state["status"] = "discarded"
    return queue
