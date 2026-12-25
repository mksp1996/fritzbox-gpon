"""Compute the health index from existing coordinators only."""
from datetime import datetime, timezone
from time import monotonic
import logging

from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN, CONF_HEALTH_WARNING, CONF_HEALTH_CRITICAL
from .health import (DEFAULT_WARNING, DEFAULT_CRITICAL, append_history, calculate,
                     counter_sample, error_ratio, sensor_data, value)

_LOGGER = logging.getLogger(__name__)


class HealthCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, router):
        super().__init__(hass, _LOGGER, name="FRITZ!Box GPON Gesundheit")
        self.router = router
        self.quality = router.quality
        self.speedtest = router.speedtest
        self.warning = entry.options.get(CONF_HEALTH_WARNING, DEFAULT_WARNING)
        self.critical = entry.options.get(CONF_HEALTH_CRITICAL, DEFAULT_CRITICAL)
        self.store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_health")
        self.history = []
        self.unsubscribers = []
        self.baseline = None
        self.ratio = None
        self.last_router = None
        self.max_gap = max(120, router.update_interval.total_seconds()*2.5)

    async def async_start(self):
        try:
            stored = await self.store.async_load()
            if isinstance(stored, list):
                self.history = stored[-144:]
        except Exception:
            _LOGGER.warning("Gesundheitsverlauf konnte nicht geladen werden")
        self.unsubscribers = [
            self.router.async_add_listener(self._router_updated),
            self.quality.async_add_listener(self._update),
            self.speedtest.async_add_listener(self._update),
        ]
        self._router_updated()

    def _router_updated(self):
        now = monotonic()
        router = self.router.data if self.router.last_update_success else {}
        sample = counter_sample(router)
        resync = value(router, "resyncs")
        showtime = value(router, "minutes_in_showtime")
        previous = self.baseline
        self.ratio = None
        if previous is not None and sample is not None and 0 < now-previous[0] <= self.max_gap:
            # Exclude reset/reconnect intervals even when packet counters increased.
            reset = (type(resync) is int and type(previous[2]) is int and resync != previous[2]
                     or type(showtime) is int and type(previous[3]) is int and showtime < previous[3])
            if not reset:
                self.ratio = error_ratio(previous[1], sample)
        self.baseline = (now, sample, resync, showtime) if sample is not None else None
        self.last_router = now if self.router.last_update_success else None
        self._update()

    def _collect(self):
        now = datetime.now(timezone.utc).timestamp()
        router_fresh = self.last_router is not None and monotonic()-self.last_router <= self.max_gap
        router = self.router.data if router_fresh and self.router.last_update_success else {}
        quality = self.quality.data if self.quality.enabled and self.quality.last_update_success else {}
        speedtest = self.speedtest.data if self.speedtest.last_update_success else {}
        result = calculate(router, quality, speedtest, self.ratio if router else None, now,
                           self.warning, self.critical)
        return result, now

    def _update(self):
        result, now = self._collect()
        self.history = append_history(self.history, result, now)
        self.async_set_updated_data(sensor_data(result, self.history))
        self.store.async_delay_save(lambda: self.history, 10)

    async def _async_update_data(self):
        result, _ = self._collect()
        return sensor_data(result, self.history)

    def stop_listeners(self):
        for unsubscribe in self.unsubscribers:
            unsubscribe()
        self.unsubscribers.clear()

    async def async_stop(self):
        self.stop_listeners()
        try:
            await self.store.async_save(self.history)
        except Exception:
            _LOGGER.warning("Gesundheitsverlauf konnte nicht gespeichert werden")
