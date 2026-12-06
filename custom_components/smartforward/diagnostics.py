"""Diagnostics support for Smart Forward."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from .const import DOMAIN, OPT_VPN_IP
from .coordinator import SmartForwardCoordinator


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostic data without exposing unrelated configuration."""
    coordinator: SmartForwardCoordinator = hass.data[DOMAIN][entry.entry_id]
    return {
        "config": {
            "tracker_entity": coordinator.tracker_entity,
            "target_entity": coordinator.target_entity,
            "options": {
                key: "[redacted]" if key == OPT_VPN_IP and value else value
                for key, value in entry.options.items()
            },
        },
        "runtime": {
            **(coordinator.data or {}),
            "mode": coordinator.mode,
            "automatic_enabled": coordinator.automatic_enabled,
            "startup_complete": coordinator.startup_complete,
        },
    }
