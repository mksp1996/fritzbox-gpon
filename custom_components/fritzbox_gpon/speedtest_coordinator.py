"""Manual and opt-in recurring speed tests; no router polling or automatic reports."""
import asyncio
from time import monotonic
import logging

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from datetime import timedelta

from .const import DOMAIN, CONF_SPEEDTEST_AUTO, CONF_SPEEDTEST_INTERVAL, CONF_SPEEDTEST_SERVER
from .speedtest import MAX_HISTORY, measure, percent, result_data, configured_servers

_LOGGER = logging.getLogger(__name__)
COOLDOWN = 300


class SpeedtestCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, router):
        super().__init__(hass, _LOGGER, name="FRITZ!Box GPON Speedtest")
        self.router = router
        self.auto = entry.options.get(CONF_SPEEDTEST_AUTO, False)
        self.interval = entry.options.get(CONF_SPEEDTEST_INTERVAL, 24)
        self.servers = configured_servers(entry.options)
        self.server_mode = entry.options.get(CONF_SPEEDTEST_SERVER, "auto")
        if self.server_mode != "auto" and self.server_mode not in self.servers:
            self.server_mode = "auto"
        self.store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_speedtest")
        # One test at a time across all entries, including during reloads.
        self.gate = hass.data.setdefault(DOMAIN, {}).setdefault("_speedtest_gate", {})
        self.history = []
        self.status = "idle"
        self.task = None
        self.unsubscribe = None
        self.stopped = False

    def _publish(self):
        self.async_set_updated_data(result_data(self.history, self.status, self.auto, self.interval, self.server_mode, self.servers))

    async def async_start(self):
        try:
            stored = await self.store.async_load()
            if isinstance(stored, list):
                self.history = [item for item in stored if isinstance(item, dict)][-MAX_HISTORY:]
        except Exception:
            _LOGGER.warning("Speedtest-Verlauf konnte nicht geladen werden")
        self.status = "success" if self.history else "idle"
        self._publish()
        if self.auto:
            self.unsubscribe = async_track_time_interval(
                self.hass, self._scheduled, timedelta(hours=self.interval))

    async def _scheduled(self, _now):
        try:
            await self.async_run()
        except HomeAssistantError:
            pass  # No retries or queued traffic.

    async def _async_update_data(self):
        # Entity refresh is read-only and never triggers traffic.
        return result_data(self.history, self.status, self.auto, self.interval, self.server_mode, self.servers)

    async def async_run(self, server_mode=None):
        mode = self.server_mode if server_mode is None else server_mode
        if mode != "auto" and mode not in self.servers:
            raise HomeAssistantError("Speedtest-Server nicht konfiguriert.")
        if self.stopped:
            raise HomeAssistantError("Speedtest nicht verfügbar.")
        now = monotonic()
        if self.gate.get("running"):
            raise HomeAssistantError("Ein Speedtest läuft bereits.")
        last = self.gate.get("last")
        if last is not None and now - last < COOLDOWN:
            raise HomeAssistantError("Bitte mindestens fünf Minuten zwischen Speedtests warten.")
        self.gate.update(running=True, last=now)
        self.status = "running"
        self._publish()
        self.task = self.hass.async_create_task(self._run(mode))
        try:
            await self.task
        finally:
            self.task = None
            self.gate["running"] = False

    async def _run(self, mode):
        try:
            result = await measure(self.servers, mode)
            # Compare only with the router's reported Internet bandwidth,
            # never the optical GPON line rate.
            router = self.router.data if self.router.last_update_success else {}
            for direction in ("download", "upload"):
                reference = (router or {}).get("internet_bandwidth_" + direction, {}).get("value")
                result[direction + "_pct"] = percent(result[direction], reference)
            history = [*self.history, result][-MAX_HISTORY:]
            await self.store.async_save(history)
            self.history = history
            self.status = "success"
        except asyncio.CancelledError:
            self.status = "idle"
            raise
        except Exception as err:
            self.status = "error"
            _LOGGER.warning("Speedtest fehlgeschlagen: %s", type(err).__name__)
            raise HomeAssistantError("Speedtest fehlgeschlagen.") from err
        finally:
            self._publish()

    async def async_stop(self):
        self.stopped = True
        if self.unsubscribe:
            self.unsubscribe()
            self.unsubscribe = None
        if self.task:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
