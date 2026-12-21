import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import callback
from .const import (DOMAIN, DEFAULT_PORT, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL,
                    CONF_QUALITY_ENABLED, CONF_QUALITY_TARGET, DEFAULT_QUALITY_TARGET)
from .internet_quality import validate_target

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
            vol.Required(CONF_PASSWORD): str,
        }))
    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return FritzboxGponOptionsFlow()

class FritzboxGponOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                user_input = {**user_input, CONF_QUALITY_TARGET: validate_target(
                    user_input.get(CONF_QUALITY_TARGET, DEFAULT_QUALITY_TARGET))}
            except ValueError:
                errors[CONF_QUALITY_TARGET] = "invalid_quality_target"
            else:
                return self.async_create_entry(title="", data=user_input)
        schema = vol.Schema({
            vol.Optional(CONF_SCAN_INTERVAL, default=self.config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)):
                vol.All(vol.Coerce(int), vol.Range(min=30, max=3600)),
            vol.Optional(CONF_QUALITY_ENABLED, default=self.config_entry.options.get(CONF_QUALITY_ENABLED, True)): bool,
            vol.Optional(CONF_QUALITY_TARGET, default=self.config_entry.options.get(CONF_QUALITY_TARGET, DEFAULT_QUALITY_TARGET)):
                str
        })
        return self.async_show_form(step_id="init", errors=errors,
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}))
