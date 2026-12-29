"""Asks flowers.doner.cloud for the list, and writes down what was ticked."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import FlowersBusyError, FlowersError, FlowersKeyError, Home, ask
from .const import DOMAIN, INTERVAL, KEEP

_LOGGER = logging.getLogger(__name__)

type FlowersConfigEntry = ConfigEntry[FlowersCoordinator]


class FlowersCoordinator(DataUpdateCoordinator[Home]):
    """The list of one home."""

    config_entry: FlowersConfigEntry

    def __init__(self, hass: HomeAssistant, entry: FlowersConfigEntry) -> None:
        """Set the rhythm; it starts when Home Assistant does, so homes don't ask all at once."""
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=INTERVAL)
        self.answered: datetime | None = None
        # One request at a time: a list read before a tick must not come after it.
        self._one = asyncio.Lock()

    async def _ask(self, change: dict[str, list[int]] | None = None) -> Home:
        home = await ask(
            async_get_clientsession(self.hass),
            self.config_entry.data[CONF_API_KEY],
            self.hass.config.language,
            change,
        )
        self.answered = dt_util.utcnow()
        return home

    async def _async_update_data(self) -> Home:
        try:
            async with self._one:
                return await self._ask()
        except FlowersKeyError as error:
            raise ConfigEntryAuthFailed(str(error)) from error
        except FlowersError as error:
            if self.data and self.answered and dt_util.utcnow() - self.answered < KEEP:
                _LOGGER.debug("Keeping the last list: %s", error)
                return self.data
            wait = timedelta(minutes=30) if isinstance(error, FlowersBusyError) else None
            raise UpdateFailed(
                str(error), retry_after=wait.total_seconds() if wait else None
            ) from error

    async def change(self, **what: list[int]) -> None:
        """Write a tick down (`done`) or take it back (`undo`); say so when it did not work."""
        try:
            async with self._one:
                self.async_set_updated_data(await self._ask(what))
        except FlowersKeyError as error:
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="invalid_key"
            ) from error
        except FlowersError as error:
            _LOGGER.debug("Not written down: %s", error)
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="not_written"
            ) from error
