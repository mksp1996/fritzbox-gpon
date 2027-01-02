"""Calendar reports from already observed data. No additional queries or identifiers."""
from datetime import datetime, timedelta, timezone

from .metric_history import UNITS, numeric

MAX_REPORTS = 12
# Use a whitelist, not the coordinator payload, to prevent addresses, serials,
# login information, ICMP targets and custom speedtest origins from leaking.
METRICS = (
    "fiber_active_sample", "health_index", "rx_power", "tx_power",
    "rx_signal_margin", "tx_signal_margin", "sfp_temperature",
    "connection_rate_down", "connection_rate_up",
    "internet_bandwidth_download", "internet_bandwidth_upload",
    "internet_ping", "internet_jitter", "internet_packet_loss",
)
SPEED_UNITS = {"download": "Mbit/s", "upload": "Mbit/s", "latency": "ms",
               "jitter": "ms", "download_pct": "%", "upload_pct": "%"}


def month_start(now):
    if now.tzinfo is None:
        raise ValueError("A timezone-aware time is required")
    return now.astimezone(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def next_month(start):
    return (start + timedelta(days=32)).replace(day=1)


def completed_months(now):
    end = month_start(now)
    months = []
    for _ in range(MAX_REPORTS):
        start = (end - timedelta(days=1)).replace(day=1)
        months.append(start)
        end = start
    return list(reversed(months))


def _summary(count, days, total, low, high, unit):
    return {"unit": unit, "count": count, "days": days,
            "mean": round(total / count, 3) if count else None,
            "min": round(low, 3) if count else None,
            "max": round(high, 3) if count else None}


def _metric_summary(history, key, start, end):
    rows = [r for r in history.series.get(key, {}).get("day", [])
            if start <= r[0] < end]
    return _summary(sum(r[1] for r in rows), len(rows), sum(r[2] for r in rows),
                    min((r[3] for r in rows), default=None),
                    max((r[4] for r in rows), default=None), UNITS[key])


def _timestamp(value):
    try:
        dt = datetime.fromisoformat(value)
        return dt.astimezone(timezone.utc) if dt.tzinfo is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def build_report(history, speedtests, start, now):
    """Use UTC day buckets, exact calendar boundaries and observed counts.

    A provisional month includes only observations through generation time.
    No uptime, outage duration or historic consumption is inferred.
    """
    start = month_start(start)
    if now.tzinfo is None:
        raise ValueError("A timezone-aware time is required")
    now = now.astimezone(timezone.utc)
    end = next_month(start)
    if start > now:
        raise ValueError("Future month")
    cutoff = min(end, now)
    if cutoff == end:
        metric_end = end.timestamp()
    else:
        # Daily bucket includes observations through the current instant.
        metric_end = cutoff.timestamp() + 1
    metrics = {key: _metric_summary(history, key, start.timestamp(), metric_end)
               for key in METRICS}
    tests = []
    for item in speedtests:
        if not isinstance(item, dict):
            continue
        stamp = _timestamp(item.get("measured_at"))
        if stamp is None or not start <= stamp < end or stamp > cutoff:
            continue
        if not all(numeric(item.get(key)) and item[key] >= 0 for key in ("download", "upload")):
            continue
        tests.append((stamp, item))
    speed_metrics = {}
    for key, unit in SPEED_UNITS.items():
        samples = [(stamp.date(), item[key]) for stamp, item in tests
                   if numeric(item.get(key)) and item[key] >= 0]
        values = [value for _, value in samples]
        speed_metrics[key] = _summary(len(values), len({day for day, _ in samples}),
                                     sum(values), min(values, default=None),
                                     max(values, default=None), unit)
    return {
        "version": 1, "month": start.strftime("%Y-%m"), "timezone": "UTC",
        "start": start.isoformat(), "end_exclusive": end.isoformat(),
        "generated_at": now.isoformat(), "complete_month": now >= end,
        "calendar_days": (end - start).days,
        "metrics": metrics,
        "speedtest": {"count": len(tests), "metrics": speed_metrics},
    }


def has_observations(report):
    return report["speedtest"]["count"] > 0 or any(v["count"] > 0 for v in report["metrics"].values())


def _clean_summary(value, unit, days):
    """Read only the expected numeric fields from persisted reports."""
    if not isinstance(value, dict):
        return None
    count, observed_days = value.get("count"), value.get("days")
    if (type(count) is not int or type(observed_days) is not int
            or not 0 <= observed_days <= min(days, count) or not 0 <= count <= days * 1440
            or bool(count) != bool(observed_days)):
        return None
    low, mean, high = (value.get(k) for k in ("min", "mean", "max"))
    if count:
        if not all(numeric(x) for x in (low, mean, high)) or not low <= mean <= high:
            return None
    elif any(x is not None for x in (low, mean, high)):
        return None
    return {"unit": unit, "count": count, "days": observed_days,
            "mean": mean, "min": low, "max": high}


def load_archive(stored, now):
    """Bound and validate archived reports; strip all unrecognized fields."""
    if not isinstance(stored, dict):
        return {}
    result = {}
    for start in completed_months(now):
        key = start.strftime("%Y-%m")
        row = stored.get(key)
        if not isinstance(row, dict) or row.get("version") != 1:
            continue
        end = next_month(start)
        generated = _timestamp(row.get("generated_at"))
        if generated is None or not end <= generated <= now:
            continue
        days = (end - start).days
        metrics = row.get("metrics")
        speed = row.get("speedtest")
        if not isinstance(metrics, dict) or not isinstance(speed, dict) or not isinstance(speed.get("metrics"), dict):
            continue
        clean_metrics = {name: _clean_summary(metrics.get(name), UNITS[name], days) for name in METRICS}
        clean_speed = {name: _clean_summary(speed["metrics"].get(name), unit, days)
                       for name, unit in SPEED_UNITS.items()}
        count = speed.get("count")
        if (type(count) is not int or not 0 <= count <= days * 1440
                or any(v is None for v in (*clean_metrics.values(), *clean_speed.values()))
                or any(v["count"] > count for v in clean_speed.values())
                or clean_speed["download"]["count"] != count or clean_speed["upload"]["count"] != count):
            continue
        report = {"version": 1, "month": key, "timezone": "UTC",
                  "start": start.isoformat(), "end_exclusive": end.isoformat(),
                  "generated_at": generated.isoformat(), "complete_month": True,
                  "calendar_days": days, "metrics": clean_metrics,
                  "speedtest": {"count": count, "metrics": clean_speed}}
        if has_observations(report):
            result[key] = report
    return result


def update_archive(stored, history, speedtests, now):
    """Freeze each observed completed month once; reconstruct only what exists."""
    archive = load_archive(stored, now)
    for start in completed_months(now):
        key = start.strftime("%Y-%m")
        if key in archive:
            continue
        report = build_report(history, speedtests, start, now)
        if has_observations(report):
            archive[key] = report
    return archive
