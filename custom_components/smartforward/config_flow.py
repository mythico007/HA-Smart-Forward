"""Config flow for Smart Forward."""

from __future__ import annotations

import ipaddress
from typing import Any

import secrets
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_TARGET,
    CONF_TRACKER,
    CONF_IPHONE_ENABLED,
    CONF_IPHONE_WEBHOOK_ID,
    CONF_ANDROID_ENABLED,
    CONF_ANDROID_WEBHOOK_ID,
    DEFAULT_ARRIVAL_DELAY,
    DEFAULT_AWAY_DELAY,
    DEFAULT_MAX_ATTEMPTS,
    DEFAULT_MODE,
    DEFAULT_RECONCILE_INTERVAL,
    DEFAULT_STARTUP_GRACE,
    DEFAULT_VPN_FAILURE_THRESHOLD,
    DEFAULT_VPN_POLL_INTERVAL,
    DOMAIN,
    MODES,
    OPT_ARRIVAL_DELAY,
    OPT_AWAY_DELAY,
    OPT_MODE,
    OPT_MAX_ATTEMPTS,
    OPT_RECONCILE_INTERVAL,
    OPT_STARTUP_GRACE,
    OPT_VPN_FAILURE_THRESHOLD,
    OPT_VPN_IP,
    OPT_VPN_POLL_INTERVAL,
)


class SmartForwardConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure Smart Forward."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Select a presence tracker or person and the call-forwarding switch."""
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_TARGET])
            self._abort_if_unique_id_configured()
            user_input.setdefault(CONF_IPHONE_WEBHOOK_ID, secrets.token_urlsafe(24))
            user_input.setdefault(CONF_ANDROID_WEBHOOK_ID, secrets.token_urlsafe(24))
            return self.async_create_entry(title="Smart Forward", data=user_input)

        schema = vol.Schema(
            {
                vol.Required(CONF_TRACKER): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=["device_tracker", "person"]
                    )
                ),
                vol.Required(CONF_TARGET): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="switch")
                ),
                vol.Required(
                    CONF_IPHONE_ENABLED, default=False
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_ANDROID_ENABLED, default=False
                ): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> SmartForwardOptionsFlow:
        """Create the options flow."""
        return SmartForwardOptionsFlow(config_entry)


class SmartForwardOptionsFlow(config_entries.OptionsFlow):
    """Configure Smart Forward timing and initial mode."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.FlowResult:
        """Set timing and mode options."""
        errors: dict[str, str] = {}
        if user_input is not None:
            vpn_ip = user_input.get(OPT_VPN_IP, "").strip()
            if (
                user_input.get(CONF_IPHONE_ENABLED)
                and not self._entry.data.get(CONF_IPHONE_WEBHOOK_ID)
            ):
                webhook_id = secrets.token_urlsafe(24)
                self.hass.config_entries.async_update_entry(
                    self._entry,
                    data={
                        **self._entry.data,
                        CONF_IPHONE_WEBHOOK_ID: webhook_id,
                    },
                )
            if (
                user_input.get(CONF_ANDROID_ENABLED)
                and not self._entry.data.get(CONF_ANDROID_WEBHOOK_ID)
            ):
                webhook_id = secrets.token_urlsafe(24)
                self.hass.config_entries.async_update_entry(
                    self._entry,
                    data={
                        **self._entry.data,
                        CONF_ANDROID_WEBHOOK_ID: webhook_id,
                    },
                )
            if vpn_ip:
                try:
                    user_input[OPT_VPN_IP] = str(ipaddress.ip_address(vpn_ip))
                except ValueError:
                    errors["base"] = "invalid_ip"
                else:
                    return self.async_create_entry(title="", data=user_input)
            else:
                user_input[OPT_VPN_IP] = ""
                return self.async_create_entry(title="", data=user_input)

        current = self._entry.options
        if user_input is not None:
            current = {**current, **user_input}
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_TRACKER,
                    default=current.get(
                        CONF_TRACKER, self._entry.data[CONF_TRACKER]
                    ),
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=["device_tracker", "person"]
                    )
                ),
                vol.Required(
                    CONF_IPHONE_ENABLED,
                    default=current.get(
                        CONF_IPHONE_ENABLED,
                        self._entry.data.get(CONF_IPHONE_ENABLED, False),
                    ),
                ): selector.BooleanSelector(),
                vol.Required(
                    CONF_ANDROID_ENABLED,
                    default=current.get(
                        CONF_ANDROID_ENABLED,
                        self._entry.data.get(CONF_ANDROID_ENABLED, False),
                    ),
                ): selector.BooleanSelector(),
                vol.Required(
                    OPT_ARRIVAL_DELAY,
                    default=current.get(OPT_ARRIVAL_DELAY, DEFAULT_ARRIVAL_DELAY),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=3600, step=5, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Required(
                    OPT_AWAY_DELAY,
                    default=current.get(OPT_AWAY_DELAY, DEFAULT_AWAY_DELAY),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=7200, step=5, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Required(
                    OPT_STARTUP_GRACE,
                    default=current.get(OPT_STARTUP_GRACE, DEFAULT_STARTUP_GRACE),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0, max=3600, step=5, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Required(
                    OPT_RECONCILE_INTERVAL,
                    default=current.get(
                        OPT_RECONCILE_INTERVAL, DEFAULT_RECONCILE_INTERVAL
                    ),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=60,
                        max=86400,
                        step=60,
                        mode=selector.NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(
                    OPT_MAX_ATTEMPTS,
                    default=current.get(OPT_MAX_ATTEMPTS, DEFAULT_MAX_ATTEMPTS),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=3, step=1, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Optional(
                    OPT_VPN_IP, default=current.get(OPT_VPN_IP, "")
                ): selector.TextSelector(),
                vol.Required(
                    OPT_VPN_POLL_INTERVAL,
                    default=current.get(
                        OPT_VPN_POLL_INTERVAL, DEFAULT_VPN_POLL_INTERVAL
                    ),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=10, max=300, step=5, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Required(
                    OPT_VPN_FAILURE_THRESHOLD,
                    default=current.get(
                        OPT_VPN_FAILURE_THRESHOLD,
                        DEFAULT_VPN_FAILURE_THRESHOLD,
                    ),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1, max=10, step=1, mode=selector.NumberSelectorMode.BOX
                    )
                ),
                vol.Required(
                    OPT_MODE, default=current.get(OPT_MODE, DEFAULT_MODE)
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(MODES),
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
            }
        )
        return self.async_show_form(
            step_id="init", data_schema=schema, errors=errors
        )
