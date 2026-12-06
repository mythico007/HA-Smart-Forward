"""Decision logic for Smart Forward."""

from .const import (
    DECISION_KEEP,
    DECISION_OFF,
    DECISION_ON,
    MODE_AUTO,
    MODE_FORCE_OFF,
    MODE_FORCE_ON,
    PRESENCE_AWAY,
    PRESENCE_PRESENT,
)


def decide(
    *,
    mode: str,
    automatic_enabled: bool,
    presence_state: str,
    startup_complete: bool,
    vpn_ip_configured: bool = False,
    vpn_ip_reachable: bool | None = None,
) -> tuple[bool | None, str]:
    """Return the desired switch state and a machine-readable reason."""
    if mode == MODE_FORCE_ON:
        return True, "forced_on"
    if mode == MODE_FORCE_OFF:
        return False, "forced_off"
    if mode != MODE_AUTO:
        return None, "invalid_mode"
    if not automatic_enabled:
        return None, "automatic_disabled"
    if not startup_complete:
        return None, "startup_grace"
    if vpn_ip_configured and vpn_ip_reachable is True:
        return True, "vpn_ip_reachable"
    if vpn_ip_configured and vpn_ip_reachable is False:
        return False, "vpn_ip_unreachable"
    if vpn_ip_configured:
        return None, "vpn_ip_uncertain"
    if presence_state == PRESENCE_AWAY:
        return True, "confirmed_away"
    if presence_state == PRESENCE_PRESENT:
        return False, "confirmed_present"
    return None, "presence_uncertain"


def decision_name(desired: bool | None) -> str:
    """Return the public decision state."""
    if desired is None:
        return DECISION_KEEP
    return DECISION_ON if desired else DECISION_OFF


def update_ip_reachability(
    current: bool | None,
    consecutive_failures: int,
    response_alive: bool,
    failure_threshold: int,
) -> tuple[bool | None, int]:
    """Debounce missed ICMP replies while accepting the first successful reply."""
    if response_alive:
        return True, 0

    consecutive_failures += 1
    if consecutive_failures >= failure_threshold:
        return False, consecutive_failures
    return current, consecutive_failures
