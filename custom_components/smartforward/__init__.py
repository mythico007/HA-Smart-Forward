"""Smart Forward Home Assistant integration."""

from __future__ import annotations

from aiohttp import web
from homeassistant.components import webhook
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_state_change_event

from .const import DOMAIN
from .coordinator import SmartForwardCoordinator

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DEVICE_TRACKER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Smart Forward from a config entry."""
    coordinator = SmartForwardCoordinator(hass, entry)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    if coordinator.iphone_enabled:
        webhook.async_register(
            hass,
            DOMAIN,
            "Smart Forward iPhone presence",
            coordinator.iphone_webhook_id,
            lambda hass, webhook_id, request: async_handle_iphone_webhook(
                hass, entry.entry_id, request
            ),
        )
    if coordinator.android_enabled:
        webhook.async_register(
            hass,
            DOMAIN,
            "Smart Forward Android presence",
            coordinator.android_webhook_id,
            lambda hass, webhook_id, request: async_handle_android_webhook(
                hass, entry.entry_id, request
            ),
        )
    entry.async_on_unload(
        async_track_state_change_event(
            hass, [coordinator.tracker_entity], coordinator.async_tracker_changed
        )
    )
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    await coordinator.async_config_entry_first_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.async_startup_grace()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False

    coordinator: SmartForwardCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
    if coordinator.iphone_enabled:
        webhook.async_unregister(hass, coordinator.iphone_webhook_id)
    if coordinator.android_enabled:
        webhook.async_unregister(hass, coordinator.android_webhook_id)
    await coordinator.async_shutdown()
    return True


async def async_handle_iphone_webhook(
    hass: HomeAssistant, entry_id: str, request: web.Request
) -> web.Response:
    """Validate and apply an iPhone Wi-Fi shortcut presence event."""
    coordinator: SmartForwardCoordinator = hass.data[DOMAIN][entry_id]
    try:
        payload = await request.json()
    except Exception:
        payload = {}

    status = str(payload.get("status", "")).lower().strip()
    if status not in ("home", "present", "away", "absent", "unknown"):
        return web.json_response(
            {
                "ok": False,
                "error": "status must be home, away, or unknown",
            },
            status=400,
        )

    coordinator.async_iphone_presence(status, payload)
    return web.json_response({"ok": True, "status": status})


async def async_handle_android_webhook(
    hass: HomeAssistant, entry_id: str, request: web.Request
) -> web.Response:
    """Validate and apply an Android Wi-Fi automation presence event."""
    coordinator: SmartForwardCoordinator = hass.data[DOMAIN][entry_id]
    try:
        payload = await request.json()
    except Exception:
        payload = {}

    status = str(payload.get("status", "")).lower().strip()
    if status not in ("home", "present", "away", "absent", "unknown"):
        return web.json_response(
            {
                "ok": False,
                "error": "status must be home, away, or unknown",
            },
            status=400,
        )

    coordinator.async_android_presence(status, payload)
    return web.json_response({"ok": True, "status": status})


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the integration when its options change."""
    await hass.config_entries.async_reload(entry.entry_id)
