"""The form: the key of a home, copied from flowers."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.config_entries import SOURCE_REAUTH, ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import FlowersError, FlowersKeyError, ask
from .const import DOMAIN, PRIVACY, SITE

try:
    import probatio as vol
except ImportError:  # Home Assistant older than the change of the library
    import voluptuous as vol

SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_KEY): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD, autocomplete="off")
        )
    }
)


class FlowersConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a home, or give it a new key."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the key and try it."""
        errors: dict[str, str] = {}
        language = self.hass.config.language
        if user_input is not None:
            key = user_input[CONF_API_KEY].strip()
            self._async_abort_entries_match({CONF_API_KEY: key})
            try:
                home = await ask(async_get_clientsession(self.hass), key, language)
            except FlowersKeyError:
                errors["base"] = "invalid_auth"
            except FlowersError:
                errors["base"] = "cannot_connect"
            else:
                if self.source == SOURCE_REAUTH:
                    return self.async_update_reload_and_abort(
                        self._get_reauth_entry(), data={CONF_API_KEY: key}
                    )
                return self.async_create_entry(title=home.name, data={CONF_API_KEY: key})
        return self.async_show_form(
            step_id="reauth_confirm" if self.source == SOURCE_REAUTH else "user",
            data_schema=SCHEMA,
            errors=errors,
            description_placeholders={
                "site": SITE,
                "privacy": PRIVACY["pl" if language.startswith("pl") else "en"],
            },
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """Start when the service no longer takes the key."""
        return await self.async_step_user()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Take the new key."""
        return await self.async_step_user(user_input)
