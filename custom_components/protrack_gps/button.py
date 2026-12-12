"""Button platform for Protrack GPS."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import ProtrackConfigEntry, ProtrackCoordinator
from .api import APIError
from .const import CMD_RESET
from .entity import ProtrackEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ProtrackConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Protrack GPS button entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        ProtrackResetButton(coordinator, entry, imei) for imei in coordinator.devices
    )


class ProtrackResetButton(ProtrackEntity, ButtonEntity):
    """Button to reboot/reset a Protrack GPS tracker."""

    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: ProtrackCoordinator,
        entry: ProtrackConfigEntry,
        imei: str,
    ) -> None:
        """Initialize the reset button."""
        super().__init__(coordinator, entry, imei, "reset", "reset")

    async def async_press(self) -> None:
        """Send RESET command to the tracker."""
        try:
            await self.coordinator.client.send_command(self.imei, CMD_RESET)
        except APIError as err:
            raise HomeAssistantError(str(err)) from err
