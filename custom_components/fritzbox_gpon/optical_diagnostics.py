"""Optical margin and problem states using measured power and router limits.

A difference of power levels expressed in dBm is a margin in dB. The smaller
distance to either alarm boundary is the signed reserve. No universal GPON
power limits or inferred OLT-side receive level are used.
"""
from math import isfinite

WARNING_MARGIN_DB = 1.0  # Integration-defined early warning, not a FRITZ!OS alarm.

FIELDS = {
    "rx": ("NewOpticalSignalLevel", "NewLowerOpticalThreshold", "NewUpperOpticalThreshold"),
    "tx": ("NewTransmitOpticalLevel", "NewLowerTransmitPowerThreshold", "NewUpperTransmitPowerThreshold"),
}

NORMAL = "Normal"
WARNING = "Warnung"
CRITICAL = "Kritisch"


def _item(data, key):
    value = data.get(key) if isinstance(data, dict) else None
    return value if isinstance(value, dict) else {}


def _dbm(item):
    value = item.get("value")
    if item.get("unit") != "dBm" or type(value) not in (int, float):
        return None
    try:
        return float(value) if isfinite(value) else None
    except (OverflowError, ValueError):
        return None


def _current_power(data, overview, direction, tr064_field):
    key = f"{direction}_power"
    primary = _item(data, key)
    # TR-064 zero is already treated as missing by the coordinator. Keep that
    # behavior, but allow an explicitly reported 0 dBm from the live overview.
    value = _dbm(primary)
    if primary.get("source") == tr064_field and value is not None and value != 0:
        return value, tr064_field
    # The existing fiberFiber parser explicitly maps Sendeleistung and
    # Empfangsleistung from this poll's SFP properties. Keep its established
    # precedence when it supplies a current, finite optical level.
    if primary.get("source") == "data.lua?page=fiberFiber (data.sfpProperties)" and value is not None:
        return value, primary["source"]
    # fiberStats contains an hourly series. Never use a potentially older
    # graph sample for live warnings, even if the existing display uses it.
    for candidate in (_item(overview, key), primary):
        source = candidate.get("source")
        value = _dbm(candidate)
        expected = (
            "data.lua?page=inetOv (connectionData.infoMiddle.upDownInfos.details."
            + ("dsValue" if direction == "rx" else "usValue") + ")"
        )
        if value is not None and source == expected:
            return value, source
    return None, None


def _threshold(data, key, field):
    item = _item(data, key)
    return _dbm(item) if item.get("source") == field else None


def _result(value, source, unit=None, **metadata):
    return {"value": value, "unit": unit, "source": source, **metadata}


def _any_known(states):
    """Three-valued OR: one true proves a problem; both false prove no problem."""
    if any(state is True for state in states):
        return True
    if all(state is False for state in states):
        return False
    return None


def evaluate_optical_diagnostics(data, overview=None):
    """Return only diagnoses supported by the current sample.

    No warning is cleared based on a missing current reading or an invalid
    threshold pair. A proven problem in either direction remains reportable.
    """
    result = {}
    statuses = {}
    for direction, (power_field, lower_field, upper_field) in FIELDS.items():
        power, measured_source = _current_power(data, overview, direction, power_field)
        lower = _threshold(data, f"{direction}_power_min", lower_field)
        upper = _threshold(data, f"{direction}_power_max", upper_field)
        # Reversed/equal bounds (including the documented 0/0 defaults) are
        # not a usable measurement range. A single genuine 0 dBm boundary can
        # be meaningful, so do not impose an arbitrary nonzero condition.
        if power is None or lower is None or upper is None or lower >= upper:
            continue
        margin = min(power - lower, upper - power)
        if not isfinite(margin):
            continue
        margin = round(margin, 3)
        if margin == 0:
            margin = 0.0  # Do not expose a negative zero.
        status = CRITICAL if margin <= 0 else WARNING if margin <= WARNING_MARGIN_DB else NORMAL
        statuses[direction] = status
        source = f"calculated from {measured_source}, {lower_field}, {upper_field}"
        metadata = {
            "measured_power_dbm": power,
            "lower_threshold_dbm": lower,
            "upper_threshold_dbm": upper,
            "measurement_source": measured_source,
            "warning_margin_db": WARNING_MARGIN_DB,
        }
        result[f"{direction}_signal_margin"] = _result(margin, source, "dB", **metadata)
        result[f"{direction}_signal_status"] = _result(status, source, **metadata)
        result[f"{direction}_signal_warning"] = _result(status != NORMAL, source, **metadata)
        result[f"{direction}_signal_critical"] = _result(status == CRITICAL, source, **metadata)

    def state_matches(direction, severity):
        status = statuses.get(direction)
        if status is None:
            return None
        return status == CRITICAL if severity == CRITICAL else status != NORMAL

    source = "calculated from local RX and TX optical diagnoses"
    critical = _any_known([state_matches(direction, CRITICAL) for direction in FIELDS])
    warning = _any_known([state_matches(direction, WARNING) for direction in FIELDS])
    metadata = {"warning_margin_db": WARNING_MARGIN_DB}
    if critical is not None:
        result["optical_signal_critical"] = _result(critical, source, **metadata)
    if warning is not None:
        result["optical_signal_warning"] = _result(warning, source, **metadata)
    if critical is True:
        result["optical_signal_status"] = _result(CRITICAL, source, **metadata)
    elif len(statuses) == len(FIELDS):
        result["optical_signal_status"] = _result(WARNING if warning else NORMAL, source, **metadata)
    return result
