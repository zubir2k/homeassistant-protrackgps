"""Shared fixtures for Protrack GPS tests."""

from __future__ import annotations

try:
    import pycares

    if hasattr(pycares, "_shutdown_manager"):
        pycares._shutdown_manager.start()
    else:
        pycares.Channel()
except Exception:  # noqa: BLE001
    pass

from typing import Any

import pytest

from custom_components.protrack_gps.const import (
    STATUS_NORMAL,
    STATUS_OFFLINE,
)

SAMPLE_IMEI_1 = "123456789012345"
SAMPLE_IMEI_2 = "987654321098765"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in the Home Assistant test harness."""
    yield


@pytest.fixture
def sample_devices() -> dict[str, dict[str, str]]:
    """Return a sample device mapping from Protrack device/list."""
    return {
        SAMPLE_IMEI_1: {"name": "My Car", "model": "VT05S"},
        SAMPLE_IMEI_2: {"name": "Delivery Van", "model": "GT06N"},
    }


@pytest.fixture
def sample_track_data() -> dict[str, dict[str, Any]]:
    """Return realistic telemetry for online and offline trackers."""
    return {
        SAMPLE_IMEI_1: {
            "imei": SAMPLE_IMEI_1,
            "datastatus": STATUS_NORMAL,
            "latitude": 3.0091,
            "longitude": 101.7872,
            "gpstime": 1733900000,
            "hearttime": 1733900060,
            "course": 180,
            "speed": 62.5,
            "battery": 95,
            "externalpower": 13.8,
            "mileage": 125400,
            "todaymileage": 15250,
            "temperature": [-4.5],
            "fuel": 42.3,
            "accstatus": 1,
            "doorstatus": 0,
            "chargestatus": 1,
            "oilpowerstatus": 1,
            "defencestatus": 0,
            "platenumber": "WXY1234",
            "simcard": "60190001111",
        },
        SAMPLE_IMEI_2: {
            "imei": SAMPLE_IMEI_2,
            "datastatus": STATUS_OFFLINE,
            "latitude": 3.1390,
            "longitude": 101.6869,
            "gpstime": 1733890000,
            "hearttime": 1733890030,
            "course": 45,
            "speed": 50,
            "battery": 80,
            "externalpower": 12.1,
            "mileage": 50000,
            "todaymileage": 0,
            "temperature": [28.0],
            "fuel": 20.0,
            "accstatus": 1,
            "doorstatus": 1,
            "chargestatus": 0,
            "oilpowerstatus": 1,
            "defencestatus": 1,
        },
    }
