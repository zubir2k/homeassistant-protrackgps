"""DataUpdateCoordinator for Protrack GPS."""

from __future__ import annotations

import logging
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
    DOMAIN,
    STATUS_BLOCKED,
    STATUS_EXPIRED,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

type ProtrackConfigEntry = ConfigEntry[ProtrackCoordinator]


class ProtrackCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Coordinator for polling Protrack GPS tracking data."""

    config_entry: ProtrackConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ProtrackConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
            config_entry=entry,
        )
        self.client = ProtrackClient(
            async_get_clientsession(hass),
            entry.data[CONF_ACCOUNT],
            entry.data[CONF_PASSWORD_HASH],
        )
        self.devices: dict[str, dict[str, str]] = entry.data[CONF_DEVICES]

    def _sync_tracker_repairs(self, data: dict[str, dict[str, Any]]) -> None:
        """Create or clear Integration Health repairs for expired or blocked trackers."""
        for imei, info in self.devices.items():
            row = data.get(imei, {})
            raw_status = row.get("datastatus")
            try:
                status = int(float(raw_status)) if raw_status is not None else None
            except (TypeError, ValueError):
                status = None

            expired_id = f"tracker_expired_{self.config_entry.entry_id}_{imei}"
            blocked_id = f"tracker_blocked_{self.config_entry.entry_id}_{imei}"
            placeholders = {
                "device": info.get("name") or "GPS tracker",
                "imei_last4": imei[-4:],
            }

            if status == STATUS_EXPIRED:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    expired_id,
                    is_fixable=False,
                    is_persistent=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="tracker_expired",
                    translation_placeholders=placeholders,
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, expired_id)

            if status == STATUS_BLOCKED:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    blocked_id,
                    is_fixable=False,
                    is_persistent=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="tracker_blocked",
                    translation_placeholders=placeholders,
                )
            else:
                ir.async_delete_issue(self.hass, DOMAIN, blocked_id)

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        """Fetch latest telemetry for configured trackers."""
        if not self.devices:
            return {}
        try:
            data = await self.client.track(list(self.devices))
        except APIError as err:
            if err.is_auth_error:
                raise ConfigEntryAuthFailed(str(err)) from err
            raise UpdateFailed(str(err)) from None

        self._sync_tracker_repairs(data)
        return data
