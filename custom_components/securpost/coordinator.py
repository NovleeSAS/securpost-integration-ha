"""DataUpdateCoordinator for Securpost."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, final, override

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api.client import SecurpostApiError, SecurpostAuthError
from .const import DOMAIN

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

    from .api.client import SecurpostApi
    from .api.models import Config, Device, MailboxEvent

_LOGGER = logging.getLogger(__name__)

_BEFORE_ANY_EVENT = datetime.min.replace(tzinfo=UTC)


@dataclass(slots=True)
class SecurpostCoordinatorData:
    """Latest devices snapshot + events newly observed on this poll cycle."""

    devices: dict[str, Device] = field(default_factory=dict)
    new_events: dict[str, MailboxEvent] = field(default_factory=dict)


@final
class SecurpostDataCoordinator(DataUpdateCoordinator[SecurpostCoordinatorData]):
    """Polls Securpost API at the cadence advertised by the API."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: SecurpostApi,
        entry: ConfigEntry,
        capabilities: Config,
    ) -> None:
        """Wire the coordinator to the API client and server capabilities."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=capabilities.poll_interval_seconds),
        )
        self.client: SecurpostApi = client
        # Devices appearing for the first time are recorded silently — HA-restart must
        # not replay stale events with "now" timestamps.
        self._last_event_dates: dict[str, datetime] = {}

    @override
    async def _async_update_data(self) -> SecurpostCoordinatorData:
        try:
            devices = await self.client.list_devices()
        except SecurpostAuthError as err:
            msg = f"Securpost rejected the access token: {err}"
            raise ConfigEntryAuthFailed(msg) from err
        except SecurpostApiError as err:
            msg = f"Failed to refresh from Securpost API: {err}"
            raise UpdateFailed(msg) from err

        devices_by_id: dict[str, Device] = {}
        new_events: dict[str, MailboxEvent] = {}
        for device in devices:
            devices_by_id[device.id] = device
            if device.last_event is None:
                _ = self._last_event_dates.setdefault(device.id, _BEFORE_ANY_EVENT)
                continue
            created_at = device.last_event.created_at
            # Deleting the latest history entry makes `lastEvent` go back to an older one, so
            # only a later date means a new event.
            if created_at > self._last_event_dates.setdefault(device.id, created_at):
                self._last_event_dates[device.id] = created_at
                new_events[device.id] = device.last_event

        # Drop dates of devices that disappeared from the snapshot. Without this an
        # unpaired-then-repaired mailbox would skip its cold-start replay guard.
        self._last_event_dates = {
            device_id: created_at
            for device_id, created_at in self._last_event_dates.items()
            if device_id in devices_by_id
        }

        return SecurpostCoordinatorData(devices=devices_by_id, new_events=new_events)
