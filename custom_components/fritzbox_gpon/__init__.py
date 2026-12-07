import logging
from pathlib import Path

import yaml
from homeassistant import config_entries
from homeassistant.components import frontend
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.components.lovelace.dashboard import DashboardsCollection, LovelaceStorage
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from .const import DOMAIN, PLATFORMS
from .coordinator import GponCoordinator

_LOGGER = logging.getLogger(__name__)
DASHBOARD_URL = "fritzbox-gpon"
DASHBOARD_TITLE = "FRITZ!Box GPON"
DASHBOARD_ICON = "mdi:fiber-optic"
DASHBOARD_CONFIG_VERSION = 2


def _resolve_dashboard_entities(hass: HomeAssistant, entry: config_entries.ConfigEntry, config: dict) -> dict:
    """Replace integration entity keys with the actual registered entity IDs."""
    registry = er.async_get(hass)
    prefix = f"{entry.entry_id}_"
    entity_ids = {
        item.unique_id[len(prefix):]: item.entity_id
        for item in er.async_entries_for_config_entry(registry, entry.entry_id)
        if item.platform == DOMAIN and item.domain == "sensor" and item.unique_id.startswith(prefix)
    }

    def resolve(value):
        if isinstance(value, dict):
            return {
                key: (entity_ids.get(item[5:], item) if key == "entity" and isinstance(item, str) and item.startswith("gpon:") else resolve(item))
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [resolve(item) for item in value]
        return value

    missing = sorted({
        item[5:]
        for card in _walk(config)
        if isinstance(card, dict)
        for key, item in card.items()
        if key == "entity" and isinstance(item, str) and item.startswith("gpon:") and item[5:] not in entity_ids
    })
    if missing:
        _LOGGER.warning("GPON-Dashboard: Entity-Registry enthält noch nicht alle Sensoren: %s", ", ".join(missing))
    return resolve(config)


def _walk(value):
    """Yield nested dashboard configuration nodes."""
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    return True


async def _async_create_dashboard(hass: HomeAssistant, entry: config_entries.ConfigEntry) -> None:
    """Create or migrate the integration dashboard using actual entity registry IDs."""
    lovelace_data = hass.data.get(LOVELACE_DATA)
    if lovelace_data is None:
        _LOGGER.warning("Lovelace ist noch nicht bereit; GPON-Dashboard wird nicht angelegt.")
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

    dashboard = lovelace_data.dashboards.get(DASHBOARD_URL)
    if dashboard is None:
        dashboard = LovelaceStorage(hass, existing)

    version_store = Store(hass, 1, f"{DOMAIN}_dashboard_config")
    saved_version = await version_store.async_load()
    if (
        not saved_version
        or saved_version.get("version", 0) < DASHBOARD_CONFIG_VERSION
        or saved_version.get("entry_id") != entry.entry_id
    ):
        dashboard_file = Path(__file__).with_name("dashboard.yaml")
        try:
            dashboard_yaml = await hass.async_add_executor_job(dashboard_file.read_text, "utf-8")
            template = yaml.safe_load(dashboard_yaml)
            dashboard_config = _resolve_dashboard_entities(hass, entry, template)
            await dashboard.async_save(dashboard_config)
            await version_store.async_save(
                {"version": DASHBOARD_CONFIG_VERSION, "entry_id": entry.entry_id}
            )
        except (OSError, yaml.YAMLError, HomeAssistantError):
            _LOGGER.exception("GPON-Dashboard konnte nicht aktualisiert werden.")
            return

    if DASHBOARD_URL not in lovelace_data.dashboards:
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
    _LOGGER.info("FRITZ!Box-GPON-Dashboard bereit: /%s", DASHBOARD_URL)


async def async_setup_entry(hass: HomeAssistant, entry: config_entries.ConfigEntry) -> bool:
    coordinator = GponCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _async_create_dashboard(hass, entry)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: config_entries.ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return ok
