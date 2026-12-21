"""Parse explicitly labelled FRITZ!OS internet-overview data."""

import re
from math import isfinite


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _rows(value):
    """FRITZ!OS uses both arrays and indexed objects for details."""
    if isinstance(value, dict):
        value = value.values()
    elif not isinstance(value, list):
        return
    yield from (row for row in value if isinstance(row, dict))


def _text(value):
    if isinstance(value, str):
        value = value.strip()
        if value and value not in {"-", "—", "–"}:
            return value
    return None


def _label(row, key="text"):
    return (_text(row.get(key)) or "").rstrip(":").strip().casefold()


def _number(value, unit):
    """Accept an explicit unit and decimal comma or decimal point."""
    value = _text(value)
    if value is None:
        return None
    match = re.fullmatch(r"([+-]?\d+(?:[.,]\d+)?)\s*" + re.escape(unit), value)
    if match is None:
        return None
    result = float(match[1].replace(",", "."))
    return result if isfinite(result) else None


_DURATION_UNITS = {
    "tag": 86400, "tage": 86400,
    "stunde": 3600, "stunden": 3600,
    "minute": 60, "minuten": 60,
    "sekunde": 1, "sekunden": 1,
}


def parse_duration(value):
    """Convert the German FRITZ!OS duration string to seconds."""
    value = _text(value)
    if value is None:
        return None
    total = 0
    seen = set()
    for part in re.split(r"\s*,\s*|\s+und\s+", value.casefold()):
        match = re.fullmatch(r"(\d+)\s+(tag(?:e)?|stunde(?:n)?|minute(?:n)?|sekunde(?:n)?)", part)
        if match is None:
            return None
        factor = _DURATION_UNITS[match[2]]
        if factor in seen:
            return None
        seen.add(factor)
        try:
            total += int(match[1]) * factor
        except ValueError:
            return None
    return total


def internet_active(value):
    """Only explicit internet states are meaningful for a binary sensor."""
    return {"aktiv": True, "inaktiv": False}.get((_text(value) or "").casefold())


def parse_inetov(reply):
    """Return sensor items without interpreting chart values or SFP vendor as OLT."""
    connection = _mapping(_mapping(_mapping(reply).get("data")).get("connectionData"))
    left = _mapping(connection.get("infoLeft"))
    middle = _mapping(connection.get("infoMiddle"))
    right = _mapping(connection.get("infoRight"))
    left_more = _mapping(left.get("moreDetails"))
    right_more = _mapping(right.get("moreDetails"))
    data = {}

    def add(key, value, path, unit=None):
        if value is not None:
            data[key] = {
                "value": value,
                "unit": unit,
                "source": f"data.lua?page=inetOv (connectionData.{path})",
            }

    for row in _rows(right.get("details")):
        key = {"hersteller/modell": "olt_manufacturer", "versionsnummer": "olt_version"}.get(_label(row))
        value = row.get("value")
        if key:
            # Version identifiers may also be delivered as JSON numbers.
            if isinstance(value, int) and not isinstance(value, bool):
                value = str(value)
            add(key, _text(value), "infoRight.details")
    for row in _rows(right_more.get("details")):
        if _label(row) in {"ponid", "pon-id"}:
            add("pon_id", _text(row.get("value")), "infoRight.moreDetails.details")

    for row in _rows(left.get("details")):
        if _label(row) == "modem-software-version":
            add("modem_software_version", _text(row.get("value")), "infoLeft.details")

    title = _text(left_more.get("title"))
    if title and title.casefold().startswith("sfp-modul:"):
        add("module_type", _text(title.split(":", 1)[1]), "infoLeft.moreDetails.title")
    for row in _rows(left_more.get("details")):
        mapping = {
            "pon-seriennummer": ("gpon_serial", None),
            "steckverbinder": ("sfp_connector", None),
            "lasertemperatur": ("sfp_temperature", "°C"),
            "versorgungsspannung des lasers": ("sfp_voltage", "V"),
        }.get(_label(row))
        if mapping:
            key, unit = mapping
            value = _number(row.get("value"), unit) if unit else _text(row.get("value"))
            add(key, value, "infoLeft.moreDetails.details", unit)

    for row in _rows(middle.get("details")):
        label, value = _label(row), row.get("value")
        if label == "glasfaser-internet":
            add("fiber_internet_status", _text(value), "infoMiddle.details")
        elif label == "verbindungsdauer":
            add("fiber_connection_uptime", parse_duration(value), "infoMiddle.details", "s")
        elif label == "verbindungstyp":
            add("fiber_mode", _text(value), "infoMiddle.details")

    # The line repeats the status and duration; use it only if the
    # corresponding labelled details are absent. State is a separate field.
    lines = connection.get("line")
    if isinstance(lines, list) and len(lines) == 1 and isinstance(lines[0], dict):
        line = lines[0]
        if "fiber_internet_status" not in data and _label(line, "trainStatePrefix") == "glasfaser-internet":
            add("fiber_internet_status", _text(line.get("trainState")), "line.trainState")
        if "fiber_connection_uptime" not in data and _label(line, "timePrefix") == "verbindungsdauer":
            add("fiber_connection_uptime", parse_duration(line.get("time")), "line.time", "s")
        add("fiber_line_state", _text(line.get("state")), "line.state")

    for row in _rows(_mapping(middle.get("upDownInfos")).get("details")):
        path = "infoMiddle.upDownInfos.details"
        if _label(row) == "wellenlänge":
            for key, field in (("tx_wavelength", "usValue"), ("rx_wavelength", "dsValue")):
                wavelength = _number(row.get(field), "nm")
                if wavelength is not None and wavelength > 0:
                    add(key, wavelength, path + "." + field, "nm")
        if _label(row) == "sendeleistung":
            add("tx_power", _number(row.get("usValue"), "dBm"), path + ".usValue", "dBm")
        if _label(row, "textDs") == "empfangsleistung":
            add("rx_power", _number(row.get("dsValue"), "dBm"), path + ".dsValue", "dBm")

    for key, field in (("connection_rate_down", "dsRate"), ("connection_rate_up", "usRate")):
        rate = _number(connection.get(field), "Gbit/s")
        if rate is not None and rate >= 0:
            add(key, rate, field, "Gbit/s")
    return data


def merge_inetov(data, overview):
    """Keep established readings, filling only missing values from inetOv.

    OLT fields have no SFP fallback. An explicit zero in the overview
    (e.g. 0 dBm or zero seconds) remains a legitimate value.
    """
    for key, item in overview.items():
        current = _mapping(data.get(key)).get("value")
        if key in {"olt_manufacturer", "olt_version"} or current is None or (
            isinstance(current, str) and _text(current) is None
        ):
            data[key] = item
