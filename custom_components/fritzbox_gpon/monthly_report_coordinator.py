"""Locally archive monthly reports even when the cockpit is closed."""
import asyncio
from datetime import datetime, timedelta, timezone
import logging

from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .monthly_report import build_report, load_archive, month_start, update_archive

_LOGGER = logging.getLogger(__name__)


def report_store(hass, entry):
    return Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_monthly_reports")


class MonthlyReports:
    def __init__(self, hass, entry, router):
        self.hass = hass
        self.router = router
        self.store = report_store(hass, entry)
        self.archive = {}
        self.lock = asyncio.Lock()
        self.unsubscribe = None
        self.stopped = False

    async def async_start(self):
        now = datetime.now(timezone.utc)
        try:
            self.archive = load_archive(await self.store.async_load(), now)
        except Exception:
            _LOGGER.warning("Monatsberichte konnten nicht geladen werden")
        await self._refresh(now)
        self.unsubscribe = async_track_time_interval(
            self.hass, self._refresh, timedelta(hours=1))

    async def _refresh(self, now):
        async with self.lock:
            if self.stopped:
                return
            archive = update_archive(self.archive, self.router.history.history,
                                     self.router.speedtest.history, now)
            if archive == self.archive:
                return
            try:
                await self.store.async_save(archive)
            except Exception:
                # Keep the prior archive; next hourly check can retry.
                _LOGGER.warning("Monatsberichte konnten nicht gespeichert werden")
                return
            self.archive = archive

    def query(self):
        now = datetime.now(timezone.utc)
        # Preview is recalculated from existing observations, not a stored report.
        preview = build_report(self.router.history.history, self.router.speedtest.history,
                               month_start(now), now)
        return {"current": preview, "archive": list(reversed(sorted(
            load_archive(self.archive, now).values(), key=lambda row: row["month"])))}

    async def async_stop(self):
        self.stopped = True
        if self.unsubscribe:
            self.unsubscribe()
            self.unsubscribe = None
        # A pending save must finish before the entry can be removed or reloaded.
        async with self.lock:
            pass
