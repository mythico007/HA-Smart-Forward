"""Sensors for Smart Forward."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SmartForwardCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Set up Smart Forward sensors."""
    coordinator: SmartForwardCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            SmartForwardValueSensor(coordinator, entry, "presence_state"),
            SmartForwardValueSensor(coordinator, entry, "decision"),
            SmartForwardValueSensor(coordinator, entry, "last_reason"),
            SmartForwardValueSensor(coordinator, entry, "last_success"),
            SmartForwardValueSensor(coordinator, entry, "last_error"),
            SmartForwardValueSensor(coordinator, entry, "retry_count"),
        ]
        + (
            [SmartForwardValueSensor(coordinator, entry, "iphone_webhook_url")]
            if coordinator.iphone_enabled
            else []
        )
        + (
            [SmartForwardValueSensor(coordinator, entry, "android_webhook_url")]
            if coordinator.android_enabled
            else []
        )
        + (
            [SmartForwardValueSensor(coordinator, entry, "vpn_ip_error")]
            if coordinator.vpn_ip
            else []
        )
    )


class SmartForwardValueSensor(
    CoordinatorEntity[SmartForwardCoordinator], SensorEntity
):
    """Expose a coordinator diagnostic value."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: SmartForwardCoordinator, entry: ConfigEntry, key: str
    ) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = coordinator.device_info
        if key == "last_success":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        elif key == "retry_count":
            self._attr_native_unit_of_measurement = "attempts"
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> str | int | datetime | None:
        """Return the current diagnostic value."""
        value: Any = self.coordinator.data.get(self._key)
        return value
