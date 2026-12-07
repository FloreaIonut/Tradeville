"""Senzorul principal: numărul de poziții, cu toate datele ca atribute."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([TradevillePortfolioSensor(hass.data[DOMAIN][entry.entry_id], entry)])


class TradevillePortfolioSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_name = "Portofoliu"
    _attr_icon = "mdi:briefcase"
    _attr_native_unit_of_measurement = "poziții"
    # Lista de poziții nu se salvează în istoric (baza de date ar crește la fiecare actualizare).
    _unrecorded_attributes = frozenset({"pozitii"})

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_portofoliu"
        self.entity_id = "sensor.tradeville_portofoliu"

    @property
    def native_value(self):
        return len(self.coordinator.data.get("portfolio", []))

    @property
    def extra_state_attributes(self):
        return {"ok": True, "pozitii": self.coordinator.data.get("portfolio", [])}
