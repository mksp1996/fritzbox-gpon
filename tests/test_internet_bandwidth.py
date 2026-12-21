"""Regression tests for the separate Internet-bandwidth sensors."""
import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon/internet_bandwidth.py"
spec = importlib.util.spec_from_file_location("internet_bandwidth", path)
bandwidth = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bandwidth)


def group(mode="FIBER", down="140000000", up="70787500", count="1"):
    return {
        "NewTotalNumberSyncGroups": count,
        "NewSyncGroupMode": mode,
        "Newmax_ds": down,
        "Newmax_us": up,
        # The current measurements and optical rates must not be used.
        "Newds_current_bps": "0,123,456",
        "Newus_current_bps": "0,123,456",
        "NewLayer1DownstreamMaxBitRate": "2500000000",
        "NewLayer1UpstreamMaxBitRate": "1250000000",
    }


class TestInternetBandwidth(unittest.TestCase):
    def test_bytes_per_second_converted_to_megabits(self):
        data = bandwidth.parse_internet_bandwidth([group()])
        self.assertEqual(data["internet_bandwidth_download"]["value"], 1120.0)
        self.assertEqual(data["internet_bandwidth_upload"]["value"], 566.3)
        self.assertEqual(data["internet_bandwidth_download"]["unit"], "Mbit/s")
        self.assertEqual(data["internet_bandwidth_upload"]["unit"], "Mbit/s")
        self.assertTrue(data["internet_bandwidth_download"]["source"].endswith(".Newmax_ds"))

    def test_only_unique_fiber_group(self):
        data = bandwidth.parse_internet_bandwidth([group("DSL", "12000000"), group()])
        self.assertEqual(data["internet_bandwidth_download"]["value"], 1120.0)
        self.assertEqual(bandwidth.parse_internet_bandwidth([group("DSL")]), {})
        self.assertEqual(bandwidth.parse_internet_bandwidth([group(), group()]), {})
        self.assertEqual(bandwidth.parse_internet_bandwidth([group(mode=None)]), {})

    def test_invalid_missing_or_zero_never_fabricate_bandwidth(self):
        for invalid in [None, "", "0", "nan", "-1", "1.5", True, 2.0, {}, "4294967296"]:
            with self.subTest(invalid=invalid):
                self.assertEqual(bandwidth.parse_internet_bandwidth([group(down=invalid, up=invalid)]), {})
        data = bandwidth.parse_internet_bandwidth([group(down=None)])
        self.assertNotIn("internet_bandwidth_download", data)
        self.assertEqual(data["internet_bandwidth_upload"]["value"], 566.3)

    def test_group_count_is_bounded(self):
        self.assertEqual(bandwidth.sync_group_count(group(count="2")), 2)
        for invalid in [None, "0", "-1", "100", 1.5, True]:
            self.assertIsNone(bandwidth.sync_group_count(group(count=invalid)))


class TestOnlineMonitorPolling(unittest.IsolatedAsyncioTestCase):
    async def test_one_group_requires_one_request(self):
        queried = []

        async def read(index):
            queried.append(index)
            return group()

        result = await bandwidth.read_internet_bandwidth(read)
        self.assertEqual(queried, [0])
        self.assertEqual(result["internet_bandwidth_upload"]["value"], 566.3)

    async def test_select_fiber_among_multiple_groups(self):
        queried = []
        groups = [group("DSL", count="2"), group(count="2")]

        async def read(index):
            queried.append(index)
            return groups[index]

        result = await bandwidth.read_internet_bandwidth(read)
        self.assertEqual(queried, [0, 1])
        self.assertEqual(result["internet_bandwidth_download"]["value"], 1120.0)

    async def test_reject_inconsistent_group_list(self):
        groups = [group(count="2"), group("DSL", count="3")]

        async def read(index):
            return groups[index]

        self.assertEqual(await bandwidth.read_internet_bandwidth(read), {})


if __name__ == "__main__":
    unittest.main()
