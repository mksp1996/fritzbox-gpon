"""Reauthentication regressions with synthetic router responses and HA test doubles."""
import importlib
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp


class AuthFailed(Exception):
    pass


class UpdateFailed(Exception):
    pass


class ConfigFlow:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__()

    def _get_reauth_entry(self):
        return self.entry

    def async_show_form(self, **kwargs):
        return {"type": "form", **kwargs}

    def async_update_reload_and_abort(self, entry, *, data_updates):
        self.updated.append((entry, data_updates))
        return {"type": "abort", "reason": "reauth_successful"}


class Required:
    def __init__(self, key, **kwargs):
        self.key = key
        self.default = kwargs.get("default")


class TextSelector:
    def __init__(self, config):
        self.config = config


def module(name, **kwargs):
    obj = types.ModuleType(name)
    obj.__dict__.update(kwargs)
    return obj


class ReauthTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        package = module("reauth_test_package", __path__=[
            str(Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon")
        ])
        config_entries = module("homeassistant.config_entries", ConfigFlow=ConfigFlow,
                                OptionsFlowWithReload=object)
        selector = module("homeassistant.helpers.selector", TextSelector=TextSelector,
                          TextSelectorConfig=lambda **kw: kw,
                          TextSelectorType=types.SimpleNamespace(PASSWORD="password"))
        dependencies = {
            package.__name__: package,
            "homeassistant": module("homeassistant", config_entries=config_entries),
            "homeassistant.config_entries": config_entries,
            "homeassistant.const": module("homeassistant.const", CONF_HOST="host",
                                          CONF_PORT="port", CONF_USERNAME="username",
                                          CONF_PASSWORD="password"),
            "homeassistant.core": module("homeassistant.core", HomeAssistant=object,
                                         callback=lambda f: f),
            "homeassistant.exceptions": module("homeassistant.exceptions",
                                               ConfigEntryAuthFailed=AuthFailed),
            "homeassistant.helpers": module("homeassistant.helpers", selector=selector),
            "homeassistant.helpers.selector": selector,
            "homeassistant.helpers.update_coordinator": module(
                "homeassistant.helpers.update_coordinator",
                DataUpdateCoordinator=object, UpdateFailed=UpdateFailed),
            "homeassistant.helpers.storage": module("homeassistant.helpers.storage", Store=object),
            "voluptuous": module("voluptuous", Required=Required, Schema=lambda x: x),
        }
        with patch.dict(sys.modules, dependencies):
            self.flow_module = importlib.import_module("reauth_test_package.config_flow")
            self.connection_module = importlib.import_module("reauth_test_package.coordinator")
        self.flow = self.flow_module.FritzboxGponConfigFlow()
        self.entry = types.SimpleNamespace(
            entry_id="test-entry", unique_id="router.example",
            data={"host": "router.example", "port": 49000, "username": "old",
                  "password": "old-secret", "extra": "keep"},
            options={"scan_interval": 120},
        )
        self.flow.entry = self.entry
        self.flow.updated = []
        self.credentials = {"username": "new", "password": "new-secret"}

    async def test_initial_form_never_prefills_password(self):
        result = await self.flow.async_step_reauth(self.entry.data)
        fields = {marker.key: (marker.default, rule)
                  for marker, rule in result["data_schema"].items()}
        self.assertEqual(result["step_id"], "reauth_confirm")
        self.assertEqual(fields["username"][0], "old")
        self.assertIsNone(fields["password"][0])
        self.assertEqual(fields["password"][1].config["type"], "password")
        self.assertEqual(self.flow.updated, [])

    async def test_valid_credentials_update_same_entry(self):
        with patch.object(self.flow_module, "GponConnection") as factory:
            factory.return_value.async_validate_credentials = AsyncMock()
            result = await self.flow.async_step_reauth_confirm(self.credentials)
            factory.assert_called_once_with("router.example", 49000, "new", "new-secret")
            factory.return_value.async_validate_credentials.assert_awaited_once()
        self.assertEqual(result["reason"], "reauth_successful")
        self.assertEqual(self.flow.updated, [(self.entry, self.credentials)])
        self.assertEqual(self.entry.options, {"scan_interval": 120})

    async def test_rejected_credentials_and_network_failure_do_not_update(self):
        for error, expected in ((AuthFailed(), "invalid_auth"),
                                (aiohttp.ClientConnectionError(), "cannot_connect"),
                                (TimeoutError(), "cannot_connect"),
                                (UpdateFailed(), "cannot_connect")):
            with self.subTest(error=type(error)):
                with patch.object(self.flow_module, "GponConnection") as factory:
                    factory.return_value.async_validate_credentials = AsyncMock(side_effect=error)
                    result = await self.flow.async_step_reauth_confirm(self.credentials)
                self.assertEqual(result["errors"], {"base": expected})
                fields = {marker.key: marker.default for marker in result["data_schema"]}
                self.assertEqual(fields, {"username": "new", "password": None})
                self.assertEqual(self.flow.updated, [])
                self.assertEqual(self.entry.data["password"], "old-secret")

    def connection(self, responses, web_error=None):
        connection = self.connection_module.GponConnection(
            "router.example", 49000, "new", "new-secret")
        connection._get_session = AsyncMock(return_value=MagicMock())
        connection._discover = AsyncMock()
        connection._soap = AsyncMock(side_effect=responses)
        connection._get_web_sid = AsyncMock(side_effect=web_error)
        return connection

    async def test_read_only_probe_accepts_supported_action_and_optional_web_failure(self):
        connection = self.connection([{"NewFiberMode": "GPON"}, UpdateFailed(), UpdateFailed()],
                                     aiohttp.ClientConnectionError())
        with patch.object(self.connection_module.aiohttp, "ClientSession", return_value=MagicMock()):
            await connection.async_validate_credentials()
        connection._discover.assert_awaited_once()
        self.assertEqual([call.args[1] for call in connection._soap.await_args_list],
                         ["GetInfo", "GetInfoGPON", "GetStatistics"])
        connection._get_web_sid.assert_awaited_once()

    async def test_read_only_probe_rejects_denied_access(self):
        connection = self.connection([AuthFailed()])
        with self.assertRaises(AuthFailed):
            await connection.async_validate_credentials()
        connection._get_web_sid.assert_not_awaited()

    async def test_read_only_probe_rejects_missing_fiber_data(self):
        connection = self.connection([{}, {}, {}])
        with self.assertRaises(UpdateFailed):
            await connection.async_validate_credentials()

    async def test_read_only_probe_rejects_web_login_failure(self):
        connection = self.connection([{"NewFiberMode": "GPON"}, {}, {}], AuthFailed())
        with patch.object(self.connection_module.aiohttp, "ClientSession", return_value=MagicMock()):
            with self.assertRaises(AuthFailed):
                await connection.async_validate_credentials()
