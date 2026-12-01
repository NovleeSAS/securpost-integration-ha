"""HTTP client for the Securpost integration API.

The rest of the integration depends on the `SecurpostApi` protocol and the
`models` dataclasses, never on this concrete class. That seam keeps the wire
format in one place: to switch to a generated client, implement `SecurpostApi`
and return the same models.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Protocol, final

import aiohttp
import httpx
from homeassistant.exceptions import OAuth2TokenRequestReauthError

from custom_components.securpost.const import API_BASE_URL

from .models import (
    Battery,
    Config,
    Device,
    DeviceContent,
    DeviceState,
    MailboxEvent,
    Trigger,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant.helpers.config_entry_oauth2_flow import OAuth2Session

HTTP_UNAUTHORIZED = 401


class SecurpostApiError(Exception):
    """Generic error from the Securpost API."""


class SecurpostAuthError(SecurpostApiError):
    """The access token was rejected; re-authentication is required."""


class SecurpostApi(Protocol):
    """The API surface the integration depends on."""

    async def get_config(self) -> Config:
        """Return server-advertised polling capabilities."""
        ...

    async def list_devices(self) -> list[Device]:
        """Return the current snapshot of every visible device."""
        ...

    async def aclose(self) -> None:
        """Release any held network resources."""
        ...


@final
class SecurpostApiClient:
    """Talks to `/integrations/v1/*` over HTTPS, injecting the OAuth token per call."""

    def __init__(self, oauth_session: OAuth2Session) -> None:
        """Bind the OAuth2 session and open a shared httpx pool."""
        self._oauth = oauth_session
        self._httpx: httpx.AsyncClient = httpx.AsyncClient(base_url=API_BASE_URL)

    async def get_config(self) -> Config:
        """Return server-advertised polling capabilities."""
        raw = await self._get("/integrations/v1/config")
        try:
            return Config(poll_interval_seconds=int(raw["pollIntervalSeconds"]))
        except (KeyError, TypeError, ValueError) as err:
            msg = f"Malformed config payload: {err}"
            raise SecurpostApiError(msg) from err

    async def list_devices(self) -> list[Device]:
        """Return the current snapshot of every visible device."""
        raw = await self._get("/integrations/v1/devices")
        try:
            return [_parse_device(item) for item in raw]
        except (KeyError, TypeError, ValueError) as err:
            msg = f"Malformed devices payload: {err}"
            raise SecurpostApiError(msg) from err

    async def aclose(self) -> None:
        """Close the underlying httpx connection pool."""
        await self._httpx.aclose()

    async def _get(self, path: str) -> Any:  # noqa: ANN401  # decoded JSON is untyped
        try:
            await self._oauth.async_ensure_token_valid()
        except OAuth2TokenRequestReauthError as err:
            msg = "Refresh token rejected"
            raise SecurpostAuthError(msg) from err
        except aiohttp.ClientError as err:
            msg = f"OAuth token refresh failed: {err}"
            raise SecurpostApiError(msg) from err
        token = self._oauth.token["access_token"]
        try:
            response = await self._httpx.get(
                path, headers={"Authorization": f"Bearer {token}"}
            )
        except httpx.HTTPError as err:
            msg = f"HTTP error on {path}: {err}"
            raise SecurpostApiError(msg) from err
        if response.status_code == HTTP_UNAUTHORIZED:
            msg = "Access token rejected"
            raise SecurpostAuthError(msg)
        if response.is_error:
            msg = f"HTTP error on {path}: {response.status_code}"
            raise SecurpostApiError(msg)
        return response.json()


def _parse_device(raw: Mapping[str, Any]) -> Device:
    battery: Mapping[str, Any] = raw["battery"]
    last_event: Mapping[str, Any] | None = raw.get("lastEvent")
    return Device(
        id=raw["id"],
        name=raw.get("name"),
        available_batch_count=int(raw["availableBatchCount"]),
        disconnected=bool(raw["disconnected"]),
        battery=Battery(level=battery.get("level"), low=bool(battery["low"])),
        last_event=_parse_event(last_event) if last_event is not None else None,
    )


def _parse_event(raw: Mapping[str, Any]) -> MailboxEvent:
    content = raw.get("deviceContent")
    return MailboxEvent(
        id=raw["id"],
        trigger=Trigger(raw["trigger"]),
        device_state=DeviceState(raw["deviceState"]),
        device_content=DeviceContent(content) if content is not None else None,
        created_at=datetime.fromisoformat(raw["createdAt"]),
    )
