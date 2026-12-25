"""Bounded HTTP speed measurements, independent of FRITZ!Box and ICMP."""
import asyncio
from datetime import datetime, timezone
import math
import os
from statistics import median, mean
from time import perf_counter
from uuid import uuid4

import aiohttp

TARGET = "https://speed.cloudflare.com"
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


def result_data(history, status, auto, interval):
    """Return HA sensor-shaped readings, retaining only successful measurements."""
    last = history[-1] if history else {}
    data = {"speedtest_status": {"value": status, "source": "HTTP / Cloudflare",
                                 "auto": auto, "interval_hours": interval,
                                 "history": history[-MAX_HISTORY:]}}
    for key in METRICS + ("measured_at",):
        data["speedtest_" + key] = {"value": last.get(key), "source": "HTTP / Cloudflare"}
    return data


async def _download(session, size):
    start = perf_counter()
    async with session.get(TARGET + "/__down", params={"bytes": size, "nonce": uuid4().hex},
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


async def _upload(session, size):
    # Generate only synthetic data, outside the measured interval and event loop.
    payload = await asyncio.to_thread(os.urandom, size)
    start = perf_counter()
    async with session.post(TARGET + "/__up", data=payload, allow_redirects=False,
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


async def measure():
    """Measure from the HA host (not the browser), without router credentials."""
    async with asyncio.timeout(90):
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=25),
            cookie_jar=aiohttp.DummyCookieJar(), auto_decompress=False,
            headers={"Accept-Encoding": "identity", "Cache-Control": "no-cache"},
        ) as session:
            await _download(session, 0)  # Warm connection; exclude handshake.
            rtts = [await _download(session, 0) * 1000 for _ in range(5)]
            down = await _ramp(session, _download, DOWNLOAD_SIZES)
            up = await _ramp(session, _upload, UPLOAD_SIZES)
    return {
        "download": down, "upload": up, "latency": round(median(rtts), 2),
        "jitter": round(mean(abs(b - a) for a, b in zip(rtts, rtts[1:])), 2),
        "measured_at": datetime.now(timezone.utc).isoformat(),
    }
