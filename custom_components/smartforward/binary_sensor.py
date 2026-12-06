"""Binary sensors for Smart Forward."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, PRESENCE_PRESENT
from .coordinator import SmartForwardCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Set up Smart Forward binary sensors."""
    coordinator: SmartForwardCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            SmartForwardPresenceSensor(coordinator, entry),
            SmartForwardSynchronizedSensor(coordinator, entry),
        ]
    )


class SmartForwardPresenceSensor(
    CoordinatorEntity[SmartForwardCoordinator], BinarySensorEntity
):
    """Expose stable presence."""

    _attr_device_class = BinarySensorDeviceClass.PRESENCE
    _attr_has_entity_name = True
    _attr_translation_key = "presence"

    def __init__(self, coordinator: SmartForwardCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_presence"
        self._attr_device_info = coordinator.device_info

    @property
    def is_on(self) -> bool | None:
        """Return true for present, false for away, unknown otherwise."""
        state = self.coordinator.data["presence_state"]
        if state == PRESENCE_PRESENT:
            return True
        if state == "away":
            return False
        return None

    @property
    def extra_state_attributes(self):
        """Expose the last confirmed state."""
        return {"stable_presence": self.coordinator.data["stable_presence"]}


class SmartForwardSynchronizedSensor(
    CoordinatorEntity[SmartForwardCoordinator], BinarySensorEntity
):
    """Expose whether the target matches the desired state."""

    _attr_has_entity_name = True
    _attr_translation_key = "synchronized"

    def __init__(self, coordinator: SmartForwardCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_synchronized"
        self._attr_device_info = coordinator.device_info

    @property
    def is_on(self) -> bool | None:
        """Return whether the target is synchronized."""
        return self.coordinator.synchronized
