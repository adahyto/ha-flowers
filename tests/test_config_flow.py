"""Adding a home and giving it a new key."""

from http import HTTPStatus

from homeassistant.config_entries import SOURCE_REAUTH, SOURCE_USER
from homeassistant.const import CONF_API_KEY
from homeassistant.data_entry_flow import FlowResultType
import pytest

from custom_components.flowers_doner_cloud.const import DOMAIN, URL

from .conftest import KEY


async def _submit(hass, key: str = KEY):
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert flow["type"] is FlowResultType.FORM
    assert flow["description_placeholders"] == {
        "site": "https://flowers.doner.cloud",
        "privacy": "https://doner.cloud/en/privacy/",
    }
    return await hass.config_entries.flow.async_configure(flow["flow_id"], {CONF_API_KEY: key})


async def test_adds_the_home_of_the_key(hass, aioclient_mock, answer) -> None:
    """The key goes in the header, never in the address."""
    aioclient_mock.get(URL, json=answer)
    result = await _submit(hass, f" {KEY}\n")
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Green sill"
    assert result["data"] == {CONF_API_KEY: KEY}
    for method, url, _, headers in aioclient_mock.mock_calls:
        assert method.upper() == "GET"
        assert dict(url.query) == {"lang": "en"}
        assert KEY not in str(url)
        assert headers["Authorization"] == f"Bearer {KEY}"
        assert headers["User-Agent"] == "ha-flowers/0.1.0"


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (HTTPStatus.UNAUTHORIZED, "invalid_auth"),
        (HTTPStatus.TOO_MANY_REQUESTS, "cannot_connect"),
        (HTTPStatus.BAD_GATEWAY, "cannot_connect"),
    ],
)
async def test_says_what_is_wrong_and_lets_try_again(
    hass, aioclient_mock, answer, status, error
) -> None:
    """The form stays, then works."""
    aioclient_mock.get(URL, status=status)
    result = await _submit(hass)
    assert result["errors"] == {"base": error}
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=answer)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_API_KEY: KEY})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_adds_a_home_once(hass, entry) -> None:
    """The same key twice makes no sense."""
    entry.add_to_hass(hass)
    result = await _submit(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_asks_for_a_new_key_when_the_old_one_stops_working(
    hass, start, aioclient_mock, answer, entry
) -> None:
    """Turned off or renewed in flowers: the list goes away until the new key."""
    aioclient_mock.get(URL, status=HTTPStatus.UNAUTHORIZED)
    await start()
    [flow] = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == SOURCE_REAUTH
    assert flow["step_id"] == "reauth_confirm"
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL, json=answer)
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {CONF_API_KEY: "n" * 22}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data == {CONF_API_KEY: "n" * 22}
    assert hass.states.get("todo.green_sill_to_water").state == "3"
