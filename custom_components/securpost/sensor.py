"""Sensor: number of deliveries waiting in the mailbox."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from homeassistant.components.sensor import SensorEntity, SensorStateClass

from .entity import SecurpostDeviceEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from . import SecurpostConfigEntry
    from .coordinator import SecurpostDataCoordinator


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    entry: SecurpostConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Securpost sensors from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities(
        PackageCountSensor(coordinator, device_id)
        for device_id in coordinator.data.devices
    )


@final
class PackageCountSensor(  # pyright: ignore[reportIncompatibleVariableOverride]
    SecurpostDeviceEntity, SensorEntity
):
    """Number of items awaiting pickup, like the mobile app's badge."""

    _attr_translation_key = "package_count"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:mailbox"

    def __init__(self, coordinator: SecurpostDataCoordinator, device_id: str) -> None:
        """Initialize the package count sensor for a single device."""
        super().__init__(coordinator, device_id)
        self._attr_unique_id = f"{device_id}_package_count"

    @property
    @override
    def native_value(self) -> float | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return the current package count for this device."""
        device = self.coordinator.data.devices.get(self._device_id)
        return device.available_batch_count if device else None
