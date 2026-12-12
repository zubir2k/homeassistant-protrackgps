"""Lock platform for Protrack GPS door control."""

from __future__ import annotations

from typing import Any

from homeassistant.components.lock import LockEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import ProtrackConfigEntry, ProtrackCoordinator
from .api import APIError
from .const import CMD_LOCK_DOOR, CMD_UNLOCK_DOOR, STATUS_NORMAL
from .entity import ProtrackEntity, number

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ProtrackConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Protrack GPS door lock entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        ProtrackDoorLock(coordinator, entry, imei) for imei in coordinator.devices
    )


class ProtrackDoorLock(ProtrackEntity, LockEntity):
    """Door lock control for compatible Protrack GPS trackers."""

    def __init__(
        self,
        coordinator: ProtrackCoordinator,
        entry: ProtrackConfigEntry,
        imei: str,
    ) -> None:
        """Initialize the door lock entity."""
        super().__init__(coordinator, entry, imei, "door_lock", "door_lock")

    @property
    def is_locked(self) -> bool | None:
        """Return True if the door is closed/locked, False if open, None if unsupported."""
        if number(self.row.get("datastatus")) != STATUS_NORMAL:
            return None
        door = number(self.row.get("doorstatus"))
        if door == 0:
            return True
        if door == 1:
            return False
        return None

    async def async_lock(self, **kwargs: Any) -> None:
        """Send LOCKDOOR command to the tracker."""
        try:
            await self.coordinator.client.send_and_wait_command(
                self.imei, CMD_LOCK_DOOR
            )
        except APIError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()

    async def async_unlock(self, **kwargs: Any) -> None:
        """Send UNLOCKDOOR command to the tracker."""
        try:
            await self.coordinator.client.send_and_wait_command(
                self.imei, CMD_UNLOCK_DOOR
            )
        except APIError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
