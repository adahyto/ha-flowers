"""What to attach to a bug report, without the key and the names."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import FlowersConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: FlowersConfigEntry
) -> dict[str, Any]:
    """Give numbers only: names of plants and rooms are the household's own."""
    coordinator = entry.runtime_data
    home = coordinator.data
    return {
        "answered": coordinator.answered,
        "last_update_success": coordinator.last_update_success,
        "waiting": len(home.waiting),
        "late": sum(plant.late for plant in home.waiting),
        "done": len(home.done),
        "next": home.next,
    }
