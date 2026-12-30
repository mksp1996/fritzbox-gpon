"""Bounded local history of observed numeric values, independent of Recorder."""
from math import isfinite

MINUTE = 60
HOUR = 3600
DAY = 86400
# Each tier keeps one extra boundary bucket; timestamps are UTC.
TIERS = {"minute": (MINUTE, DAY), "hour": (HOUR, 30 * DAY), "day": (DAY, 365 * DAY)}
RANGES = {"15m": (900, "minute"), "1h": (HOUR, "minute"),
          "6h": (6 * HOUR, "minute"), "24h": (DAY, "minute"),
          "7d": (7 * DAY, "hour"), "30d": (30 * DAY, "hour"),
          "365d": (365 * DAY, "day")}
ROUTER_UNITS = {"connection_rate_down": "Gbit/s", "connection_rate_up": "Gbit/s",
                "rx_power": "dBm", "tx_power": "dBm",
                "internet_bandwidth_download": "Mbit/s",
                "internet_bandwidth_upload": "Mbit/s", "sfp_temperature": "°C"}
QUALITY_UNITS = {"internet_ping": "ms", "internet_jitter": "ms", "internet_packet_loss": "%"}
UNITS = {**ROUTER_UNITS, **QUALITY_UNITS, "health_index": "Punkte"}


def numeric(value):
    return type(value) in (int, float) and abs(value) <= 1e15 and isfinite(value)


def router_values(data):
    """Use exactly the existing sensor's rate conversion, not the PHY rate for WAN."""
    for key in ROUTER_UNITS:
        item = data.get(key)
        if not isinstance(item, dict):
            continue
        value = item.get("value")
        if not numeric(value):
            continue
        if key.startswith("connection_rate_") and item.get("unit") != "Gbit/s":
            value /= 1_000_000  # same conversion as GponSensor.native_value
        yield key, value


class MetricHistory:
    """One valid observation per metric/minute; hourly/daily sample aggregates."""
    def __init__(self, stored, target, now):
        self.target = target
        self.series = {}
        if not isinstance(stored, dict) or not isinstance(stored.get("series"), dict):
            return
        for key in UNITS:
            if key in QUALITY_UNITS and stored.get("target") != target:
                continue
            tiers = stored["series"].get(key)
            if not isinstance(tiers, dict):
                continue
            clean = {}
            for tier, (step, retention) in TIERS.items():
                rows = tiers.get(tier)
                if not isinstance(rows, list):
                    continue
                cutoff = int((now - retention) // step) * step
                valid = {}
                for row in rows[-(retention // step + 2):]:
                    if not isinstance(row, list) or len(row) != 5:
                        continue
                    ts, count, total, low, high = row
                    if (type(ts) is int and cutoff <= ts <= now and ts % step == 0
                            and type(count) is int and 1 <= count <= step // MINUTE
                            and all(numeric(v) for v in (total, low, high))
                            and low <= high and low - 1e-9 * max(1, abs(low)) <= total / count
                            <= high + 1e-9 * max(1, abs(high))):
                        valid[ts] = row.copy()
                clean[tier] = [valid[ts] for ts in sorted(valid)]
            self.series[key] = clean

    def snapshot(self):
        return {"target": self.target, "series": {key: {tier: [r.copy() for r in rows]
                for tier, rows in tiers.items()} for key, tiers in self.series.items()}}

    def add(self, key, value, timestamp):
        if key not in UNITS or not numeric(value) or not numeric(timestamp) or timestamp < 0:
            return False
        tiers = self.series.setdefault(key, {})
        minute = int(timestamp // MINUTE) * MINUTE
        minutes = tiers.setdefault("minute", [])
        # Reject repeat notifications and reordered/clock-skewed observations.
        if minutes and minutes[-1][0] >= minute:
            return False
        for tier, (step, retention) in TIERS.items():
            bucket = int(timestamp // step) * step
            rows = tiers.setdefault(tier, [])
            if rows and rows[-1][0] == bucket:
                row = rows[-1]
                row[1] += 1
                row[2] += value
                row[3] = min(row[3], value)
                row[4] = max(row[4], value)
            elif not rows or rows[-1][0] < bucket:
                rows.append([bucket, 1, value, value, value])
            # Bound work and storage even after prolonged uptime.
            cutoff = int((timestamp - retention) // step) * step
            while rows and rows[0][0] < cutoff:
                rows.pop(0)
        return True

    def query(self, key, period, now):
        duration, tier = RANGES[period]
        step = TIERS[tier][0]
        start = int((now - duration) // step) * step
        rows = [r for r in self.series.get(key, {}).get(tier, []) if start <= r[0] <= now]
        # Keep minute resolution for short windows, but reduce the 24-hour
        # chart to five-minute aggregates (without losing min/max/count).
        if period == "24h":
            step = 5 * MINUTE
            start = int((now - duration) // step) * step
            combined = {}
            for ts, count, total, low, high in rows:
                bucket = int(ts // step) * step
                if bucket not in combined:
                    combined[bucket] = [bucket, count, total, low, high]
                else:
                    row = combined[bucket]
                    row[1] += count
                    row[2] += total
                    row[3] = min(row[3], low)
                    row[4] = max(row[4], high)
            rows = list(combined.values())
        count = sum(r[1] for r in rows)
        return {"unit": UNITS[key], "step_ms": step * 1000, "start_ms": start * 1000,
                "end_ms": int(now * 1000), "count": count,
                "mean": sum(r[2] for r in rows) / count if count else None,
                "min": min((r[3] for r in rows), default=None),
                "max": max((r[4] for r in rows), default=None),
                "points": [[r[0] * 1000, r[2] / r[1], r[3], r[4], r[1]] for r in rows]}
