"""Sensor platform for Protrack GPS."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    PERCENTAGE,
    UnitOfElectricPotential,
    UnitOfLength,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import ProtrackConfigEntry, ProtrackCoordinator
from .const import STATUS_MAP, STATUS_NORMAL
from .entity import ProtrackEntity, number, timestamp

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class ProtrackSensorDescription(SensorEntityDescription):
    """Describes a Protrack GPS sensor entity."""

    live: bool = False


SENSORS: tuple[ProtrackSensorDescription, ...] = (
    ProtrackSensorDescription(
        key="datastatus",
        translation_key="datastatus",
        device_class=SensorDeviceClass.ENUM,
        options=list(STATUS_MAP.values()),
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ProtrackSensorDescription(
        key="speed",
        translation_key="speed",
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        device_class=SensorDeviceClass.SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        live=True,
    ),
    ProtrackSensorDescription(
        key="battery",
        translation_key="battery",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        live=True,
    ),
    ProtrackSensorDescription(
        key="externalpower",
        translation_key="externalpower",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        live=True,
    ),
    ProtrackSensorDescription(
        key="mileage",
        translation_key="mileage",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    ProtrackSensorDescription(
        key="todaymileage",
        translation_key="todaymileage",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL,
    ),
    ProtrackSensorDescription(
        key="acctime",
        translation_key="acctime",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        live=True,
    ),
    ProtrackSensorDescription(
        key="hearttime",
        translation_key="hearttime",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ProtrackSensorDescription(
        key="gpstime",
        translation_key="gpstime",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    ProtrackSensorDescription(
        key="temperature",
        translation_key="temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        live=True,
    ),
    ProtrackSensorDescription(
        key="fuel",
        translation_key="fuel",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.VOLUME_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        live=True,
    ),
    ProtrackSensorDescription(
        key="driver",
        translation_key="driver",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ProtrackConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Protrack GPS sensor entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        ProtrackSensor(coordinator, entry, imei, description)
        for imei in coordinator.devices
        for description in SENSORS
    )


class ProtrackSensor(ProtrackEntity, SensorEntity):
    """Representation of a Protrack GPS sensor."""

    entity_description: ProtrackSensorDescription

    def __init__(
        self,
        coordinator: ProtrackCoordinator,
        entry: ProtrackConfigEntry,
        imei: str,
        description: ProtrackSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(
            coordinator,
            entry,
            imei,
            description.key,
            description.translation_key or description.key,
        )
        self.entity_description = description

    @property
    def native_value(self) -> str | float | datetime | None:
        """Return the sensor value."""
        key = self.entity_description.key
        if (
            self.entity_description.live
            and number(self.row.get("datastatus")) != STATUS_NORMAL
        ):
            return None

        val: Any = self.row.get(key)
        if key == "datastatus":
            status = number(val)
            return STATUS_MAP.get(int(status)) if status is not None else None
        if key in ("gpstime", "hearttime"):
            return timestamp(val)
        if key == "temperature":
            return number(val[0]) if isinstance(val, list) and val else None
        if key == "driver":
            if isinstance(val, dict) and (val.get("name") or val.get("id")):
                return str(val.get("name") or val.get("id"))
            return None

        n = number(val)
        if n is None or n < 0:
            return None
        if key in ("mileage", "todaymileage"):
            return round(n / 1000, 3)
        return n
