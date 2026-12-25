"""Bounded HTTP speed measurements, independent of FRITZ!Box and ICMP."""
import asyncio
from datetime import datetime, timezone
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
MAX_HISTORY = 20
METRICS = ("download", "upload", "latency", "jitter", "download_pct", "upload_pct")


def rate_mbps(size, seconds):
    if size <= 0 or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("Invalid transfer")
    return round(size * 8 / seconds / 1_000_000, 2)


def percent(speed, reference):
    if isinstance(reference, (int, float)) and math.isfinite(reference) and reference > 0:
        return round(speed / reference * 100, 1)
    return None


def result_data(history, status, auto, interval, mode="auto", servers=None):
    """Return HA sensor-shaped readings, retaining only successful measurements."""
    last = history[-1] if history else {}
    servers = servers or configured_servers({})
    data = {"speedtest_status": {"value": status, "source": "HTTP",
                                 "auto": auto, "interval_hours": interval,
                                 "server_mode": mode,
                                 "server_choices": {key: server[3] for key, server in servers.items()},
                                 "history": [{**item, "server": legacy_server(item)} for item in history[-MAX_HISTORY:]]},
            "speedtest_server": {"value": legacy_server(last), "source": "HTTP"}}
    for key in METRICS + ("measured_at",):
        data["speedtest_" + key] = {"value": last.get(key), "source": "HTTP"}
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


async def _upload(session, size, server=None):
    origin, _, path, _ = server or configured_servers({})["cloudflare"]
    # Generate only synthetic data, outside the measured interval and event loop.
    payload = await asyncio.to_thread(os.urandom, size)
    start = perf_counter()
    async with session.post(origin + path, data=payload, allow_redirects=False,
                            headers={"Content-Type": "application/octet-stream"}) as response:
        if response.status not in (200, 201, 204):
            raise ValueError("Upload HTTP status")
        # No response body is needed for the measurement.
    return perf_counter() - start


async def _ramp(session, transfer, sizes):
    value = None
    for size in sizes:
        elapsed = await transfer(session, size)
        value = rate_mbps(size, elapsed)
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


async def measure(servers=None, mode="cloudflare"):
    """Measure from the HA host (not the browser), without router credentials."""
    async with asyncio.timeout(90):
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=25),
            cookie_jar=aiohttp.DummyCookieJar(), auto_decompress=False,
            headers={"Accept-Encoding": "identity", "Cache-Control": "no-cache"},
        ) as session:
            server = await select_server(session, servers or configured_servers({}), mode)
            download = partial(_download, server=server)
            upload = partial(_upload, server=server)
            await download(session, 0)  # Warm connection; exclude handshake.
            rtts = [await download(session, 0) * 1000 for _ in range(5)]
            down = await _ramp(session, download, DOWNLOAD_SIZES)
            up = await _ramp(session, upload, UPLOAD_SIZES)
    return {
        "download": down, "upload": up, "latency": round(median(rtts), 2),
        "jitter": round(mean(abs(b - a) for a, b in zip(rtts, rtts[1:])), 2),
        "server": server[3], "measured_at": datetime.now(timezone.utc).isoformat(),
    }
