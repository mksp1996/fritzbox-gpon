"""Internet bandwidth reported by the TR-064 online monitor.

The documented Newmax_ds and Newmax_us fields are bytes per second,
not optical GPON line rates or current traffic samples.
"""
import re

MAX_SYNC_GROUPS = 8
ONLINE_MONITOR_ACTION = "X_AVM-DE_GetOnlineMonitor"


def _positive_uint32(value):
    """Parse a positive TR-064 unsigned integer without guessing its units."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and re.fullmatch(r"[0-9]{1,10}", value.strip()):
        number = int(value.strip())
    else:
        return None
    return number if 0 < number <= 4294967295 else None


def sync_group_count(payload):
    """Bound the number of optional requests for a valid group count."""
    if not isinstance(payload, dict):
        return None
    count = _positive_uint32(payload.get("NewTotalNumberSyncGroups"))
    return count if count is not None and count <= MAX_SYNC_GROUPS else None


def parse_internet_bandwidth(groups):
    """Use only the unambiguous fiber sync group; do not infer missing rates."""
    fiber = [
        group for group in groups
        if isinstance(group, dict)
        and str(group.get("NewSyncGroupMode", "")).strip().upper() == "FIBER"
    ]
    if len(fiber) != 1:
        return {}

    data = {}
    for key, field in (
        ("internet_bandwidth_download", "Newmax_ds"),
        ("internet_bandwidth_upload", "Newmax_us"),
    ):
        value = _positive_uint32(fiber[0].get(field))
        if value is not None:
            data[key] = {
                "value": value * 8 / 1_000_000,
                "unit": "Mbit/s",
                "source": f"WANCommonInterfaceConfig.{ONLINE_MONITOR_ACTION}.{field}",
            }
    return data


async def read_internet_bandwidth(read_group):
    """Read all advertised groups before selecting the unique fiber group."""
    first = await read_group(0)
    count = sync_group_count(first)
    if count is None:
        return {}
    groups = [first]
    for index in range(1, count):
        group = await read_group(index)
        # A changing group list cannot safely identify one connection.
        if sync_group_count(group) != count:
            return {}
        groups.append(group)
    return parse_internet_bandwidth(groups)
