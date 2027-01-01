"""Connection status and derived optical alarm sensors."""
from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .inetov import internet_active


OPTICAL_PROBLEMS = {
    "rx_signal_warning": "RX-Signalwarnung",
    "rx_signal_critical": "RX-Signal kritisch",
    "tx_signal_warning": "TX-Signalwarnung",
    "tx_signal_critical": "TX-Signal kritisch",
    "optical_signal_warning": "Glasfaser Signalwarnung",
    "optical_signal_critical": "Glasfaser Signal kritisch",
}


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        FiberInternetActive(coordinator, entry),
        InternetReachable(coordinator.quality, entry),
        OpticalProblem(coordinator.speedtest, entry, "speedtest_performance_warning", "Speedtest wiederholt niedrige Bandbreite"),
        *(DiagnosisWarning(coordinator.diagnosis, entry, key, name) for key, name in {
            "diagnosis_high_ping": "Internet Ping erhöht",
            "diagnosis_high_jitter": "Internet Jitter erhöht",
            "diagnosis_packet_loss": "Internet Paketverlust erkannt",
        }.items()),
        *(OpticalProblem(coordinator, entry, key, name) for key, name in OPTICAL_PROBLEMS.items()),
        *(OpticalProblem(coordinator.history, entry, key, name) for key, name in {
            "rx_trend_warning": "RX Signalreserve Langzeitwarnung",
            "tx_trend_warning": "TX Signalreserve Langzeitwarnung",
            "optical_trend_warning": "Glasfaser Langzeitwarnung",
        }.items()),
    ])


class FiberInternetActive(CoordinatorEntity, BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_name = "Glasfaser-Internet aktiv"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_fiber_internet_active"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="FRITZ!Box GPON",
            manufacturer="AVM",
            model="FRITZ!Box 5590 Fiber WANFiber",
        )

    @property
    def is_on(self):
        item = (self.coordinator.data or {}).get("fiber_internet_status", {})
        return internet_active(item.get("value") if isinstance(item, dict) else None)

    @property
    def available(self):
        return super().available and self.is_on is not None

    @property
    def extra_state_attributes(self):
        item = (self.coordinator.data or {}).get("fiber_internet_status", {})
        return {"tr064_field": item.get("source") if isinstance(item, dict) else None}

class OpticalProblem(CoordinatorEntity, BinarySensorEntity):
    """A warning or critical state with unknown distinct from False."""

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator, entry, key, name):
        super().__init__(coordinator)
        self.key = key
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="FRITZ!Box GPON",
            manufacturer="AVM",
            model="FRITZ!Box 5590 Fiber WANFiber",
        )

    @property
    def is_on(self):
        item = (self.coordinator.data or {}).get(self.key, {})
        value = item.get("value") if isinstance(item, dict) else None
        return value if type(value) is bool else None

    @property
    def available(self):
        return super().available and self.is_on is not None

    @property
    def extra_state_attributes(self):
        item = (self.coordinator.data or {}).get(self.key, {})
        return {"tr064_field": item.get("source"), **{
            name: item[name] for name in (
                "measured_power_dbm", "lower_threshold_dbm", "upper_threshold_dbm",
                "measurement_source", "warning_margin_db",
            ) if name in item
        }} if isinstance(item, dict) else {}


class InternetReachable(OpticalProblem):
    """At least one ICMP reply from the configured target."""
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry, "internet_reachable", "Internet Prüfziel erreichbar")

    @property
    def extra_state_attributes(self):
        item = (self.coordinator.data or {}).get(self.key, {})
        return {name: item[name] for name in (
            "source", "target", "measured_at", "packets_sent", "packets_received",
        ) if name in item}


class DiagnosisWarning(OpticalProblem):
    """Problem sensors use the existing ICMP warning thresholds."""

    @property
    def extra_state_attributes(self):
        item = (self.coordinator.data or {}).get(self.key, {})
        return {name: item[name] for name in ("source", "threshold", "measurement") if name in item}
