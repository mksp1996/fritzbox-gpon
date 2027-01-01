"""Conservative optical reserve trend, separate from absolute optical alarms."""
from math import isfinite
from statistics import median

HOUR = 3600
DAY = 86400
DIRECTIONS = ("rx", "tx")
WARNING_DROP_DB = 1.0
BASELINE_HOURS = 72
RECENT_HOURS = 24
SOURCE = "local optical reserve trend (observed hourly means)"
TREND_KEYS = {f"{direction}_signal_margin": "dB" for direction in DIRECTIONS}


def _number(value):
    return type(value) in (float, int) and abs(value) <= 1e6 and isfinite(value)


def valid_reference(direction, reference):
    """Only live sources already supported by optical_diagnostics; no hourly fallback."""
    if not isinstance(reference, list) or len(reference) != 3:
        return False
    source, low, high = reference
    expected = (
        "NewOpticalSignalLevel" if direction == "rx" else "NewTransmitOpticalLevel",
        "data.lua?page=fiberFiber (data.sfpProperties)",
        "data.lua?page=inetOv (connectionData.infoMiddle.upDownInfos.details."
        + ("dsValue" if direction == "rx" else "usValue") + ")",
    )
    return source in expected and _number(low) and _number(high) and low < high


def verified_margin(direction, data):
    item = data.get(f"{direction}_signal_margin")
    if not isinstance(item, dict) or item.get("unit") != "dB":
        return None
    ref = [item.get("measurement_source"), item.get("lower_threshold_dbm"),
           item.get("upper_threshold_dbm")]
    power, value = item.get("measured_power_dbm"), item.get("value")
    if not valid_reference(direction, ref) or not _number(power) or not _number(value):
        return None
    if abs(value - min(power - ref[1], ref[2] - power)) > 0.001:
        return None
    return ref, value


def evaluate_direction(rows, now, current_valid):
    """Compare completed hours only. Missing hours never count as observations."""
    end = int(now // HOUR) * HOUR
    recent_start = end - RECENT_HOURS * HOUR
    baseline_start = recent_start - BASELINE_HOURS * HOUR
    long_start = recent_start - 14 * DAY
    hours = {r[0]: r[2] / r[1] for r in rows if long_start <= r[0] < end and r[1] > 0}

    def intervals(start, count, size):
        return [[hours[t] for t in range(start + i * size * HOUR,
                                        start + (i + 1) * size * HOUR, HOUR) if t in hours]
                for i in range(count)]

    baseline = intervals(baseline_start, 3, 24)
    recent = intervals(recent_start, 4, 6)
    # A second, older reference can expose slower changes that a rolling
    # three-day baseline would otherwise gradually absorb.
    long_baseline = [group for group in intervals(long_start, 7, 24) if len(group) >= 12]
    result = {"source": SOURCE, "baseline_hours": sum(map(len, baseline)),
              "recent_hours": sum(map(len, recent)), "baseline_required_hours": 36,
              "recent_required_hours": 12, "threshold_db": WARNING_DROP_DB,
              "reference_period": "72h", "baseline_db": None, "recent_db": None,
              "change_db": None, "affected_periods": None, "warning": None,
              "status": "Lernphase" if current_valid else "Nicht verfügbar"}
    # Require observations in each recent six-hour window; no extrapolation.
    if not current_valid or any(len(v) < 3 for v in recent):
        return result

    latest = median([v for group in recent for v in group])

    def compare(groups, period, required):
        base = median([v for group in groups for v in group])
        change = latest - base
        affected = sum(base - median(group) >= WARNING_DROP_DB - 1e-9 for group in recent)
        warning = -change >= WARNING_DROP_DB - 1e-9 and affected >= 3
        status = "Verschlechterung" if warning else "Beobachten" if affected or -change >= WARNING_DROP_DB - 1e-9 else "Unauffällig"
        return {"baseline_db": round(base, 3), "recent_db": round(latest, 3),
                "change_db": round(change, 3), "affected_periods": affected,
                "warning": warning, "status": status, "reference_period": period,
                "baseline_hours": sum(map(len, groups)), "baseline_required_hours": required}

    candidates = []
    if all(len(v) >= 12 for v in baseline):
        candidates.append(compare(baseline, "72h", 36))
    if len(long_baseline) >= 5:
        candidates.append(compare(long_baseline, "older_7d", 60))
    if candidates:
        # Prefer an actual sustained warning, then an observed fluctuation,
        # then the greater reserve loss. Both use the same recent data.
        priority = {"Verschlechterung": 2, "Beobachten": 1, "Unauffällig": 0}
        result.update(max(candidates, key=lambda x: (priority[x["status"]], -x["change_db"])))
    return result


def sensor_data(history, data, now):
    """Trend results are independent of instantaneous alarm and fault reporting."""
    result = {}
    warnings = []
    for direction in DIRECTIONS:
        key = f"{direction}_signal_margin"
        current = verified_margin(direction, data)
        valid = current is not None and current[0] == history.margin_references.get(direction)
        r = evaluate_direction(history.series.get(key, {}).get("hour", []), now, valid)
        attrs = {k: v for k, v in r.items() if k not in ("status", "change_db", "warning")}
        result[f"{direction}_trend_status"] = {"value": r["status"], **attrs}
        if r["change_db"] is not None:
            result[f"{direction}_trend_change"] = {"value": r["change_db"], "unit": "dB", **attrs}
        if r["warning"] is not None:
            result[f"{direction}_trend_warning"] = {"value": r["warning"], **attrs}
        warnings.append(r["warning"])
    # A proven warning survives missing data in the other direction. Never
    # issue an all-clear based on partial evidence.
    overall = True if True in warnings else False if all(v is False for v in warnings) else None
    if overall is not None:
        result["optical_trend_warning"] = {"value": overall, "source": SOURCE}
    return result
