"""Manual and opt-in recurring speed tests; no router polling or automatic reports."""
import asyncio
from time import monotonic
import logging

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from datetime import timedelta

from .const import DOMAIN, CONF_SPEEDTEST_AUTO, CONF_SPEEDTEST_INTERVAL, CONF_SPEEDTEST_SERVER, CONF_SPEEDTEST_PROFILE
from .speedtest import (PROFILES, measure, percent, result_data, configured_servers,
                        retained_history, history_statistics)

_LOGGER = logging.getLogger(__name__)
COOLDOWN = 300


class SpeedtestCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, router):
        super().__init__(hass, _LOGGER, name="FRITZ!Box GPON Speedtest")
        self.router = router
        self.auto = entry.options.get(CONF_SPEEDTEST_AUTO, False)
        self.interval = entry.options.get(CONF_SPEEDTEST_INTERVAL, 24)
        self.servers = configured_servers(entry.options)
        self.profile = entry.options.get(CONF_SPEEDTEST_PROFILE, "standard")
        if self.profile not in PROFILES:
            self.profile = "standard"
        self.progress = {}
        self.statistics = {}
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
        self.async_set_updated_data(self._result_data())

    def _result_data(self):
        return result_data(self.history, self.status, self.auto, self.interval, self.server_mode,
                           self.servers, self.profile, self.progress, self.statistics)

    def _progress(self, phase, rate=None):
        self.progress = {"phase": phase, "profile": self.progress.get("profile")}
        if rate is not None:
            self.progress["rate"] = rate
        self._publish()

    async def async_start(self):
        try:
            stored = await self.store.async_load()
            if isinstance(stored, list):
                self.history = retained_history(stored)
        except Exception:
            _LOGGER.warning("Speedtest-Verlauf konnte nicht geladen werden")
        self.statistics = history_statistics(self.history)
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
        return self._result_data()

    async def async_run(self, server_mode=None, profile=None):
        mode = self.server_mode if server_mode is None else server_mode
        profile = self.profile if profile is None else profile
        if profile not in PROFILES:
            raise HomeAssistantError("Speedtest-Profil nicht verfügbar.")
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
        self.progress = {"phase": "server", "profile": profile}
        self._publish()
        self.task = self.hass.async_create_task(self._run(mode, profile))
        try:
            await self.task
        finally:
            self.task = None
            self.gate["running"] = False

    async def _run(self, mode, profile):
        try:
            result = await measure(self.servers, mode, profile, self._progress)
            # Compare only with the router's reported Internet bandwidth,
            # never the optical GPON line rate.
            router = self.router.data if self.router.last_update_success else {}
            for direction in ("download", "upload"):
                reference = (router or {}).get("internet_bandwidth_" + direction, {}).get("value")
                result[direction + "_pct"] = percent(result[direction], reference)
                result[direction + "_reference"] = reference if result[direction + "_pct"] is not None else None
            history = retained_history([*self.history, result])
            await self.store.async_save(history)
            self.history = history
            self.statistics = history_statistics(history)
            self.status = "success"
        except asyncio.CancelledError:
            self.status = "idle"
            raise
        except Exception as err:
            self.status = "error"
            _LOGGER.warning("Speedtest fehlgeschlagen: %s", type(err).__name__)
            raise HomeAssistantError("Speedtest fehlgeschlagen.") from err
        finally:
            self.progress = {}
            self._publish()

    async def async_stop(self):
        self.stopped = True
        if self.unsubscribe:
            self.unsubscribe()
            self.unsubscribe = None
        if self.task:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
