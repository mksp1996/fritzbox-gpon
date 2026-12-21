"""Independent, asynchronous ICMP monitor; no FRITZ!Box credentials or API."""
import asyncio
from datetime import datetime, timedelta, timezone
import logging

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_QUALITY_ENABLED, CONF_QUALITY_TARGET, DEFAULT_QUALITY_TARGET
from .internet_quality import (
    PROBE_COUNT, PROBE_INTERVAL, PROBE_TIMEOUT, SCAN_SECONDS,
    summarize_probe, validate_target,
)

_LOGGER = logging.getLogger(__name__)


class QualityCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        self.enabled = entry.options.get(CONF_QUALITY_ENABLED, True)
        self.target = entry.options.get(CONF_QUALITY_TARGET, DEFAULT_QUALITY_TARGET)
        super().__init__(hass, _LOGGER, name="FRITZ!Box GPON ICMP",
                         update_interval=timedelta(seconds=SCAN_SECONDS) if self.enabled else None)

    async def _async_update_data(self):
        if not self.enabled:
            return {}
        # Import here so missing ICMP support cannot prevent the GPON setup.
        try:
            from icmplib import async_ping, ICMPLibError
        except ImportError as err:
            raise UpdateFailed("ICMP-Bibliothek nicht verfügbar") from err
        try:
            target = validate_target(self.target)
            async with asyncio.timeout(10):
                host = await async_ping(target, count=PROBE_COUNT,
                                        interval=PROBE_INTERVAL, timeout=PROBE_TIMEOUT,
                                        privileged=False)
        except (ICMPLibError, OSError, ValueError, TimeoutError) as err:
            raise UpdateFailed("ICMP-Messung nicht verfügbar") from err
        data = summarize_probe(target, host.packets_sent, host.rtts,
                               datetime.now(timezone.utc).isoformat())
        if not data:
            raise UpdateFailed("ICMP-Messung unvollständig (lokaler Sendefehler)")
        return data
