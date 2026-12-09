"""Device tracker for a configured VPN IP address."""

from __future__ import annotations

from homeassistant.components.device_tracker import ScannerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SmartForwardCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Set up the VPN IP tracker when an address is configured."""
    coordinator: SmartForwardCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = []
    if coordinator.vpn_ip:
        entities.append(SmartForwardVpnTracker(coordinator, entry))
    if coordinator.iphone_enabled:
        entities.append(SmartForwardIphoneTracker(coordinator, entry))
    if coordinator.android_enabled:
        entities.append(SmartForwardAndroidTracker(coordinator, entry))
    if entities:
        async_add_entities(entities)


class SmartForwardVpnTracker(
    CoordinatorEntity[SmartForwardCoordinator], ScannerEntity
):
    """Expose ICMP reachability as a Home Assistant device tracker."""

    _attr_has_entity_name = True
    _attr_translation_key = "vpn_ip_tracker"

    def __init__(self, coordinator: SmartForwardCoordinator, entry: ConfigEntry) -> None:
        """Initialize the tracker entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_vpn_ip_tracker"
        self._attr_device_info = coordinator.device_info

    @property
    def ip_address(self) -> str:
        """Return the monitored IP address."""
        return self.coordinator.vpn_ip

    @property
    def is_connected(self) -> bool:
        """Return whether the configured address responds to ping."""
        return self.coordinator.vpn_ip_reachable is True

    @property
    def available(self) -> bool:
        """Mark the tracker unknown until a valid ping result is available."""
        return (
            super().available
            and self.coordinator.vpn_ip_reachable is not None
        )


class SmartForwardIphoneTracker(
    CoordinatorEntity[SmartForwardCoordinator], ScannerEntity
):
    """Expose iPhone shortcut Wi-Fi presence to Home Assistant."""

    _attr_has_entity_name = True
    _attr_translation_key = "iphone_tracker"

    def __init__(self, coordinator: SmartForwardCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_iphone_tracker"
        self._attr_device_info = coordinator.device_info

    @property
    def is_connected(self) -> bool:
        """Return whether the iPhone reported it is home."""
        return self.coordinator.iphone_state == "home"

    @property
    def available(self) -> bool:
        """Mark the tracker unknown until an iPhone event arrives."""
        return super().available and self.coordinator.iphone_state is not None


class SmartForwardAndroidTracker(
    CoordinatorEntity[SmartForwardCoordinator], ScannerEntity
):
    """Expose Android automation Wi-Fi presence to Home Assistant."""

    _attr_has_entity_name = True
    _attr_translation_key = "android_tracker"

    def __init__(self, coordinator: SmartForwardCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_android_tracker"
        self._attr_device_info = coordinator.device_info

    @property
    def is_connected(self) -> bool:
        """Return whether Android reported it is home."""
        return self.coordinator.android_state == "home"

    @property
    def available(self) -> bool:
        """Mark the tracker unknown until an Android event arrives."""
        return super().available and self.coordinator.android_state is not None
