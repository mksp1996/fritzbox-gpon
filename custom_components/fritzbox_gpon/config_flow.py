import asyncio
import xml.etree.ElementTree as ET

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.helpers import selector
from .coordinator import GponConnection
from .const import (DOMAIN, DEFAULT_PORT, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL,
                    CONF_QUALITY_ENABLED, CONF_QUALITY_TARGET, DEFAULT_QUALITY_TARGET,
                    CONF_FAULT_AUTO, CONF_FAULT_SCRIPT, CONF_FAULT_DELAY,
                    CONF_FAULT_WARNINGS, DEFAULT_FAULT_DELAY,
                    CONF_SPEEDTEST_AUTO, CONF_SPEEDTEST_INTERVAL, CONF_SPEEDTEST_SERVER, CONF_SPEEDTEST_PROFILE,
                    CONF_HEALTH_WARNING, CONF_HEALTH_CRITICAL)
from .internet_quality import validate_target
from .fault_report import validate_script
from .health import DEFAULT_WARNING, DEFAULT_CRITICAL
from .speedtest import CUSTOM_SERVER_KEYS, SERVER_MODES, PROFILES, validate_server_url, configured_servers

class FritzboxGponConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_HOST].lower())
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=f"FRITZ!Box GPON ({user_input[CONF_HOST]})", data=user_input)
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required(CONF_HOST, default="fritz.box"): str,
            vol.Required(CONF_PORT, default=DEFAULT_PORT): vol.Coerce(int),
            vol.Required(CONF_USERNAME): str,
            vol.Required(CONF_PASSWORD): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            ),
        }))
    async def async_step_reauth(self, entry_data):
        """Start reauthentication of the existing router entry."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        """Validate replacement credentials before updating the entry."""
        entry = self._get_reauth_entry()
        errors = {}
        if user_input is not None:
            credentials = {
                CONF_USERNAME: user_input[CONF_USERNAME],
                CONF_PASSWORD: user_input[CONF_PASSWORD],
            }
            connection = GponConnection(
                entry.data[CONF_HOST], entry.data[CONF_PORT],
                credentials[CONF_USERNAME], credentials[CONF_PASSWORD],
            )
            try:
                await connection.async_validate_credentials()
            except ConfigEntryAuthFailed:
                errors["base"] = "invalid_auth"
            except (aiohttp.ClientError, asyncio.TimeoutError, ET.ParseError, UpdateFailed, ValueError):
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(entry, data_updates=credentials)
        username = (
            user_input[CONF_USERNAME] if user_input is not None
            else entry.data.get(CONF_USERNAME, "")
        )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({
                vol.Required(CONF_USERNAME, default=username): str,
                vol.Required(CONF_PASSWORD): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
            }),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return FritzboxGponOptionsFlow()

class FritzboxGponOptionsFlow(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                user_input = {**user_input, CONF_QUALITY_TARGET: validate_target(
                    user_input.get(CONF_QUALITY_TARGET, DEFAULT_QUALITY_TARGET))}
            except ValueError:
                errors[CONF_QUALITY_TARGET] = "invalid_quality_target"
            try:
                user_input[CONF_FAULT_SCRIPT] = validate_script(user_input.get(CONF_FAULT_SCRIPT, ""))
            except ValueError:
                errors[CONF_FAULT_SCRIPT] = "invalid_fault_script"
            if user_input.get(CONF_FAULT_AUTO) and not user_input.get(CONF_FAULT_SCRIPT):
                errors[CONF_FAULT_SCRIPT] = "fault_script_required"
            for key in CUSTOM_SERVER_KEYS:
                try:
                    user_input[key] = validate_server_url(user_input.get(key, ""))
                except ValueError:
                    errors[key] = "invalid_speedtest_server"
            mode = user_input.get(CONF_SPEEDTEST_SERVER, "auto")
            if mode != "auto" and mode not in configured_servers(user_input):
                errors[CONF_SPEEDTEST_SERVER] = "missing_speedtest_server"
            if user_input.get(CONF_HEALTH_CRITICAL, DEFAULT_CRITICAL) >= user_input.get(CONF_HEALTH_WARNING, DEFAULT_WARNING):
                errors[CONF_HEALTH_CRITICAL] = "invalid_health_thresholds"
            if not errors:
                return self.async_create_entry(title="", data=user_input)
        schema = vol.Schema({
            vol.Optional(CONF_HEALTH_WARNING, default=self.config_entry.options.get(CONF_HEALTH_WARNING, DEFAULT_WARNING)):
                vol.All(vol.Coerce(int), vol.Range(min=1, max=100)),
            vol.Optional(CONF_HEALTH_CRITICAL, default=self.config_entry.options.get(CONF_HEALTH_CRITICAL, DEFAULT_CRITICAL)):
                vol.All(vol.Coerce(int), vol.Range(min=1, max=99)),
            vol.Optional(CONF_SPEEDTEST_SERVER, default=self.config_entry.options.get(CONF_SPEEDTEST_SERVER, "auto")):
                vol.In(SERVER_MODES),
            **{vol.Optional(key, default=self.config_entry.options.get(key, "")): str for key in CUSTOM_SERVER_KEYS},
            vol.Optional(CONF_SPEEDTEST_PROFILE, default=self.config_entry.options.get(CONF_SPEEDTEST_PROFILE, "standard")):
                vol.In(tuple(PROFILES)),
            vol.Optional(CONF_SPEEDTEST_AUTO, default=self.config_entry.options.get(CONF_SPEEDTEST_AUTO, False)): bool,
            vol.Optional(CONF_SPEEDTEST_INTERVAL, default=self.config_entry.options.get(CONF_SPEEDTEST_INTERVAL, 24)):
                vol.All(vol.Coerce(int), vol.Range(min=6, max=168)),
            vol.Optional(CONF_SCAN_INTERVAL, default=self.config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)):
                vol.All(vol.Coerce(int), vol.Range(min=30, max=3600)),
            vol.Optional(CONF_QUALITY_ENABLED, default=self.config_entry.options.get(CONF_QUALITY_ENABLED, True)): bool,
            vol.Optional(CONF_QUALITY_TARGET, default=self.config_entry.options.get(CONF_QUALITY_TARGET, DEFAULT_QUALITY_TARGET)):
                str,
            vol.Optional(CONF_FAULT_AUTO, default=self.config_entry.options.get(CONF_FAULT_AUTO, False)): bool,
            vol.Optional(CONF_FAULT_SCRIPT, default=self.config_entry.options.get(CONF_FAULT_SCRIPT, "")): str,
            vol.Optional(CONF_FAULT_DELAY, default=self.config_entry.options.get(CONF_FAULT_DELAY, DEFAULT_FAULT_DELAY)):
                vol.All(vol.Coerce(int), vol.Range(min=1, max=60)),
            vol.Optional(CONF_FAULT_WARNINGS, default=self.config_entry.options.get(CONF_FAULT_WARNINGS, False)): bool,
        })
        return self.async_show_form(step_id="init", errors=errors,
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}))
