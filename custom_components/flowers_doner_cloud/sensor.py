"""How many plants wait, and when the next ones are due."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import Home
from .coordinator import FlowersConfigEntry, FlowersCoordinator
from .entity import FlowersEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class FlowersDescription(SensorEntityDescription):
    """A sensor and where its value is in the list."""

    value: Callable[[Home], int | datetime | None]
    more: Callable[[Home], dict[str, Any]] | None = None


SENSORS = (
    FlowersDescription(
        key="waiting",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda home: len(home.waiting),
        more=lambda home: {
            "plants": [plant.name for plant in home.waiting],
            "late": sum(plant.late for plant in home.waiting),
        },
    ),
    FlowersDescription(
        key="next_watering",
        device_class=SensorDeviceClass.TIMESTAMP,
        value=lambda home: home.next,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FlowersConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors of the home."""
    async_add_entities(FlowersSensor(entry.runtime_data, about) for about in SENSORS)


class FlowersSensor(FlowersEntity, SensorEntity):
    """One value of the list."""

    entity_description: FlowersDescription

    def __init__(self, coordinator: FlowersCoordinator, about: FlowersDescription) -> None:
        """Take the value by its description."""
        super().__init__(coordinator, about.key)
        self.entity_description = about

    @property
    def native_value(self) -> int | datetime | None:
        """Unknown when no plant has a date."""
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """The names, for a message."""
        more = self.entity_description.more
        return more(self.coordinator.data) if more else None
