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

    def test_server_configuration_and_url_validation(self):
        for invalid in ("http://example.com", "https://user:pw@example.com",
                        "https://example.com/path", "https://example.com?q=x",
                        "https://example.com:99999", "https://example.com/#fragment"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    speedtest.validate_server_url(invalid)
        self.assertEqual(speedtest.validate_server_url(" https://EXAMPLE.com/ "), "https://example.com")
        servers = speedtest.configured_servers({
            "speedtest_custom1": "https://example.com",
            "speedtest_custom2": "https://example.com/",
            "speedtest_custom3": "",
        })
        self.assertEqual(list(servers), ["cloudflare", "custom1"])
        self.assertEqual(servers["custom1"], ("https://example.com", "/down", "/up", "example.com"))

    async def test_auto_selects_lowest_reachable_latency(self):
        servers = speedtest.configured_servers({
            "speedtest_custom1": "https://one.example",
            "speedtest_custom2": "https://two.example",
        })
        with patch.object(speedtest, "_probe", AsyncMock(side_effect=[.03, TimeoutError(), .01])):
            chosen = await speedtest.select_server(None, servers, "auto")
        self.assertEqual(chosen, servers["custom2"])

    async def test_manual_selection_does_not_probe_other_servers(self):
        servers = speedtest.configured_servers({"speedtest_custom1": "https://one.example"})
        with patch.object(speedtest, "_probe", AsyncMock()) as probe:
            chosen = await speedtest.select_server(None, servers, "custom1")
            probe.assert_not_awaited()
        self.assertEqual(chosen, servers["custom1"])
        with self.assertRaises(ValueError):
            await speedtest.select_server(None, servers, "custom2")

    async def test_auto_rejects_all_unreachable_servers(self):
        with patch.object(speedtest, "_probe", AsyncMock(side_effect=TimeoutError())):
            with self.assertRaises(ValueError):
                await speedtest.select_server(None, speedtest.configured_servers({}), "auto")

    def test_last_server_and_legacy_history(self):
        data = speedtest.result_data([{"download": 500}, {"server": "custom.example", "download": 600}],
                                     "success", False, 24)
        self.assertEqual(data["speedtest_server"]["value"], "custom.example")
        self.assertEqual(data["speedtest_status"]["history"][0]["server"], "Cloudflare")
        self.assertIsNone(speedtest.result_data([], "idle", False, 24)["speedtest_server"]["value"])

    async def test_parallel_round_uses_wall_time_and_hard_budget(self):
        import asyncio
        active = peak = 0
        sizes = []
        async def transfer(_session, size):
            nonlocal active, peak
            sizes.append(size)
            active += 1
            peak = max(active, peak)
            await asyncio.sleep(0)
            active -= 1
            return .01  # Intentionally unrelated to shared elapsed time.
        with patch.object(speedtest, "perf_counter", side_effect=[0, .1, 1, 1.1]):
            result = await speedtest._parallel_measure(None, transfer, 12_000_000, 10, 25_000_000)
        self.assertEqual(peak, 4)
        self.assertEqual(sum(sizes), 12_000_000)
        self.assertEqual(result, 480)

    async def test_parallel_target_stops_after_completed_round(self):
        transfer = AsyncMock(return_value=.1)
        with patch.object(speedtest, "perf_counter", side_effect=[0, 4]):
            result = await speedtest._parallel_measure(None, transfer, 600_000_000, 3, 25_000_000)
        self.assertEqual(result, 8)
        self.assertEqual(transfer.await_count, 4)

    async def test_failed_stream_cancels_siblings(self):
        import asyncio
        tasks = []
        async def transfer(_session, _size):
            tasks.append(asyncio.current_task())
            await asyncio.sleep(0)
            if asyncio.current_task() is tasks[0]:
                raise ValueError("short response")
            await asyncio.sleep(100)
        with self.assertRaises(ExceptionGroup):
            await speedtest._parallel_measure(None, transfer, 600_000_000, 5, 25_000_000)
        self.assertEqual(len(tasks), 4)
        self.assertTrue(all(task.done() for task in tasks))
        self.assertEqual(sum(task.cancelled() for task in tasks), 3)

    async def test_gigabit_upload_reuses_one_synthetic_payload_per_round(self):
        payloads = []
        async def transfer(_session, size, payload):
            self.assertEqual(len(payload), size)
            payloads.append(payload)
        with patch.object(speedtest, "perf_counter", side_effect=[0, 4]):
            await speedtest._parallel_measure(None, transfer, 300_000_000, 3, 10_000_000, upload=True)
        self.assertEqual(len(payloads), 4)
        self.assertTrue(all(value is payloads[0] for value in payloads))

    async def test_gigabit_profile_uses_bounded_budgets_and_reports_phases(self):
        from unittest.mock import Mock
        progress = Mock()
        async def parallel(_session, transfer, budget, target, max_size, callback, upload=False):
            self.assertEqual(target, 5)
            self.assertEqual(budget, 300_000_000 if upload else 600_000_000)
            self.assertLessEqual(max_size, 25_000_000)
            callback(500 if upload else 1000)
            return 500 if upload else 1000
        with patch.object(speedtest, "_download", AsyncMock(return_value=.01)), patch.object(
                speedtest, "_parallel_measure", AsyncMock(side_effect=parallel)):
            result = await speedtest.measure(profile="gigabit_5", progress=progress)
        self.assertEqual(result["profile"], "gigabit_5")
        self.assertEqual(result["download"], 1000)
        self.assertEqual(result["upload"], 500)
        self.assertEqual([call.args for call in progress.call_args_list],
                         [("server", None), ("latency", None), ("download", None),
                          ("download", 1000), ("upload", None), ("upload", 500)])

    async def test_invalid_profile_never_creates_session(self):
        with patch.object(speedtest.aiohttp, "ClientSession") as session:
            with self.assertRaises(ValueError):
                await speedtest.measure(profile="unknown")
            session.assert_not_called()

    def test_long_history_is_bounded_and_statistics_are_observed(self):
        from datetime import datetime, timedelta, timezone
        now = datetime(2027, 1, 1, tzinfo=timezone.utc)
        def row(age, down, up):
            return {"measured_at": (now - timedelta(days=age)).isoformat(), "download": down, "upload": up}
        rows = [row(366, 10, 10), row(100, 400, 200), row(40, 600, 300),
                row(1, 1000, 500), row(0, 800, None), row(-1, 9999, 9999)]
        kept = speedtest.retained_history(rows, now)
        self.assertEqual(len(kept), 4)
        stats = speedtest.history_statistics(kept, now)
        self.assertEqual(stats["30"]["download"], {"avg": 900, "min": 800, "max": 1000, "count": 2})
        self.assertEqual(stats["30"]["upload"]["count"], 1)
        self.assertEqual(stats["90"]["count"], 3)
        self.assertEqual(stats["365"]["count"], 4)
        self.assertEqual(len(speedtest.retained_history([rows[3]] * 2000, now)), 1500)
        self.assertEqual(len(speedtest.retained_history(rows[:1], now)), 1)
        self.assertEqual(speedtest.history_statistics(rows[:1], now)["365"]["count"], 0)

    def test_warning_requires_three_comparable_tests_in_same_direction(self):
        sample = {"download_pct": 70, "upload_pct": 100, "download_reference": 1000,
                  "upload_reference": 500, "server": "Cloudflare", "profile": "gigabit_5"}
        history = [sample.copy() for _ in range(3)]
        self.assertEqual(speedtest.performance_status(history), "Download wiederholt niedrig")
        self.assertTrue(speedtest.result_data(history, "success", False, 24)["speedtest_performance_warning"]["value"])
        self.assertIsNone(speedtest.result_data(history[:2], "success", False, 24)["speedtest_performance_warning"]["value"])
        history[-1]["download_pct"] = 80
        self.assertFalse(speedtest.result_data(history, "success", False, 24)["speedtest_performance_warning"]["value"])
        for changed in ({"profile": "standard"}, {"server": "custom"}, {"download_reference": 900},
                        {"upload_reference": None}, {"download_pct": None}):
            self.assertEqual(speedtest.performance_status([sample, sample, {**sample, **changed}]), "Nicht vergleichbar")
