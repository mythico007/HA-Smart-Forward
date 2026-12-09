"""Coordination, synchronization, and diagnostics for Smart Forward."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import Any

from icmplib import SocketPermissionError, async_ping
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON, STATE_OFF
from homeassistant.core import Event, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ANDROID_ENABLED,
    CONF_ANDROID_WEBHOOK_ID,
    CONF_IPHONE_ENABLED,
    CONF_IPHONE_WEBHOOK_ID,
    CONF_TARGET,
    CONF_TRACKER,
    DEFAULT_ARRIVAL_DELAY,
    DEFAULT_AWAY_DELAY,
    DEFAULT_MAX_ATTEMPTS,
    DEFAULT_MODE,
    DEFAULT_RECONCILE_INTERVAL,
    DEFAULT_STARTUP_GRACE,
    DEFAULT_VPN_FAILURE_THRESHOLD,
    DEFAULT_VPN_POLL_INTERVAL,
    DOMAIN,
    OPT_ARRIVAL_DELAY,
    OPT_AWAY_DELAY,
    OPT_MODE,
    OPT_MAX_ATTEMPTS,
    OPT_RECONCILE_INTERVAL,
    OPT_STARTUP_GRACE,
    OPT_VPN_FAILURE_THRESHOLD,
    OPT_VPN_IP,
    OPT_VPN_POLL_INTERVAL,
    RETRY_DELAYS,
    VERIFY_DELAY,
)
from .controller import decide, decision_name, update_ip_reachability
from .presence import PresenceEngine

_LOGGER = logging.getLogger(__name__)


class SmartForwardCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Manage stable presence and keep the configured switch in sync."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.iphone_enabled = entry.options.get(
            CONF_IPHONE_ENABLED,
            entry.data.get(CONF_IPHONE_ENABLED, False),
        )
        self.iphone_webhook_id = entry.data.get(CONF_IPHONE_WEBHOOK_ID, "")
        self.iphone_state: str | None = None
        self.iphone_last_event = None
        self.iphone_last_payload: dict[str, Any] | None = None
        self.android_enabled = entry.options.get(
            CONF_ANDROID_ENABLED,
            entry.data.get(CONF_ANDROID_ENABLED, False),
        )
        self.android_webhook_id = entry.data.get(CONF_ANDROID_WEBHOOK_ID, "")
        self.android_state: str | None = None
        self.android_last_event = None
        self.android_last_payload: dict[str, Any] | None = None
        self.tracker_entity: str = entry.options.get(
            CONF_TRACKER, entry.data[CONF_TRACKER]
        )
        self.target_entity: str = entry.data[CONF_TARGET]
        options = entry.options
        self._startup_grace = int(
            options.get(OPT_STARTUP_GRACE, DEFAULT_STARTUP_GRACE)
        )
        arrival_delay = int(
            options.get(OPT_ARRIVAL_DELAY, DEFAULT_ARRIVAL_DELAY)
        )
        away_delay = int(options.get(OPT_AWAY_DELAY, DEFAULT_AWAY_DELAY))
        reconcile_interval = int(
            options.get(OPT_RECONCILE_INTERVAL, DEFAULT_RECONCILE_INTERVAL)
        )
        self._max_attempts = int(
            options.get(OPT_MAX_ATTEMPTS, DEFAULT_MAX_ATTEMPTS)
        )
        self._vpn_ip = options.get(OPT_VPN_IP, "")
        self._vpn_poll_interval = int(
            options.get(OPT_VPN_POLL_INTERVAL, DEFAULT_VPN_POLL_INTERVAL)
        )
        self._vpn_failure_threshold = int(
            options.get(
                OPT_VPN_FAILURE_THRESHOLD, DEFAULT_VPN_FAILURE_THRESHOLD
            )
        )
        self.vpn_ip_reachable: bool | None = None
        self.vpn_ip_error: str | None = None
        self._vpn_ip_failed_checks = 0
        self._vpn_cancel: Any = None
        self._vpn_initial_ping_task: asyncio.Task | None = None
        self.mode = options.get(OPT_MODE, DEFAULT_MODE)
        self.automatic_enabled = True
        self.startup_complete = False
        self.last_reason = "startup_grace"
        self.last_error: str | None = None
        self.last_success = None
        self.retry_count = 0
        self._sync_lock = asyncio.Lock()
        self._grace_cancel: Any = None
        self.presence = PresenceEngine(
            hass, arrival_delay, away_delay, self._presence_changed
        )
        self.device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Smart Forward",
            manufacturer="Smart Forward",
            model="Presence-based call forwarding",
        )

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=reconcile_interval),
        )

    @property
    def vpn_ip(self) -> str:
        """Return the configured IP address."""
        return self._vpn_ip

    @property
    def iphone_webhook_url(self) -> str | None:
        """Return the relative iPhone shortcut webhook URL."""
        if not self.iphone_enabled or not self.iphone_webhook_id:
            return None
        return f"/api/webhook/{self.iphone_webhook_id}"

    @property
    def android_webhook_url(self) -> str | None:
        """Return the relative Android automation webhook URL."""
        if not self.android_enabled or not self.android_webhook_id:
            return None
        return f"/api/webhook/{self.android_webhook_id}"

    async def _async_update_data(self) -> dict[str, Any]:
        """Evaluate the desired state and reconcile the target switch."""
        desired, reason = decide(
            mode=self.mode,
            automatic_enabled=self.automatic_enabled,
            presence_state=self.presence.state,
            startup_complete=self.startup_complete,
            vpn_ip_configured=bool(self._vpn_ip),
            vpn_ip_reachable=self.vpn_ip_reachable,
        )
        self.last_reason = reason
        if desired is not None:
            await self._async_sync(desired)
        return self._snapshot(desired)

    async def async_tracker_changed(self, _event: Event) -> None:
        """Update presence after the tracker changes."""
        if self.startup_complete:
            self.presence.observe(self._tracker_state())
        await self.async_request_refresh()

    def async_iphone_presence(self, status: str, payload: dict[str, Any]) -> None:
        """Apply a presence update received from an iPhone shortcut."""
        self._async_webhook_presence("iPhone", status, payload)

    def async_android_presence(self, status: str, payload: dict[str, Any]) -> None:
        """Apply a presence update received from an Android automation."""
        self._async_webhook_presence("Android", status, payload)

    def _async_webhook_presence(
        self, source: str, status: str, payload: dict[str, Any]
    ) -> None:
        """Store and apply one smartphone webhook presence event."""
        if status == "unknown":
            raw_state = None
        else:
            raw_state = {
                "home": "home",
                "present": "home",
                "away": "not_home",
                "absent": "not_home",
            }.get(status)
            if raw_state is None:
                return

        if source == "iPhone":
            self.iphone_state = raw_state
            self.iphone_last_payload = payload
            self.iphone_last_event = dt_util.utcnow()
        else:
            self.android_state = raw_state
            self.android_last_payload = payload
            self.android_last_event = dt_util.utcnow()

        if raw_state is None:
            _LOGGER.info("%s presence webhook marked presence unknown", source)
        else:
            _LOGGER.info(
                "%s presence webhook changed Smart Forward presence to %s",
                source,
                status,
            )
        if raw_state is None:
            if self.startup_complete:
                self.presence.observe(None)
        elif self.startup_complete:
            self.presence.observe(raw_state)
        self.hass.async_create_task(self.async_request_refresh())

    def async_startup_grace(self) -> None:
        """Begin the startup grace timer after entities have been set up."""
        if self._vpn_ip:
            self._vpn_cancel = async_track_time_interval(
                self.hass,
                self._async_poll_vpn_ip,
                timedelta(seconds=self._vpn_poll_interval),
            )
            self._vpn_initial_ping_task = self.hass.async_create_task(
                self._async_poll_vpn_ip()
            )
        self._grace_cancel = async_call_later(
            self.hass, self._startup_grace, self._async_finish_startup
        )

    def _async_finish_startup(self, _now) -> None:
        """Enable presence decisions after the startup grace."""
        self._grace_cancel = None
        self.startup_complete = True
        self.presence.observe(self._tracker_state())
        self.hass.async_create_task(self.async_request_refresh())

    def _presence_changed(self) -> None:
        """Schedule a state refresh after presence processing."""
        if self.startup_complete:
            self.hass.async_create_task(self.async_request_refresh())

    def _tracker_state(self) -> str | None:
        webhook_events = []
        if self.iphone_enabled and self.iphone_last_event is not None:
            webhook_events.append((self.iphone_last_event, self.iphone_state))
        if self.android_enabled and self.android_last_event is not None:
            webhook_events.append((self.android_last_event, self.android_state))
        if webhook_events:
            return max(webhook_events, key=lambda event: event[0])[1]
        if self.iphone_enabled:
            return self.iphone_state
        if self.android_enabled:
            return self.android_state
        state = self.hass.states.get(self.tracker_entity)
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        return state.state

    async def _async_poll_vpn_ip(self, _now=None) -> None:
        """Ping the configured VPN address and update its debounced state."""
        if not self._vpn_ip:
            return

        previous = (self.vpn_ip_reachable, self.vpn_ip_error)
        try:
            response = await async_ping(
                self._vpn_ip,
                count=1,
                timeout=2,
                privileged=False,
            )
        except SocketPermissionError as err:
            self.vpn_ip_error = "icmp_permission_error"
            self._vpn_ip_failed_checks = 0
            if previous != (self.vpn_ip_reachable, self.vpn_ip_error):
                _LOGGER.error(
                    "ICMP permission error while checking configured VPN IP: %s",
                    type(err).__name__,
                )
                await self.async_request_refresh()
            return

        self.vpn_ip_error = None
        self.vpn_ip_reachable, self._vpn_ip_failed_checks = update_ip_reachability(
            self.vpn_ip_reachable,
            self._vpn_ip_failed_checks,
            response.is_alive,
            self._vpn_failure_threshold,
        )
        if previous != (self.vpn_ip_reachable, self.vpn_ip_error):
            await self.async_request_refresh()

    async def async_set_mode(self, mode: str) -> None:
        """Set and persist the operating mode."""
        self.mode = mode
        self.hass.config_entries.async_update_entry(
            self.entry, options={**self.entry.options, OPT_MODE: mode}
        )
        await self.async_request_refresh()

    async def async_set_automatic(self, enabled: bool) -> None:
        """Enable or disable presence-based automatic control."""
        self.automatic_enabled = enabled
        await self.async_request_refresh()

    async def async_manual_sync(self) -> None:
        """Immediately recalculate and synchronize the desired state."""
        await self.async_request_refresh()

    async def _async_sync(self, desired: bool) -> None:
        """Synchronize, verify, and retry a target switch."""
        async with self._sync_lock:
            actual_state = self.hass.states.get(self.target_entity)
            expected = STATE_ON if desired else STATE_OFF
            if actual_state is None or actual_state.state in (
                "unknown",
                "unavailable",
            ):
                self.last_error = "target_unavailable"
                self.retry_count = 0
                return

            if actual_state.state == expected:
                self.last_error = None
                self.retry_count = 0
                self.last_success = dt_util.utcnow()
                return

            for attempt in range(1, self._max_attempts + 1):
                self.retry_count = attempt
                service = "turn_on" if desired else "turn_off"
                try:
                    await self.hass.services.async_call(
                        "switch",
                        service,
                        {"entity_id": self.target_entity},
                        blocking=True,
                    )
                except HomeAssistantError as err:
                    _LOGGER.warning(
                        "Switch service failed for %s: %s",
                        self.target_entity,
                        type(err).__name__,
                    )
                    self.last_error = type(err).__name__
                else:
                    await asyncio.sleep(VERIFY_DELAY.total_seconds())
                    current = self.hass.states.get(self.target_entity)
                    if current is not None and current.state == expected:
                        self.last_error = None
                        self.last_success = dt_util.utcnow()
                        return
                    self.last_error = "verification_failed"

                if attempt < self._max_attempts:
                    await asyncio.sleep(RETRY_DELAYS[attempt - 1])

            _LOGGER.error(
                "Could not synchronize %s after %s attempts",
                self.target_entity,
                self._max_attempts,
            )

    @property
    def synchronized(self) -> bool | None:
        """Whether the latest desired state matches the target."""
        if self.data is None or self.data["desired"] is None:
            return None
        state = self.hass.states.get(self.target_entity)
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        return state.state == (STATE_ON if self.data["desired"] else STATE_OFF)

    def _snapshot(self, desired: bool | None) -> dict[str, Any]:
        return {
            "presence_state": self.presence.state,
            "stable_presence": self.presence.stable_state,
            "iphone_enabled": self.iphone_enabled,
            "iphone_webhook_url": self.iphone_webhook_url,
            "iphone_state": self.iphone_state,
            "iphone_last_event": self.iphone_last_event,
            "android_enabled": self.android_enabled,
            "android_webhook_url": self.android_webhook_url,
            "android_state": self.android_state,
            "android_last_event": self.android_last_event,
            "vpn_ip_reachable": self.vpn_ip_reachable,
            "vpn_ip_error": self.vpn_ip_error,
            "vpn_ip_failed_checks": self._vpn_ip_failed_checks,
            "decision": decision_name(desired),
            "desired": desired,
            "last_reason": self.last_reason,
            "last_error": self.last_error,
            "last_success": self.last_success,
            "retry_count": self.retry_count,
            "actual_state": self._target_state(),
        }

    def _target_state(self) -> str | None:
        state = self.hass.states.get(self.target_entity)
        return None if state is None else state.state

    async def async_shutdown(self) -> None:
        """Cancel outstanding timers."""
        if self._vpn_cancel is not None:
            self._vpn_cancel()
            self._vpn_cancel = None
        if self._vpn_initial_ping_task is not None:
            self._vpn_initial_ping_task.cancel()
            try:
                await self._vpn_initial_ping_task
            except asyncio.CancelledError:
                pass
            self._vpn_initial_ping_task = None
        if self._grace_cancel is not None:
            self._grace_cancel()
            self._grace_cancel = None
        self.presence.shutdown()
        await super().async_shutdown()
