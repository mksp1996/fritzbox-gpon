"""Calendar-period Internet consumption from explicit IGD 64-bit byte counters.

The router's pre-installation usage and bytes lost over a counter reset cannot
be reconstructed. Samples crossing a calendar boundary are split by elapsed
time, with an explicit estimated flag. No 32-bit fallback is used.
"""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import re

DIRECTIONS = {
    "download": "NewX_AVM_DE_TotalBytesReceived64",
    "upload": "NewX_AVM_DE_TotalBytesSent64",
}
PERIODS = ("day", "week", "month", "year")
SOURCE = "IGD.WANCommonInterfaceConfig.GetAddonInfos"


def _uint64(value):
    if type(value) is int:
        number = value
    elif isinstance(value, str) and re.fullmatch(r"[0-9]{1,20}", value.strip()):
        number = int(value.strip())
    else:
        return None
    return number if 0 <= number < 2**64 else None


def parse_consumption_counters(reply):
    """Use only the documented 64-bit fields, never the truncated totals."""
    if not isinstance(reply, dict):
        return {}
    counters = {}
    for direction, field in DIRECTIONS.items():
        value = _uint64(reply.get(field))
        if value is not None:
            counters[direction] = value
    return counters


def _timestamp(value):
    try:
        stamp = datetime.fromisoformat(value)
        return stamp.astimezone(timezone.utc) if stamp.tzinfo is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def _period_starts(now, zone):
    """Local midnight; calendar weeks start Monday, including DST changes."""
    local = now.astimezone(zone)
    midnight = local.replace(hour=0, minute=0, second=0, microsecond=0)
    return {
        "day": midnight,
        "week": midnight - timedelta(days=midnight.weekday()),
        "month": midnight.replace(day=1),
        "year": midnight.replace(month=1, day=1),
    }


def _microseconds(delta):
    return (delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _entry(period_start, value, partial, estimated, source):
    return {
        "value": value,
        "unit": "B",
        "source": source,
        "period_start": period_start,
        "partial": partial,
        "estimated": estimated,
    }


def update_usage(previous, counters, now, time_zone):
    """Return a new small persistence snapshot and currently available sensors.

    A missing direction leaves its baseline untouched and publishes no values
    for that direction. Reconnecting to an unchanged counter recovers the
    measured delta even after a Home Assistant restart. A decrease is treated
    conservatively as a reset: omit the unknown interval, keep earlier totals,
    and mark affected periods partial. Accumulation starts at the first sample.
    """
    if now.tzinfo is None:
        raise ValueError("A timezone-aware counter sample is required")
    now = now.astimezone(timezone.utc)
    zone = ZoneInfo(time_zone)
    previous = _mapping(previous)
    # A changed calendar timezone needs a new baseline, not a mix of periods.
    if previous.get("time_zone") != time_zone:
        previous = {}
    old_directions = _mapping(previous.get("directions"))
    state = {"time_zone": time_zone, "directions": {
        key: value for key, value in old_directions.items() if key in DIRECTIONS
    }}
    values = {}
    starts = _period_starts(now, zone)
    for direction, field in DIRECTIONS.items():
        counter = _uint64(_mapping(counters).get(direction))
        if counter is None:
            continue
        old = _mapping(old_directions.get(direction))
        before = _timestamp(old.get("last_at"))
        last_counter = _uint64(old.get("last_counter"))
        baseline = before is not None and last_counter is not None
        if baseline and now <= before:
            # Duplicate samples or backward clock adjustments cannot consume
            # bytes twice or advance the stored baseline.
            continue
        delta = counter - last_counter if baseline and counter >= last_counter else None
        periods = {}
        for period, local_start in starts.items():
            start = local_start.astimezone(timezone.utc)
            period_key = local_start.date().isoformat()
            old_period = _mapping(_mapping(old.get("periods")).get(period))
            old_total = old_period.get("bytes")
            same_period = (
                baseline and old_period.get("key") == period_key
                and type(old_total) is int and old_total >= 0
            )
            total = old_total if same_period else 0
            partial = (bool(old_period.get("partial", True)) if same_period
                       else not baseline or before > start)
            estimated = bool(old_period.get("estimated", False)) if same_period else False
            if delta is None:
                # The initial counter is only a baseline, not usage today.
                # A reset also leaves an unobservable interval.
                partial = True
            elif before >= start:
                total += delta
            else:
                # Cumulative bytes cannot reveal when traffic occurred within
                # a sample interval. Approximate the part in this period.
                overlap = _microseconds(now - start)
                elapsed = _microseconds(now - before)
                total += delta * overlap // elapsed
                estimated = estimated or (delta > 0 and overlap > 0)
            periods[period] = {
                "key": period_key, "bytes": total, "partial": partial,
                "estimated": estimated,
            }
            values[f"data_usage_{period}_{direction}"] = _entry(
                local_start.isoformat(), total, partial, estimated,
                f"{SOURCE}.{field} (delta)",
            )
        state["directions"][direction] = {
            "last_counter": counter, "last_at": now.isoformat(), "periods": periods,
        }

    # Never present a combined total based on only one available direction.
    for period in PERIODS:
        down = values.get(f"data_usage_{period}_download")
        up = values.get(f"data_usage_{period}_upload")
        if down is not None and up is not None:
            values[f"data_usage_{period}_total"] = _entry(
                down["period_start"], down["value"] + up["value"],
                down["partial"] or up["partial"],
                down["estimated"] or up["estimated"], f"{SOURCE} (sum of deltas)",
            )
    return state, values
