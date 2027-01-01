"""Record existing coordinator observations; no polling or additional entity states."""
from datetime import datetime, timezone
import logging
from time import monotonic, time

from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN
from .metric_history import MetricHistory, QUALITY_UNITS, router_values
from .optical_trend import sensor_data

_LOGGER = logging.getLogger(__name__)


def history_store(hass, entry):
    return Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_metric_history")


class HistoryCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, router):
        super().__init__(hass, _LOGGER, name="FRITZ!Box GPON Langzeittrend")
        self.store = history_store(hass, entry)
        self.router = router
        self.quality = router.quality
        self.health = router.health
        self.history = MetricHistory(None, self.quality.target, time())
        self.unsubscribers = []
        self.last_save = None

    async def async_start(self):
        try:
            stored = await self.store.async_load()
            self.history = MetricHistory(stored, self.quality.target, time())
        except Exception:
            _LOGGER.warning("Messwertverlauf konnte nicht geladen werden")
        self.unsubscribers = [
            self.router.async_add_listener(self._router_updated),
            self.quality.async_add_listener(self._quality_updated),
            self.health.async_add_listener(self._health_updated),
        ]
        self._router_updated()
        self._quality_updated()
        self._health_updated()

    def _save_later(self, changed):
        # Do not keep rescheduling a delayed save on each live notification.
        now = monotonic()
        if changed and (self.last_save is None or now - self.last_save >= 300):
            self.last_save = now
            self.store.async_delay_save(self.history.snapshot, 10)

    def _router_updated(self):
        now = time()
        data = (self.router.data or {}) if self.router.last_update_success else {}
        changed = False
        for key, value in router_values(data):
            changed |= self.history.add(key, value, now)
        changed |= self.history.record_margins(data, now)
        self._save_later(changed)
        self.async_set_updated_data(sensor_data(self.history, data, now))

    async def _async_update_data(self):
        # Refresh only the analysis of current observations, never poll the router.
        data = (self.router.data or {}) if self.router.last_update_success else {}
        return sensor_data(self.history, data, time())

    def _quality_updated(self):
        if not self.quality.enabled or not self.quality.last_update_success:
            return
        changed = False
        now = time()
        for key in QUALITY_UNITS:
            item = (self.quality.data or {}).get(key, {})
            if not isinstance(item, dict) or item.get("target") != self.quality.target:
                continue
            try:
                measured = datetime.fromisoformat(item["measured_at"])
                if measured.tzinfo is None:
                    continue
                timestamp = measured.astimezone(timezone.utc).timestamp()
            except (KeyError, TypeError, ValueError, OverflowError):
                continue
            if 0 <= now - timestamp <= 180:
                changed |= self.history.add(key, item.get("value"), timestamp)
        self._save_later(changed)

    def _health_updated(self):
        if not self.health.last_update_success:
            return
        item = (self.health.data or {}).get("health_index", {})
        # Keep the existing 24 h chart for partial estimates; do not mix these
        # with fully covered scores in the extended history.
        if isinstance(item, dict) and item.get("coverage") == 100:
            self._save_later(self.history.add("health_index", item.get("value"), time()))

    def query(self, key, period):
        return self.history.query(key, period, time())

    def stop_listeners(self):
        for unsubscribe in self.unsubscribers:
            unsubscribe()
        self.unsubscribers.clear()

    async def async_stop(self):
        self.stop_listeners()
        try:
            await self.store.async_save(self.history.snapshot())
        except Exception:
            _LOGGER.warning("Messwertverlauf konnte nicht gespeichert werden")
