from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, config_entry, async_add_entities):
    coordinator = hass.data[DOMAIN][config_entry.entry_id]
    async_add_entities(
        FritzboxGponSensor(coordinator, key) for key in coordinator.data
    )


class FritzboxGponSensor(CoordinatorEntity, SensorEntity):
    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_name = f"FRITZ!Box GPON {key}"
        self._attr_unique_id = f"{DOMAIN}_{key}"

    @property
    def native_value(self):
        value = self.coordinator.data.get(self.key)
        if isinstance(value, (str, int, float)):
            return value
        return str(value)
