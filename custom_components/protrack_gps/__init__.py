"""The Protrack GPS integration."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    issue_registry as ir,
)

from .const import CONF_DEVICES, DOMAIN, PLATFORMS
from .coordinator import ProtrackConfigEntry, ProtrackCoordinator
from .services import async_setup_services, async_unload_services

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

__all__ = [
    "CONFIG_SCHEMA",
    "ProtrackConfigEntry",
    "ProtrackCoordinator",
    "async_remove_config_entry_device",
    "async_setup_entry",
    "async_unload_entry",
]


def _cleanup_stale_devices_and_repairs(
    hass: HomeAssistant, entry: ProtrackConfigEntry
) -> None:
    """Remove Device Registry entries and repairs for trackers no longer selected."""
    configured = set(entry.data.get(CONF_DEVICES, {}))
    dev_reg = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(dev_reg, entry.entry_id):
        prefix = f"{entry.entry_id}_"
        imeis = [
            ident[1].removeprefix(prefix)
            for ident in device.identifiers
            if ident[0] == DOMAIN and ident[1].startswith(prefix)
        ]
        if imeis and all(imei not in configured for imei in imeis):
            dev_reg.async_remove_device(device.id)
            for imei in imeis:
                ir.async_delete_issue(
                    hass, DOMAIN, f"tracker_expired_{entry.entry_id}_{imei}"
                )
                ir.async_delete_issue(
                    hass, DOMAIN, f"tracker_blocked_{entry.entry_id}_{imei}"
                )


async def async_setup_entry(hass: HomeAssistant, entry: ProtrackConfigEntry) -> bool:
    """Set up Protrack GPS from a config entry."""
    _cleanup_stale_devices_and_repairs(hass, entry)
    coordinator = ProtrackCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await async_setup_services(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: ProtrackConfigEntry
) -> None:
    """Reload entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ProtrackConfigEntry) -> bool:
    """Unload a Protrack GPS config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok and not hass.config_entries.async_loaded_entries(DOMAIN):
        await async_unload_services(hass)
    return unload_ok


async def async_remove_config_entry_device(
    hass: HomeAssistant,
    config_entry: ProtrackConfigEntry,
    device_entry: dr.DeviceEntry,
) -> bool:
    """Allow manual removal of devices that are no longer configured."""
    configured = set(config_entry.data.get(CONF_DEVICES, {}))
    prefix = f"{config_entry.entry_id}_"
    return not any(
        ident[0] == DOMAIN
        and ident[1].startswith(prefix)
        and ident[1].removeprefix(prefix) in configured
        for ident in device_entry.identifiers
    )
