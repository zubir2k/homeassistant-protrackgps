"""Unit and integration tests for Protrack GPS entities and value parsing."""

from __future__ import annotations

from datetime import timezone
from unittest.mock import AsyncMock, patch

from homeassistant.components.sensor import SensorDeviceClass
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.protrack_gps.api import md5
from custom_components.protrack_gps.const import (
    CONF_ACCOUNT,
    CONF_DEVICES,
    CONF_PASSWORD_HASH,
    DOMAIN,
)
from custom_components.protrack_gps.entity import number, timestamp


def test_number_parsing() -> None:
    """Verify number helper rejects booleans, NaN, inf, and invalid strings."""
    assert number(12.5) == 12.5
    assert number("42") == 42.0
    assert number(0) == 0.0
    assert number(None) is None
    assert number(True) is None
    assert number(False) is None
    assert number("nan") is None
    assert number("inf") is None
    assert number("abc") is None


def test_timestamp_parsing() -> None:
    """Verify timestamp helper converts valid Unix epochs to UTC datetime."""
    dt = timestamp(1700000000)
    assert dt is not None
    assert dt.tzinfo == timezone.utc
    assert timestamp(0) is None
    assert timestamp(100) is None
    assert timestamp(None) is None


async def test_device_tracker_sensors_and_binary_sensors(
    hass, sample_devices, sample_track_data
) -> None:
    """Verify all entities instantiate cleanly and handle online/offline telemetry."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="demouser",
        data={
            CONF_ACCOUNT: "DemoUser",
            CONF_PASSWORD_HASH: md5("secret"),
            CONF_DEVICES: sample_devices,
        },
    )
    entry.add_to_hass(hass)

    with patch("custom_components.protrack_gps.coordinator.ProtrackClient") as mock_cls:
        mock_cls.return_value.track = AsyncMock(return_value=sample_track_data)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    # Online tracker (My Car)
    tracker = hass.states.get("device_tracker.my_car_location")
    assert tracker is not None
    assert tracker.attributes["latitude"] == 3.0091
    assert tracker.attributes["longitude"] == 101.7872
    assert tracker.attributes["course"] == 180
    assert tracker.attributes["gps_status"] == "normal"

    assert hass.states.get("sensor.my_car_gps_status").state == "normal"
    assert hass.states.get("sensor.my_car_speed").state == "62.5"
    assert hass.states.get("sensor.my_car_gps_battery").state == "95.0"
    assert hass.states.get("sensor.my_car_external_voltage").state == "13.8"
    assert hass.states.get("sensor.my_car_total_mileage").state == "125.4"
    assert hass.states.get("sensor.my_car_daily_mileage").state == "15.25"
    assert hass.states.get("sensor.my_car_temperature").state == "-4.5"

    fuel = hass.states.get("sensor.my_car_fuel")
    assert fuel is not None
    assert fuel.state == "42.3"
    assert fuel.attributes["device_class"] == SensorDeviceClass.VOLUME_STORAGE

    assert hass.states.get("binary_sensor.my_car_ignition").state == "on"
    assert hass.states.get("binary_sensor.my_car_gps_online").state == "on"
    assert hass.states.get("binary_sensor.my_car_door").state == "off"
    assert hass.states.get("binary_sensor.my_car_charging").state == "on"
    assert hass.states.get("binary_sensor.my_car_fuel_supply").state == "on"
    assert hass.states.get("binary_sensor.my_car_defence").state == "off"

    # Offline tracker (Delivery Van): retains last valid coordinates & mileage, suppresses live fields
    van_tracker = hass.states.get("device_tracker.delivery_van_location")
    assert van_tracker is not None
    assert van_tracker.attributes["latitude"] == 3.1390
    assert hass.states.get("sensor.delivery_van_gps_status").state == "offline"
    assert hass.states.get("sensor.delivery_van_total_mileage").state == "50.0"
    assert hass.states.get("sensor.delivery_van_speed").state == "unknown"
    assert hass.states.get("sensor.delivery_van_fuel").state == "unknown"
    assert hass.states.get("binary_sensor.delivery_van_gps_online").state == "off"
    assert hass.states.get("binary_sensor.delivery_van_ignition").state == "unknown"
