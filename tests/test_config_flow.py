"""Tests for Protrack GPS config, reauth, and options flows."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.protrack_gps.api import APIError, md5
from custom_components.protrack_gps.const import (
    CONF_ACCOUNT,
    CONF_DEVICES,
    CONF_PASSWORD_HASH,
    DOMAIN,
)

from .conftest import SAMPLE_IMEI_1, SAMPLE_IMEI_2


async def test_user_flow_success(hass, sample_devices) -> None:
    """Test two-step user config flow creates config entry."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    with patch("custom_components.protrack_gps.config_flow.ProtrackClient") as mock_cls:
        mock_cls.return_value.devices = AsyncMock(return_value=sample_devices)
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "DemoUser", CONF_PASSWORD: "secret"},
        )

    assert result2["type"] is FlowResultType.FORM
    assert result2["step_id"] == "select"

    # Empty selection shows error
    result_empty = await hass.config_entries.flow.async_configure(
        result2["flow_id"],
        {CONF_DEVICES: []},
    )
    assert result_empty["type"] is FlowResultType.FORM
    assert result_empty["errors"] == {"base": "select_devices"}

    with patch("custom_components.protrack_gps.async_setup_entry", return_value=True):
        result3 = await hass.config_entries.flow.async_configure(
            result2["flow_id"],
            {CONF_DEVICES: [SAMPLE_IMEI_1]},
        )

    assert result3["type"] is FlowResultType.CREATE_ENTRY
    assert result3["title"] == "Protrack GPS (DemoUser)"
    assert result3["data"] == {
        CONF_ACCOUNT: "DemoUser",
        CONF_PASSWORD_HASH: md5("secret"),
        CONF_DEVICES: {SAMPLE_IMEI_1: sample_devices[SAMPLE_IMEI_1]},
    }


@pytest.mark.parametrize(
    ("exc", "expected_error"),
    [
        (APIError(20001), "invalid_auth"),
        (APIError(10007), "permission_denied"),
        (APIError(10016), "account_blocked"),
        (APIError("timeout"), "cannot_connect"),
        (RuntimeError("unexpected"), "unknown"),
    ],
)
async def test_user_flow_errors(hass, exc, expected_error) -> None:
    """Test error mapping on initial credentials step."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    with patch("custom_components.protrack_gps.config_flow.ProtrackClient") as mock_cls:
        mock_cls.return_value.devices = AsyncMock(side_effect=exc)
        result2 = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "demo", CONF_PASSWORD: "bad"},
        )
    assert result2["type"] is FlowResultType.FORM
    assert result2["errors"] == {"base": expected_error}


async def test_user_flow_no_devices_and_duplicate_abort(hass, sample_devices) -> None:
    """Test aborting when account has no devices or is already configured."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    with patch("custom_components.protrack_gps.config_flow.ProtrackClient") as mock_cls:
        mock_cls.return_value.devices = AsyncMock(return_value={})
        res_empty = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_USERNAME: "emptyuser", CONF_PASSWORD: "secret"},
        )
    assert res_empty["type"] is FlowResultType.ABORT
    assert res_empty["reason"] == "no_devices"

    existing = MockConfigEntry(
        domain=DOMAIN,
        unique_id="demouser",
        data={
            CONF_ACCOUNT: "DemoUser",
            CONF_PASSWORD_HASH: md5("secret"),
            CONF_DEVICES: {SAMPLE_IMEI_1: sample_devices[SAMPLE_IMEI_1]},
        },
    )
    existing.add_to_hass(hass)

    result_dup = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    res_dup2 = await hass.config_entries.flow.async_configure(
        result_dup["flow_id"],
        {CONF_USERNAME: "DEMOUSER", CONF_PASSWORD: "secret"},
    )
    assert res_dup2["type"] is FlowResultType.ABORT
    assert res_dup2["reason"] == "already_configured"


async def test_reauth_flow(hass, sample_devices) -> None:
    """Test reauthentication flow updates password hash and reloads."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="demouser",
        data={
            CONF_ACCOUNT: "DemoUser",
            CONF_PASSWORD_HASH: md5("oldpass"),
            CONF_DEVICES: {SAMPLE_IMEI_1: sample_devices[SAMPLE_IMEI_1]},
        },
    )
    entry.add_to_hass(hass)

    result = await entry.start_reauth_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"

    # Bad password shows error
    with patch("custom_components.protrack_gps.config_flow.ProtrackClient") as mock_cls:
        mock_cls.return_value.devices = AsyncMock(side_effect=APIError(20001))
        res_err = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PASSWORD: "wrong"}
        )
    assert res_err["type"] is FlowResultType.FORM
    assert res_err["errors"] == {"base": "invalid_auth"}

    # Good password updates and aborts with reauth_successful
    with (
        patch("custom_components.protrack_gps.config_flow.ProtrackClient") as mock_cls,
        patch("custom_components.protrack_gps.async_setup_entry", return_value=True),
    ):
        mock_cls.return_value.devices = AsyncMock(return_value=sample_devices)
        res_ok = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_PASSWORD: "newpass"}
        )
    assert res_ok["type"] is FlowResultType.ABORT
    assert res_ok["reason"] == "reauth_successful"
    assert entry.data[CONF_PASSWORD_HASH] == md5("newpass")


async def test_options_flow_manages_devices_and_scan_interval(
    hass, sample_devices
) -> None:
    """Options flow exposes device selection and scan_interval and updates entry."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="demouser",
        data={
            CONF_ACCOUNT: "DemoUser",
            CONF_PASSWORD_HASH: md5("secret"),
            CONF_DEVICES: {SAMPLE_IMEI_1: sample_devices[SAMPLE_IMEI_1]},
        },
    )
    entry.add_to_hass(hass)

    with patch("custom_components.protrack_gps.config_flow.ProtrackClient") as mock_cls:
        mock_cls.return_value.devices = AsyncMock(return_value=sample_devices)
        result = await hass.config_entries.options.async_init(entry.entry_id)

    assert result["type"] is FlowResultType.FORM
    assert "scan_interval" in result["data_schema"].schema

    with (
        patch("custom_components.protrack_gps.config_flow.ProtrackClient") as mock_cls,
        patch("custom_components.protrack_gps.async_setup_entry", return_value=True),
    ):
        mock_cls.return_value.devices = AsyncMock(return_value=sample_devices)
        result2 = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {CONF_DEVICES: [SAMPLE_IMEI_1, SAMPLE_IMEI_2], "scan_interval": 60},
        )

    assert result2["type"] is FlowResultType.CREATE_ENTRY
    assert result2["data"] == {"scan_interval": 60}
    assert set(entry.data[CONF_DEVICES]) == {SAMPLE_IMEI_1, SAMPLE_IMEI_2}
