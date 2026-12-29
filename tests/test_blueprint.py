"""The ready automations, with a phone of the real mobile_app integration."""

from pathlib import Path
import re
import shutil

from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)

from custom_components.flowers_doner_cloud.const import URL

FOLDER = Path(__file__).parent.parent / "blueprints/automation/flowers_doner_cloud"
PUSH = "https://push.example.com/send"


@pytest.fixture
async def phone(hass) -> str:
    """A phone that takes notifications; gives its device id."""
    assert await async_setup_component(hass, "mobile_app", {})
    entry = MockConfigEntry(
        domain="mobile_app",
        title="Phone",
        data={
            "app_data": {"push_token": "token", "push_url": PUSH},
            "app_id": "app",
            "app_name": "App",
            "app_version": "1",
            "device_id": "phone-1",
            "device_name": "Phone",
            "manufacturer": "Maker",
            "model": "Model",
            "os_name": "OS",
            "os_version": "1",
            "supports_encryption": False,
            "user_id": "user",
            "webhook_id": "hook",
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    [device] = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    return device.id


@pytest.fixture
async def automation(hass, start, aioclient_mock, phone, tmp_path, freezer, request):
    """The automation of a blueprint, at 18:00."""
    target = Path(hass.config.path("blueprints/automation/flowers_doner_cloud"))
    shutil.copytree(FOLDER, target, dirs_exist_ok=True)
    aioclient_mock.post(PUSH, json={"rateLimits": {"successful": 1, "errors": 0, "maximum": 150, "resetsAt": "2026-12-30T00:00:00.000Z"}}, status=201)  # fmt: skip
    await start()
    file = getattr(request, "param", "water_reminder.yaml")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "use_blueprint": {
                    "path": f"flowers_doner_cloud/{file}",
                    "input": {"plants": "todo.green_sill_to_water", "phone": phone},
                }
            }
        },
    )
    await hass.async_block_till_done()
    assert len(hass.states.async_all("automation")) == 1

    async def _evening():
        freezer.move_to(dt_util.parse_datetime("2026-12-29T18:00:01+01:00"))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    yield _evening
    await hass.services.async_call("automation", "turn_off", {"entity_id": "all"}, blocking=True)
    shutil.rmtree(target)


def _sent(aioclient_mock) -> list[dict]:
    return [body for _, url, body, _ in aioclient_mock.mock_calls if str(url) == PUSH]


def _changes(aioclient_mock) -> list[dict]:
    return [
        body
        for method, url, body, _ in aioclient_mock.mock_calls
        if method.upper() == "POST" and str(url).startswith(URL)
    ]


@pytest.mark.parametrize(
    ("automation", "title", "button"),
    [
        ("water_reminder.yaml", "Time to water", "Watered"),
        ("water_reminder_pl.yaml", "Pora podlać", "Podlane"),
    ],
    indirect=["automation"],
)
async def test_sends_the_plants_and_writes_down_what_the_button_says(
    hass, automation, aioclient_mock, answer, title, button
) -> None:
    """The button ticks the plants of the notification that still wait, not those that came later."""
    await automation()
    [push] = _sent(aioclient_mock)
    assert push["title"] == title
    assert push["message"].split("\n") == [
        "Monstera: Living room · 400 ml",
        "Pothos in a jar: Kitchen · change the water",
        "Aloe: 100 ml",
    ]
    assert push["data"]["actions"] == [{"action": "FLOWERS_P12_P7_P31", "title": button}]

    aioclient_mock.post(URL, json=answer)
    hass.bus.async_fire("mobile_app_notification_action", {"action": "FLOWERS_P12_P31_P99"})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert _changes(aioclient_mock) == [{"done": [12]}, {"done": [31]}]
    assert len(_sent(aioclient_mock)) == 1


async def test_quiet_when_nothing_waits(hass, automation, answer, aioclient_mock) -> None:
    """No message on a day without watering."""
    answer["waiting"] = []
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=answer)
    aioclient_mock.post(URL, json=answer)
    aioclient_mock.post(PUSH, json={}, status=201)
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": "todo.green_sill_to_water", "item": "P12", "status": "completed"},
        blocking=True,
    )
    await automation()
    assert _sent(aioclient_mock) == []


async def test_run_by_hand_sends_the_message(hass, automation, aioclient_mock) -> None:
    """The way people try an automation out."""
    [state] = hass.states.async_all("automation")
    await hass.services.async_call(
        "automation", "trigger", {"entity_id": state.entity_id}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(_sent(aioclient_mock)) == 1
    assert _changes(aioclient_mock) == []


async def test_other_buttons_are_not_ours(hass, automation, aioclient_mock) -> None:
    """Every notification of every automation fires the same event."""
    runs = async_capture_events(hass, "automation_triggered")
    for data in ({"action": "OPEN_GATE"}, {"action": None}, {}):
        hass.bus.async_fire("mobile_app_notification_action", data)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert runs == []
    assert _changes(aioclient_mock) == []


def test_both_languages_do_the_same() -> None:
    """Only the texts differ."""
    logic = [
        re.sub(r'"[^"{]*"|https://\S+', "", (FOLDER / file).read_text().split("  input:")[1])
        for file in ("water_reminder.yaml", "water_reminder_pl.yaml")
    ]
    assert logic[0] == logic[1]
