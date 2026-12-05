import asyncio
import logging
import hashlib
import json
import xml.etree.ElementTree as ET
from datetime import timedelta

import aiohttp
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, CONF_HOST, CONF_PORT, CONF_USERNAME, CONF_PASSWORD

_LOGGER = logging.getLogger(__name__)


class FritzboxGponCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        self.host = entry.data[CONF_HOST]
        self.port = entry.data.get(CONF_PORT, 80)
        self.username = entry.data[CONF_USERNAME]
        self.password = entry.data[CONF_PASSWORD]
        self.session = aiohttp.ClientSession()
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=30),
        )

    async def _async_update_data(self):
        try:
            return await self._fetch_data()
        except Exception as err:
            raise UpdateFailed(f"Error communicating with FRITZ!Box GPON: {err}") from err

    async def _fetch_data(self):
        url = f"http://{self.host}:{self.port}/"
        auth = aiohttp.BasicAuth(self.username, self.password)
        async with self.session.get(url, auth=auth, timeout=aiohttp.ClientTimeout(total=15)) as response:
            response.raise_for_status()
            body = await response.text()
        try:
            root = ET.fromstring(body)
            result = {child.tag.split("}")[-1]: child.text for child in root.iter() if child.text}
        except ET.ParseError:
            try:
                result = json.loads(body)
            except json.JSONDecodeError:
                result = {"response": body}
        result["last_response_hash"] = hashlib.sha256(body.encode()).hexdigest()
        return result

    async def async_shutdown(self):
        await self.session.close()
