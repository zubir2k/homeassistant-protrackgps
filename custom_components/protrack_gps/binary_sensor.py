"""Binary sensor platform for Protrack GPS."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import STATUS_MAP, STATUS_NORMAL
from .coordinator import ProtrackConfigEntry, ProtrackCoordinator
from .entity import ProtrackEntity, number

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class ProtrackBinarySensorDescription(BinarySensorEntityDescription):
    """Describes a Protrack GPS binary sensor entity."""


BINARY_SENSORS: tuple[ProtrackBinarySensorDescription, ...] = (
    ProtrackBinarySensorDescription(
        key="accstatus",
        translation_key="ignition",
    ),
    ProtrackBinarySensorDescription(
        key="online",
        translation_key="gps_online",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ProtrackBinarySensorDescription(
        key="doorstatus",
        translation_key="door",
        device_class=BinarySensorDeviceClass.DOOR,
    ),
    ProtrackBinarySensorDescription(
        key="chargestatus",
        translation_key="charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ProtrackBinarySensorDescription(
        key="oilpowerstatus",
        translation_key="fuel_supply",
        device_class=BinarySensorDeviceClass.POWER,
    ),
    ProtrackBinarySensorDescription(
        key="defencestatus",
        translation_key="defence",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ProtrackConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Protrack GPS binary sensor entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        ProtrackBinarySensor(coordinator, entry, imei, description)
        for imei in coordinator.devices
        for description in BINARY_SENSORS
    )


class ProtrackBinarySensor(ProtrackEntity, BinarySensorEntity):
    """Representation of a Protrack GPS binary sensor."""

    entity_description: ProtrackBinarySensorDescription

    def __init__(
        self,
        coordinator: ProtrackCoordinator,
        entry: ProtrackConfigEntry,
        imei: str,
        description: ProtrackBinarySensorDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(
            coordinator,
            entry,
            imei,
            description.key,
            description.translation_key or description.key,
        )
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return True if the binary sensor is on."""
        status = number(self.row.get("datastatus"))
        if self.entity_description.key == "online":
            if status is not None and int(status) in STATUS_MAP:
                return int(status) == STATUS_NORMAL
            return None
        if status != STATUS_NORMAL:
            return None
        value = number(self.row.get(self.entity_description.key))
        return bool(value) if value in (0, 1) else None
