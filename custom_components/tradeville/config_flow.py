"""Formularul de configurare din UI (user + parolă)."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TradevilleAuthError, TradevilleClient, TradevilleError
from .const import CONF_INTERVAL, DEFAULT_INTERVAL, DOMAIN

SCHEMA = vol.Schema({vol.Required(CONF_USERNAME): str, vol.Required(CONF_PASSWORD): str})


class TradevilleConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        detail = ""
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_USERNAME].lower())
            self._abort_if_unique_id_configured()
            client = TradevilleClient(
                async_get_clientsession(self.hass), user_input[CONF_USERNAME], user_input[CONF_PASSWORD]
            )
            try:
                await client.fetch()
            except TradevilleAuthError as err:
                errors["base"] = "invalid_auth"
                detail = f"Răspuns Tradeville: {err}"
            except TradevilleError as err:
                errors["base"] = "cannot_connect"
                detail = f"Eroare: {err}"
            else:
                return self.async_create_entry(title=f"Tradeville ({user_input[CONF_USERNAME]})", data=user_input)
        return self.async_show_form(
            step_id="user", data_schema=SCHEMA, errors=errors, description_placeholders={"detail": detail}
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]):
        return await self.async_step_user()

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return TradevilleOptionsFlow()


class TradevilleOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        cur = self.config_entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({vol.Required(CONF_INTERVAL, default=cur): vol.All(int, vol.Range(min=1, max=120))}),
        )
