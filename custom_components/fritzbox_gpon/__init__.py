"""FRITZ!Box GPON integration and its dedicated frontend panel."""
from __future__ import annotations

import logging
import voluptuous as vol
from pathlib import Path

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, device_registry as dr, entity_registry as er
from homeassistant.helpers.service import async_register_admin_service

from .const import DOMAIN, PLATFORMS
from .coordinator import GponCoordinator
from .quality_coordinator import QualityCoordinator
from .speedtest_coordinator import SpeedtestCoordinator
from .speedtest import PROFILES, SERVER_MODES
from .diagnosis_coordinator import DiagnosisCoordinator
from .health_coordinator import HealthCoordinator
from .history_coordinator import HistoryCoordinator, history_store
from .metric_history import RANGES, UNITS
from .monthly_report_coordinator import MonthlyReports, report_store
from .panel_device import select_panel_device_id

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_LOGGER = logging.getLogger(__name__)
PANEL_URL = "fritzbox-gpon-cockpit"
PANEL_TITLE = "FRITZ!Box GPON"
PANEL_ICON = "mdi:ethernet"
PANEL_STATIC_URL = "/fritzbox_gpon_panel"


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    async def manual_report(call):
        router = hass.data.get(DOMAIN, {}).get(call.data["entry_id"])
        if router is None or not hasattr(router, "diagnosis"):
            raise HomeAssistantError("FRITZ!Box GPON nicht verfügbar")
        await router.diagnosis.faults.async_manual(router.diagnosis.data or {})

    async_register_admin_service(hass, DOMAIN, "report_fault", manual_report,
                                 schema=vol.Schema({vol.Required("entry_id"): str}))
    async def run_speedtest(call):
        router = hass.data.get(DOMAIN, {}).get(call.data["entry_id"])
        if router is None or not hasattr(router, "speedtest"):
            raise HomeAssistantError("FRITZ!Box GPON nicht verfügbar")
        await router.speedtest.async_run(call.data.get("server_mode"), call.data.get("profile"))

    async_register_admin_service(hass, DOMAIN, "run_speedtest", run_speedtest,
                                 schema=vol.Schema({vol.Required("entry_id"): str, vol.Optional("server_mode"): vol.In(SERVER_MODES), vol.Optional("profile"): vol.In(tuple(PROFILES))}))
    websocket_api.async_register_command(hass, websocket_metric_history)
    websocket_api.async_register_command(hass, websocket_monthly_reports)
    return True


def _get_panel_entities(hass: HomeAssistant, entry) -> dict[str, str]:
    """Resolve the config entry's actual sensor entity IDs from the registry."""
    registry = er.async_get(hass)
    prefix = f"{entry.entry_id}_"
    return {
        item.unique_id[len(prefix):]: item.entity_id
        for item in er.async_entries_for_config_entry(registry, entry.entry_id)
        if item.platform == DOMAIN
        and item.domain in {"sensor", "binary_sensor"}
        and item.unique_id.startswith(prefix)
    }


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/metric_history",
    vol.Required("entry_id"): str,
    vol.Required("key"): vol.In(tuple(UNITS)),
    vol.Required("period"): vol.In(tuple(RANGES)),
})
@callback
def websocket_metric_history(hass, connection, msg):
    """Read only this integration's history with normal entity read permissions."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        connection.send_error(msg["id"], "not_found", "Integration not available")
        return
    entity_id = _get_panel_entities(hass, entry).get(msg["key"])
    if not entity_id or not connection.user.permissions.check_entity(entity_id, POLICY_READ):
        connection.send_error(msg["id"], websocket_api.ERR_UNAUTHORIZED, "Not authorized")
        return
    router = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if router is None or not hasattr(router, "history"):
        connection.send_error(msg["id"], "not_found", "History not available")
        return
    connection.send_result(msg["id"], router.history.query(msg["key"], msg["period"]))


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/monthly_reports",
    vol.Required("entry_id"): str,
})
@callback
def websocket_monthly_reports(hass, connection, msg):
    """Aggregated reports contain multiple sensors; restrict to administrators."""
    if not connection.user.is_admin:
        connection.send_error(msg["id"], websocket_api.ERR_UNAUTHORIZED, "Not authorized")
        return
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        connection.send_error(msg["id"], "not_found", "Integration not available")
        return
    router = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if router is None or not hasattr(router, "monthly_reports"):
        connection.send_error(msg["id"], "not_found", "Reports not available")
        return
    connection.send_result(msg["id"], router.monthly_reports.query())


async def _async_register_panel(hass: HomeAssistant, entry) -> None:
    """Serve and register the standalone FRITZ!Box-style frontend."""
    panel_data = hass.data.setdefault(DOMAIN, {})
    entities = _get_panel_entities(hass, entry)
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    device_id = select_panel_device_id(devices, DOMAIN, entry.entry_id)

    if not panel_data.get("_panel_static_registered"):
        frontend_dir = Path(__file__).parent / "frontend"
        await hass.http.async_register_static_paths(
            [StaticPathConfig(PANEL_STATIC_URL, str(frontend_dir), cache_headers=False)]
        )
        panel_data["_panel_static_registered"] = True

    await panel_custom.async_register_panel(
        hass,
        webcomponent_name="fritzbox-gpon-panel",
        frontend_url_path=PANEL_URL,
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=f"{PANEL_STATIC_URL}/panel.js?v=0.1.95",
        config={
            "entities": entities,
            "device_id": device_id,
            "entry_id": entry.entry_id,
            "device_name": "FRITZ!Box Fiber",
        },
        require_admin=False,
        embed_iframe=False,
    )
    panel_data["_panel_registered"] = True
    _LOGGER.info(
        "Eigenständiges FRITZ!Box-GPON-Cockpit unter /%s registriert (%d Sensoren).",
        PANEL_URL,
        len(entities),
    )


async def async_setup_entry(hass: HomeAssistant, entry) -> bool:
    coordinator = GponCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    coordinator.quality = QualityCoordinator(hass, entry)
    await coordinator.quality.async_refresh()
    coordinator.speedtest = SpeedtestCoordinator(hass, entry, coordinator)
    await coordinator.speedtest.async_start()
    coordinator.diagnosis = DiagnosisCoordinator(hass, entry, coordinator)
    entry.async_on_unload(coordinator.diagnosis.stop_listeners)
    await coordinator.diagnosis.async_start()
    coordinator.health = HealthCoordinator(hass, entry, coordinator)
    entry.async_on_unload(coordinator.health.stop_listeners)
    await coordinator.health.async_start()
    coordinator.history = HistoryCoordinator(hass, entry, coordinator)
    entry.async_on_unload(coordinator.history.stop_listeners)
    await coordinator.history.async_start()
    coordinator.monthly_reports = MonthlyReports(hass, entry, coordinator)
    await coordinator.monthly_reports.async_start()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _async_register_panel(hass, entry)
    return True


async def async_unload_entry(hass: HomeAssistant, entry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        await hass.data[DOMAIN][entry.entry_id].monthly_reports.async_stop()
        await hass.data[DOMAIN][entry.entry_id].history.async_stop()
        await hass.data[DOMAIN][entry.entry_id].health.async_stop()
        await hass.data[DOMAIN][entry.entry_id].speedtest.async_stop()
        await hass.data[DOMAIN][entry.entry_id].diagnosis.async_stop()
        hass.data[DOMAIN].pop(entry.entry_id, None)
        frontend.async_remove_panel(hass, PANEL_URL, warn_if_unknown=False)
        hass.data[DOMAIN].pop("_panel_registered", None)
    return ok


async def async_remove_entry(hass: HomeAssistant, entry) -> None:
    """Remove only the local history belonging to the removed entry."""
    await history_store(hass, entry).async_remove()
    await report_store(hass, entry).async_remove()
