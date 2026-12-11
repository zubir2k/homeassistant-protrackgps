"""Async client for the Protrack 365 Open API."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import logging
import time
from typing import Any

import aiohttp

BASE_URL = "https://api.protrack365.com/api/"
_LOGGER = logging.getLogger(__name__)

TOKEN_ERRORS = {10002, 10003, 10010, 10011, 10012}
AUTH_ERRORS = {10007, 10016, 20001}


class APIError(Exception):
    """Exception raised when a Protrack API request fails."""

    def __init__(self, code: int | str, *, retryable: bool = False) -> None:
        """Initialize the API error."""
        self.code = code
        self.retryable = retryable
        self.is_auth_error = code in AUTH_ERRORS
        super().__init__(f"Protrack API error {code}")


def md5(text: str) -> str:
    """Return the lowercase 32-character MD5 hex digest of text."""
    return hashlib.md5(text.encode("utf-8"), usedforsecurity=False).hexdigest()


class ProtrackClient:
    """Async client for Protrack Open API."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        account: str,
        password_hash: str,
    ) -> None:
        """Initialize the Protrack API client."""
        self.session = session
        self.account = account
        self.password_hash = password_hash
        self.token: str | None = None
        self.refresh_at: float = 0
        self.pause_until: float = 0
        self.rate_failures: int = 0
        self._auth_lock = asyncio.Lock()

    def _rate_limit(self, retry_after: str | None = None) -> None:
        """Apply exponential backoff cooldown on HTTP 429 or API code 10009."""
        self.rate_failures += 1
        delay = min(1800, 300 * 2 ** min(self.rate_failures - 1, 3))
        if retry_after:
            try:
                seconds = float(int(retry_after))
            except (ValueError, TypeError):
                try:
                    seconds = (
                        parsedate_to_datetime(retry_after) - datetime.now(timezone.utc)
                    ).total_seconds()
                except (ValueError, TypeError, OverflowError):
                    seconds = 0
            delay = max(delay, seconds)
        self.pause_until = max(self.pause_until, time.monotonic() + delay)

    async def _get_once(self, path: str, params: dict[str, Any]) -> Any:
        """Execute a single HTTP GET request against the Protrack API."""
        try:
            async with self.session.get(
                BASE_URL + path,
                params=params,
                timeout=aiohttp.ClientTimeout(total=30),
                allow_redirects=False,
            ) as response:
                if response.status == 429:
                    self._rate_limit(response.headers.get("Retry-After"))
                    raise APIError(f"{path}: HTTP 429 (rate limited)")
                if response.status != 200:
                    raise APIError(
                        f"{path}: HTTP {response.status}",
                        retryable=response.status in {408, 500, 502, 503, 504},
                    )
                try:
                    data = await response.json(content_type=None)
                except (ValueError, UnicodeError):
                    raise APIError(
                        f"{path}: invalid JSON response", retryable=True
                    ) from None
        except asyncio.TimeoutError:
            raise APIError(f"{path}: request timeout (30 s)", retryable=True) from None
        except (aiohttp.ClientConnectorCertificateError, aiohttp.ClientSSLError):
            raise APIError(f"{path}: TLS certificate or SSL failure") from None
        except aiohttp.ClientError as err:
            # Log only the exception class, never URL, credentials, or GPS data.
            raise APIError(f"{path}: {type(err).__name__}", retryable=True) from None

        if not isinstance(data, dict):
            raise APIError(f"{path}: invalid response structure", retryable=True)

        code = data.get("code")
        if (
            isinstance(code, str)
            and code.isascii()
            and code.isdecimal()
            and len(code) <= 8
        ):
            code = int(code)

        if code == 10009:
            self._rate_limit()
            raise APIError(10009)
        if code != 0:
            raise APIError(
                code if isinstance(code, int) else "unknown",
                retryable=code == 10000,
            )
        return data.get("record")

    async def _get(self, path: str, params: dict[str, Any]) -> Any:
        """Execute a GET request with rate-limit guard and single transient retry."""
        remaining = self.pause_until - time.monotonic()
        if remaining > 0:
            raise APIError(f"rate limit cooldown ({int(remaining) + 1} s remaining)")
        try:
            record = await self._get_once(path, params)
        except APIError as err:
            # A failed authorization may already have invalidated the old token.
            # Avoid immediate repeated token creation; retry read-only requests once.
            if not err.retryable or path == "authorization":
                raise
            _LOGGER.debug("Protrack read failed (%s); retrying in 5 s", err)
            await asyncio.sleep(5)
            record = await self._get_once(path, params)
        self.rate_failures = 0
        return record

    async def authorize(self, *, force: bool = False) -> None:
        """Fetch and cache a Protrack API access token."""
        async with self._auth_lock:
            if not force and self.token and time.monotonic() < self.refresh_at:
                return
            stamp = str(int(time.time()))
            record = await self._get(
                "authorization",
                {
                    "account": self.account,
                    "time": stamp,
                    "signature": md5(self.password_hash + stamp),
                },
            )
            if not isinstance(record, dict) or not record.get("access_token"):
                raise APIError("missing access token")
            self.token = record["access_token"]
            try:
                expires = int(record.get("expires_in", 7200))
            except (ValueError, TypeError, OverflowError):
                expires = 7200
            self.refresh_at = time.monotonic() + max(1, min(5400, expires - 60))

    async def request(self, path: str, **params: Any) -> Any:
        """Make an authenticated API request, refreshing token if needed."""
        if not self.token or time.monotonic() >= self.refresh_at:
            await self.authorize()
        try:
            return await self._get(path, {**params, "access_token": self.token})
        except APIError as err:
            if err.code not in TOKEN_ERRORS:
                raise
            await self.authorize(force=True)
            return await self._get(path, {**params, "access_token": self.token})

    async def devices(self) -> dict[str, dict[str, str]]:
        """Fetch the list of GPS trackers registered to the account."""
        rows = await self.request("device/list")
        if not isinstance(rows, list):
            raise APIError("invalid device list")
        return {
            str(row["imei"]): {
                "name": row.get("devicename") or "GPS tracker",
                "model": row.get("devicetype") or "GPS tracker",
            }
            for row in rows
            if isinstance(row, dict) and row.get("imei")
        }

    async def track(self, ids: list[str]) -> dict[str, dict[str, Any]]:
        """Fetch the latest tracking telemetry for up to 100 IMEIs per batch."""
        result: dict[str, dict[str, Any]] = {}
        for start in range(0, len(ids), 100):
            rows = await self.request("track", imeis=",".join(ids[start : start + 100]))
            if not isinstance(rows, list):
                raise APIError("invalid tracking data")
            result.update(
                {
                    str(row["imei"]): row
                    for row in rows
                    if isinstance(row, dict) and row.get("imei")
                }
            )
        return result


Client = ProtrackClient
