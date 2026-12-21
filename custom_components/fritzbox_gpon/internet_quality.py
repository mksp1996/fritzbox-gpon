"""Pure helpers for a small, target-specific ICMP measurement window."""
from ipaddress import ip_address
from math import isfinite
from statistics import mean

PROBE_COUNT = 5
PROBE_INTERVAL = 0.2
PROBE_TIMEOUT = 1.0
SCAN_SECONDS = 60
SOURCE = "Home Assistant (ICMP)"


def validate_target(value):
    """Only numeric unicast IP addresses; no DNS lookup or shell input."""
    address = ip_address(value.strip())
    if (address.is_unspecified or address.is_multicast or address.is_loopback
            or address.is_link_local or address.is_reserved):
        raise ValueError("Choose a unicast IP address")
    return str(address)


def summarize_probe(target, sent, rtts, measured_at):
    """Missing/invalid or unsent probes are not evidence of packet loss."""
    if type(sent) is not int or sent != PROBE_COUNT:
        return {}
    if not isinstance(rtts, (list, tuple)) or len(rtts) > sent:
        return {}
    if any(type(rtt) not in (int, float) or not isfinite(rtt) or rtt < 0 for rtt in rtts):
        return {}
    attrs = {"source": SOURCE, "target": target, "measured_at": measured_at,
             "packets_sent": sent, "packets_received": len(rtts)}
    def item(value, unit=None):
        return {**attrs, "value": value, "unit": unit}

    loss = 100 * (sent - len(rtts)) / sent
    result = {
        "internet_packet_loss": item(loss, "%"),
        "internet_reachable": item(bool(rtts)),
    }
    if not rtts:
        result["internet_quality_status"] = item("Keine Antwort")
        return result

    avg = mean(rtts)
    jitter = mean(abs(b-a) for a, b in zip(rtts, rtts[1:])) if len(rtts) > 1 else None
    status = ("Kritisch" if loss >= 40 or avg >= 100 or (jitter is not None and jitter >= 30)
              else "Warnung" if loss > 0 or avg >= 50 or (jitter is not None and jitter >= 15)
              else "Gut")
    result.update({
        "internet_ping": item(round(rtts[-1], 3), "ms"),
        "internet_ping_avg": item(round(avg, 3), "ms"),
        "internet_ping_min": item(round(min(rtts), 3), "ms"),
        "internet_ping_max": item(round(max(rtts), 3), "ms"),
        "internet_quality_status": item(status),
    })
    if jitter is not None:
        result["internet_jitter"] = item(round(jitter, 3), "ms")
    return result
