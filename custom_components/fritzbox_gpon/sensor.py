from datetime import datetime, timezone
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfDataRate, UnitOfInformation, UnitOfTime
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN
from .diagnosis import WINDOWS, QUALITY_FIELDS

# Keep recorder attributes bounded. Home Assistant stores state attributes with
# every state change, so large diagnostic payloads must not be copied to entities.
MAX_HISTORY_ATTRIBUTES = 200
MAX_CONNECTION_EVENTS_ATTRIBUTES = 8

SENSORS = {
    "rx_trend_status": ("RX Langzeittrend", "mdi:chart-line", None, None),
    "tx_trend_status": ("TX Langzeittrend", "mdi:chart-line", None, None),
    "rx_trend_change": ("RX Signalreserve Trendänderung", "mdi:chart-line", "measurement", "dB"),
    "tx_trend_change": ("TX Signalreserve Trendänderung", "mdi:chart-line", "measurement", "dB"),
    "health_index": ("Glasfaser-Gesundheitsindex", "mdi:heart-pulse", "measurement", None),
    "health_coverage": ("Glasfaser-Gesundheitsindex Datenabdeckung", "mdi:percent", "measurement", "%"),
    "health_status": ("Glasfaser-Gesundheitsstatus", "mdi:traffic-light", None, None),
    "speedtest_download": ("Speedtest Download", "mdi:download", "measurement", "Mbit/s"),
    "speedtest_upload": ("Speedtest Upload", "mdi:upload", "measurement", "Mbit/s"),
    "speedtest_latency": ("Speedtest HTTP-Latenz", "mdi:timer-outline", "measurement", "ms"),
    "speedtest_jitter": ("Speedtest HTTP-Jitter", "mdi:chart-line", "measurement", "ms"),
    "speedtest_download_pct": ("Speedtest Download Anteil Internet-Bandbreite", "mdi:percent", "measurement", "%"),
    "speedtest_upload_pct": ("Speedtest Upload Anteil Internet-Bandbreite", "mdi:percent", "measurement", "%"),
    "speedtest_measured_at": ("Speedtest Letzte erfolgreiche Messung", "mdi:clock-outline", None, None),
    "speedtest_server": ("Speedtest Messserver", "mdi:server-network", None, None),
    "speedtest_performance_status": ("Speedtest Bewertung letzte drei Tests", "mdi:chart-line", None, None),
    "speedtest_status": ("Speedtest Status", "mdi:speedometer", None, None),
    "internet_ping": ("Internet Ping aktuell", "mdi:timer-outline", "measurement", "ms"),
    "internet_ping_avg": ("Internet Ping Durchschnitt", "mdi:timer-outline", "measurement", "ms"),
    "internet_ping_min": ("Internet Ping Minimum", "mdi:timer-outline", "measurement", "ms"),
    "internet_ping_max": ("Internet Ping Maximum", "mdi:timer-outline", "measurement", "ms"),
    "internet_jitter": ("Internet Jitter", "mdi:chart-line", "measurement", "ms"),
    "internet_packet_loss": ("Internet Paketverlust", "mdi:percent", "measurement", "%"),
    "internet_quality_status": ("Internet Qualitätsstatus", "mdi:traffic-light", None, None),
    "rx_power": ("Optische Empfangsleistung (RX)", "mdi:arrow-down-bold-circle-outline", "measurement", "dBm"),
    "sfp_temperature": ("Glasfaser-Lasertemperatur", "mdi:thermometer", "measurement", "°C"),
    "sfp_connection_status": ("Glasfaser-SFP-Verbindungsstatus", "mdi:lan-connect", None, None),
    "sfp_voltage": ("SFP-Versorgungsspannung", "mdi:flash", "measurement", "V"),
    "sfp_tx_bias_current": ("SFP-Sendestrom", "mdi:current-dc", "measurement", "mA"),
    "sfp_connector": ("SFP-Steckverbinder", "mdi:ethernet", None, None),
    "olt_manufacturer": ("OLT-Hersteller / Netzbetreiber", "mdi:domain", None, None),
    "olt_version": ("OLT-Versionsnummer", "mdi:counter", None, None),
    "pon_id": ("PON-ID", "mdi:identifier", None, None),
    "ploam_status": ("PLOAM-Status", "mdi:lan-check", None, None),
    "equalization_delay": ("GPON Equalization Delay", "mdi:timer-outline", "measurement", "Bits"),
    "gem_ports_upstream": ("GEM-Ports Upstream", "mdi:lan", "measurement", "ports"),
    "gem_ports_downstream": ("GEM-Ports Downstream", "mdi:lan", "measurement", "ports"),
    "omci_packets_upstream": ("OMCI-Pakete Upstream", "mdi:counter", "total_increasing", "packets"),
    "omci_packets_downstream": ("OMCI-Pakete Downstream", "mdi:counter", "total_increasing", "packets"),
    "multicast_packets_upstream": ("Multicast-Pakete Upstream", "mdi:counter", "total_increasing", "packets"),
    "multicast_packets_downstream": ("Multicast-Pakete Downstream", "mdi:counter", "total_increasing", "packets"),
    "unicast_packets_upstream": ("Unicast-Pakete Upstream", "mdi:counter", "total_increasing", "packets"),
    "unicast_packets_downstream": ("Unicast-Pakete Downstream", "mdi:counter", "total_increasing", "packets"),
    "fec_upstream": ("FEC Upstream", "mdi:check-network-outline", None, None),
    "fec_downstream": ("FEC Downstream", "mdi:check-network-outline", None, None),
    "pon_encryption_upstream": ("PON-Verschlüsselung Upstream", "mdi:lock", None, None),
    "pon_encryption_downstream": ("PON-Verschlüsselung Downstream", "mdi:lock", None, None),
    "tx_power": ("Optische Sendeleistung (TX)", "mdi:arrow-up-bold-circle-outline", "measurement", "dBm"),
    "rx_power_min": ("RX-Grenzwert Minimum", "mdi:arrow-down-bold", "measurement", "dBm"),
    "rx_power_max": ("RX-Grenzwert Maximum", "mdi:arrow-up-bold", "measurement", "dBm"),
    "tx_power_min": ("TX-Grenzwert Minimum", "mdi:arrow-down-bold", "measurement", "dBm"),
    "tx_power_max": ("TX-Grenzwert Maximum", "mdi:arrow-up-bold", "measurement", "dBm"),
    "rx_signal_margin": ("RX-Signalreserve", "mdi:arrow-down-bold-circle-outline", "measurement", "dB"),
    "tx_signal_margin": ("TX-Signalreserve", "mdi:arrow-up-bold-circle-outline", "measurement", "dB"),
    "rx_signal_status": ("RX-Signalstatus", "mdi:traffic-light", None, None),
    "tx_signal_status": ("TX-Signalstatus", "mdi:traffic-light", None, None),
    "optical_signal_status": ("Glasfaser optischer Qualitätsstatus", "mdi:traffic-light", None, None),
    "modem_software_version": ("Modem-Software-Version", "mdi:chip", None, None),
    "fiber_connection_uptime": ("Glasfaser-Internet Verbindungsdauer", "mdi:timer-outline", "measurement", "s"),
    "fiber_internet_status": ("Glasfaser-Internetstatus", "mdi:wan", None, None),
    "fiber_line_state": ("Glasfaser Leitungsstatus", "mdi:lan-connect", None, None),
    "fiber_mode": ("Glasfasermodus", "mdi:fiber-optic", None, None),
    "module_manufacturer": ("SFP-Hersteller", "mdi:factory", None, None),
    "module_type": ("SFP-Typ", "mdi:ethernet", None, None),
    "module_serial_number": ("SFP-Seriennummer", "mdi:identifier", None, None),
    "tx_wavelength": ("Wellenlänge Senderichtung (TX)", "mdi:waveform", "measurement", "nm"),
    "rx_wavelength": ("Wellenlänge Empfangsrichtung (RX)", "mdi:waveform", "measurement", "nm"),
    "gpon_serial": ("GPON-Seriennummer", "mdi:identifier", None, None),
    "onu_id": ("ONU-ID", "mdi:identifier", None, None),
    "uni_type": ("UNI-Typ", "mdi:ethernet", None, None),
    "gem_port_count": ("GEM-Port-Anzahl", "mdi:lan", "measurement", "ports"),
    "bytes_sent": ("Glasfaser Bytes gesendet", "mdi:upload", "total_increasing", "B"),
    "bytes_received": ("Glasfaser Bytes empfangen", "mdi:download", "total_increasing", "B"),
    "packets_sent": ("Glasfaser Pakete gesendet", "mdi:upload-network", "total_increasing", "packets"),
    "packets_received": ("Glasfaser Pakete empfangen", "mdi:download-network", "total_increasing", "packets"),
    "packet_errors_sent": ("Glasfaser Paketfehler gesendet", "mdi:alert-circle-outline", "total_increasing", "packets"),
    "packet_errors_received": ("Glasfaser Paketfehler empfangen", "mdi:alert-circle-outline", "total_increasing", "packets"),
    "packets_multicast": ("Glasfaser Multicast-Pakete", "mdi:lan", "total_increasing", "packets"),
    "internet_provider": ("Internetanbieter", "mdi:domain", None, None),
    "ipv4_connection_status": ("Internet IPv4 Verbindungsstatus", "mdi:lan-connect", None, None),
    "ipv4_connection_uptime": ("Internet IPv4 Verbindungsdauer", "mdi:timer-outline", "measurement", "s"),
    "ipv4_connected_since": ("Internet IPv4 verbunden seit", "mdi:clock-outline", None, None),
    "ipv4_address": ("Internet IPv4-Adresse", "mdi:ip-network", None, None),
    "ipv6_connection_status": ("Internet IPv6 Verbindungsstatus", "mdi:lan-connect", None, None),
    "ipv6_connection_uptime": ("Internet IPv6 Verbindungsdauer", "mdi:timer-outline", "measurement", "s"),
    "ipv6_connected_since": ("Internet IPv6 verbunden seit", "mdi:clock-outline", None, None),
    "ipv6_address": ("Internet IPv6-Adresse", "mdi:ip-network", None, None),
    "ipv6_prefix": ("Internet IPv6-Präfix", "mdi:ip-network-outline", None, None),
    "ipv6_address_valid_lifetime": ("IPv6-Adresse gültig für", "mdi:timer-outline", "measurement", "s"),
    "ipv6_address_preferred_lifetime": ("IPv6-Adresse bevorzugt für", "mdi:timer-outline", "measurement", "s"),
    "ipv6_prefix_valid_lifetime": ("IPv6-Präfix gültig für", "mdi:timer-outline", "measurement", "s"),
    "ipv6_prefix_preferred_lifetime": ("IPv6-Präfix bevorzugt für", "mdi:timer-outline", "measurement", "s"),
    "dns_ipv4_server_1": ("DNS IPv4 Server 1", "mdi:dns", None, None),
    "dns_ipv4_server_2": ("DNS IPv4 Server 2", "mdi:dns", None, None),
    "dns_ipv6_server_1": ("DNS IPv6 Server 1", "mdi:dns", None, None),
    "dns_ipv6_server_2": ("DNS IPv6 Server 2", "mdi:dns", None, None),
    "internet_bandwidth_download": ("Internet-Bandbreite Download (max.)", "mdi:download", "measurement", "Mbit/s"),
    "internet_bandwidth_upload": ("Internet-Bandbreite Upload (max.)", "mdi:upload", "measurement", "Mbit/s"),
    "data_usage_day_download": ("Datenverbrauch Download heute", "mdi:download", "total", "B"),
    "data_usage_day_upload": ("Datenverbrauch Upload heute", "mdi:upload", "total", "B"),
    "data_usage_day_total": ("Datenverbrauch Gesamt heute", "mdi:chart-bar", "total", "B"),
    "data_usage_week_download": ("Datenverbrauch Download diese Woche", "mdi:download", "total", "B"),
    "data_usage_week_upload": ("Datenverbrauch Upload diese Woche", "mdi:upload", "total", "B"),
    "data_usage_week_total": ("Datenverbrauch Gesamt diese Woche", "mdi:chart-bar", "total", "B"),
    "data_usage_month_download": ("Datenverbrauch Download diesen Monat", "mdi:download", "total", "B"),
    "data_usage_month_upload": ("Datenverbrauch Upload diesen Monat", "mdi:upload", "total", "B"),
    "data_usage_month_total": ("Datenverbrauch Gesamt diesen Monat", "mdi:chart-bar", "total", "B"),
    "data_usage_year_download": ("Datenverbrauch Download dieses Jahr", "mdi:download", "total", "B"),
    "data_usage_year_upload": ("Datenverbrauch Upload dieses Jahr", "mdi:upload", "total", "B"),
    "data_usage_year_total": ("Datenverbrauch Gesamt dieses Jahr", "mdi:chart-bar", "total", "B"),
    "connection_rate_down": ("Glasfaser Verbindungsrate Download", "mdi:download", "measurement", "Gbit/s"),
    "connection_rate_up": ("Glasfaser Verbindungsrate Upload", "mdi:upload", "measurement", "Gbit/s"),
    "best_train_state": ("Glasfaser Trainingsstatus", "mdi:check-network-outline", None, None),
    "resyncs": ("Glasfaser Resynchronisierungen", "mdi:sync-alert", "total_increasing", "resyncs"),
    "minutes_in_showtime": ("Glasfaser Showtime-Dauer", "mdi:timer-outline", "measurement", "min"),
    "traffic_download_bps": ("Aktueller Glasfaser Download-Durchsatz", "mdi:download-network", "measurement", "Mbit/s"),
    "traffic_upload_bps": ("Aktueller Glasfaser Upload-Durchsatz", "mdi:upload-network", "measurement", "Mbit/s"),
    "utilization_total_download_pct": ("Glasfaser-Gesamtauslastung Download", "mdi:chart-line", "measurement", "%"),
    "utilization_total_upload_pct": ("Glasfaser-Gesamtauslastung Upload", "mdi:chart-line", "measurement", "%"),
    "utilization_own_download_pct": ("Eigener Glasfaser-Anteil Download", "mdi:chart-line", "measurement", "%"),
    "utilization_own_upload_pct": ("Eigener Glasfaser-Anteil Upload", "mdi:chart-line", "measurement", "%"),
    "utilization_own_theoretical_max_upload_pct": ("Eigener Anteil theoretisches Maximum Upload", "mdi:chart-line", "measurement", "%"),
}


DIAGNOSIS_METRICS = {
    "reachability": ("Prüfziel Erreichbarkeit", "%"),
    "packet_loss": ("ICMP Paketverlust", "%"),
    "ping_avg": ("ICMP Ping Durchschnitt", "ms"),
    "jitter_avg": ("ICMP Jitter Durchschnitt", "ms"),
    "interruptions": ("ICMP Phasen ohne Antwort", None),
    "no_reply_seconds": ("ICMP beobachtete Zeit ohne Antwort", "s"),
}
SENSORS["diagnosis_status"] = ("Verbindungsdiagnose", "mdi:stethoscope", None, None)
for window in WINDOWS:
    for field in QUALITY_FIELDS:
        label, unit = DIAGNOSIS_METRICS[field]
        SENSORS[f"diagnosis_{window}_{field}"] = (f"{label} {window}", "mdi:chart-line", "measurement", unit)

QUALITY_KEYS = {"internet_ping", "internet_ping_avg", "internet_ping_min", "internet_ping_max",
                "internet_jitter", "internet_packet_loss", "internet_quality_status"}


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([GponSensor(coordinator.history if key.startswith(("rx_trend_", "tx_trend_")) else coordinator.health if key.startswith("health_") else coordinator.speedtest if key.startswith("speedtest_") else coordinator.diagnosis if key.startswith("diagnosis_") else coordinator.quality if key in QUALITY_KEYS else coordinator, entry, key, meta)
                        for key, meta in SENSORS.items()])


class GponSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, key, meta):
        super().__init__(coordinator)
        self.key = key
        self._attr_name, self._attr_icon, self._attr_state_class, unit = meta
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_native_unit_of_measurement = (
            UnitOfInformation.BYTES if unit == "B"
            else UnitOfDataRate.MEGABITS_PER_SECOND if key in {"traffic_download_bps", "traffic_upload_bps", "internet_bandwidth_download", "internet_bandwidth_upload", "speedtest_download", "speedtest_upload"}
            else UnitOfDataRate.GIGABITS_PER_SECOND if key in {"connection_rate_down", "connection_rate_up"}
            else UnitOfTime.SECONDS if unit == "s"
            else unit
        )
        if key.startswith("data_usage_"):
            self._attr_device_class = SensorDeviceClass.DATA_SIZE
        elif unit in {"s", "ms"}:
            self._attr_device_class = SensorDeviceClass.DURATION
        elif key in {"ipv4_connected_since", "ipv6_connected_since", "speedtest_measured_at"}:
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        elif key in {"internet_bandwidth_download", "internet_bandwidth_upload", "speedtest_download", "speedtest_upload"}:
            self._attr_device_class = SensorDeviceClass.DATA_RATE
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="FRITZ!Box GPON",
            manufacturer="AVM",
            model="FRITZ!Box 5590 Fiber WANFiber",
        )

    @property
    def available(self):
        return super().available and self.key in (self.coordinator.data or {})

    @property
    def native_value(self):
        item = (self.coordinator.data or {}).get(self.key)
        if not isinstance(item, dict):
            return None
        value = item.get("value")
        if self.key in {"ipv4_connected_since", "ipv6_connected_since", "speedtest_measured_at"} and value is not None:
            return datetime.fromisoformat(value)
        if self.key in {"connection_rate_down", "connection_rate_up"} and value is not None:
            return value if item.get("unit") == "Gbit/s" else value / 1_000_000
        if self.key in {"traffic_download_bps", "traffic_upload_bps"} and value is not None:
            return value / 1_000_000
        return value

    @property
    def last_reset(self):
        # Known calendar boundaries are explicit, even when the first value
        # of a new period is higher than the last value of the previous one.
        if self.key.startswith("data_usage_"):
            item = (self.coordinator.data or {}).get(self.key, {})
            if isinstance(item, dict) and item.get("period_start"):
                return datetime.fromisoformat(item["period_start"]).astimezone(timezone.utc)
        return None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        item = data.get(self.key)
        attrs = {
            "tr064_field": item.get("source") if isinstance(item, dict) else None,
        }

        if self.key == "health_index" and isinstance(item, dict):
            attrs.update({name: item[name] for name in ("category", "coverage", "components", "warning_threshold", "critical_threshold", "history") if name in item})

        if self.key == "speedtest_status" and isinstance(item, dict):
            attrs.update({name: item[name] for name in ("auto", "interval_hours", "history", "server_mode", "server_choices", "profile", "progress", "statistics") if name in item})

        if self.key.startswith("diagnosis_") and isinstance(item, dict):
            attrs.update({name: item[name] for name in ("code", "fiber", "optical", "icmp", "events", "rounds", "window", "fault_report") if name in item})

        if self.key in QUALITY_KEYS and isinstance(item, dict):
            attrs.update({name: item[name] for name in (
                "target", "measured_at", "packets_sent", "packets_received",
            ) if name in item})

        if self.key in {"rx_trend_status", "tx_trend_status"} and isinstance(item, dict):
            attrs.update({name: item[name] for name in (
                "baseline_db", "recent_db", "baseline_hours", "recent_hours",
                "baseline_required_hours", "recent_required_hours", "threshold_db",
                "affected_periods", "reference_period",
            ) if name in item})

        # Small coverage metadata for the Internet consumption cards.
        if self.key.startswith("data_usage_") and isinstance(item, dict):
            attrs.update({name: item[name] for name in ("period_start", "partial", "estimated") if name in item})

        # Small, non-sensitive provenance for calculated optical diagnoses.
        if self.key in {"rx_signal_margin", "tx_signal_margin", "rx_signal_status",
                        "tx_signal_status", "optical_signal_status"} and isinstance(item, dict):
            attrs.update({name: item[name] for name in (
                "measured_power_dbm", "lower_threshold_dbm", "upper_threshold_dbm",
                "measurement_source", "warning_margin_db",
            ) if name in item})

        # Only chart-backed utilization entities need the sampled arrays. Keep a
        # small recent window so Recorder never receives multi-day JSON payloads.
        if self.key.startswith("utilization_") and isinstance(item, dict):
            history = item.get("history")
            timestamps = item.get("history_timestamps")
            if isinstance(history, list) and isinstance(timestamps, list):
                attrs["history"] = history[-MAX_HISTORY_ATTRIBUTES:]
                attrs["history_timestamps"] = timestamps[-MAX_HISTORY_ATTRIBUTES:]
            if item.get("sample_interval_ms") is not None:
                attrs["sample_interval_ms"] = item["sample_interval_ms"]
            if item.get("last_sample_time") is not None:
                attrs["last_sample_time"] = item["last_sample_time"]

        # Keep connection monitoring attributes on the resync counter only.
        # Full raw TR-064 payloads and device-log messages are intentionally not
        # copied into Recorder attributes; they caused repeated >16 KiB warnings.
        if self.key == "resyncs":
            attrs.update({
                "fiber_connection_status": data.get("_fiber_connection_status"),
                "last_reconnect": data.get("_last_reconnect"),
                "connection_events": data.get("_connection_events", [])[-MAX_CONNECTION_EVENTS_ATTRIBUTES:],
                "connection_statistics": data.get("_connection_statistics", {}),
                "device_log_available": data.get("_device_log_available"),
            })
        return attrs
