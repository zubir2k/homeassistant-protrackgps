"""The Protrack GPS integration."""

from __future__ import annotations

from datetime import timedelta
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import issue_registry as ir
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
    STATUS_BLOCKED,
    STATUS_EXPIRED,
)
from .services import async_setup_services, async_unload_services

_LOGGER = logging.getLogger(__name__)

type ProtrackConfigEntry = ConfigEntry[ProtrackCoordinator]


class ProtrackCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Coordinator for polling Protrack GPS tracking data and alarms."""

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
        self._last_alarm_ts: int | None = None
        self.latest_alarms: dict[str, list[dict[str, Any]]] = {}

    def _sync_device_repairs(self, data: dict[str, dict[str, Any]]) -> None:
        """Create or clear Repairs issues for expired or blocked trackers."""
        for imei, info in self.devices.items():
            row = data.get(imei, {})
            status = row.get("datastatus")
            issue_id = f"device_status_{self.config_entry.entry_id}_{imei}"
            if status in (STATUS_EXPIRED, STATUS_BLOCKED):
                key = "device_expired" if status == STATUS_EXPIRED else "device_blocked"
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    issue_id,
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key=key,
                    translation_placeholders={
                        "name": info["name"],
                        "imei_tail": imei[-4:],
                    },
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    async def _poll_alarms(self) -> dict[str, list[dict[str, Any]]]:
        """Poll new alarm events since the previous refresh."""
        now = int(time.time())
        if self._last_alarm_ts is None:
            self._last_alarm_ts = now
            return {}

        begin = self._last_alarm_ts + 1
        if begin > now:
            return {}

        alarms_by_imei: dict[str, list[dict[str, Any]]] = {}
        max_seen = self._last_alarm_ts
        for imei in self.devices:
            try:
                rows = await self.client.alarms(imei, begin, now)
            except APIError as err:
                if err.is_auth_error:
                    raise ConfigEntryAuthFailed(str(err)) from err
                _LOGGER.debug("Skipping alarm poll for …%s: %s", imei[-4:], err)
                continue
            if rows:
                rows.sort(key=lambda r: int(r.get("gpstime") or r.get("systemtime") or 0))
                alarms_by_imei[imei] = rows
                for row in rows:
                    ts = int(row.get("systemtime") or row.get("gpstime") or 0)
                    if ts > max_seen:
                        max_seen = ts
        self._last_alarm_ts = max(max_seen, now)
        return alarms_by_imei

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        """Fetch latest telemetry and alarms for configured trackers."""
        if not self.devices:
            return {}
        try:
            data = await self.client.track(list(self.devices))
        except APIError as err:
            if err.is_auth_error:
                raise ConfigEntryAuthFailed(str(err)) from err
            raise UpdateFailed(str(err)) from None

        self._sync_device_repairs(data)
        self.latest_alarms = await self._poll_alarms()
        return data


async def async_setup_entry(hass: HomeAssistant, entry: ProtrackConfigEntry) -> bool:
    """Set up Protrack GPS from a config entry."""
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
