"""Reauthentication regressions with synthetic router responses and HA test doubles."""
import importlib
import hashlib
import threading
import ast
import json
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
            "voluptuous": module("voluptuous", Required=Required, Schema=lambda x: x, Coerce=lambda x: x),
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

    async def test_setup_password_is_masked(self):
        result = await self.flow.async_step_user()
        fields = {marker.key: (marker.default, rule)
                  for marker, rule in result["data_schema"].items()}
        self.assertEqual(result["step_id"], "user")
        self.assertIsNone(fields["password"][0])
        self.assertEqual(fields["password"][1].config["type"], "password")

    async def test_pbkdf2_runs_off_event_loop_and_preserves_response(self):
        connection = self.connection_module.GponConnection(
            "router.example", 49000, "new", "new-secret")
        challenge = "2$1000$01020304$1000$05060708"
        login_sid = "0123456789abcdef"
        session = MagicMock()
        first_response = session.get.return_value.__aenter__.return_value
        first_response.raise_for_status = MagicMock()
        first_response.text = AsyncMock(return_value=(
            f"<SessionInfo><SID>0000000000000000</SID>"
            f"<Challenge>{challenge}</Challenge></SessionInfo>"))
        second_response = session.post.return_value.__aenter__.return_value
        second_response.raise_for_status = MagicMock()
        second_response.text = AsyncMock(return_value=(
            f"<SessionInfo><SID>{login_sid}</SID></SessionInfo>"))
        real_hash = hashlib.pbkdf2_hmac
        expected1 = real_hash("sha256", b"new-secret", bytes.fromhex("01020304"), 1000)
        expected2 = real_hash("sha256", expected1, bytes.fromhex("05060708"), 1000)
        loop_thread = threading.get_ident()
        hashing_threads = []

        def observe_hash(*args):
            hashing_threads.append(threading.get_ident())
            return real_hash(*args)

        with patch.object(self.connection_module.hashlib, "pbkdf2_hmac", side_effect=observe_hash):
            self.assertEqual(await connection._get_web_sid(session), login_sid)
        self.assertEqual(len(hashing_threads), 2)
        self.assertTrue(all(thread != loop_thread for thread in hashing_threads))
        self.assertEqual(session.post.call_args.kwargs["data"], {
            "username": "new", "response": "05060708$" + expected2.hex()
        })

    def web_coordinator(self):
        coordinator = self.connection_module.GponCoordinator.__new__(
            self.connection_module.GponCoordinator)
        coordinator.timeout = aiohttp.ClientTimeout(total=15)
        coordinator.web_base_url = "http://router.example"
        coordinator._get_web_sid = AsyncMock(side_effect=["test-sid-1", "test-sid-2"])
        coordinator._extend_utilization_history = AsyncMock()
        return coordinator

    async def test_web_requests_share_one_session_and_sid_per_poll(self):
        coordinator = self.web_coordinator()
        session = MagicMock()
        session.__aenter__.return_value = session

        def post(url, *, data):
            context = MagicMock()
            page = data["page"]
            response = context.__aenter__.return_value
            response.status = 200
            response.raise_for_status = MagicMock()
            replies = {
                "fiberStats": {"data": {"opt_ds": [[0, 0, -117]], "opt_us": [[0, 0, 25]]}},
                "fiberFiber": {"data": {"sfpProperties": [{"title": "Interne Temperatur", "val": "45.2"}]}},
                "inetOv": {"data": {"connectionData": {"infoRight": {
                    "details": [{"value": "Example OLT", "text": "Hersteller/Modell:"}]
                }}}},
                "netMoni": {"data": {}},
            }
            response.json = AsyncMock(return_value=replies[page])
            return context

        session.post.side_effect = post
        monitor_response = session.get.return_value.__aenter__.return_value
        monitor_response.status = 200
        monitor_response.json = AsyncMock(return_value={"data": [{"mediaType": "fiber", "type": "own", "downstream": [1], "upstream": [2]}]})
        with patch.object(self.connection_module.aiohttp, "ClientSession", return_value=session) as factory:
            for index in (1, 2):
                session.post.reset_mock()
                session.get.reset_mock()
                data = {"rx_power": {"value": -12.0, "source": "TR-064"}}
                overview = await coordinator._fetch_web_data(data)
                self.assertEqual(data["rx_power"]["value"], -12.0)
                self.assertEqual(data["tx_power"]["value"], 2.5)
                self.assertEqual(overview["olt_manufacturer"]["value"], "Example OLT")
                self.assertEqual([call.kwargs["data"]["page"] for call in session.post.call_args_list],
                                 ["fiberStats", "fiberFiber", "inetOv", "netMoni"])
                self.assertTrue(all(call.kwargs["data"]["sid"] == f"test-sid-{index}"
                                    for call in session.post.call_args_list))
                self.assertEqual(session.get.call_args.kwargs["headers"]["Authorization"],
                                 f"AVM-SID test-sid-{index}")
            self.assertEqual(factory.call_count, 2)
        self.assertEqual(coordinator._get_web_sid.await_count, 2)

    async def test_web_login_failure_keeps_tr064_values_without_retry(self):
        coordinator = self.web_coordinator()
        coordinator._get_web_sid = AsyncMock(side_effect=AuthFailed())
        session = MagicMock()
        data = {"rx_power": {"value": -12.0}}
        with patch.object(self.connection_module.aiohttp, "ClientSession", return_value=session):
            with self.assertLogs(level="WARNING"):
                result = await coordinator._fetch_web_data(data)
        self.assertEqual(result, {})
        self.assertEqual(data, {"rx_power": {"value": -12.0}})
        coordinator._get_web_sid.assert_awaited_once()
        coordinator._extend_utilization_history.assert_not_awaited()

    async def test_optional_web_source_failure_does_not_skip_other_sources(self):
        coordinator = self.web_coordinator()
        session = MagicMock()
        session.__aenter__.return_value = session
        coordinator._fetch_fiber_stats = AsyncMock(side_effect=UpdateFailed())
        coordinator._fetch_utilization = AsyncMock(return_value={})
        coordinator._fetch_sfp_temperature = AsyncMock(return_value={"sfp_temperature": {"value": 45}})
        coordinator._fetch_web_overviews = AsyncMock(return_value={})
        data = {}
        with patch.object(self.connection_module.aiohttp, "ClientSession", return_value=session):
            with self.assertLogs(level="WARNING"):
                await coordinator._fetch_web_data(data)
        self.assertEqual(data["sfp_temperature"]["value"], 45)
        for getter in (coordinator._fetch_fiber_stats, coordinator._fetch_utilization,
                       coordinator._fetch_sfp_temperature, coordinator._fetch_web_overviews):
            getter.assert_awaited_once_with(session, "test-sid-1")

    def test_single_entry_and_legacy_dashboard_is_not_deleted(self):
        root = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon"
        manifest = json.loads((root / "manifest.json").read_text())
        self.assertIs(manifest["single_config_entry"], True)
        module_ast = ast.parse((root / "__init__.py").read_text())
        removed = [(node.name, call.func.attr) for node in module_ast.body
                   if isinstance(node, ast.AsyncFunctionDef)
                   for call in ast.walk(node) if isinstance(call, ast.Call)
                   and isinstance(call.func, ast.Attribute)
                   and call.func.attr in {"async_delete_item", "async_remove_panel"}]
        self.assertEqual(removed, [("async_unload_entry", "async_remove_panel")])

    def test_reauth_success_has_localized_abort_message(self):
        root = Path(__file__).resolve().parents[1] / "custom_components/fritzbox_gpon"
        messages = {}
        for file in ("strings.json", "translations/en.json", "translations/de.json"):
            data = json.loads((root / file).read_text())
            message = data["config"]["abort"]["reauth_successful"]
            self.assertIsInstance(message, str)
            self.assertTrue(message.strip())
            messages[file] = message
        self.assertEqual(messages["strings.json"], messages["translations/en.json"])
        self.assertNotEqual(messages["translations/de.json"], messages["translations/en.json"])
