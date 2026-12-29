"""What Home Assistant shows, and what a tick does."""

from datetime import timedelta
from http import HTTPStatus

from homeassistant.components.todo import DOMAIN as TODO
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.flowers_doner_cloud.const import URL
from custom_components.flowers_doner_cloud.diagnostics import async_get_config_entry_diagnostics

from .conftest import KEY

LIST = "todo.green_sill_to_water"


async def _later(hass, freezer, minutes: float) -> None:
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _items(hass) -> list[dict]:
    got = await hass.services.async_call(
        TODO, "get_items", {"entity_id": LIST}, blocking=True, return_response=True
    )
    return got[LIST]["items"]


async def _update(hass, item: str, **what: str) -> None:
    await hass.services.async_call(
        TODO, "update_item", {"entity_id": LIST, "item": item, **what}, blocking=True
    )


async def test_shows_the_home(hass, start) -> None:
    """Every entity with its value."""
    await start()
    states = {state.entity_id: state.state for state in hass.states.async_all()}
    assert states == {
        LIST: "3",
        "sensor.green_sill_plants_waiting": "3",
        "sensor.green_sill_next_watering": "2027-01-02T09:00:00+00:00",
    }
    waiting = hass.states.get("sensor.green_sill_plants_waiting").attributes
    assert waiting["plants"] == ["Monstera", "Pothos in a jar", "Aloe"]
    assert waiting["late"] == 1


async def test_the_list(hass, start) -> None:
    """The place, the amount and the day by the clock of the home."""
    await start()
    assert [
        (row["uid"], row["summary"], row["status"], row.get("due"), row.get("description"))
        for row in await _items(hass)
    ] == [
        ("P12", "Monstera", "needs_action", "2026-12-27", "Living room · 400 ml"),
        ("P7", "Pothos in a jar", "needs_action", "2026-12-29", "Kitchen · change the water"),
        ("P31", "Aloe", "needs_action", "2026-12-30", "100 ml"),
        ("E901", "Basil", "completed", None, "Kitchen · 150 ml"),
    ]


async def test_in_polish(hass, start, aioclient_mock) -> None:
    """The names come in the language of Home Assistant."""
    hass.config.language = "pl"
    await start()
    assert dict(aioclient_mock.mock_calls[0][1].query) == {"lang": "pl"}
    got = await hass.services.async_call(
        TODO,
        "get_items",
        {"entity_id": "todo.green_sill_do_podlania"},
        blocking=True,
        return_response=True,
    )
    assert "wymiana wody" in got["todo.green_sill_do_podlania"]["items"][1]["description"]


async def test_a_tick_is_written_down_and_can_be_taken_back(
    hass, start, aioclient_mock, answer
) -> None:
    """The answer to the tick is the new list: no second question."""
    await start()
    monstera = answer["waiting"].pop(0)
    answer["done"].insert(
        0,
        {k: monstera[k] for k in ("plant", "name", "room", "do", "ml")}
        | {"event": 902, "at": "2026-12-29T15:00:00.000Z"},
    )
    aioclient_mock.post(URL, json=answer)
    await _update(hass, "Monstera", status="completed")
    method, url, body, headers = aioclient_mock.mock_calls[-1]
    assert (method.upper(), dict(url.query), body) == ("POST", {"lang": "en"}, {"done": [12]})
    assert headers["Authorization"] == f"Bearer {KEY}"
    assert hass.states.get(LIST).state == "2"
    assert (await _items(hass))[2]["uid"] == "E902"

    await _update(hass, "E902", status="needs_action")
    assert aioclient_mock.mock_calls[-1][2] == {"undo": [902]}
    assert aioclient_mock.call_count == 3


async def test_a_tick_of_what_is_ticked_asks_nothing(hass, start, aioclient_mock) -> None:
    """No request, no second watering."""
    await start()
    await _update(hass, "E901", status="completed")
    assert aioclient_mock.call_count == 1


async def test_the_names_stay(hass, start, aioclient_mock) -> None:
    """They belong to flowers; say so instead of a change that disappears."""
    await start()
    with pytest.raises(ServiceValidationError):
        await _update(hass, "Monstera", rename="Swiss cheese")
    assert aioclient_mock.call_count == 1


async def test_says_when_a_tick_was_not_written_down(hass, start, aioclient_mock) -> None:
    """The plant stays on the list."""
    await start()
    aioclient_mock.post(URL, exc=TimeoutError)
    with pytest.raises(HomeAssistantError):
        await _update(hass, "Monstera", status="completed")
    assert hass.states.get(LIST).state == "3"


async def test_a_tick_with_a_dead_key_asks_for_a_new_one(hass, start, aioclient_mock) -> None:
    """Turned off since the last question."""
    await start()
    aioclient_mock.post(URL, status=HTTPStatus.UNAUTHORIZED)
    with pytest.raises(HomeAssistantError):
        await _update(hass, "Monstera", status="completed")
    await hass.async_block_till_done()
    [flow] = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == SOURCE_REAUTH


async def test_asks_every_quarter(hass, start, aioclient_mock, freezer) -> None:
    """Not more often, however many entities there are."""
    await start()
    assert aioclient_mock.call_count == 1
    await _later(hass, freezer, 14)
    assert aioclient_mock.call_count == 1
    await _later(hass, freezer, 2)
    assert aioclient_mock.call_count == 2


async def test_keeps_the_last_list_for_three_hours(hass, start, aioclient_mock, freezer) -> None:
    """A short break of the service is not seen; a long one is."""
    await start()
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, status=HTTPStatus.BAD_GATEWAY)
    await _later(hass, freezer, 16)
    await _later(hass, freezer, 150)
    assert hass.states.get(LIST).state == "3"
    await _later(hass, freezer, 16)
    assert hass.states.get(LIST).state == "unavailable"


@pytest.mark.parametrize("status", [HTTPStatus.TOO_MANY_REQUESTS, HTTPStatus.NOT_FOUND])
async def test_tries_again_when_down_at_the_start(hass, aioclient_mock, entry, status) -> None:
    """Home Assistant shows it and comes back later by itself."""
    aioclient_mock.get(URL, status=status)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_diagnostics_have_no_key_and_no_names(hass, start, entry) -> None:
    """Safe to paste into a public issue."""
    await start()
    text = str(await async_get_config_entry_diagnostics(hass, entry))
    assert "'waiting': 3" in text
    for secret in (KEY, "Monstera", "Kitchen", "Green sill"):
        assert secret not in text


async def test_unloads(hass, start, entry) -> None:
    """Removing the home leaves nothing running."""
    await start()
    assert await hass.config_entries.async_unload(entry.entry_id)
