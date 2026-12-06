"""Switch entities for Smart Forward."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SmartForwardCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Set up Smart Forward switches."""
    coordinator: SmartForwardCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SmartForwardAutomaticSwitch(coordinator, entry)])


class SmartForwardAutomaticSwitch(
    CoordinatorEntity[SmartForwardCoordinator], SwitchEntity
):
    """Enable or disable automatic presence-based control."""

    _attr_has_entity_name = True
    _attr_translation_key = "automatic"

    def __init__(self, coordinator: SmartForwardCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_automatic"
        self._attr_device_info = coordinator.device_info

    @property
    def is_on(self) -> bool:
        """Return whether automatic control is enabled."""
        return self.coordinator.automatic_enabled

    async def async_turn_on(self, **kwargs) -> None:
        """Enable automatic control."""
        await self.coordinator.async_set_automatic(True)

    async def async_turn_off(self, **kwargs) -> None:
        """Disable automatic control."""
        await self.coordinator.async_set_automatic(False)
