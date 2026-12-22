"""Combine existing independent coordinator observations without new queries."""
from datetime import datetime, timezone
import logging

from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN
from .fault_report_coordinator import FaultReporter
from .fault_report import numeric
from .diagnosis import classify, probe_timestamp, prune, record_events, record_probe, statistics

_LOGGER = logging.getLogger(__name__)


class DiagnosisCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, router):
        super().__init__(hass, _LOGGER, name="FRITZ!Box GPON Diagnose")
        self.router = router
        self.quality = router.quality
        self.store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_diagnosis")
        self.state = {}
        self.previous = None
        self.evidence = None
        self.unsubscribers = []
        self.faults = FaultReporter(hass, entry, self._fault_changed)

    async def async_start(self):
        try:
            stored = await self.store.async_load()
        except Exception:
            _LOGGER.warning("Diagnoseverlauf konnte nicht geladen werden", exc_info=True)
            stored = None
        # Never combine history from different ICMP targets.
        if isinstance(stored, dict) and stored.get("target") == self.quality.target:
            self.state = stored
        else:
            self.state = {"target": self.quality.target}
        await self.faults.async_start()
        self.unsubscribers = [
            self.router.async_add_listener(lambda: self._update("router")),
            self.quality.async_add_listener(lambda: self._update("icmp")),
        ]
        self._update()

    def _update(self, source=None):
        self.async_set_updated_data(self._collect(source))

    def _fault_changed(self):
        if self.data and "diagnosis_status" in self.data:
            self.async_set_updated_data({**self.data, "diagnosis_status": {
                **self.data["diagnosis_status"], "fault_report": self.faults.snapshot()}})

    async def _async_update_data(self):
        # A manual entity refresh only recomputes existing observations.
        return self._collect()

    def _collect(self, source=None):
        now = datetime.now(timezone.utc).timestamp()
        router = self.router.data if self.router.last_update_success else {}
        quality = self.quality.data if self.quality.enabled and self.quality.last_update_success else {}
        ts = probe_timestamp(quality)
        if ts is None or not 0 <= now-ts <= 180:
            quality = {}
        self.previous = record_probe(self.state, quality, self.previous, now)
        data, evidence = classify(router, quality, self.quality.enabled)
        self.evidence = record_events(self.state, self.evidence, evidence, now)
        prune(self.state, now)
        data.update(statistics(self.state, now))
        data["diagnosis_status"]["events"] = self.state.get("events", [])[-12:]
        # Only the current optical diagnostic's verified reading, not old graph samples.
        measurements = {}
        for direction in ("rx", "tx"):
            signal = (router or {}).get(f"{direction}_signal_margin", {})
            for field, key in (("measured_power_dbm", f"{direction}_power_dbm"),
                               ("value", f"{direction}_margin_db")):
                v = signal.get(field)
                if numeric(v):
                    measurements[key] = v
        for field, key in (("internet_ping_avg", "ping_avg_ms"), ("internet_jitter", "jitter_ms"),
                           ("internet_packet_loss", "packet_loss_percent")):
            v = quality.get(field, {}).get("value")
            if numeric(v) and v >= 0:
                measurements[key] = v
        data["fault_measurements"] = measurements
        self.faults.observe(data, source)
        data["diagnosis_status"]["fault_report"] = self.faults.snapshot()
        self.store.async_delay_save(lambda: self.state, 10)
        return data

    def stop_listeners(self):
        for unsubscribe in self.unsubscribers:
            unsubscribe()
        self.unsubscribers.clear()

    async def async_stop(self):
        self.stop_listeners()
        await self.faults.async_stop()
        try:
            await self.store.async_save(self.state)
        except Exception:
            _LOGGER.warning("Diagnoseverlauf konnte nicht gespeichert werden", exc_info=True)
