"""Shared base entity binding a Securpost device to the HA device registry."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

if TYPE_CHECKING:
    from .coordinator import SecurpostDataCoordinator


class SecurpostDeviceEntity(CoordinatorEntity["SecurpostDataCoordinator"]):
    """Base for entities backed by a single Securpost mailbox device."""

    _attr_has_entity_name: bool = True

    def __init__(self, coordinator: SecurpostDataCoordinator, device_id: str) -> None:
        """Bind to one device and register it in the device registry.

        Entities are only created for ids present in ``coordinator.data.devices``
        (see each platform's ``async_setup_entry``), so the lookup never misses.
        """
        super().__init__(coordinator)
        self._device_id: str = device_id
        device = coordinator.data.devices[device_id]
        self._attr_device_info: DeviceInfo | None = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=device.name,
            manufacturer="Securpost",
            model="Mailbox",
        )
