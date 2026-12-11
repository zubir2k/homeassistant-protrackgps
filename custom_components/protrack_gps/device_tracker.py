"""Device tracker platform for Protrack GPS."""

from __future__ import annotations

from typing import Any

from homeassistant.components.device_tracker import SourceType, TrackerEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import STATUS_MAP
from .coordinator import ProtrackConfigEntry, ProtrackCoordinator
from .entity import ProtrackEntity, number, timestamp

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ProtrackConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Protrack GPS device tracker entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        ProtrackTracker(coordinator, entry, imei) for imei in coordinator.devices
    )


class ProtrackTracker(ProtrackEntity, TrackerEntity):
    """Representation of a Protrack GPS tracker."""

    _attr_source_type = SourceType.GPS
    _unrecorded_attributes = frozenset({"gps_fix_time"})

    def __init__(
        self,
        coordinator: ProtrackCoordinator,
        entry: ProtrackConfigEntry,
        imei: str,
    ) -> None:
        """Initialize the device tracker."""
        super().__init__(coordinator, entry, imei, "location", "location")

    @property
    def _coords(self) -> tuple[float | None, float | None]:
        """Return validated (latitude, longitude) or (None, None)."""
        lat = number(self.row.get("latitude"))
        lon = number(self.row.get("longitude"))
        if (
            lat is None
            or lon is None
            or not -90 <= lat <= 90
            or not -180 <= lon <= 180
            or (lat == 0 and lon == 0)
            or timestamp(self.row.get("gpstime")) is None
        ):
            return None, None
        return lat, lon

    @property
    def available(self) -> bool:
        """Return True when valid coordinates exist (retained when parked/offline)."""
        return super().available and self._coords[0] is not None

    @property
    def latitude(self) -> float | None:
        """Return latitude value of the device."""
        return self._coords[0]

    @property
    def longitude(self) -> float | None:
        """Return longitude value of the device."""
        return self._coords[1]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional tracker telemetry attributes."""
        fix = timestamp(self.row.get("gpstime"))
        attrs: dict[str, Any] = {
            "gps_fix_time": fix.isoformat() if fix else None,
        }
        course = number(self.row.get("course"))
        if course is not None and 0 <= course <= 360:
            attrs["course"] = int(course)
        status = number(self.row.get("datastatus"))
        if status is not None and int(status) in STATUS_MAP:
            attrs["gps_status"] = STATUS_MAP[int(status)]
        return attrs
