"""Bounded HTTP speed measurements, independent of FRITZ!Box and ICMP."""
import asyncio
from datetime import datetime, timedelta, timezone
import math
import os
from statistics import median, mean
from time import perf_counter
from uuid import uuid4
from urllib.parse import urlsplit
import re
from functools import partial

import aiohttp

TARGET = "https://speed.cloudflare.com"
SERVER_MODES = ("auto", "cloudflare", "custom1", "custom2", "custom3")
CUSTOM_SERVER_KEYS = ("speedtest_custom1", "speedtest_custom2", "speedtest_custom3")


def validate_server_url(value):
    """Only explicit HTTPS origins, never credentials, path, query or fragment."""
    value = value.strip()
    if not value:
        return ""
    if len(value) > 200 or any(c.isspace() or ord(c) < 32 for c in value):
        raise ValueError("Invalid server URL")
    url = urlsplit(value)
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.password is not None or url.path not in ("", "/")
            or url.query or url.fragment or not re.fullmatch(r"[a-zA-Z0-9.:-]+", url.hostname)
            or url.port is not None and not 1 <= url.port <= 65535):
        raise ValueError("Invalid HTTPS origin")
    return "https://" + url.netloc.lower()


def configured_servers(options):
    """The additional servers must intentionally implement the Worker speedtest API."""
    servers = {"cloudflare": (TARGET, "/__down", "/__up", "Cloudflare")}
    for i, key in enumerate(CUSTOM_SERVER_KEYS, 1):
        try:
            origin = validate_server_url(options.get(key, ""))
        except (ValueError, AttributeError):
            continue
        if origin and origin not in {server[0] for server in servers.values()}:
            servers[f"custom{i}"] = (origin, "/down", "/up", urlsplit(origin).netloc)
    return servers


def legacy_server(item):
    # All measurements before server selection were performed against Cloudflare.
    return item.get("server", "Cloudflare") if item else None


DOWNLOAD_SIZES = (1_000_000, 10_000_000, 50_000_000)
UPLOAD_SIZES = (1_000_000, 10_000_000, 25_000_000)
MAX_HISTORY = 20  # Recent tests exposed as entity attributes.
MAX_STORED_HISTORY = 1500
PROFILES = {"standard": None, "gigabit_3": 3, "gigabit_5": 5, "gigabit_10": 10}
DOWNLOAD_BUDGET = 600_000_000
UPLOAD_BUDGET = 300_000_000
PARALLEL_STREAMS = 4
MAX_ROUNDS = 16
PERFORMANCE_THRESHOLD = 80
METRICS = ("download", "upload", "latency", "jitter", "download_pct", "upload_pct")


def rate_mbps(size, seconds):
    if size <= 0 or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Invalid transfer")
    return round(size * 8 / seconds / 1_000_000, 2)


def percent(speed, reference):
    if _numeric(reference) and reference > 0:
        return round(speed / reference * 100, 1)
    return None


def _numeric(value):
    return type(value) in (float, int) and math.isfinite(value) and value >= 0


def _timestamp(item):
    try:
        value = datetime.fromisoformat(item["measured_at"])
        return value.astimezone(timezone.utc) if value.tzinfo else None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None


def retained_history(history, now=None):
    """Bound disk history; preserve the last successful test even if it is old."""
    now = now or datetime.now(timezone.utc)
    valid = [item for item in history if isinstance(item, dict)]
    recent = [item for item in valid if (stamp := _timestamp(item)) is not None
              and now - timedelta(days=365) <= stamp <= now]
    return (recent or valid[-1:])[-MAX_STORED_HISTORY:]


def history_statistics(history, now=None):
    """Observed successful tests only, grouped by the requested time range."""
    now = now or datetime.now(timezone.utc)
    summary = {"as_of": now.isoformat()}
    for days in (30, 90, 365):
        rows = [item for item in history if (stamp := _timestamp(item)) is not None
                and now - timedelta(days=days) <= stamp <= now]
        values = {"count": len(rows)}
        for key in ("download", "upload"):
            samples = [item[key] for item in rows if _numeric(item.get(key))]
            values[key] = {"avg": round(mean(samples), 2), "min": min(samples),
                           "max": max(samples), "count": len(samples)} if samples else None
        summary[str(days)] = values
    return summary


def performance_status(history):
    """Compare the last three successful comparable tests, never infer provider fault."""
    rows = history[-3:]
    if len(rows) < 3:
        return "Zu wenige Messungen"
    first = rows[0]
    for item in rows:
        if (legacy_server(item) != legacy_server(first)
                or item.get("profile", "standard") != first.get("profile", "standard")):
            return "Nicht vergleichbar"
        for direction in ("download", "upload"):
            ref = item.get(direction + "_reference")
            if (not _numeric(ref) or ref <= 0 or ref != first.get(direction + "_reference")
                    or not _numeric(item.get(direction + "_pct"))):
                return "Nicht vergleichbar"
    low = [direction for direction in ("download", "upload") if all(
        item[direction + "_pct"] < PERFORMANCE_THRESHOLD for item in rows)]
    return {"download": "Download wiederholt niedrig", "upload": "Upload wiederholt niedrig",
            "download,upload": "Download und Upload wiederholt niedrig"}.get(",".join(low), "Keine wiederholte Unterschreitung")


def result_data(history, status, auto, interval, mode="auto", servers=None,
                profile="standard", progress=None, statistics=None):
    """Return HA sensor-shaped readings, retaining only successful measurements."""
    last = history[-1] if history else {}
    servers = servers or configured_servers({})
    data = {"speedtest_status": {"value": status, "source": "HTTP",
                                 "auto": auto, "interval_hours": interval,
                                 "server_mode": mode,
                                 "profile": profile,
                                 "progress": progress or {},
                                 "statistics": statistics if statistics is not None else history_statistics(history),
                                 "server_choices": {key: server[3] for key, server in servers.items()},
                                 "history": [{**item, "server": legacy_server(item)} for item in history[-MAX_HISTORY:]]},
            "speedtest_server": {"value": legacy_server(last), "source": "HTTP"},
            "speedtest_performance_status": {"value": performance_status(history), "source": "HTTP"}}
    for key in METRICS + ("measured_at",):
        data["speedtest_" + key] = {"value": last.get(key), "source": "HTTP"}
    assessment = data["speedtest_performance_status"]["value"]
    data["speedtest_performance_warning"] = {
        "value": True if assessment.endswith("wiederholt niedrig") else
        False if assessment == "Keine wiederholte Unterschreitung" else None,
        "source": "HTTP",
    }
    return data


async def _download(session, size, server=None):
    origin, path, _, _ = server or configured_servers({})["cloudflare"]
    start = perf_counter()
    async with session.get(origin + path, params={"bytes": size, "nonce": uuid4().hex},
                           allow_redirects=False) as response:
        if response.status != 200:
            raise ValueError("Download HTTP status")
        received = 0
        async for chunk in response.content.iter_chunked(64 * 1024):
            received += len(chunk)
            if received > size:
                raise ValueError("Unexpected download size")
        if received != size:
            raise ValueError("Incomplete download")
    return perf_counter() - start


async def _upload(session, size, server=None, payload=None):
    origin, _, path, _ = server or configured_servers({})["cloudflare"]
    # Generate only synthetic data, outside the measured interval and event loop.
    if payload is None:
        payload = await asyncio.to_thread(os.urandom, size)
    start = perf_counter()
    async with session.post(origin + path, data=payload, allow_redirects=False,
                            headers={"Content-Type": "application/octet-stream"}) as response:
        if response.status not in (200, 201, 204):
            raise ValueError("Upload HTTP status")
        # No response body is needed for the measurement.
    return perf_counter() - start


async def _ramp(session, transfer, sizes, progress=None):
    value = None
    for size in sizes:
        elapsed = await transfer(session, size)
        value = rate_mbps(size, elapsed)
        if progress:
            progress(value)
        # Avoid oversized transfers on slower connections.
        if elapsed >= 1:
            break
    return value


async def _probe(session, server):
    # Limit each candidate to one warm-up, two tiny latency probes and a tiny upload.
    async with asyncio.timeout(5):
        await _download(session, 0, server)
        times = [await _download(session, 0, server) for _ in range(2)]
        await _upload(session, 1, server)
        return median(times)


async def select_server(session, servers, mode):
    if mode != "auto":
        if mode not in servers:
            raise ValueError("Unconfigured speedtest server")
        return servers[mode]
    ranked = []
    for server in servers.values():
        try:
            elapsed = await _probe(session, server)
            ranked.append((elapsed, server))
        except (aiohttp.ClientError, OSError, ValueError, TimeoutError):
            continue
    if not ranked:
        raise ValueError("No reachable speedtest server")
    return min(ranked, key=lambda item: item[0])[1]


async def _parallel_measure(session, transfer, budget, target, max_size, progress=None, upload=False):
    """Measure aggregate payload over wall time, not the sum of stream rates.

    Each round finishes all four requests. TaskGroup cancels siblings on error.
    The target duration is best effort; the byte cap and outer timeout are hard.
    """
    used = 0
    elapsed = 0.0
    size = 1_000_000
    for _ in range(MAX_ROUNDS):
        size = min(size, (budget - used) // PARALLEL_STREAMS)
        if size < 1_000_000:
            break
        # Shared immutable random test bytes, created before the timed upload round.
        payload = await asyncio.to_thread(os.urandom, size) if upload else None
        start = perf_counter()
        async with asyncio.TaskGroup() as group:
            for _ in range(PARALLEL_STREAMS):
                if upload:
                    group.create_task(transfer(session, size, payload=payload))
                else:
                    group.create_task(transfer(session, size))
        duration = perf_counter() - start
        rate_mbps(size * PARALLEL_STREAMS, duration)  # Reject invalid timing.
        used += size * PARALLEL_STREAMS
        elapsed += duration
        value = rate_mbps(used, elapsed)
        if progress:
            progress(value)
        if elapsed >= target:
            break
        # About one second per round at the latest observed speed; avoid tiny requests.
        size = min(max_size, max(1_000_000, int(size / duration)))
    return rate_mbps(used, elapsed)


async def measure(servers=None, mode="cloudflare", profile="standard", progress=None):
    """Measure from the HA host (not the browser), without router credentials."""
    if profile not in PROFILES:
        raise ValueError("Invalid speedtest profile")
    def update(phase, rate=None):
        if progress:
            progress(phase, rate)

    async with asyncio.timeout(90):
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=25),
            connector=aiohttp.TCPConnector(limit=PARALLEL_STREAMS, limit_per_host=PARALLEL_STREAMS),
            cookie_jar=aiohttp.DummyCookieJar(), auto_decompress=False,
            headers={"Accept-Encoding": "identity", "Cache-Control": "no-cache"},
        ) as session:
            update("server")
            server = await select_server(session, servers or configured_servers({}), mode)
            download = partial(_download, server=server)
            upload = partial(_upload, server=server)
            update("latency")
            await download(session, 0)  # Warm connection; exclude handshake.
            rtts = [await download(session, 0) * 1000 for _ in range(5)]
            update("download")
            if profile == "standard":
                down = await _ramp(session, download, DOWNLOAD_SIZES, lambda rate: update("download", rate))
            else:
                down = await _parallel_measure(session, download, DOWNLOAD_BUDGET,
                                               PROFILES[profile], 25_000_000,
                                               lambda rate: update("download", rate))
            update("upload")
            if profile == "standard":
                up = await _ramp(session, upload, UPLOAD_SIZES, lambda rate: update("upload", rate))
            else:
                up = await _parallel_measure(session, upload, UPLOAD_BUDGET,
                                             PROFILES[profile], 10_000_000,
                                             lambda rate: update("upload", rate), upload=True)
    return {
        "download": down, "upload": up, "latency": round(median(rtts), 2),
        "jitter": round(mean(abs(b - a) for a, b in zip(rtts, rtts[1:])), 2),
        "server": server[3], "profile": profile,
        "measured_at": datetime.now(timezone.utc).isoformat(),
    }
