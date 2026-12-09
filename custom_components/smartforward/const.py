"""Constants for Smart Forward."""

from datetime import timedelta

DOMAIN = "smartforward"

CONF_TRACKER = "tracker_entity"
CONF_TARGET = "target_entity"
CONF_IPHONE_ENABLED = "iphone_enabled"
CONF_IPHONE_WEBHOOK_ID = "iphone_webhook_id"
CONF_ANDROID_ENABLED = "android_enabled"
CONF_ANDROID_WEBHOOK_ID = "android_webhook_id"

OPT_ARRIVAL_DELAY = "arrival_delay"
OPT_AWAY_DELAY = "away_delay"
OPT_STARTUP_GRACE = "startup_grace"
OPT_RECONCILE_INTERVAL = "reconcile_interval"
OPT_MAX_ATTEMPTS = "max_attempts"
OPT_VPN_IP = "vpn_ip"
OPT_VPN_POLL_INTERVAL = "vpn_poll_interval"
OPT_VPN_FAILURE_THRESHOLD = "vpn_failure_threshold"
OPT_MODE = "mode"

DEFAULT_ARRIVAL_DELAY = 5
DEFAULT_AWAY_DELAY = 120
DEFAULT_STARTUP_GRACE = 60
DEFAULT_RECONCILE_INTERVAL = 900
DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_VPN_POLL_INTERVAL = 30
DEFAULT_VPN_FAILURE_THRESHOLD = 3
DEFAULT_MODE = "auto"

MODE_AUTO = "auto"
MODE_FORCE_ON = "force_on"
MODE_FORCE_OFF = "force_off"
MODES = (MODE_AUTO, MODE_FORCE_ON, MODE_FORCE_OFF)

PRESENCE_PRESENT = "present"
PRESENCE_AWAY = "away"
PRESENCE_UNCERTAIN = "uncertain"

DECISION_ON = "on"
DECISION_OFF = "off"
DECISION_KEEP = "keep"

RETRY_DELAYS = (5, 15)
VERIFY_DELAY = timedelta(seconds=1)
