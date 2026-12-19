from homeassistant.components.sensor import SensorEntity
from homeassistant.const import UnitOfDataRate, UnitOfInformation
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

SENSORS = {
    "rx_power": ("Optische Empfangsleistung (RX)", "mdi:arrow-down-bold-circle-outline", "measurement", "dBm"),
    "sfp_temperature": ("Glasfaser-Lasertemperatur", "mdi:thermometer", "measurement", "°C"),
    "sfp_connection_status": ("Glasfaser-SFP-Verbindungsstatus", "mdi:lan-connect", None, None),
    "sfp_voltage": ("SFP-Versorgungsspannung", "mdi:flash", "measurement", "V"),
    "sfp_tx_bias_current": ("SFP-Sendestrom", "mdi:current-dc", "measurement", "mA"),
    "sfp_connector": ("SFP-Steckverbinder", "mdi:ethernet", None, None),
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
    "fiber_mode": ("Glasfasermodus", "mdi:fiber-optic", None, None),
    "module_manufacturer": ("SFP-Hersteller", "mdi:factory", None, None),
    "module_type": ("SFP-Typ", "mdi:ethernet", None, None),
    "module_serial_number": ("SFP-Seriennummer", "mdi:identifier", None, None),
    "tx_wavelength": ("Wellenlänge Senderichtung (TX)", "mdi:waveform", "measurement", "nm"),
    "rx_wavelength": ("Wellenlänge Empfangsrichtung (RX)", "mdi:waveform", "measurement", "nm"),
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
async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([GponSensor(coordinator, entry, key, meta) for key, meta in SENSORS.items()])

class GponSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    def __init__(self, coordinator, entry, key, meta):
        super().__init__(coordinator)
        self.key = key
        self._attr_name, self._attr_icon, self._attr_state_class, unit = meta
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_native_unit_of_measurement = (
            UnitOfInformation.BYTES if unit == "B"
            else UnitOfDataRate.MEGABITS_PER_SECOND if key in {"traffic_download_bps", "traffic_upload_bps"}
            else UnitOfDataRate.GIGABITS_PER_SECOND if key in {"connection_rate_down", "connection_rate_up"}
            else unit
        )
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)},
            name="FRITZ!Box GPON", manufacturer="AVM", model="FRITZ!Box 5590 Fiber WANFiber")
    @property
    def available(self):
        return super().available and self.key in self.coordinator.data
    @property
    def native_value(self):
        item = self.coordinator.data.get(self.key)
        if not isinstance(item, dict):
            return None
        value = item.get("value")
        if self.key in {"connection_rate_down", "connection_rate_up"} and value is not None:
            return value / 1_000_000
        if self.key in {"traffic_download_bps", "traffic_upload_bps"} and value is not None:
            return value / 1_000_000
        return value
    @property
    def extra_state_attributes(self):
        item = self.coordinator.data.get(self.key)
        return {
            "tr064_field": item.get("source") if isinstance(item, dict) else None,
            "raw_gpon_fields": self.coordinator.data.get("_raw_attributes", {}),
            "returned_fields": self.coordinator.data.get("_available_fields", []),
            "history": item.get("history") if isinstance(item, dict) else None,
            "history_timestamps": item.get("history_timestamps") if isinstance(item, dict) else None,
            "sample_interval_ms": item.get("sample_interval_ms") if isinstance(item, dict) else None,
            "last_sample_time": item.get("last_sample_time") if isinstance(item, dict) else None,
            "fiber_connection_status": self.coordinator.data.get("_fiber_connection_status"),
            "last_reconnect": self.coordinator.data.get("_last_reconnect"),
            "connection_events": self.coordinator.data.get("_connection_events", []) if self.key == "resyncs" else None,
            "connection_statistics": self.coordinator.data.get("_connection_statistics", {}) if self.key == "resyncs" else None,
            "device_log_available": self.coordinator.data.get("_device_log_available") if self.key == "resyncs" else None,
            "device_log_events": self.coordinator.data.get("_device_log_events", []) if self.key == "resyncs" else None,
        }
