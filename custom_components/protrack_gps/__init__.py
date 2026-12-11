"""The Protrack GPS integration."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import APIError, ProtrackClient
from .const import (
    CONF_ACCOUNT,
    CONF_DEVICES,
    CONF_PASSWORD_HASH,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    PLATFORMS,
)

_LOGGER = logging.getLogger(__name__)

type ProtrackConfigEntry = ConfigEntry[ProtrackCoordinator]


class ProtrackCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Coordinator for polling Protrack GPS tracking data."""

    config_entry: ProtrackConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ProtrackConfigEntry) -> None:
        """Initialize the coordinator."""
        scan_interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
            config_entry=entry,
        )
        self.client = ProtrackClient(
            async_get_clientsession(hass),
            entry.data[CONF_ACCOUNT],
            entry.data[CONF_PASSWORD_HASH],
        )
        self.devices: dict[str, dict[str, str]] = entry.data[CONF_DEVICES]

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        """Fetch latest telemetry for configured trackers."""
        if not self.devices:
            return {}
        try:
            return await self.client.track(list(self.devices))
        except APIError as err:
            if err.is_auth_error:
                raise ConfigEntryAuthFailed(str(err)) from err
            raise UpdateFailed(str(err)) from None


async def async_setup_entry(hass: HomeAssistant, entry: ProtrackConfigEntry) -> bool:
    """Set up Protrack GPS from a config entry."""
    coordinator = ProtrackCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: ProtrackConfigEntry
) -> None:
    """Reload entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ProtrackConfigEntry) -> bool:
    """Unload a Protrack GPS config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
