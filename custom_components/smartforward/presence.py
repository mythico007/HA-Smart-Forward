"""Debounced, fail-safe presence state machine."""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_call_later

from .const import PRESENCE_AWAY, PRESENCE_PRESENT, PRESENCE_UNCERTAIN


class PresenceEngine:
    """Convert presence-entity states into stable present/away/uncertain states."""

    def __init__(
        self,
        hass: HomeAssistant,
        arrival_delay: int,
        away_delay: int,
        on_change: Callable[[], None],
    ) -> None:
        self.hass = hass
        self.arrival_delay = arrival_delay
        self.away_delay = away_delay
        self.on_change = on_change
        self.stable_state: str | None = None
        self.pending_state: str | None = None
        self._uncertain = True
        self._cancel_timer: Callable[[], None] | None = None

    @property
    def state(self) -> str:
        """Return the effective presence state."""
        if (
            self._uncertain
            or self.pending_state is not None
            or self.stable_state is None
        ):
            return PRESENCE_UNCERTAIN
        return self.stable_state

    def observe(self, raw_state: str | None) -> None:
        """Process the current presence entity state."""
        target = {
            "home": PRESENCE_PRESENT,
            "not_home": PRESENCE_AWAY,
        }.get(raw_state or "")

        if target is None:
            self._cancel_pending()
            self._uncertain = True
            self.on_change()
            return

        self._uncertain = False
        if target == self.stable_state:
            self._cancel_pending()
            self.on_change()
            return

        if target == self.pending_state:
            return

        self._cancel_pending()
        self.pending_state = target
        delay = self.arrival_delay if target == PRESENCE_PRESENT else self.away_delay
        self._cancel_timer = async_call_later(
            self.hass, delay, self._async_confirm_pending
        )
        self.on_change()

    def _async_confirm_pending(self, _now) -> None:
        """Confirm the pending state after its debounce period."""
        if self.pending_state is None:
            return
        self.stable_state = self.pending_state
        self.pending_state = None
        self._cancel_timer = None
        self.on_change()

    def _cancel_pending(self) -> None:
        """Cancel a pending transition."""
        if self._cancel_timer is not None:
            self._cancel_timer()
        self._cancel_timer = None
        self.pending_state = None

    def shutdown(self) -> None:
        """Cancel pending callbacks."""
        self._cancel_pending()
