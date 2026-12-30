import asyncio
import logging
import hashlib
import json
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
from datetime import timedelta, datetime, timezone
from urllib.parse import urljoin
import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.helpers.storage import Store
from .inetov import parse_inetov, merge_inetov
from .internet_bandwidth import ONLINE_MONITOR_ACTION, read_internet_bandwidth
from .data_usage import parse_consumption_counters, update_usage
from .optical_diagnostics import evaluate_optical_diagnostics
from .internet_details import (
    local_control_url, select_wan_service, parse_wan_info, parse_provider,
    parse_netmoni, parse_igd_ipv6, parse_igd_dns, discover_igd_services,
)
from .const import DOMAIN, CONF_HOST, CONF_PORT, CONF_USERNAME, CONF_PASSWORD, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)
SOAP_ENV = "http://schemas.xmlsoap.org/soap/envelope/"

# Field names observed in the FRITZ!Box 5590 Fiber response.
FIELD_MAP = {
    "NewOpticalSignalLevel": ("rx_power", "dBm"),
    "NewTransmitOpticalLevel": ("tx_power", "dBm"),
    "NewLowerOpticalThreshold": ("rx_power_min", "dBm"),
    "NewUpperOpticalThreshold": ("rx_power_max", "dBm"),
    "NewLowerTransmitPowerThreshold": ("tx_power_min", "dBm"),
    "NewUpperTransmitPowerThreshold": ("tx_power_max", "dBm"),
    "NewFiberMode": ("fiber_mode", None),
    "NewSFPVendor": ("module_manufacturer", None),
    "NewSFPType": ("module_type", None),
    "NewSFPTYPE": ("module_type", None),
    "NewSFPSerialNumber": ("module_serial_number", None),
    "NewTXWaveLength": ("tx_wavelength", "nm"),
    "NewTXWavelength": ("tx_wavelength", "nm"),
    "NewGPONSerial": ("gpon_serial", None),
    "NewONUId": ("onu_id", None),
    "NewUNIType": ("uni_type", None),
    "NewGEMPortCount": ("gem_port_count", "ports"),
    "NewBytesSent": ("bytes_sent", "B"),
    "NewBytesReceived": ("bytes_received", "B"),
    "NewPacketsSent": ("packets_sent", "packets"),
    "NewPacketsReceived": ("packets_received", "packets"),
    "NewPacketErrorsSent": ("packet_errors_sent", "packets"),
    "NewPacketErrorsReceived": ("packet_errors_received", "packets"),
    "NewPacketsMulticast": ("packets_multicast", "packets"),
    "NewConnectionRateDown": ("connection_rate_down", "bit/s"),
    "NewConnectionRateUp": ("connection_rate_up", "bit/s"),
    "NewBestTrainState": ("best_train_state", None),
    "NewResyncs": ("resyncs", "resyncs"),
    "NewMinutesInShowtime": ("minutes_in_showtime", "min"),
}
def local(tag):
    return tag.rsplit("}", 1)[-1]

def normalize_utilization_percent(value):
    """Normalize percentages and repair values stored as hundredths of a percent."""
    number = float(value)
    if not 0 <= number <= 10000:
        raise ValueError(f"Ungültiger Prozentwert: {number}")
    if number > 100:
        number /= 100
    return round(number, 6)

class GponConnection:
    """Read-only FRITZ!Box connection shared by polling and credential validation."""

    def __init__(self, host, port, username, password):
        self.host, self.port = host, port
        self.username, self.password = username, password
        self.control_url = None
        self.service_type = None
        self.wan_common_control_url = None
        self.wan_common_service_type = None
        self._wan_services = []
        self._layer3_service = None
        self.device_info_control_url = None
        self.device_info_service_type = None
        self.timeout = aiohttp.ClientTimeout(total=15)
        self.web_base_url = f"http://{self.host}"

    async def _get_session(self):
        # Restore the earlier authentication path that worked for the user.
        # Newer aiohttp versions support DigestAuthMiddleware as a client middleware;
        # older versions fall back to BasicAuth for compatibility.
        try:
            middleware = aiohttp.DigestAuthMiddleware(self.username, self.password)
            return aiohttp.ClientSession(
                middlewares=[middleware],
                timeout=self.timeout,
            )
        except (AttributeError, TypeError):
            return aiohttp.ClientSession(
                auth=aiohttp.BasicAuth(self.username, self.password),
                timeout=self.timeout,
            )

    async def _get_web_sid(self, session):
        """Log in to the FRITZ!Box web interface and return a temporary SID."""
        login_url = f"{self.web_base_url}/login_sid.lua?version=2"
        async with session.get(login_url) as resp:
            resp.raise_for_status()
            xml = await resp.text()
        root = ET.fromstring(xml)
        values = {local(node.tag): (node.text or "").strip() for node in root.iter() if not list(node)}
        challenge = values.get("Challenge", "")
        sid = values.get("SID", "")
        if sid and sid != "0000000000000000":
            return sid
        if not challenge:
            raise UpdateFailed("FRITZ!Box-Weblogin lieferte keine Challenge.")
        if challenge.startswith("2$"):
            # Current FRITZ!OS PBKDF2 challenge format: 2$iterations1$salt1$iterations2$salt2
            parts = challenge.split("$")
            if len(parts) != 5:
                raise UpdateFailed("Unbekanntes Format der FRITZ!Box-Login-Challenge.")
            iterations1, salt1, iterations2, salt2 = int(parts[1]), bytes.fromhex(parts[2]), int(parts[3]), bytes.fromhex(parts[4])
            hash1 = hashlib.pbkdf2_hmac("sha256", self.password.encode("utf-8"), salt1, iterations1)
            hash2 = hashlib.pbkdf2_hmac("sha256", hash1, salt2, iterations2)
            # AVM specifies only salt2 + "$" + the second PBKDF2 hash,
            # not the full challenge string.
            response_value = f"{parts[4]}${hash2.hex()}"
        else:
            # Legacy FRITZ!OS challenge-response: MD5 of challenge-password,
            # encoded as UTF-16 little-endian (AVM Session ID technical note).
            digest = hashlib.md5((challenge + "-" + self.password).encode("utf-16le")).hexdigest()
            response_value = f"{challenge}-{digest}"
        payload = {"username": self.username, "response": response_value}
        async with session.post(login_url, data=payload) as resp:
            resp.raise_for_status()
            xml = await resp.text()
        root = ET.fromstring(xml)
        values = {local(node.tag): (node.text or "").strip() for node in root.iter() if not list(node)}
        sid = values.get("SID", "")
        if not sid or sid == "0000000000000000":
            raise ConfigEntryAuthFailed("FRITZ!Box-Webanmeldung fehlgeschlagen. Benutzername und Kennwort prüfen.")
        return sid

    async def _discover(self, session):
        async with session.get(f"http://{self.host}:{self.port}/tr64desc.xml") as resp:
            if resp.status in (401, 403):
                raise ConfigEntryAuthFailed("FRITZ!Box-Zugriff verweigert; Benutzerrechte/TR-064 prüfen.")
            resp.raise_for_status()
            root = ET.fromstring(await resp.text())
        for node in root.iter():
            if local(node.tag) != "service":
                continue
            vals = {local(child.tag): (child.text or "").strip() for child in node}
            service_type = vals.get("serviceType", "")
            control = vals.get("controlURL", "").lstrip("/")
            if "WANFiber" in service_type:
                self.service_type = service_type
                self.control_url = urljoin(f"http://{self.host}:{self.port}/", control)
            elif service_type.rsplit(":", 1)[0].endswith(":WANCommonInterfaceConfig") and control:
                if not self.wan_common_control_url:
                    self.wan_common_service_type = service_type
                    self.wan_common_control_url = urljoin(f"http://{self.host}:{self.port}/", control)
            elif service_type.rsplit(":", 1)[0].endswith((":WANIPConnection", ":WANPPPConnection", ":Layer3Forwarding")):
                url = local_control_url(f"http://{self.host}:{self.port}/", vals.get("controlURL"))
                if url:
                    service = {"serviceType": service_type, "serviceId": vals.get("serviceId", ""), "url": url}
                    if service_type.rsplit(":", 1)[0].endswith(":Layer3Forwarding"):
                        self._layer3_service = service
                    elif service not in self._wan_services:
                        self._wan_services.append(service)
            elif "DeviceInfo" in service_type:
                self.device_info_service_type = service_type
                self.device_info_control_url = urljoin(f"http://{self.host}:{self.port}/", control)
        if not self.control_url:
            raise UpdateFailed("TR-064-Dienst X_AVM-DE_WANFiber wurde in tr64desc.xml nicht gefunden.")

    async def _soap_request(self, session, control_url, service_type, action, arguments=None):
        # Argument names are fixed by the internal TR-064 call sites.
        action_xml = f'<u:{action} xmlns:u="{service_type}"/>'
        if arguments:
            args_xml = "".join(f"<{key}>{escape(str(value))}</{key}>" for key, value in arguments.items())
            action_xml = f'<u:{action} xmlns:u="{service_type}">{args_xml}</u:{action}>'
        body = (f'<?xml version="1.0" encoding="utf-8"?>'
                f'<s:Envelope xmlns:s="{SOAP_ENV}" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
                f'<s:Body>{action_xml}</s:Body></s:Envelope>')
        headers = {"Content-Type": 'text/xml; charset="utf-8"',
                   "SOAPAction": f'"{service_type}#{action}"'}
        async with session.post(control_url, data=body.encode(), headers=headers) as resp:
            txt = await resp.text()
            if resp.status in (401, 403):
                raise ConfigEntryAuthFailed("Anmeldung fehlgeschlagen; FRITZ!Box-Benutzerrechte prüfen.")
            if resp.status >= 400:
                raise UpdateFailed(f"{action} fehlgeschlagen (HTTP {resp.status}): {txt[:160]}")
        root = ET.fromstring(txt)
        return {local(n.tag): n.text.strip() for n in root.iter() if not list(n) and n.text}

    async def _soap(self, session, action):
        if not self.control_url:
            await self._discover(session)
        return await self._soap_request(session, self.control_url, self.service_type, action)

    async def async_validate_credentials(self):
        """Check authenticated WANFiber access without polling or storing data."""
        async with asyncio.timeout(30):
            async with await self._get_session() as session:
                await self._discover(session)
                raw = {}
                for action in ("GetInfo", "GetInfoGPON", "GetStatistics"):
                    try:
                        raw.update(await self._soap(session, action))
                    except ConfigEntryAuthFailed:
                        raise
                    except (UpdateFailed, ET.ParseError):
                        # Some firmware versions do not support all three actions.
                        continue
                if not any(field in FIELD_MAP for field in raw):
                    raise UpdateFailed("No usable WANFiber response.")
        # Web credentials must also work if the optional web login responds.
        # An unavailable web interface does not prevent TR-064-only recovery.
        try:
            async with asyncio.timeout(15):
                async with aiohttp.ClientSession(timeout=self.timeout) as session:
                    await self._get_web_sid(session)
        except ConfigEntryAuthFailed:
            raise
        except aiohttp.ClientResponseError as err:
            if err.status in (401, 403):
                raise ConfigEntryAuthFailed("FRITZ!Box web access denied.") from err
        except (aiohttp.ClientError, ET.ParseError, ValueError, UpdateFailed, TimeoutError):
            pass


class GponCoordinator(GponConnection, DataUpdateCoordinator):
    def __init__(self, hass: HomeAssistant, entry):
        self.entry = entry
        GponConnection.__init__(
            self, entry.data[CONF_HOST], entry.data[CONF_PORT],
            entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD],
        )
        self._igd_service = None
        self._igd_common_service = None
        self._igd_next_discovery = 0
        self._device_log_store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_device_log")
        self._device_log_events = None
        self._previous_counters = None
        self._previous_time = None
        self._utilization_store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_utilization_history")
        self._utilization_history = None
        self._utilization_last_sample = None
        self._connection_store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_connection_events")
        self._connection_state = None
        self._usage_store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_data_usage")
        self._usage_state = None
        DataUpdateCoordinator.__init__(self, hass, _LOGGER, name=DOMAIN,
            update_interval=timedelta(seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)))

    async def _fetch_fiber_stats(self):
        """Read hourly optical levels from the same FRITZ!OS page used by its UI.

        Some FRITZ!Box Fiber firmware versions return zero for optical levels
        over TR-064 although the web interface has real readings. The fiberStats
        data.lua page contains newest-first values in tenths of a dBm.
        """
        async with aiohttp.ClientSession(timeout=self.timeout) as session:
            sid = await self._get_web_sid(session)
            url = f"{self.web_base_url}/data.lua"
            payload = {"sid": sid, "page": "fiberStats", "xhrId": "all", "xhr": "1"}
            async with session.post(url, data=payload) as resp:
                if resp.status in (401, 403):
                    raise UpdateFailed(f"Glasfaser-Statusseite verweigert Zugriff (HTTP {resp.status}).")
                resp.raise_for_status()
                try:
                    reply = await resp.json(content_type=None)
                except (ValueError, aiohttp.ContentTypeError) as err:
                    raise UpdateFailed("Glasfaser-Statusseite lieferte kein gültiges JSON.") from err

        series = reply.get("data", {}) if isinstance(reply, dict) else {}
        levels = {}
        for series_key, sensor_key in (("opt_ds", "rx_power"), ("opt_us", "tx_power")):
            rows = series.get(series_key, []) if isinstance(series, dict) else []
            if not isinstance(rows, list) or not rows:
                continue
            newest = rows[0]
            if not isinstance(newest, list) or len(newest) < 3:
                continue
            try:
                # The FRITZ!OS page reports tenths of a dBm (e.g. -195 = -19.5 dBm).
                level = float(newest[2]) / 10
            except (TypeError, ValueError):
                continue
            levels[sensor_key] = {
                "value": level,
                "unit": "dBm",
                "source": f"data.lua?page=fiberStats ({series_key})",
            }
        return levels

    async def _fetch_web_overviews(self):
        """Read inetOv and netMoni with one existing web login."""
        data = {}
        async with aiohttp.ClientSession(timeout=self.timeout) as session:
            sid = await self._get_web_sid(session)
            url = f"{self.web_base_url}/data.lua"
            for page, parser in (("inetOv", parse_inetov), ("netMoni", parse_netmoni)):
                payload = {"sid": sid, "page": page, "xhrId": "all", "xhr": "1", "lang": "de"}
                try:
                    async with session.post(url, data=payload) as resp:
                        resp.raise_for_status()
                        reply = await resp.json(content_type=None)
                    data.update(parser(reply))
                except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, UpdateFailed):
                    # Never log connection details or a SID from response bodies.
                    _LOGGER.debug("FRITZ!OS-Statusseite %s nicht verfügbar.", page)
        return data

    async def _fetch_sfp_temperature(self):
        """Read the SFP internal temperature from FRITZ!OS fiberFiber data."""
        async with aiohttp.ClientSession(timeout=self.timeout) as session:
            sid = await self._get_web_sid(session)
            url = f"{self.web_base_url}/data.lua"
            payload = {"sid": sid, "page": "fiberFiber", "xhrId": "all", "xhr": "1"}
            async with session.post(url, data=payload) as resp:
                if resp.status in (401, 403):
                    raise UpdateFailed(f"SFP-Statusseite verweigert Zugriff (HTTP {resp.status}).")
                resp.raise_for_status()
                try:
                    reply = await resp.json(content_type=None)
                except (ValueError, aiohttp.ContentTypeError) as err:
                    raise UpdateFailed("SFP-Statusseite lieferte kein gültiges JSON.") from err

        fiber_data = reply.get("data", {}) if isinstance(reply, dict) else {}
        data = {}
        if "isConnected" in fiber_data:
            data["sfp_connection_status"] = {
                "value": "Verbunden" if fiber_data.get("isConnected") else "Getrennt",
                "unit": None,
                "source": "data.lua?page=fiberFiber (data.isConnected)",
            }

        # SFP optical diagnostics shown by FRITZ!OS. Several of these are
        # also available through TR-064; values from this page fill gaps and
        # provide the additional DOM diagnostics.
        sfp_map = {
            "Interne Temperatur": ("sfp_temperature", "°C"),
            "Interne Versorgungsspannung": ("sfp_voltage", "V"),
            "Sendestrom": ("sfp_tx_bias_current", "mA"),
            "Sendeleistung": ("tx_power", "dBm"),
            "Empfangsleistung": ("rx_power", "dBm"),
            "Wellenlänge Gesendet": ("tx_wavelength", "nm"),
            "Wellenlänge Empfangen": ("rx_wavelength", "nm"),
            "Steckverbinder": ("sfp_connector", None),
            "SFP-Modul": ("module_type", None),
        }
        for prop in fiber_data.get("sfpProperties", []):
            if not isinstance(prop, dict):
                continue
            mapping = sfp_map.get(prop.get("title"))
            if not mapping:
                continue
            key, unit = mapping
            raw_value = prop.get("val")
            if raw_value is None:
                continue
            if unit:
                numeric = str(raw_value).replace(unit, "").replace(",", ".").strip()
                try:
                    value = float(numeric)
                except ValueError:
                    _LOGGER.debug("SFP-Eigenschaft %s ist kein Zahlenwert: %s", prop.get("title"), raw_value)
                    continue
            else:
                value = str(raw_value).strip()
            data[key] = {"value": value, "unit": unit, "source": "data.lua?page=fiberFiber (data.sfpProperties)"}

        # Negotiated GPON values, including directional counters and states.
        negotiated_map = {
            "UNI Interface": ("uni_type", None),
            "PON-ID": ("pon_id", None),
            "ONU ID": ("onu_id", None),
            "PON-Seriennummer": ("gpon_serial", None),
            "PLOAM Status": ("ploam_status", None),
            "Equalization Delay": ("equalization_delay", "Bits"),
        }
        for prop in fiber_data.get("negotiatedValues", []):
            if not isinstance(prop, dict):
                continue
            title = prop.get("title")
            raw_value = prop.get("val")
            if title in negotiated_map and raw_value is not None and not isinstance(raw_value, dict):
                key, unit = negotiated_map[title]
                numeric = str(raw_value).replace(",", ".").strip()
                if unit:
                    try:
                        value = float(numeric)
                    except ValueError:
                        continue
                else:
                    value = str(raw_value).strip()
                data[key] = {"value": value, "unit": unit, "source": "data.lua?page=fiberFiber (data.negotiatedValues)"}

            directional = {
                "GEM Ports": ("gem_ports", "ports", "measurement"),
                "OMCI Pakete": ("omci_packets", "packets", "total_increasing"),
                "Multicast Pakete": ("multicast_packets", "packets", "total_increasing"),
                "Unicast Pakete": ("unicast_packets", "packets", "total_increasing"),
            }
            if title in directional and isinstance(raw_value, dict):
                prefix, unit, _state_class = directional[title]
                for direction, suffix in (("us", "upstream"), ("ds", "downstream")):
                    raw_direction = raw_value.get(direction)
                    if raw_direction in (None, ""):
                        continue
                    try:
                        value = int(raw_direction)
                    except (TypeError, ValueError):
                        value = str(raw_direction).strip()
                    data[f"{prefix}_{suffix}"] = {
                        "value": value, "unit": unit,
                        "source": f"data.lua?page=fiberFiber (data.negotiatedValues: {title}.{direction})",
                    }
            elif title in {"FEC", "PON-Verschlüsselung"} and isinstance(raw_value, dict):
                prefix = "fec" if title == "FEC" else "pon_encryption"
                for direction, suffix in (("us", "upstream"), ("ds", "downstream")):
                    state = raw_value.get(direction)
                    if state not in (None, ""):
                        data[f"{prefix}_{suffix}"] = {
                            "value": str(state).strip(),
                            "unit": None,
                            "source": f"data.lua?page=fiberFiber (data.negotiatedValues: {title}.{direction})",
                        }
        return data

    async def _fetch_utilization(self):
        """Read the same local segment-monitor endpoint used by the FRITZ!Box UI."""
        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            sid = await self._get_web_sid(session)
            url = f"{self.web_base_url}/api/v0/monitor/segment/0"
            async with session.get(url, headers={"Authorization": f"AVM-SID {sid}", "Accept": "application/json"}) as resp:
                if resp.status in (401, 403):
                    body = (await resp.text())[:240]
                    raise UpdateFailed(f"Monitor-API verweigert Zugriff (HTTP {resp.status}): {body}")
                if resp.status >= 400:
                    body = (await resp.text())[:240]
                    raise UpdateFailed(f"Monitor-API HTTP {resp.status}: {body}")
                try:
                    payload = await resp.json(content_type=None)
                except (ValueError, aiohttp.ContentTypeError) as err:
                    body = (await resp.text())[:240]
                    raise UpdateFailed(f"Monitor-API lieferte kein gültiges JSON: {body}") from err
        data = {}
        series = payload.get("data", [])
        upload_series_found = False
        for item in series:
            if item.get("mediaType") != "fiber":
                continue
            kind = item.get("type")
            for direction, suffix in (("downstream", "download"), ("upstream", "upload")):
                values = item.get(direction)
                if direction == "upstream" and isinstance(values, list) and values:
                    upload_series_found = True
                if not isinstance(values, list) or not values:
                    continue
                key_prefix = {
                    "own": "utilization_own",
                    "own_theoretical_max": "utilization_own_theoretical_max",
                    "total": "utilization_total",
                }.get(kind)
                if key_prefix:
                    key = f"{key_prefix}_{suffix}_pct"
                    normalized_values = []
                    for sample in values:
                        # The FRITZ!Box may include null entries in a series.
                        # Ignore those individual samples instead of discarding
                        # the complete direction (especially total upstream).
                        if sample is None:
                            continue
                        try:
                            normalized_values.append(normalize_utilization_percent(sample))
                        except (TypeError, ValueError) as err:
                            _LOGGER.debug("Ungültiger Messpunkt in %s.%s übersprungen: %s", kind, direction, err)
                    if not normalized_values:
                        _LOGGER.warning("Keine gültigen Messpunkte in Auslastungsreihe %s.%s", kind, direction)
                        continue
                    data[key] = {
                        "value": normalized_values[-1],
                        "unit": "%",
                        "source": f"/api/v0/monitor/segment/0 ({kind}.{direction})",
                        "history": normalized_values,
                        "sample_interval_ms": payload.get("sampleInterval"),
                        "last_sample_time": payload.get("lastSampleTime"),
                    }
        if series and not upload_series_found:
            diagnostics = [
                {
                    "mediaType": item.get("mediaType"),
                    "type": item.get("type"),
                    "keys": sorted(item.keys()),
                    "upstream_type": type(item.get("upstream")).__name__,
                    "upstream_length": len(item.get("upstream")) if isinstance(item.get("upstream"), list) else None,
                }
                for item in series if isinstance(item, dict)
            ]
            _LOGGER.warning("Glasfaser-Monitor-API: keine upstream-Reihe gefunden; Reihen-Diagnose: %s", diagnostics)
        if data:
            data["utilization_sample_interval_ms"] = payload.get("sampleInterval")
            data["utilization_last_sample_time"] = payload.get("lastSampleTime")
            _LOGGER.info("Glasfaser-Monitor-API erfolgreich: %d Auslastungswerte empfangen", len(data) - 2)
        else:
            _LOGGER.warning("Monitor-API antwortete, aber keine passenden Glasfaser-Reihen gefunden. JSON-Schlüssel: %s", list(payload.keys()) if isinstance(payload, dict) else type(payload).__name__)
        return data

    async def _extend_utilization_history(self, data):
        """Persist samples so graph ranges can extend beyond FRITZ!OS's short buffer."""
        if self._utilization_history is None:
            stored = await self._utilization_store.async_load()
            self._utilization_history = stored if isinstance(stored, dict) else {}
            # Repair persisted samples from earlier versions that stored hundredths.
            for stored_key, stored_points in list(self._utilization_history.items()):
                if not isinstance(stored_points, list):
                    self._utilization_history[stored_key] = []
                    continue
                repaired = []
                for point in stored_points:
                    try:
                        repaired.append([int(point[0]), normalize_utilization_percent(point[1])])
                    except (IndexError, TypeError, ValueError):
                        continue
                self._utilization_history[stored_key] = repaired
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        sample_time = data.get("utilization_last_sample_time")
        sample_key = str(sample_time) if sample_time is not None else str(now_ms)
        interval = int(data.get("utilization_sample_interval_ms") or 60000)
        for key, item in data.items():
            if not key.startswith("utilization_") or not isinstance(item, dict) or "history" not in item:
                continue
            values = item.get("history") or []
            if not values:
                continue
            history = self._utilization_history.setdefault(key, [])
            if not history:
                start_ms = now_ms - (len(values) - 1) * interval
                history.extend([[start_ms + index * interval, normalize_utilization_percent(value)] for index, value in enumerate(values)])
            elif self._utilization_last_sample != sample_key:
                history.append([now_ms, normalize_utilization_percent(values[-1])])
            cutoff = now_ms - 7 * 24 * 60 * 60 * 1000
            history = [point for point in history if point[0] >= cutoff]
            self._utilization_history[key] = history
            item["history"] = [point[1] for point in history]
            item["history_timestamps"] = [point[0] for point in history]
            item["sample_interval_ms"] = interval
        self._utilization_last_sample = sample_key
        await self._utilization_store.async_save(self._utilization_history)
    async def _fetch_internet_bandwidth(self, session):
        """Read the maximum Internet bandwidth, not the GPON physical rate."""
        if not self.wan_common_control_url:
            return {}

        async def read_group(index):
            return await self._soap_request(
                session,
                self.wan_common_control_url,
                self.wan_common_service_type,
                ONLINE_MONITOR_ACTION,
                {"NewSyncGroupIndex": index},
            )

        return await read_internet_bandwidth(read_group)

    async def _discover_igd(self, session):
        """Discover the optional IGD status service; no setting is changed."""
        now = asyncio.get_running_loop().time()
        if (self._igd_service and self._igd_common_service) or now < self._igd_next_discovery:
            return self._igd_service
        self._igd_next_discovery = now + 300
        base = f"http://{self.host}:{self.port}/"
        async with session.get(urljoin(base, "igddesc.xml")) as resp:
            resp.raise_for_status()
            root = ET.fromstring(await resp.text())
        ip_service, self._igd_common_service = discover_igd_services(root, base)
        if ip_service:
            self._igd_service = ip_service
        return self._igd_service

    async def _fetch_usage_counters(self, session):
        """Read only explicitly advertised IGD 64-bit Internet byte totals."""
        await self._discover_igd(session)
        service = self._igd_common_service
        if not service:
            return {}
        reply = await self._soap_request(session, service["url"], service["serviceType"], "GetAddonInfos")
        return parse_consumption_counters(reply)

    async def _track_data_usage(self, data, counters, observed_at):
        """Persist the baseline and calendar sums together before publication."""
        if not counters:
            return
        if self._usage_state is None:
            stored = await self._usage_store.async_load()
            self._usage_state = stored if isinstance(stored, dict) else {}
        state, values = update_usage(
            self._usage_state, counters, observed_at, self.hass.config.time_zone,
        )
        if values:
            if state != self._usage_state:
                await self._usage_store.async_save(state)
                self._usage_state = state
            data.update(values)

    async def _fetch_wan_details(self, session, existing, result):
        """Read optional WAN details without retaining full SOAP responses.

        Result is updated after each successful call so a slow optional service
        cannot discard earlier readings or disrupt the main GPON polling.
        """
        async def read(service, action):
            if not service:
                return {}
            try:
                return await self._soap_request(session, service["url"], service["serviceType"], action)
            except (ConfigEntryAuthFailed, aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, UpdateFailed, ValueError):
                # WAN GetInfo may include credentials or identifying information.
                _LOGGER.debug("Optionale WAN-Statusabfrage %s nicht verfügbar.", action)
                return {}

        def add(items):
            for key, item in items.items():
                if key not in existing:
                    result.setdefault(key, item)

        if self.wan_common_control_url:
            common = {"url": self.wan_common_control_url, "serviceType": self.wan_common_service_type}
            add(parse_provider(await read(common, "X_AVM-DE_GetActiveProvider")))

        default = await read(self._layer3_service, "GetDefaultConnectionService")
        service = select_wan_service(default.get("NewDefaultConnectionService"), self._wan_services)
        if service:
            add(parse_wan_info(await read(service, "GetInfo"), service["serviceType"].split(":")[-2]))

        try:
            igd = await self._discover_igd(session)
        except (aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, ValueError):
            _LOGGER.debug("Optionale IGD-Statusschnittstelle nicht verfügbar.")
            return
        if not igd:
            return
        address = await read(igd, "X_AVM_DE_GetExternalIPv6Address")
        prefix = await read(igd, "X_AVM_DE_GetIPv6Prefix")
        add(parse_igd_ipv6(address, prefix, observed_address=existing.get("ipv6_address", {}).get("value")))
        for version, action in ((4, "X_AVM_DE_GetDNSServer"), (6, "X_AVM_DE_GetIPv6DNSServer")):
            # Never mix numbered DNS slots from different sources.
            if not any(f"dns_ipv{version}_server_{index}" in existing for index in (1, 2)):
                add(parse_igd_dns(await read(igd, action), version))

    async def _fetch_device_log(self):
        """Fetch AVM's structured device log and persist unseen entries."""
        async with await self._get_session() as session:
            if not self.device_info_control_url:
                if not self.control_url:
                    await self._discover(session)
                if not self.device_info_control_url:
                    return []
            result = await self._soap_request(
                session,
                self.device_info_control_url,
                self.device_info_service_type,
                "X_AVM-DE_GetDeviceLogPath",
            )
            log_path = result.get("NewDeviceLogPath")
            if not log_path:
                return []

            log_url = urljoin(f"http://{self.host}:{self.port}/", log_path.lstrip("/"))
            async with session.get(log_url) as resp:
                if resp.status in (401, 403):
                    raise ConfigEntryAuthFailed("FRITZ!Box-Ereignisprotokoll verweigert den Zugriff.")
                resp.raise_for_status()
                root = ET.fromstring(await resp.text())

            if self._device_log_events is None:
                stored = await self._device_log_store.async_load()
                self._device_log_events = stored if isinstance(stored, list) else []

            known = {
                (event.get("id"), event.get("date"), event.get("time"), event.get("group"), event.get("message"))
                for event in self._device_log_events
            }
            added = []
            for node in root.iter():
                if local(node.tag).lower() != "event":
                    continue
                fields = {
                    local(child.tag).lower(): (child.text or "").strip()
                    for child in node
                }
                if not fields.get("msg"):
                    continue
                event = {
                    "id": fields.get("id"),
                    "group": fields.get("group"),
                    "date": fields.get("date"),
                    "time": fields.get("time"),
                    "message": fields.get("msg"),
                }
                key = (event["id"], event["date"], event["time"], event["group"], event["message"])
                if key not in known:
                    known.add(key)
                    added.append(event)

            if added:
                self._device_log_events.extend(added)
                self._device_log_events = self._device_log_events[-1000:]
                await self._device_log_store.async_save(self._device_log_events)
            return self._device_log_events[-200:]


    async def _track_connection_events(self, data):
        """Detect GPON resynchronizations and retain the observation window."""
        if self._connection_state is None:
            stored = await self._connection_store.async_load()
            self._connection_state = stored if isinstance(stored, dict) else {}
        state = self._connection_state
        state.setdefault("events", [])
        now = datetime.now(timezone.utc)
        state.setdefault("monitoring_since", now.isoformat())
        now_iso = now.isoformat()

        resync_item = data.get("resyncs")
        current_resyncs = resync_item.get("value") if isinstance(resync_item, dict) else None
        showtime_item = data.get("minutes_in_showtime")
        current_showtime = showtime_item.get("value") if isinstance(showtime_item, dict) else None
        previous_resyncs = state.get("last_resyncs")
        previous_showtime = state.get("last_showtime")
        previous_observed = state.get("last_observed")

        counter_increased = (
            isinstance(current_resyncs, (int, float))
            and isinstance(previous_resyncs, (int, float))
            and current_resyncs > previous_resyncs
        )
        showtime_reset = (
            isinstance(current_showtime, (int, float))
            and isinstance(previous_showtime, (int, float))
            and current_showtime < previous_showtime
        )

        # Close an outage interval when a successful poll resumes.
        outage_started = state.get("outage_started")
        if outage_started:
            try:
                started = datetime.fromisoformat(outage_started)
                duration = max(0, int((now - started).total_seconds()))
                state["events"].append({
                    "timestamp": now_iso,
                    "type": "recovered",
                    "title": "GPON-Verbindung wieder erreichbar",
                    "description": "Unterbrechung seit der ersten fehlgeschlagenen Abfrage beendet.",
                    "started_at": outage_started,
                    "duration_seconds": duration,
                })
                state["outage_started"] = None
            except (TypeError, ValueError):
                state["outage_started"] = None

        if counter_increased or showtime_reset:
            details = []
            if counter_increased:
                details.append(
                    f"Resynchronisierungszähler: {int(previous_resyncs)} → {int(current_resyncs)}"
                )
            if showtime_reset:
                details.append(
                    f"Showtime-Zähler zurückgesetzt: {int(previous_showtime)} → {int(current_showtime)} min"
                )
            window_text = ""
            if previous_observed:
                window_text = f" Letzte erfolgreiche Beobachtung: {previous_observed}."
            state["events"].append({
                "timestamp": now_iso,
                "type": "reconnected",
                "title": "GPON-Neusynchronisierung erkannt",
                "description": "; ".join(details) + window_text
                    + " Der genaue Ausfallbeginn und die Ausfalldauer sind aus den Polling-Werten nicht ableitbar.",
                "resyncs": int(current_resyncs) if isinstance(current_resyncs, (int, float)) else None,
            })

        # A lower counter usually means the FRITZ!Box restarted. Establish a new
        # baseline without generating a reconnect event.
        if isinstance(current_resyncs, (int, float)):
            state["last_resyncs"] = current_resyncs
        if isinstance(current_showtime, (int, float)):
            state["last_showtime"] = current_showtime
        state["last_observed"] = now_iso

        cutoff = now.timestamp() - 30 * 24 * 60 * 60
        events = []
        for event in state["events"]:
            try:
                timestamp = datetime.fromisoformat(event["timestamp"]).timestamp()
            except (KeyError, TypeError, ValueError):
                continue
            if timestamp >= cutoff:
                events.append(event)
        state["events"] = events[-100:]
        data["_connection_events"] = state["events"]
        data["_fiber_connection_status"] = (
            "Verbunden" if isinstance(current_showtime, (int, float))
            else "Status unbekannt"
        )
        data["_last_reconnect"] = (
            state["events"][-1]["timestamp"] if state["events"] else None
        )
        # Calculate downtime only inside both the requested window and the
        # period for which this integration has actually been monitoring.
        windows = {"24h": 86400, "7d": 604800, "30d": 2592000}
        statistics = {}
        try:
            monitoring_since = datetime.fromisoformat(state["monitoring_since"]).timestamp()
        except (KeyError, TypeError, ValueError):
            monitoring_since = now.timestamp()
            state["monitoring_since"] = now.isoformat()

        now_ts = now.timestamp()
        for label, seconds in windows.items():
            coverage_start = max(now_ts - seconds, monitoring_since)
            observed_seconds = max(0.0, now_ts - coverage_start)
            downtime = 0.0
            interruptions = 0

            for event in state["events"]:
                if event.get("type") != "recovered":
                    continue
                try:
                    end_time = datetime.fromisoformat(event["timestamp"]).timestamp()
                    start_time = datetime.fromisoformat(event["started_at"]).timestamp()
                except (KeyError, TypeError, ValueError):
                    continue
                overlap = max(0.0, min(end_time, now_ts) - max(start_time, coverage_start))
                if overlap > 0:
                    downtime += overlap
                    interruptions += 1

            if state.get("outage_started"):
                try:
                    start_time = datetime.fromisoformat(state["outage_started"]).timestamp()
                    overlap = max(0.0, now_ts - max(start_time, coverage_start))
                    if overlap > 0:
                        downtime += overlap
                        interruptions += 1
                except (TypeError, ValueError):
                    pass

            # Defensive clamping protects against overlapping/corrupt legacy
            # events and guarantees that reported downtime cannot exceed coverage.
            downtime = min(downtime, observed_seconds)
            availability = (
                100.0 * (observed_seconds - downtime) / observed_seconds
                if observed_seconds > 0 else None
            )
            statistics[label] = {
                "availability_percent": round(availability, 3) if availability is not None else None,
                "downtime_seconds": int(downtime),
                "interruptions": interruptions,
                "average_downtime_seconds": int(downtime / interruptions) if interruptions else 0,
                "observed_seconds": int(observed_seconds),
            }
        data["_connection_statistics"] = statistics

        await self._connection_store.async_save(state)

    async def _async_update_data(self):
        data, raw = {}, {}
        try:
            async with await self._get_session() as session:
                for action in ("GetInfo", "GetInfoGPON", "GetStatistics"):
                    try:
                        raw.update(await self._soap(session, action))
                    except ConfigEntryAuthFailed:
                        raise
                    except (aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, UpdateFailed) as err:
                        _LOGGER.debug("WANFiber %s nicht verfügbar: %s", action, err)
                # Optional, documented monitor action; missing rights or fields
                # must not affect any of the established GPON sensors.
                if raw:
                    try:
                        data.update(await self._fetch_internet_bandwidth(session))
                    except (ConfigEntryAuthFailed, aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, UpdateFailed, ValueError) as err:
                        _LOGGER.debug("Internet-Bandbreite über TR-064 nicht verfügbar: %s", err)
            for field, value in raw.items():
                if field in FIELD_MAP:
                    key, unit = FIELD_MAP[field]
                    try:
                        if key in {"rx_power","tx_power"}:
                            # FRITZ!Box 5590 response observed by user returns 0 for
                            # optical levels; expose as unavailable rather than fake 0 dBm.
                            raw_level = float(value)
                            val = None if raw_level == 0 else raw_level / 1000
                        elif key in {"rx_power_min","rx_power_max","tx_power_min","tx_power_max"}:
                            val = float(value) / 1000
                        elif key in {"bytes_sent","bytes_received","packets_sent","packets_received",
                                     "packet_errors_sent","packet_errors_received","packets_multicast",
                                     "connection_rate_down","connection_rate_up","resyncs","minutes_in_showtime",
                                     "onu_id","gem_port_count","tx_wavelength"}:
                            val = int(value)
                        else:
                            val = value
                    except (ValueError, TypeError):
                        val = value
                    data[key] = {"value": val, "unit": unit, "source": field}
                else:
                    # Preserve all unknown GPON fields as diagnostic attributes.
                    pass
            # Fall back to the optical readings displayed by the FRITZ!OS UI
            # when TR-064 reports zero or omits the current optical levels.
            if any(data.get(key, {}).get("value") is None for key in ("rx_power", "tx_power")):
                try:
                    optical = await self._fetch_fiber_stats()
                    for key, item in optical.items():
                        if data.get(key, {}).get("value") is None:
                            data[key] = item
                except (ConfigEntryAuthFailed, aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, ValueError, UpdateFailed) as err:
                    _LOGGER.warning("Optische Pegel über FRITZ!OS-Statusseite nicht verfügbar: %s", err)

            # Only publish a receive wavelength if the FRITZ!Box actually returns
            # a corresponding field. Do not infer it from GPON standards or fiber mode.
            for field, value in raw.items():
                normalized = field.lower().replace("_", "")
                if "wavelength" in normalized and ("rx" in normalized or "receive" in normalized):
                    try:
                        wavelength = int(float(value))
                    except (TypeError, ValueError):
                        continue
                    if wavelength > 0:
                        data["rx_wavelength"] = {
                            "value": wavelength,
                            "unit": "nm",
                            "source": field,
                        }
                        break

            # Fetch actual optical segment utilization from the FRITZ!OS web API.
            # This is the same endpoint used by the Netzauslastung page in the UI.
            try:
                data.update(await self._fetch_utilization())
                await self._extend_utilization_history(data)
            except (ConfigEntryAuthFailed, aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, ValueError, UpdateFailed) as err:
                # Keep TR-064 sensors working even if the undocumented web API is unavailable.
                # Log at warning level so the reason is visible without enabling debug logging.
                _LOGGER.warning("Glasfaser-Auslastung über FRITZ!OS-API nicht verfügbar: %s", err)

            # Read SFP diagnostics first to preserve existing source precedence.
            try:
                data.update(await self._fetch_sfp_temperature())
            except (ConfigEntryAuthFailed, aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, ValueError, UpdateFailed) as err:
                _LOGGER.warning("SFP-Lasertemperatur über FRITZ!OS nicht verfügbar: %s", err)

            # Reuse the one existing inetOv request for the new sensors and
            # explicit fallback readings. OLT information stays separate.
            web_overview = {}
            try:
                web_overview = await self._fetch_web_overviews()
                merge_inetov(data, web_overview)
            except (ConfigEntryAuthFailed, aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, ValueError, UpdateFailed) as err:
                _LOGGER.debug("Internet-Übersicht über FRITZ!OS nicht verfügbar: %s", err)

            # Diagnose using the final current sample, not the hourly chart
            # fallback; existing optical sensor values and sources stay intact.
            data.update(evaluate_optical_diagnostics(data, web_overview))

            # Optional protocol-specific WAN and IGD details; limit total time.
            # Do not publish raw service payloads or let these calls fail GPON.
            if raw:
                wan_details = {}
                try:
                    async with await self._get_session() as session:
                        await asyncio.wait_for(self._fetch_wan_details(session, data, wan_details), timeout=15)
                except (ConfigEntryAuthFailed, aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, UpdateFailed, ValueError):
                    _LOGGER.debug("Optionale Internet-Verbindungsdetails teilweise nicht verfügbar.")
                data.update(wan_details)

                # IGD 64-bit counters are optional and have a separate, bounded
                # local request. Never substitute WANFiber's 32-bit counters.
                try:
                    async with await self._get_session() as session:
                        counters = await asyncio.wait_for(self._fetch_usage_counters(session), timeout=5)
                    await self._track_data_usage(data, counters, datetime.now(timezone.utc))
                except Exception:
                    # Do not log raw SOAP replies or Storage contents; and do
                    # not let optional usage accounting break existing sensors.
                    _LOGGER.debug("Internet-Verbrauchszähler vorübergehend nicht verfügbar.")

            # Estimate local WAN traffic from deltas of cumulative byte counters.
            # This is not the provider's total GPON/PON utilization graph.
            now = asyncio.get_running_loop().time()
            sent = data.get("bytes_sent", {}).get("value")
            received = data.get("bytes_received", {}).get("value")
            if sent is not None and received is not None:
                if self._previous_counters is not None and self._previous_time is not None:
                    elapsed = max(now - self._previous_time, 0.001)
                    prev_sent, prev_received = self._previous_counters
                    delta_sent = max(int(sent) - int(prev_sent), 0)
                    delta_received = max(int(received) - int(prev_received), 0)
                    data["traffic_upload_bps"] = {"value": round(delta_sent * 8 / elapsed), "unit": "bit/s", "source": "byte-counter delta"}
                    data["traffic_download_bps"] = {"value": round(delta_received * 8 / elapsed), "unit": "bit/s", "source": "byte-counter delta"}
                    # Default reference capacity 1 Gbit/s each way; user can interpret
                    # as approximate utilization and change constants in the options later.
                    data["utilization_upload_pct"] = {"value": round(delta_sent * 8 / elapsed / 1_000_000_000 * 100, 3), "unit": "%", "source": "estimated from byte-counter delta / 1 Gbit/s reference"}
                    data["utilization_download_pct"] = {"value": round(delta_received * 8 / elapsed / 1_000_000_000 * 100, 3), "unit": "%", "source": "estimated from byte-counter delta / 1 Gbit/s reference"}
                self._previous_counters = (int(sent), int(received))
                self._previous_time = now
            if not raw:
                raise UpdateFailed("Keine Daten von X_AVM-DE_WANFiber erhalten.")
            await self._track_connection_events(data)
            try:
                data["_device_log_events"] = await self._fetch_device_log()
                data["_device_log_available"] = True
            except (ConfigEntryAuthFailed, aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, UpdateFailed) as err:
                _LOGGER.debug("FRITZ!Box-Ereignisprotokoll nicht verfügbar: %s", err)
                data["_device_log_events"] = self._device_log_events[-200:] if self._device_log_events else []
                data["_device_log_available"] = False
            data["_raw_attributes"] = raw
            data["_available_fields"] = list(raw.keys())
            return data
        except ConfigEntryAuthFailed:
            raise
        except Exception as err:
            try:
                if self._connection_state is None:
                    stored = await self._connection_store.async_load()
                    self._connection_state = stored if isinstance(stored, dict) else {"events": []}
                state = self._connection_state
                if not state.get("outage_started"):
                    now_iso = datetime.now(timezone.utc).isoformat()
                    state["outage_started"] = now_iso
                    state.setdefault("events", []).append({
                        "timestamp": now_iso,
                        "type": "interrupted",
                        "title": "GPON-Abfrage fehlgeschlagen",
                        "description": "Erste fehlgeschlagene Abfrage erkannt; der tatsächliche Beginn kann früher liegen.",
                    })
                    state["events"] = state["events"][-100:]
                    await self._connection_store.async_save(state)
            except Exception as store_err:
                _LOGGER.warning("GPON-Unterbrechung konnte nicht gespeichert werden: %s", store_err)
            raise UpdateFailed(f"GPON-Abfrage fehlgeschlagen: {err}") from err
