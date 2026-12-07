"""Formularul de configurare din UI (user + parolă)."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TradevilleAuthError, TradevilleClient, TradevilleError
from .const import CONF_INTERVAL, CONF_SYMBOLS, DEFAULT_INTERVAL, DEFAULT_SYMBOLS, DOMAIN, parse_symbols

SCHEMA = vol.Schema({vol.Required(CONF_USERNAME): str, vol.Required(CONF_PASSWORD): str})


class TradevilleConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _test(self, user: str, password: str) -> tuple[dict[str, str], str]:
        client = TradevilleClient(async_get_clientsession(self.hass), user, password)
        try:
            await client.fetch()
        except TradevilleAuthError as err:
            return {"base": "invalid_auth"}, f"Răspuns Tradeville: {err}"
        except TradevilleError as err:
            return {"base": "cannot_connect"}, f"Eroare: {err}"
        return {}, ""

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        detail = ""
        if user_input is not None:
            user = user_input[CONF_USERNAME].strip()
            await self.async_set_unique_id(user.lower())
            self._abort_if_unique_id_configured()
            errors, detail = await self._test(user, user_input[CONF_PASSWORD])
            if not errors:
                return self.async_create_entry(
                    title=f"Tradeville ({user})", data={CONF_USERNAME: user, CONF_PASSWORD: user_input[CONF_PASSWORD]}
                )
        return self.async_show_form(
            step_id="user", data_schema=SCHEMA, errors=errors, description_placeholders={"detail": detail}
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None):
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        detail = ""
        if user_input is not None:
            errors, detail = await self._test(entry.data[CONF_USERNAME], user_input[CONF_PASSWORD])
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD]}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): str}),
            errors=errors,
            description_placeholders={"detail": detail, "user": entry.data[CONF_USERNAME]},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return TradevilleOptionsFlow()


class TradevilleOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            user_input[CONF_SYMBOLS] = ", ".join(parse_symbols(user_input.get(CONF_SYMBOLS, "")))
            return self.async_create_entry(data=user_input)
        opts = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_INTERVAL, default=opts.get(CONF_INTERVAL, DEFAULT_INTERVAL)): vol.All(
                        vol.Coerce(int), vol.Range(min=1, max=120)
                    ),
                    vol.Optional(CONF_SYMBOLS, default=opts.get(CONF_SYMBOLS, DEFAULT_SYMBOLS)): str,
                }
            ),
        )
