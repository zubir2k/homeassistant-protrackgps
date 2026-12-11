"""Constants for the Protrack GPS integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.const import Platform

DOMAIN = "protrack_gps"
VERSION = "0.2.1"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.DEVICE_TRACKER,
    Platform.SENSOR,
]

CONF_ACCOUNT = "account"
CONF_PASSWORD_HASH = "password_hash"
CONF_DEVICES = "devices"

UPDATE_INTERVAL = timedelta(seconds=120)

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
