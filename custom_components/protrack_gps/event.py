"""Event platform for Protrack GPS alarms."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import ProtrackConfigEntry, ProtrackCoordinator
from .const import ALARM_TYPES
from .entity import ProtrackEntity, timestamp

EVENT_TYPES = [*ALARM_TYPES.values(), "unknown"]
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ProtrackConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Protrack GPS alarm event entities."""
    coordinator = entry.runtime_data
    async_add_entities(
        ProtrackAlarmEvent(coordinator, entry, imei) for imei in coordinator.devices
    )


class ProtrackAlarmEvent(ProtrackEntity, EventEntity):
    """Event entity firing on Protrack GPS device alarms."""

    _attr_event_types = EVENT_TYPES

    def __init__(
        self,
        coordinator: ProtrackCoordinator,
        entry: ProtrackConfigEntry,
        imei: str,
    ) -> None:
        """Initialize the alarm event entity."""
        super().__init__(coordinator, entry, imei, "alarm", "alarm")

    @callback
    def _handle_coordinator_update(self) -> None:
        """Trigger HA events for any new alarms returned for this tracker."""
        for alarm in self.coordinator.latest_alarms.get(self.imei, []):
            raw_type = alarm.get("alarmtype")
            try:
                alarm_code = int(raw_type)
            except (ValueError, TypeError):
                alarm_code = -1
            event_type = ALARM_TYPES.get(alarm_code, "unknown")
            fix = timestamp(alarm.get("gpstime"))
            attrs: dict[str, Any] = {
                "alarm_code": alarm_code,
                "speed": alarm.get("speed"),
                "course": alarm.get("course"),
                "gps_fix_time": fix.isoformat() if fix else None,
            }
            if alarm.get("geofencename"):
                attrs["geofence_name"] = alarm["geofencename"]
            self._trigger_event(event_type, attrs)
        super()._handle_coordinator_update()
