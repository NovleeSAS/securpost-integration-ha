"""DataUpdateCoordinator for Securpost."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import timedelta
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
        # Per-device "last seen" event id. On each poll, a device whose `lastEvent.id`
        # differs from what we recorded has produced a new event since the previous cycle.
        # Devices appearing for the first time are recorded silently — HA-restart must
        # not replay stale events with "now" timestamps.
        self._last_event_ids: dict[str, str] = {}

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
                continue
            prev_event_id = self._last_event_ids.get(device.id)
            self._last_event_ids[device.id] = device.last_event.id
            if prev_event_id is not None and prev_event_id != device.last_event.id:
                new_events[device.id] = device.last_event

        # Drop ids of devices that disappeared from the snapshot. Without this an
        # unpaired-then-repaired mailbox would skip its cold-start replay guard.
        self._last_event_ids = {
            device_id: event_id
            for device_id, event_id in self._last_event_ids.items()
            if device_id in devices_by_id
        }

        return SecurpostCoordinatorData(devices=devices_by_id, new_events=new_events)
