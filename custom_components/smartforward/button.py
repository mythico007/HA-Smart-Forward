"""Buttons for Smart Forward."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SmartForwardCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Set up Smart Forward buttons."""
    coordinator: SmartForwardCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SmartForwardSyncButton(coordinator, entry)])


class SmartForwardSyncButton(
    CoordinatorEntity[SmartForwardCoordinator], ButtonEntity
):
    """Trigger an immediate reconciliation."""

    _attr_has_entity_name = True
    _attr_translation_key = "sync"

    def __init__(self, coordinator: SmartForwardCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_sync"
        self._attr_device_info = coordinator.device_info

    async def async_press(self) -> None:
        """Recalculate and reconcile."""
        await self.coordinator.async_manual_sync()
