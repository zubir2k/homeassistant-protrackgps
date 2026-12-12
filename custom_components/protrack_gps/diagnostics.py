"""Diagnostics support for Protrack GPS."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .coordinator import ProtrackConfigEntry

TO_REDACT = {
    "account",
    "password",
    "password_hash",
    "access_token",
    "devices",
    "imei",
    "latitude",
    "longitude",
    "gps_fix_time",
    "platenumber",
    "simcard",
    "iccid",
    "driver",
    "geofencename",
    "geofenceid",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ProtrackConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry with sensitive fields redacted."""
    coordinator = entry.runtime_data
    trackers = {
        f"tracker_{idx}": async_redact_data(row, TO_REDACT)
        for idx, row in enumerate((coordinator.data or {}).values(), start=1)
    }
    return {
        "entry": {
            "entry_id": entry.entry_id,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": dict(entry.options),
        },
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "configured_device_count": len(coordinator.devices),
            "trackers": trackers,
        },
    }
