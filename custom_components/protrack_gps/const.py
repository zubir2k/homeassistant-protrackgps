"""Constants for the Protrack GPS integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "protrack_gps"
VERSION = "0.2.0"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.DEVICE_TRACKER,
    Platform.SENSOR,
]

CONF_ACCOUNT = "account"
CONF_PASSWORD_HASH = "password_hash"
CONF_DEVICES = "devices"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL = 120
MIN_SCAN_INTERVAL = 30
MAX_SCAN_INTERVAL = 3600

STATUS_NEVER_ONLINE = 1
STATUS_NORMAL = 2
STATUS_EXPIRED = 3
STATUS_OFFLINE = 4
STATUS_BLOCKED = 5

STATUS_MAP: dict[int, str] = {
    STATUS_NEVER_ONLINE: "never_online",
    STATUS_NORMAL: "normal",
    STATUS_EXPIRED: "expired",
    STATUS_OFFLINE: "offline",
    STATUS_BLOCKED: "blocked",
}
