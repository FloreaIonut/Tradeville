"""Integrarea Tradeville: portofoliul din contul tău, în Home Assistant."""
from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import TradevilleAuthError, TradevilleClient, TradevilleError
from .const import CONF_INTERVAL, CONF_SYMBOLS, DEFAULT_INTERVAL, DEFAULT_SYMBOLS, DOMAIN, parse_symbols

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    client = TradevilleClient(
        async_get_clientsession(hass), entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD]
    )

    symbols = parse_symbols(entry.options.get(CONF_SYMBOLS, DEFAULT_SYMBOLS))

    async def _update():
        try:
            return await client.fetch(symbols)
        except TradevilleAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except TradevilleError as err:
            raise UpdateFailed(str(err)) from err

    minutes = entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
    coordinator = DataUpdateCoordinator(
        hass, _LOGGER, name=DOMAIN, update_method=_update, update_interval=timedelta(minutes=minutes)
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return ok
