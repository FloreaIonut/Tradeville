"""Senzori: portofoliul și lista de cotații."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TradevillePortfolioSensor(coordinator, entry), TradevilleQuotesSensor(coordinator, entry)])


class _Base(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry: ConfigEntry, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self.entity_id = f"sensor.tradeville_{key}"


class TradevillePortfolioSensor(_Base):
    _attr_name = "Portofoliu"
    _attr_icon = "mdi:briefcase"
    _attr_native_unit_of_measurement = "poziții"
    # Listele nu se salvează în istoric (baza de date ar crește la fiecare actualizare).
    _unrecorded_attributes = frozenset({"pozitii"})

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "portofoliu")

    @property
    def native_value(self):
        return len(self.coordinator.data.get("portfolio", []))

    @property
    def extra_state_attributes(self):
        quotes = self.coordinator.data.get("quotes", {})
        rows = []
        for row in self.coordinator.data.get("portfolio", []):
            q = quotes.get(str(row.get("Symbol") or "").upper()) or {}
            rows.append({**row, "LivePrice": q.get("Price"), "RefPrice": q.get("RefPrice"), "Name": q.get("Name")})
        return {"ok": True, "pozitii": rows}


class TradevilleQuotesSensor(_Base):
    _attr_name = "Lista"
    _attr_icon = "mdi:format-list-bulleted"
    _attr_native_unit_of_measurement = "simboluri"
    _unrecorded_attributes = frozenset({"cotatii"})

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "lista")

    @property
    def native_value(self):
        return len(self.coordinator.data.get("quotes", {}))

    @property
    def extra_state_attributes(self):
        return {"cotatii": list(self.coordinator.data.get("quotes", {}).values())}
