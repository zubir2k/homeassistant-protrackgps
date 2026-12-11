"""Tests for Protrack GPS setup, unload, repairs, stale devices, and diagnostics."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.protrack_gps import async_remove_config_entry_device
from custom_components.protrack_gps.api import APIError, md5
from custom_components.protrack_gps.const import (
    CONF_ACCOUNT,
    CONF_DEVICES,
    CONF_PASSWORD_HASH,
    DOMAIN,
    STATUS_BLOCKED,
    STATUS_EXPIRED,
    STATUS_NORMAL,
)
from custom_components.protrack_gps.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import SAMPLE_IMEI_1, SAMPLE_IMEI_2


async def test_setup_diagnostics_redaction_and_unload(
    hass, sample_devices, sample_track_data
) -> None:
    """Verify setup, zero PII/IMEI leakage in diagnostics, and clean unload."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Protrack GPS (secret_account)",
        unique_id="secret_account",
        data={
            CONF_ACCOUNT: "secret_account",
            CONF_PASSWORD_HASH: md5("super_secret"),
            CONF_DEVICES: sample_devices,
        },
    )
    entry.add_to_hass(hass)

    with patch("custom_components.protrack_gps.coordinator.ProtrackClient") as mock_cls:
        mock_cls.return_value.track = AsyncMock(return_value=sample_track_data)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED

    # Diagnostics must not expose raw IMEIs (even as dict keys), account, password hash, or coords
    diag = await async_get_config_entry_diagnostics(hass, entry)
    serialized = json.dumps(diag)
    assert SAMPLE_IMEI_1 not in serialized
    assert SAMPLE_IMEI_2 not in serialized
    assert "secret_account" not in serialized
    assert md5("super_secret") not in serialized
    assert "3.0091" not in serialized
    assert "101.7872" not in serialized
    assert "WXY1234" not in serialized
    assert "60190001111" not in serialized
    assert diag["coordinator"]["configured_device_count"] == 2
    assert list(diag["coordinator"]["trackers"]) == ["tracker_1", "tracker_2"]

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_auth_error_triggers_reauth_and_transient_error_triggers_retry(
    hass, sample_devices
) -> None:
    """Auth error enters SETUP_ERROR with reauth; transient error enters SETUP_RETRY."""
    entry_auth = MockConfigEntry(
        domain=DOMAIN,
        unique_id="authfail",
        data={
            CONF_ACCOUNT: "authfail",
            CONF_PASSWORD_HASH: md5("bad"),
            CONF_DEVICES: {SAMPLE_IMEI_1: sample_devices[SAMPLE_IMEI_1]},
        },
    )
    entry_auth.add_to_hass(hass)

    with patch("custom_components.protrack_gps.coordinator.ProtrackClient") as mock_cls:
        mock_cls.return_value.track = AsyncMock(side_effect=APIError(20001))
        assert not await hass.config_entries.async_setup(entry_auth.entry_id)
        await hass.async_block_till_done()
    assert entry_auth.state is ConfigEntryState.SETUP_ERROR

    entry_retry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="netfail",
        data={
            CONF_ACCOUNT: "netfail",
            CONF_PASSWORD_HASH: md5("ok"),
            CONF_DEVICES: {SAMPLE_IMEI_1: sample_devices[SAMPLE_IMEI_1]},
        },
    )
    entry_retry.add_to_hass(hass)

    with patch("custom_components.protrack_gps.coordinator.ProtrackClient") as mock_cls:
        mock_cls.return_value.track = AsyncMock(side_effect=APIError("timeout"))
        assert not await hass.config_entries.async_setup(entry_retry.entry_id)
        await hass.async_block_till_done()
    assert entry_retry.state is ConfigEntryState.SETUP_RETRY


async def test_tracker_health_repairs_and_stale_device_cleanup(
    hass, sample_devices, sample_track_data
) -> None:
    """Expired/blocked trackers create auto-clearing repairs; removed trackers are cleaned up."""
    data_issues = {
        SAMPLE_IMEI_1: {**sample_track_data[SAMPLE_IMEI_1], "datastatus": STATUS_EXPIRED},
        SAMPLE_IMEI_2: {**sample_track_data[SAMPLE_IMEI_2], "datastatus": STATUS_BLOCKED},
    }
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
        client = mock_cls.return_value
        client.track = AsyncMock(return_value=data_issues)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        issue_reg = ir.async_get(hass)
        expired_id = f"tracker_expired_{entry.entry_id}_{SAMPLE_IMEI_1}"
        blocked_id = f"tracker_blocked_{entry.entry_id}_{SAMPLE_IMEI_2}"
        assert issue_reg.async_get_issue(DOMAIN, expired_id) is not None
        assert issue_reg.async_get_issue(DOMAIN, blocked_id) is not None

        # Active device cannot be manually removed while configured
        dev_reg = dr.async_get(hass)
        devices_by_ident = {
            ident: d
            for d in dr.async_entries_for_config_entry(dev_reg, entry.entry_id)
            for ident in d.identifiers
        }
        dev1 = devices_by_ident.get((DOMAIN, f"{entry.entry_id}_{SAMPLE_IMEI_1}"))
        assert dev1 is not None
        assert await async_remove_config_entry_device(hass, entry, dev1) is False

        # Once status returns to normal, repairs auto-delete
        recovered = {
            SAMPLE_IMEI_1: {**sample_track_data[SAMPLE_IMEI_1], "datastatus": STATUS_NORMAL},
            SAMPLE_IMEI_2: {**sample_track_data[SAMPLE_IMEI_2], "datastatus": STATUS_NORMAL},
        }
        client.track = AsyncMock(return_value=recovered)
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert issue_reg.async_get_issue(DOMAIN, expired_id) is None
        assert issue_reg.async_get_issue(DOMAIN, blocked_id) is None

        # Unselecting tracker 2 cleans up its device on reload
        hass.config_entries.async_update_entry(
            entry,
            data={
                **entry.data,
                CONF_DEVICES: {SAMPLE_IMEI_1: sample_devices[SAMPLE_IMEI_1]},
            },
        )
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

        remaining_idents = {
            ident
            for d in dr.async_entries_for_config_entry(dev_reg, entry.entry_id)
            for ident in d.identifiers
        }
        assert (DOMAIN, f"{entry.entry_id}_{SAMPLE_IMEI_2}") not in remaining_idents
        assert (DOMAIN, f"{entry.entry_id}_{SAMPLE_IMEI_1}") in remaining_idents
