"""Parse read-only WAN, IGD and netMoni connection details.

Never retain raw responses: WAN GetInfo may contain account names and MACs.
"""
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address, ip_network
import re
from urllib.parse import urljoin, urlsplit


def _text(value):
    return value.strip() if isinstance(value, str) and value.strip() else None


def _uint(value, maximum=4294967295):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and re.fullmatch(r"[0-9]{1,10}", value.strip()):
        number = int(value.strip())
    else:
        return None
    return number if 0 <= number <= maximum else None


def _ip(value, version, *, wan=False):
    if not isinstance(value, str) or "%" in value:
        return None
    try:
        address = ip_address(value.strip())
    except ValueError:
        return None
    if (address.version != version or address.is_unspecified or address.is_multicast
            or (wan and (address.is_loopback or address.is_link_local))):
        return None
    return str(address)


def _item(value, source, unit=None):
    return {"value": value, "unit": unit, "source": source}


def _mapping(value):
    return value if isinstance(value, dict) else {}


def local_control_url(base_url, control):
    """Use only the router's own relative service URLs."""
    if not isinstance(control, str) or not control:
        return None
    try:
        parts = urlsplit(control)
    except ValueError:
        return None
    if parts.scheme or parts.netloc or control.startswith("//") or parts.fragment:
        return None
    return urljoin(base_url, control.lstrip("/"))


def discover_igd_services(root, base_url):
    """Find uniquely advertised local IP and common-interface IGD services."""
    candidates = {"WANIPConnection": [], "WANCommonInterfaceConfig": []}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "service":
            continue
        fields = {child.tag.rsplit("}", 1)[-1]: (child.text or "").strip() for child in node}
        kind = fields.get("serviceType", "")
        service_kind = kind.rsplit(":", 1)[0].rsplit(":", 1)[-1]
        if service_kind not in candidates:
            continue
        url = local_control_url(base_url, fields.get("controlURL"))
        if url:
            candidates[service_kind].append({"serviceType": kind, "url": url})
    return tuple(items[0] if len(items) == 1 else None for items in candidates.values())


def select_wan_service(default_service, services):
    """Select the uniquely matching advertised WAN service, never a guess."""
    match = re.fullmatch(r"\d+\.(WANIPConnection|WANPPPConnection)\.(\d+)", _text(default_service) or "")
    if not match:
        return None
    kind, instance = match.groups()
    candidates = [
        service for service in services
        if service.get("serviceType", "").rsplit(":", 1)[0].endswith(":" + kind)
        and service.get("serviceId", "").rsplit(":", 1)[-1] == kind + instance
    ]
    return candidates[0] if len(candidates) == 1 else None


def parse_wan_info(reply, service, *, now=None):
    """Read per-protocol statuses and uptimes from the active TR-064 service."""
    reply = _mapping(reply)
    now = now or datetime.now(timezone.utc)
    data = {}
    states = {"Unconfigured", "Connecting", "Authenticating", "PendingDisconnect",
              "Disconnecting", "Disconnected", "Connected"}
    for proto, status_field, uptime_field in (
        ("ipv4", "NewConnectionStatus", "NewUptime"),
        ("ipv6", "NewX_AVM-DE_IPv6ConnectionStatus", "NewX_AVM-DE_IPv6Uptime"),
    ):
        status = reply.get(status_field)
        if isinstance(status, str) and status in states:
            data[proto + "_connection_status"] = _item(status, f"{service}.GetInfo.{status_field}")
        if status != "Connected":
            continue
        uptime = _uint(reply.get(uptime_field))
        if uptime is not None:
            source = f"{service}.GetInfo.{uptime_field}"
            data[proto + "_connection_uptime"] = _item(uptime, source, "s")
            since = now.replace(microsecond=0) - timedelta(seconds=uptime)
            data[proto + "_connected_since"] = _item(since.isoformat(), source + " (calculated)")
    if reply.get("NewConnectionStatus") == "Connected":
        address = _ip(reply.get("NewExternalIPAddress"), 4, wan=True)
        if address:
            data["ipv4_address"] = _item(address, f"{service}.GetInfo.NewExternalIPAddress")
    return data


def parse_provider(reply):
    provider = _text(_mapping(reply).get("NewX_AVM-DE_Provider"))
    return {"internet_provider": _item(provider, "WANCommonInterfaceConfig.X_AVM-DE_GetActiveProvider")} if provider else {}


def parse_netmoni(reply):
    """Read the verified IP and used-DNS fields from a unique web connection."""
    root = _mapping(_mapping(reply).get("data"))
    rows = root.get("connections")
    if not isinstance(rows, list):
        rows = _mapping(root.get("internet")).get("connections")
    if not isinstance(rows, list):
        return {}
    connections = [row for row in rows if isinstance(row, dict)
                   and (isinstance(row.get("ipv4"), dict) or isinstance(row.get("ipv6"), dict))]
    if len(connections) != 1:
        return {}
    data = {}
    for version in (4, 6):
        proto = f"ipv{version}"
        row = _mapping(connections[0].get(proto))
        address = _ip(row.get("ip"), version, wan=True)
        source = f"data.lua?page=netMoni (connections.{proto}"
        if address:
            data[proto + "_address"] = _item(address, source + ".ip)")
        dns = row.get("dns")
        if isinstance(dns, list):
            servers = []
            for entry in dns:
                address = _ip(_mapping(entry).get("ip"), version)
                if address and address not in servers:
                    servers.append(address)
            for index, address in enumerate(servers[:2], 1):
                data[f"dns_{proto}_server_{index}"] = _item(address, source + ".dns)")
    return data


def parse_igd_ipv6(address_reply, prefix_reply, *, observed_address=None):
    """Use documented IGD address/prefix and lifetime fields."""
    address_reply, prefix_reply = _mapping(address_reply), _mapping(prefix_reply)
    data = {}
    address = _ip(address_reply.get("NewExternalIPv6Address"), 6, wan=True)
    # If two sources report different addresses, do not attach lifetimes to
    # another connection. Prefer the actual web overview address.
    if observed_address and address and address != observed_address:
        return {}
    if address:
        source = "IGD.WANIPConnection.X_AVM_DE_GetExternalIPv6Address"
        data["ipv6_address"] = _item(address, source + ".NewExternalIPv6Address")
        for suffix, field in (("valid", "NewValidLifetime"), ("preferred", "NewPreferedLifetime")):
            seconds = _uint(address_reply.get(field), 4294967294)
            if seconds is not None:
                data[f"ipv6_address_{suffix}_lifetime"] = _item(seconds, source + "." + field, "s")

    prefix, length = _text(prefix_reply.get("NewIPv6Prefix")), _uint(prefix_reply.get("NewPrefixLength"), 128)
    if prefix and length is not None and length > 0:
        try:
            network = ip_network(prefix if "/" in prefix else f"{prefix}/{length}", strict=True)
        except ValueError:
            network = None
        if network and network.version == 6 and network.prefixlen == length and not network.network_address.is_unspecified:
            source = "IGD.WANIPConnection.X_AVM_DE_GetIPv6Prefix"
            data["ipv6_prefix"] = _item(str(network), source + ".NewIPv6Prefix")
            for suffix, field in (("valid", "NewValidLifetime"), ("preferred", "NewPreferedLifetime")):
                seconds = _uint(prefix_reply.get(field), 4294967294)
                if seconds is not None:
                    data[f"ipv6_prefix_{suffix}_lifetime"] = _item(seconds, source + "." + field, "s")
    return data


def parse_igd_dns(reply, version):
    """Return DNS addresses, without claiming which one is currently active."""
    data = {}
    for index in (1, 2):
        field = f"NewIPv{version}DNSServer{index}"
        address = _ip(_mapping(reply).get(field), version)
        if address:
            action = "X_AVM_DE_GetDNSServer" if version == 4 else "X_AVM_DE_GetIPv6DNSServer"
            data[f"dns_ipv{version}_server_{index}"] = _item(address, f"IGD.WANIPConnection.{action}.{field}")
    return data
