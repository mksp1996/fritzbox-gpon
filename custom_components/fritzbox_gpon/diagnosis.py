"""Conservative connection diagnosis and bounded ICMP observation statistics."""
from datetime import datetime
from math import isfinite

SOURCE = "FRITZ!Box GPON Diagnose"
WINDOWS = {"24h": 24, "7d": 168, "30d": 720}
QUALITY_FIELDS = ("reachability", "packet_loss", "ping_avg", "jitter_avg", "interruptions", "no_reply_seconds")
WARNINGS = {"diagnosis_high_ping": ("internet_ping_avg", 50),
            "diagnosis_high_jitter": ("internet_jitter", 15),
            "diagnosis_packet_loss": ("internet_packet_loss", 0)}
STATUS = {
    "good": "Unauffällig", "fiber_inactive": "Glasfaser-Internet inaktiv",
    "optical_critical": "Optischer Grenzwert erreicht",
    "optical_warning": "Optische Signalwarnung",
    "target_down_fiber_active": "Prüfziel ohne Antwort (Glasfaser aktiv)",
    "target_down_fiber_unknown": "Prüfziel ohne Antwort (Glasfaserstatus unbekannt)",
    "quality_critical": "ICMP-Qualität kritisch",
    "quality_warning": "ICMP-Qualitätswarnung",
    "unknown": "Unvollständige Messdaten",
    "disabled": "ICMP-Prüfung deaktiviert",
}
EVENT_STATES = {
    "fiber": {"aktiv", "inaktiv", "Unbekannt"},
    "optical": {"Normal", "Warnung", "Kritisch", "Unbekannt"},
    "icmp": {"Gut", "Warnung", "Kritisch", "Keine Antwort", "Unbekannt", "Deaktiviert"},
}
MAX_GAP = 150   # seconds; never infer continuity over missed/disabled rounds


def value(data, key):
    item = (data or {}).get(key)
    return item.get("value") if isinstance(item, dict) else None


def number(data, key):
    v = value(data, key)
    return v if type(v) in (int, float) and isfinite(v) and v >= 0 else None


def item(v, **attrs):
    return {"value": v, "source": SOURCE, **attrs}


def classify(router, quality, enabled=True):
    """Report evidence, not an inferred provider failure."""
    fiber = value(router, "fiber_internet_status")
    fiber = fiber.strip().casefold() if isinstance(fiber, str) else None
    fiber = fiber if fiber in {"aktiv", "inaktiv"} else "Unbekannt"
    optical = value(router, "optical_signal_status")
    optical_warning = value(router, "optical_signal_warning")
    optical = optical if optical in ("Normal", "Warnung", "Kritisch") else "Unbekannt"
    if value(router, "optical_signal_critical") is True:
        optical = "Kritisch"
    elif optical == "Unbekannt" and optical_warning is True:
        optical = "Warnung"
    icmp = value(quality, "internet_quality_status") if enabled else "Deaktiviert"
    icmp = icmp if icmp in EVENT_STATES["icmp"] else "Unbekannt"
    if fiber == "inaktiv":
        code = "fiber_inactive"
    elif optical == "Kritisch" or value(router, "optical_signal_critical") is True:
        code = "optical_critical"
    elif icmp == "Keine Antwort":
        code = "target_down_fiber_active" if fiber == "aktiv" else "target_down_fiber_unknown"
    elif icmp == "Kritisch":
        code = "quality_critical"
    elif optical == "Warnung" or optical_warning is True:
        code = "optical_warning"
    elif icmp == "Warnung":
        code = "quality_warning"
    elif not enabled:
        code = "disabled"
    elif fiber == "aktiv" and optical == "Normal" and icmp == "Gut":
        code = "good"
    else:
        code = "unknown"
    evidence = {"fiber": fiber, "optical": optical, "icmp": icmp}
    data = {"diagnosis_status": item(STATUS[code], code=code, **evidence)}
    for key, (metric, threshold) in WARNINGS.items():
        n = number(quality, metric) if enabled else None
        if n is not None:
            data[key] = item(n > threshold if key == "diagnosis_packet_loss" else n >= threshold,
                             threshold=threshold, measurement=n)
    return data, evidence


def probe_timestamp(quality):
    try:
        dt = datetime.fromisoformat(quality["internet_packet_loss"]["measured_at"])
        return dt.timestamp() if dt.tzinfo else None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None


def record_probe(state, quality, previous, now):
    """Count each valid probe round once; estimate adjacent no-reply intervals."""
    ts = probe_timestamp(quality)
    loss = number(quality, "internet_packet_loss")
    if ts is None or not isfinite(ts) or not 0 <= now-ts <= 180 or loss is None or loss > 100:
        return None
    if ts <= state.get("last_probe", 0):
        return previous
    down = value(quality, "internet_reachable") is False
    if type(value(quality, "internet_reachable")) is not bool or down != (loss == 100):
        return None
    gap = ts-previous[0] if previous else 0
    contiguous = previous is not None and 0 < gap <= MAX_GAP
    previous_down = contiguous and previous[1]
    hour = str(int(ts//3600))
    bucket = state.setdefault("buckets", {}).setdefault(hour, [0, 0, 0.0, 0.0, 0, 0.0, 0, 0, 0.0])
    # rounds, reachable rounds, loss sum, ping sum/count, jitter sum/count, starts, observed no-reply span
    bucket[0] += 1
    bucket[1] += int(not down)
    bucket[2] += loss
    for key, pos in (("internet_ping_avg", 3), ("internet_jitter", 5)):
        n = number(quality, key)
        if n is not None and not down:
            bucket[pos] += n
            bucket[pos+1] += 1
    if down:
        bucket[7] += int(not previous_down)
        if previous_down:
            bucket[8] += gap
    state["last_probe"] = ts
    return (ts, down)


def prune(state, now):
    hour = int(now//3600)
    state["buckets"] = {k:v for k,v in state.get("buckets", {}).items()
                        if k.isdigit() and hour-720 <= int(k) <= hour and isinstance(v, list) and len(v)==9}
    state["events"] = [e for e in state.get("events", []) if now-2592000 <= e.get("time", 0) <= now][-20:]


def statistics(state, now):
    """Hour-bucket windows, observed rounds only, no extrapolated uptime."""
    hour = int(now//3600)
    result = {}
    for period, hours in WINDOWS.items():
        selected = [v for k,v in state.get("buckets", {}).items() if hour-hours <= int(k) <= hour]
        if not selected:
            continue
        sums = [sum(v[i] for v in selected) for i in range(9)]
        rounds, reaches, loss, ping, ping_n, jitter, jitter_n, interruptions, seconds = sums
        if not rounds:
            continue
        measures = {
            "reachability": round(100*reaches/rounds, 2),
            "packet_loss": round(loss/rounds, 2),
            "ping_avg": round(ping/ping_n, 2) if ping_n else None,
            "jitter_avg": round(jitter/jitter_n, 2) if jitter_n else None,
            "interruptions": interruptions,
            "no_reply_seconds": round(seconds),
        }
        for field, v in measures.items():
            if v is not None:
                result[f"diagnosis_{period}_{field}"] = item(v, rounds=rounds, window=period)
    return result


def record_events(state, previous, evidence, now):
    """Only store a bounded, fixed vocabulary (no raw device log or IP)."""
    if previous is not None:
        for kind, after in evidence.items():
            before = previous.get(kind)
            if before != after:
                state.setdefault("events", []).append({"time": now, "kind": kind, "before": before, "after": after})
    return dict(evidence)
