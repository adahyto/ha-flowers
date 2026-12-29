"""The plants to water from flowers.doner.cloud in Home Assistant."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import FlowersConfigEntry, FlowersCoordinator

PLATFORMS = [Platform.SENSOR, Platform.TODO]


async def async_setup_entry(hass: HomeAssistant, entry: FlowersConfigEntry) -> bool:
    """Set up one home."""
    coordinator = FlowersCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FlowersConfigEntry) -> bool:
    """Remove one home."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
