"""Transparent, integration-defined health heuristic; not a GPON standard."""
from datetime import datetime
from math import isfinite

WEIGHTS = {"optical": 30, "stability": 25, "errors": 15, "quality": 20, "speed": 10}
SOURCE = "FRITZ!Box GPON Gesundheitsindex"
MAX_HISTORY = 144
BUCKET = 600
MIN_COVERAGE = 50
DEFAULT_WARNING = 75
DEFAULT_CRITICAL = 50
COUNTERS = ("packets_sent", "packets_received", "packet_errors_sent", "packet_errors_received")
SPEED_MAX_AGE = 86400


def value(data, key):
    item = (data or {}).get(key)
    return item.get("value") if isinstance(item, dict) else None


def number(v, lower=0, upper=None):
    if type(v) not in (int, float) or not isfinite(v) or v < lower or (upper is not None and v > upper):
        return None
    return v


def timestamp(v):
    try:
        dt = datetime.fromisoformat(v)
        return dt.timestamp() if dt.tzinfo else None
    except (TypeError, ValueError, OverflowError):
        return None


def fresh(v, now, max_age):
    ts = timestamp(v)
    return ts is not None and 0 <= now-ts <= max_age


def counter_sample(router):
    """Missing counters or non-integer counters cannot establish a baseline."""
    counts = tuple(value(router, key) for key in COUNTERS)
    if not all(type(v) is int and v >= 0 for v in counts):
        return None
    return counts


def error_ratio(previous, current):
    """Errors / (reported packets + errors), a heuristic for the sampled interval."""
    if previous is None or current is None or any(b < a for a, b in zip(previous, current)):
        return None
    ds, dr, es, er = (b-a for a, b in zip(previous, current))
    if ds+dr+es+er == 0:
        return None
    return 100 * (es+er) / (ds+dr+es+er)


def _component(score, reason):
    return {"score": score, "reason": reason}


def calculate(router, quality, speedtest, ratio, now, warning=DEFAULT_WARNING,
              critical=DEFAULT_CRITICAL):
    """Weight only available evidence; label incomplete results and known problems."""
    components = {}
    optical = value(router, "optical_signal_status")
    if value(router, "optical_signal_critical") is True or optical == "Kritisch":
        optical = "Kritisch"
    elif value(router, "optical_signal_warning") is True and optical is None:
        optical = "Warnung"
    components["optical"] = {
        "Normal": _component(100, "Gemeldete RX-/TX-Grenzwerte eingehalten."),
        "Warnung": _component(60, "Optische Reserve gering; Pegel und Steckverbindungen prüfen."),
        "Kritisch": _component(0, "Optischer Grenzwert erreicht; Glasfaserverbindung prüfen."),
    }.get(optical, _component(None, "Aktuelle Pegel oder gültige Grenzwerte fehlen."))

    fiber = value(router, "fiber_internet_status")
    fiber = fiber.strip().casefold() if isinstance(fiber, str) else None
    reconnects = sum(1 for event in (router or {}).get("_connection_events", [])
                     if isinstance(event, dict) and event.get("type") == "reconnected"
                     and fresh(event.get("timestamp"), now, 86400))
    if fiber == "inaktiv":
        components["stability"] = _component(0, "FRITZ!Box meldet Glasfaser-Internet inaktiv.")
    elif fiber == "aktiv":
        # Penalize only observed reconnects, not an assumed outage duration.
        components["stability"] = _component(max(0, 100-20*reconnects),
            f"Glasfaser aktiv; {reconnects} erkannte Neusynchronisierungen in 24 h (nur beobachtete Ereignisse).")
    else:
        components["stability"] = _component(None, "Aktueller Glasfaser-Internetstatus fehlt.")

    ratio = number(ratio, 0, 100)
    components["errors"] = (_component(round(max(0, 100-20*ratio)),
        f"Paketfehleranteil im letzten gültigen Zählerintervall: {ratio:.4f} %.")
        if ratio is not None else _component(None, "Zwei gültige, lückenlose Zählerstände mit Verkehr fehlen."))

    loss = number(value(quality, "internet_packet_loss"), 0, 100)
    ping = number(value(quality, "internet_ping_avg"))
    jitter = number(value(quality, "internet_jitter"))
    probe = (quality or {}).get("internet_packet_loss", {})
    if not isinstance(probe, dict) or not fresh(probe.get("measured_at"), now, 180) or loss is None:
        components["quality"] = _component(None, "Keine aktuelle ICMP-Messung.")
    elif loss == 100:
        components["quality"] = _component(0, "ICMP-Prüfziel antwortet nicht; kein Beweis für Providerausfall.")
    elif ping is None or jitter is None:
        components["quality"] = _component(None, "ICMP-Latenz oder Jitter fehlt.")
    else:
        score = 100 - min(60, loss) - min(25, max(0, ping-20)*.4) - min(15, max(0, jitter-5)*.6)
        components["quality"] = _component(round(max(0, score)), f"ICMP: {loss:g} % Verlust, {ping:g} ms Ping, {jitter:g} ms Jitter.")

    down = number(value(speedtest, "speedtest_download_pct"))
    up = number(value(speedtest, "speedtest_upload_pct"))
    if (value(speedtest, "speedtest_status") != "success"
            or not fresh(value(speedtest, "speedtest_measured_at"), now, SPEED_MAX_AGE)
            or down is None or up is None):
        components["speed"] = _component(None, "Kein erfolgreicher Speedtest mit beiden Bandbreitenreferenzen in 24 h.")
    else:
        components["speed"] = _component(round((min(100, down)+min(100, up))/2),
            f"Speedtest: {down:g} % Download und {up:g} % Upload der gemeldeten Maximalbandbreite. Messhost und Netzlast beachten.")

    coverage = sum(WEIGHTS[k] for k, item in components.items() if item["score"] is not None)
    if fiber == "inaktiv":
        score = 0
    elif optical == "Kritisch":
        # Known critical optical evidence must not be hidden by high other scores.
        score = min(24, round(sum(WEIGHTS[k]*item["score"] for k, item in components.items()
                                  if item["score"] is not None)/coverage))
    elif coverage >= MIN_COVERAGE:
        score = round(sum(WEIGHTS[k]*item["score"] for k, item in components.items()
                          if item["score"] is not None)/coverage)
    else:
        score = None
    category = ("Nicht verfügbar" if score is None else "Sehr gut" if score >= 90 else
                "Gut" if score >= 75 else "Verbesserungswürdig" if score >= 50 else
                "Schlecht" if score >= 25 else "Kritisch")
    alert = ("Unbekannt" if score is None else "Kritisch" if fiber == "inaktiv" or optical == "Kritisch" or score < critical
             else "Warnung" if score < warning else "Unvollständig" if coverage < 100 else "Normal")
    return {"score": score, "coverage": coverage, "category": category, "alert": alert,
            "components": {k: {**v, "weight": WEIGHTS[k]} for k,v in components.items()},
            "warning_threshold": warning, "critical_threshold": critical}


def append_history(history, result, now):
    """One bounded persistent sample per 10-minute bucket; missing values are gaps."""
    bucket = int(now//BUCKET)*BUCKET
    records = [p for p in history if isinstance(p, list) and len(p) == 3
               and number(p[0]) is not None and bucket-86400 < p[0] <= bucket
               and (p[1] is None or number(p[1], 0, 100) is not None)
               and number(p[2], 0, 100) is not None and p[0] != bucket]
    records.append([bucket, result["score"], result["coverage"]])
    return sorted(records, key=lambda p:p[0])[-MAX_HISTORY:]


def sensor_data(result, history):
    return {
        "health_index": {"value": result["score"], "source": SOURCE, **{
            k: result[k] for k in ("category", "coverage", "components", "warning_threshold", "critical_threshold")},
            "history": history},
        "health_coverage": {"value": result["coverage"], "source": SOURCE},
        "health_status": {"value": result["alert"], "source": SOURCE},
    }
