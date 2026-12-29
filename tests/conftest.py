"""Shared pieces of the tests."""

from datetime import UTC, datetime
from typing import Any

from homeassistant.const import CONF_API_KEY
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

NOW = datetime(2026, 12, 29, 15, 0, tzinfo=UTC)
KEY = "abcdefghijklmnopqrstuv"


@pytest.fixture
def answer() -> dict[str, Any]:
    """An answer of the service: one late, one for today, a change of water and one ticked an hour ago."""
    return {
        "home": "Green sill",
        "waiting": [
            {
                "plant": 12,
                "name": "Monstera",
                "room": "Living room",
                "do": "water",
                "ml": 400,
                "due": "2026-12-27T09:00:00.000Z",
                "late": True,
            },
            {
                "plant": 7,
                "name": "Pothos in a jar",
                "room": "Kitchen",
                "do": "refresh",
                "ml": None,
                "due": "2026-12-29T09:00:00.000Z",
                "late": False,
            },
            {
                "plant": 31,
                "name": "Aloe",
                "room": None,
                "do": "water",
                "ml": 100,
                "due": "2026-12-29T23:30:00.000Z",
                "late": False,
            },
        ],
        "done": [
            {
                "plant": 5,
                "name": "Basil",
                "room": "Kitchen",
                "do": "water",
                "ml": 150,
                "event": 901,
                "at": "2026-12-29T14:00:00.000Z",
            }
        ],
        "next": "2027-01-02T09:00:00.000Z",
    }


@pytest.fixture(autouse=True, scope="session")
def mock_bluetooth_adapters() -> None:
    """Replace the library's own fixture: it fails with newer habluetooth, and there is no Bluetooth here."""


@pytest.fixture(autouse=True)
def custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load this repository."""


@pytest.fixture
def entry() -> MockConfigEntry:
    """A home added before."""
    return MockConfigEntry(
        domain="flowers_doner_cloud", title="Green sill", data={CONF_API_KEY: KEY}
    )


@pytest.fixture
async def start(hass, aioclient_mock, answer, entry, freezer):
    """Set up the home at NOW."""
    freezer.move_to(NOW)
    await hass.config.async_set_time_zone("Europe/Warsaw")
    entry.add_to_hass(hass)

    async def _start():
        aioclient_mock.get("https://flowers.doner.cloud/ha/v1", json=answer)
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    return _start
