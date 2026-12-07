import logging
from pathlib import Path

import yaml
from homeassistant import config_entries
from homeassistant.components import frontend
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.lovelace.dashboard import DashboardsCollection, LovelaceStorage
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import collection
from .const import DOMAIN, PLATFORMS
from .coordinator import GponCoordinator

_LOGGER = logging.getLogger(__name__)
DASHBOARD_URL = "fritzbox-gpon"
DASHBOARD_TITLE = "FRITZ!Box GPON"
DASHBOARD_ICON = "mdi:fiber-optic"


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    return True


async def _async_create_dashboard(hass: HomeAssistant) -> None:
    """Create the integration dashboard once, without overwriting user edits."""
    lovelace_data = hass.data.get(LOVELACE_DATA)
    if lovelace_data is None:
        _LOGGER.warning("Lovelace ist noch nicht bereit; GPON-Dashboard wird nicht angelegt.")
        return

    if DASHBOARD_URL in lovelace_data.dashboards:
        return

    dashboards = DashboardsCollection(hass)
    await dashboards.async_load()
    existing = next(
        (item for item in dashboards.async_items() if item.get("url_path") == DASHBOARD_URL),
        None,
    )

    if existing is None:
        try:
            existing = await dashboards.async_create_item(
                {
                    "title": DASHBOARD_TITLE,
                    "icon": DASHBOARD_ICON,
                    "url_path": DASHBOARD_URL,
                    "show_in_sidebar": True,
                    "require_admin": False,
                }
            )
        except HomeAssistantError:
            _LOGGER.exception("FRITZ!Box-GPON-Dashboard konnte nicht registriert werden.")
            return

    dashboard = LovelaceStorage(hass, existing)
    dashboard_file = Path(__file__).with_name("dashboard.yaml")
    try:
        dashboard_yaml = await hass.async_add_executor_job(dashboard_file.read_text, "utf-8")
        dashboard_config = yaml.safe_load(dashboard_yaml)
        await dashboard.async_save(dashboard_config)
    except (OSError, yaml.YAMLError, HomeAssistantError):
        _LOGGER.exception("Dashboard-Konfiguration konnte nicht gespeichert werden.")
        return

    lovelace_data.dashboards[DASHBOARD_URL] = dashboard
    frontend.async_register_built_in_panel(
        hass,
        "lovelace",
        frontend_url_path=DASHBOARD_URL,
        sidebar_title=DASHBOARD_TITLE,
        sidebar_icon=DASHBOARD_ICON,
        config={"mode": "storage"},
        require_admin=False,
        show_in_sidebar=True,
    )
    _LOGGER.info("FRITZ!Box-GPON-Dashboard wurde automatisch angelegt: /%s", DASHBOARD_URL)


async def async_setup_entry(hass: HomeAssistant, entry: config_entries.ConfigEntry) -> bool:
    coordinator = GponCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _async_create_dashboard(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: config_entries.ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return ok
