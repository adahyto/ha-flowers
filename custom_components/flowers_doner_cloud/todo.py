"""The list "To water": a plant ticked here is written down in flowers, unticked it is taken back."""

from __future__ import annotations

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import Plant
from .const import DOMAIN
from .coordinator import FlowersConfigEntry
from .entity import FlowersEntity

PARALLEL_UPDATES = 0

REFRESH = {"pl": "wymiana wody", "en": "change the water"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FlowersConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the list of the home."""
    async_add_entities([ToWater(entry.runtime_data, "to_water")])


class ToWater(FlowersEntity, TodoListEntity):
    """What waits today, the late ones first, and what was ticked here in the last day."""

    _attr_supported_features = TodoListEntityFeature.UPDATE_TODO_ITEM

    def _about(self, plant: Plant) -> str:
        """Tell where the plant is and how much it gets."""
        language = "pl" if self.hass.config.language.startswith("pl") else "en"
        what = f"{plant.ml} ml" if plant.ml else REFRESH[language] if plant.do == "refresh" else ""
        return " · ".join(part for part in (plant.room, what) if part)

    @property
    def todo_items(self) -> list[TodoItem]:
        """Plants under P and their number, ticked waterings under E and theirs."""
        home = self.coordinator.data
        return [
            TodoItem(
                uid=f"P{plant.plant}",
                summary=plant.name,
                status=TodoItemStatus.NEEDS_ACTION,
                due=dt_util.as_local(plant.due).date(),
                description=self._about(plant),
            )
            for plant in home.waiting
        ] + [
            TodoItem(
                uid=f"E{plant.event}",
                summary=plant.name,
                status=TodoItemStatus.COMPLETED,
                completed=plant.at,
                description=self._about(plant),
            )
            for plant in home.done
        ]

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Tick or untick; the names of the plants are changed in flowers."""
        old = next(row for row in self.todo_items if row.uid == item.uid)
        if item.summary != old.summary:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_rename")
        if item.status == old.status or not item.uid:
            return
        number = int(item.uid[1:])
        if item.status == TodoItemStatus.COMPLETED:
            await self.coordinator.change(done=[number])
        else:
            await self.coordinator.change(undo=[number])
