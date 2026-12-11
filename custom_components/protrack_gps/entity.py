"""Base entity and value helpers for Protrack GPS."""

from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ProtrackConfigEntry, ProtrackCoordinator

_MIN_EPOCH = 946684800  # 2000-01-01T00:00:00Z


def number(value: Any) -> float | None:
    """Convert a value to a finite float, or return None."""
    if value is None or isinstance(value, bool):
        return None
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (ValueError, TypeError, OverflowError):
        return None


def timestamp(value: Any) -> datetime | None:
    """Convert a Unix timestamp to a UTC datetime, or return None."""
    n = number(value)
    if n is None or n < _MIN_EPOCH:
        return None
    try:
        return datetime.fromtimestamp(n, timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None


class ProtrackEntity(CoordinatorEntity[ProtrackCoordinator]):
    """Base entity for Protrack GPS trackers."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ProtrackCoordinator,
        entry: ProtrackConfigEntry,
        imei: str,
        key: str,
        translation_key: str,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator, context=imei)
        self.imei = imei
        self._attr_unique_id = f"{entry.entry_id}_{imei}_{key}"
        self._attr_translation_key = translation_key
        device = coordinator.devices[imei]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_{imei}")},
            name=device["name"],
            manufacturer="Protrack",
            model=device["model"],
        )

    @property
    def row(self) -> dict[str, Any]:
        """Return the latest telemetry dictionary for this tracker."""
        return (self.coordinator.data or {}).get(self.imei, {})

    @property
    def available(self) -> bool:
        """Return True if coordinator is healthy and tracker data is present."""
        return super().available and bool(self.row)
