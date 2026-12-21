"""Binary status reported by the FRITZ!OS internet overview."""
from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .inetov import internet_active


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([FiberInternetActive(coordinator, entry)])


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
