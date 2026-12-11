"""Unit tests for the Protrack API client."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.protrack_gps.api import APIError, ProtrackClient, md5


def _mock_response(status: int, payload: dict | list | None) -> MagicMock:
    resp = MagicMock()
    resp.status = status
    resp.headers = {}
    resp.json = AsyncMock(return_value=payload)
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=resp)
    cm.__aexit__ = AsyncMock(return_value=False)
    return cm


def test_md5_lowercase() -> None:
    """Verify MD5 produces 32-character lowercase hex."""
    digest = md5("Abc@34590")
    assert len(digest) == 32
    assert digest == digest.lower()


async def test_authorize_and_devices() -> None:
    """Verify authorization caches token and fetches device list."""
    session = MagicMock()
    session.get = MagicMock(
        side_effect=[
            _mock_response(200, {"code": 0, "record": {"access_token": "tok123", "expires_in": 7200}}),
            _mock_response(
                200,
                {
                    "code": 0,
                    "record": [
                        {
                            "imei": "123456789012345",
                            "devicename": "My Car",
                            "devicetype": "VT05S",
                        }
                    ],
                },
            ),
        ]
    )

    client = ProtrackClient(session, "demo", md5("secret"))
    devices = await client.devices()

    assert client.token == "tok123"
    assert devices == {
        "123456789012345": {"name": "My Car", "model": "VT05S"}
    }


async def test_auth_error_flags() -> None:
    """Verify auth error codes set is_auth_error=True."""
    session = MagicMock()
    session.get = MagicMock(
        return_value=_mock_response(200, {"code": 20001, "message": "Account or password error"})
    )

    client = ProtrackClient(session, "demo", md5("wrong"))
    with pytest.raises(APIError) as exc_info:
        await client.authorize()

    assert exc_info.value.code == 20001
    assert exc_info.value.is_auth_error is True


async def test_rate_limit_10009_sets_cooldown() -> None:
    """Verify API error 10009 triggers rate-limit cooldown."""
    session = MagicMock()
    session.get = MagicMock(
        return_value=_mock_response(200, {"code": 10009, "message": "Request is too frequency"})
    )

    client = ProtrackClient(session, "demo", md5("secret"))
    client.token = "tok123"
    client.refresh_at = 10**12

    with pytest.raises(APIError) as exc_info:
        await client.track(["123456789012345"])
    assert exc_info.value.code == 10009
    assert client.rate_failures == 1

    with pytest.raises(APIError) as cooldown_exc:
        await client.track(["123456789012345"])
    assert "cooldown" in str(cooldown_exc.value)
