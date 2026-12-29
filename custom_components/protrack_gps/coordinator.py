"""DataUpdateCoordinator for Protrack GPS."""

from __future__ import annotations

from datetime import timedelta
import inspect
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
    STATUS_BLOCKED,
    STATUS_EXPIRED,
)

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

    def _sync_repairs(self, data: dict[str, dict[str, Any]]) -> None:
        """Create or clear Repairs issues for expired or blocked trackers."""
        for imei, info in self.devices.items():
            row = data.get(imei, {})
            status = row.get("datastatus")
            expired_id = f"tracker_expired_{self.config_entry.entry_id}_{imei}"
            blocked_id = f"tracker_blocked_{self.config_entry.entry_id}_{imei}"

            if status == STATUS_EXPIRED:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    expired_id,
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="tracker_expired",
                    translation_placeholders={
                        "name": info["name"],
                        "imei_tail": imei[-4:],
                    },
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, expired_id)

            if status == STATUS_BLOCKED:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    blocked_id,
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="tracker_blocked",
                    translation_placeholders={
                        "name": info["name"],
                        "imei_tail": imei[-4:],
                    },
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, blocked_id)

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
                res = self.client.alarms(imei, begin, now)
                rows = await res if inspect.isawaitable(res) else []
            except APIError as err:
                if err.is_auth_error:
                    raise ConfigEntryAuthFailed(str(err)) from err
                _LOGGER.debug("Skipping alarm poll for …%s: %s", imei[-4:], err)
                continue
            if isinstance(rows, list) and rows:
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
        self.latest_alarms = {}
        if not self.devices:
            return {}
        try:
            data = await self.client.track(list(self.devices))
        except APIError as err:
            if err.is_auth_error:
                raise ConfigEntryAuthFailed(str(err)) from err
            raise UpdateFailed(str(err)) from None

        self._sync_repairs(data)
        self.latest_alarms = await self._poll_alarms()
        return data
