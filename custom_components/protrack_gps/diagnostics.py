"""Diagnostics support for Protrack GPS."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .coordinator import ProtrackConfigEntry

TO_REDACT = {
    "account",
    "username",
    "password",
    "password_hash",
    "access_token",
    "devices",
    "imei",
    "name",
    "devicename",
    "phone",
    "mobile",
    "email",
    "latitude",
    "longitude",
    "lat",
    "lon",
    "lng",
    "gps_fix_time",
    "platenumber",
    "simcard",
    "iccid",
    "driver",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ProtrackConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry with PII and raw IMEIs redacted."""
    coordinator = entry.runtime_data
    raw_rows = coordinator.data or {}
    # Anonymize top-level IMEI dict keys so raw 15-digit IMEIs are never exported
    anonymized_trackers = {
        f"tracker_{idx}": async_redact_data(row, TO_REDACT)
        for idx, (_imei, row) in enumerate(raw_rows.items(), start=1)
    }

    return {
        "entry": {
            "entry_id": entry.entry_id,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "configured_device_count": len(coordinator.devices),
            "trackers": anonymized_trackers,
        },
    }
