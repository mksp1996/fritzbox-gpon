"""Local incident storage and optional administrator-configured script delivery."""
import asyncio
from copy import deepcopy
from datetime import datetime, timezone
import json
import logging

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store

from .const import (DOMAIN, CONF_FAULT_AUTO, CONF_FAULT_SCRIPT, CONF_FAULT_DELAY,
                    CONF_FAULT_WARNINGS, DEFAULT_FAULT_DELAY, CONF_SCAN_INTERVAL,
                    DEFAULT_SCAN_INTERVAL)
from .fault_report import (CRITICAL, WARNING, IncidentTracker, RETRY_SECONDS, enqueue, make_report,
                           prune_queue, validate_script)

_LOGGER = logging.getLogger(__name__)


def timestamp():
    return datetime.now(timezone.utc).timestamp()


class FaultReporter:
    def __init__(self, hass, entry, changed):
        self.hass = hass
        self.changed = changed
        self.store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_fault_reports")
        try:
            self.script = validate_script(entry.options.get(CONF_FAULT_SCRIPT, ""))
        except (ValueError, AttributeError):
            self.script = ""
        self.automatic = bool(self.script and entry.options.get(CONF_FAULT_AUTO, False))
        self.delay = entry.options.get(CONF_FAULT_DELAY, DEFAULT_FAULT_DELAY) * 60
        self.warnings = entry.options.get(CONF_FAULT_WARNINGS, False)
        self.router_gap = 2 * entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL) + 60
        self.state = {}
        self.tracker = None
        self.task = None
        self.stopped = False

    async def async_start(self):
        try:
            stored = await self.store.async_load()
        except Exception:
            _LOGGER.warning("Störungsberichte konnten nicht geladen werden")
            stored = None
        self.state = stored if isinstance(stored, dict) else {}
        prune_queue(self.state, self.script, self.automatic, timestamp())
        self.tracker = IncidentTracker(self.state, self.delay, self.warnings)
        # Do not restore an unconfirmed candidate across restarts.

    def snapshot(self):
        return {"auto": self.automatic, "configured": bool(self.script),
                "delay_minutes": self.delay // 60, "warnings": self.warnings,
                "pending": len(self.state.get("queue", [])),
                "status": self.state.get("status", "none"),
                "last_report_at": self.state.get("latest", {}).get("created_at"),
                "last_handoff_at": self.state.get("last_handoff_at"),
                "last_report": deepcopy(self.state.get("latest"))}

    def observe(self, data, source):
        now = timestamp()
        if source:
            report = self.tracker.observe(data, now, source,
                                          self.router_gap if source == "router" else 150)
            if report:
                self._record(report, automatic=True)
        prune_queue(self.state, self.script, self.automatic, now)
        self._save_later()
        self._schedule(now)

    def _record(self, report, automatic):
        self.state["latest"] = report
        self.state["status"] = "local"
        if not automatic or self.automatic:
            enqueue(self.state, report, self.script, automatic)
        # A local event lets users create their own automations without exposing IDs.
        self.hass.bus.async_fire(f"{DOMAIN}_fault_report", {"report": deepcopy(report)})

    async def async_manual(self, data):
        now = timestamp()
        if now - self.state.get("last_manual", 0) < RETRY_SECONDS:
            raise HomeAssistantError("Eine manuelle Meldung ist frühestens nach 5 Minuten erneut möglich.")
        self.state["last_manual"] = now
        report = make_report(data, now)
        self._record(report, automatic=False)
        # A manual report during an eligible incident suppresses a duplicate auto report.
        if self.script and report["diagnosis"] in (CRITICAL | WARNING if self.warnings else CRITICAL):
            self.state["latched"] = report["diagnosis"]
            self.tracker.candidate = None
        await self.store.async_save(deepcopy(self.state))
        self.changed()
        self._schedule(now)

    def _save_later(self):
        self.store.async_delay_save(lambda: deepcopy(self.state), 10)

    def _schedule(self, now):
        queue = self.state.get("queue", [])
        if (not self.stopped and queue and queue[0]["retry_at"] <= now
                and (self.task is None or self.task.done())):
            self.task = self.hass.async_create_task(self._deliver())

    async def _deliver(self):
        # One attempt per task. Further attempts occur on existing observations.
        queue = self.state.get("queue", [])
        if not queue or self.stopped:
            return
        entry = queue[0]
        if entry["script"] != self.script or (entry["automatic"] and not self.automatic):
            return
        entry["retry_at"] = timestamp() + RETRY_SECONDS
        self.state["status"] = "queued"
        try:
            # Persist before dispatch, so a failed Internet connection or restart
            # does not lose the report. At-least-once; no remote receipt guarantee.
            await self.store.async_save(deepcopy(self.state))
            domain, service = self.script.split(".", 1)
            if not self.hass.services.has_service(domain, service):
                raise HomeAssistantError("Meldeskript nicht verfügbar")
            await self.hass.services.async_call(
                domain, service, {"message": json.dumps(entry["report"], ensure_ascii=False),
                                  "report_id": entry["report"]["report_id"]}, blocking=True)
        except Exception:
            self.state["status"] = "retry"
            _LOGGER.warning("Störungsmeldung konnte nicht an das konfigurierte Skript übergeben werden")
        else:
            if entry in self.state.get("queue", []):
                self.state["queue"].remove(entry)
            self.state["last_handoff_at"] = timestamp()
            self.state["status"] = "handed_off"
        try:
            await self.store.async_save(deepcopy(self.state))
        except Exception:
            _LOGGER.warning("Versandstatus konnte nicht gespeichert werden")
        self.changed()

    async def async_stop(self):
        self.stopped = True
        if self.task and not self.task.done():
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        try:
            await self.store.async_save(deepcopy(self.state))
        except Exception:
            _LOGGER.warning("Störungsberichte konnten nicht gespeichert werden")
