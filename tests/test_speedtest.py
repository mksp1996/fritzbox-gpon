"""Speedtest tests with fake transfers; never access external measurement servers."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, patch

spec = importlib.util.spec_from_file_location("speedtest", Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon/speedtest.py")
speedtest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(speedtest)


class SpeedtestTests(unittest.IsolatedAsyncioTestCase):
    def test_rates_and_reference(self):
        self.assertEqual(speedtest.rate_mbps(50_000_000, 0.4), 1000)
        self.assertEqual(speedtest.percent(1100, 1000), 110)
        self.assertIsNone(speedtest.percent(100, None))
        self.assertIsNone(speedtest.percent(100, 0))
        with self.assertRaises(ValueError):
            speedtest.rate_mbps(1, 0)

    def test_empty_and_failed_result(self):
        empty = speedtest.result_data([], "idle", False, 24)
        self.assertIsNone(empty["speedtest_download"]["value"])
        self.assertEqual(empty["speedtest_status"]["history"], [])
        history = [{"download": n, "measured_at": "2026-01-01T00:00:00+00:00"} for n in range(25)]
        data = speedtest.result_data(history, "error", True, 12)
        self.assertEqual(data["speedtest_status"]["value"], "error")
        self.assertEqual(data["speedtest_download"]["value"], 24)
        self.assertEqual(len(data["speedtest_status"]["history"]), 20)
        self.assertIsNone(data["speedtest_upload_pct"]["value"])

    async def test_ramp_stops_on_slow_link(self):
        transfer = AsyncMock(side_effect=[0.1, 2])
        value = await speedtest._ramp(None, transfer, speedtest.DOWNLOAD_SIZES)
        self.assertEqual(value, 40)
        self.assertEqual(transfer.await_count, 2)

    async def test_ramp_uses_largest_on_fast_link(self):
        transfer = AsyncMock(side_effect=[0.02, 0.08, 0.4])
        value = await speedtest._ramp(None, transfer, speedtest.DOWNLOAD_SIZES)
        self.assertEqual(value, 1000)
        self.assertEqual(transfer.await_count, 3)

    async def test_short_download_is_rejected(self):
        class Content:
            async def iter_chunked(self, size):
                yield b"abc"
        class Response:
            status = 200
            content = Content()
            async def __aenter__(self):
                return self
            async def __aexit__(self, *args):
                pass
        class Session:
            def get(self, *args, **kwargs):
                assert kwargs["allow_redirects"] is False
                return Response()
        with self.assertRaises(ValueError):
            await speedtest._download(Session(), 4)

    async def test_full_measurement_from_fake_transfers(self):
        download = AsyncMock(side_effect=[.02, .010, .020, .010, .020, .010, .02, .1, .4])
        upload = AsyncMock(side_effect=[.02, .2, .4])
        with patch.object(speedtest, "_download", download), patch.object(speedtest, "_upload", upload):
            result = await speedtest.measure()
        self.assertEqual(result["download"], 1000)
        self.assertEqual(result["upload"], 500)
        self.assertEqual(result["latency"], 10)
        self.assertEqual(result["jitter"], 10)
        self.assertEqual(download.await_count, 9)
        self.assertEqual(upload.await_count, 3)
