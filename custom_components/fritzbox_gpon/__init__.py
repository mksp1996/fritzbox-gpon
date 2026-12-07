"""FRITZ!Box GPON integration and its dedicated frontend panel."""
from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, PLATFORMS
from .coordinator import GponCoordinator

_LOGGER = logging.getLogger(__name__)
PANEL_URL = "fritzbox-gpon"
PANEL_TITLE = "FRITZ!Box GPON"
PANEL_ICON = "mdi:ethernet"
PANEL_STATIC_URL = "/fritzbox_gpon_panel"


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    return True


def _get_panel_entities(hass: HomeAssistant, entry) -> dict[str, str]:
    """Resolve this config entry's actual sensor entity IDs from the registry."""
    registry = er.async_get(hass)
    prefix = f"{entry.entry_id}_"
    return {
        item.unique_id[len(prefix):]: item.entity_id
        for item in er.async_entries_for_config_entry(registry, entry.entry_id)
        if item.platform == DOMAIN and item.domain == "sensor" and item.unique_id.startswith(prefix)
    }


async def _async_register_panel(hass: HomeAssistant, entry) -> None:
    """Serve and register the standalone FRITZ!Box-style frontend."""
    panel_data = hass.data.setdefault(DOMAIN, {})
    entities = _get_panel_entities(hass, entry)
    config = {
        "entities": entities,
        "device_name": "FRITZ!Box Fiber",
    }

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
        module_url=f"{PANEL_STATIC_URL}/panel.js?v=0.1.14",
        config=config,
        require_admin=False,
        embed_iframe=False,
    )
    panel_data["_panel_registered"] = True
    _LOGGER.info("Eigenständiges FRITZ!Box-GPON-Panel registriert (%d Sensoren).", len(entities))


async def async_setup_entry(hass: HomeAssistant, entry) -> bool:
    coordinator = GponCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _async_register_panel(hass, entry)
    return True


async def async_unload_entry(hass: HomeAssistant, entry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        frontend.async_remove_panel(hass, PANEL_URL, warn_if_unknown=False)
        hass.data[DOMAIN].pop("_panel_registered", None)
    return ok
