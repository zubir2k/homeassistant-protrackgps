"""Service actions for Protrack GPS."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr

from .api import APIError
from .const import CMD_SET_MILEAGE, DOMAIN, SUPPORTED_COMMANDS

if TYPE_CHECKING:
    from . import ProtrackCoordinator

SERVICE_SEND_COMMAND = "send_command"
ATTR_DEVICE_ID = "device_id"
ATTR_COMMAND = "command"
ATTR_MILEAGE = "mileage"

SERVICE_SEND_COMMAND_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): str,
        vol.Required(ATTR_COMMAND): vol.In(SUPPORTED_COMMANDS),
        vol.Optional(ATTR_MILEAGE): vol.Coerce(int),
    }
)


def _resolve_coordinator_and_imei(
    hass: HomeAssistant, device_id: str
) -> tuple[ProtrackCoordinator, str]:
    """Resolve the ProtrackCoordinator and IMEI from a Home Assistant device ID."""
    dev_reg = dr.async_get(hass)
    device = dev_reg.async_get(device_id)
    if device is None:
        raise HomeAssistantError(f"Unknown device_id: {device_id}")

    for entry_id in device.config_entries:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN or not hasattr(entry, "runtime_data"):
            continue
        coordinator: ProtrackCoordinator = entry.runtime_data
        for dom, ident in device.identifiers:
            if dom == DOMAIN and ident.startswith(f"{entry.entry_id}_"):
                imei = ident.removeprefix(f"{entry.entry_id}_")
                if imei in coordinator.devices:
                    return coordinator, imei

    raise HomeAssistantError("Device does not belong to a loaded Protrack GPS entry")


async def async_setup_services(hass: HomeAssistant) -> None:
    """Register Protrack GPS service actions."""
    if hass.services.has_service(DOMAIN, SERVICE_SEND_COMMAND):
        return

    async def handle_send_command(call: ServiceCall) -> ServiceResponse:
        """Handle the protrack_gps.send_command service call."""
        device_id: str = call.data[ATTR_DEVICE_ID]
        command: str = call.data[ATTR_COMMAND]
        param_data: dict[str, Any] | None = None

        if command == CMD_SET_MILEAGE:
            if ATTR_MILEAGE not in call.data:
                raise HomeAssistantError("mileage is required when command is SET_MILEAGE")
            param_data = {"mileage": str(call.data[ATTR_MILEAGE])}

        coordinator, imei = _resolve_coordinator_and_imei(hass, device_id)
        try:
            result = await coordinator.client.send_and_wait_command(
                imei, command, param_data
            )
        except APIError as err:
            raise HomeAssistantError(str(err)) from err

        await coordinator.async_request_refresh()
        return result

    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_COMMAND,
        handle_send_command,
        schema=SERVICE_SEND_COMMAND_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )


async def async_unload_services(hass: HomeAssistant) -> None:
    """Unregister Protrack GPS service actions."""
    hass.services.async_remove(DOMAIN, SERVICE_SEND_COMMAND)
