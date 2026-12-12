"""Constants for the Protrack GPS integration."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.const import Platform

DOMAIN = "protrack_gps"
VERSION = "0.3.0"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DEVICE_TRACKER,
    Platform.EVENT,
    Platform.LOCK,
    Platform.SENSOR,
]

CONF_ACCOUNT = "account"
CONF_PASSWORD_HASH = "password_hash"
CONF_DEVICES = "devices"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL = 120
UPDATE_INTERVAL = timedelta(seconds=DEFAULT_SCAN_INTERVAL)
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

CMD_STOP_ENGINE = "RELAY,1"
CMD_RESTORE_ENGINE = "RELAY,0"
CMD_RESET = "RESET"
CMD_LOCK_DOOR = "LOCKDOOR"
CMD_UNLOCK_DOOR = "UNLOCKDOOR"
CMD_SET_MILEAGE = "SET_MILEAGE"

SUPPORTED_COMMANDS = (
    CMD_STOP_ENGINE,
    CMD_RESTORE_ENGINE,
    CMD_RESET,
    CMD_LOCK_DOOR,
    CMD_UNLOCK_DOOR,
    CMD_SET_MILEAGE,
)

ALARM_TYPES: dict[int, str] = {
    1: "sos",
    2: "low_battery",
    3: "power_disconnect",
    4: "vibration",
    5: "geofence_in",
    6: "geofence_out",
    7: "speeding",
    8: "car_move",
    9: "engine_on",
    10: "engine_off",
    11: "tire_temperature",
    12: "tire_leak_pressure",
    13: "tire_low_pressure",
    14: "tire_high_pressure",
    15: "gps_dead_zone_in",
    16: "gps_dead_zone_out",
    17: "obd_dtc",
    18: "disassemble",
    19: "power_off",
    20: "collision",
    21: "drop",
    22: "route",
    23: "rapid_acceleration",
    24: "rapid_deceleration",
    25: "sharp_turn",
    26: "door_open",
    27: "door_close",
    28: "offline",
    29: "engine_idle",
    30: "parking",
    31: "oil_leak",
    32: "oil_theft",
    33: "jamming",
    34: "restricted_driving",
    35: "low_temperature",
    36: "high_temperature",
    37: "dump_switch_on",
    38: "dump_switch_off",
    39: "arm",
    40: "rollover",
    41: "fatigue_driving",
    42: "lack_break_fatigue_driving",
    43: "low_oil",
    44: "low_external_battery",
    45: "gps_interference_detected",
    46: "gps_interference_ended",
    47: "lte_interference_detected",
    48: "lte_interference_ended",
    49: "installation",
    50: "low_humidity",
    51: "high_humidity",
}
