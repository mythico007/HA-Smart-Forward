"""Select entities for Smart Forward."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MODES
from .coordinator import SmartForwardCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Set up Smart Forward selects."""
    coordinator: SmartForwardCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SmartForwardModeSelect(coordinator, entry)])


class SmartForwardModeSelect(CoordinatorEntity[SmartForwardCoordinator], SelectEntity):
    """Select automatic or forced call-forwarding behavior."""

    _attr_has_entity_name = True
    _attr_translation_key = "mode"
    _attr_options = list(MODES)

    def __init__(self, coordinator: SmartForwardCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_mode"
        self._attr_device_info = coordinator.device_info

    @property
    def current_option(self) -> str:
        """Return the selected mode."""
        return self.coordinator.mode

    async def async_select_option(self, option: str) -> None:
        """Change and persist the operating mode."""
        await self.coordinator.async_set_mode(option)
