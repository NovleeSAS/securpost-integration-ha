"""Typed models for the Securpost integration API.

Hand-written and independent of any HTTP client or wire format: the rest of the
integration imports these dataclasses, never a generated tree. To swap in a
generated (or alternative) client later, have it map its output onto these shapes.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime


class Trigger(StrEnum):
    """What caused the device to emit an event."""

    DETECTION = "DETECTION"
    DEVICE_INIT = "DEVICE_INIT"


class DeviceState(StrEnum):
    """Physical state of the mailbox when the event fired."""

    MAILBOX_OPEN = "MAILBOX_OPEN"
    MAILBOX_CLOSED = "MAILBOX_CLOSED"
    UNKNOWN = "UNKNOWN"


class DeviceContent(StrEnum):
    """What the device detected inside the mailbox."""

    LETTER = "LETTER"
    PARCEL = "PARCEL"
    EMPTY = "EMPTY"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True, slots=True)
class MailboxEvent:
    """A single event reported by a device."""

    id: str
    trigger: Trigger
    device_state: DeviceState
    device_content: DeviceContent | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class Battery:
    """Battery telemetry for a device."""

    level: float | None
    low: bool


@dataclass(frozen=True, slots=True)
class Device:
    """A Securpost mailbox device and its latest event."""

    id: str
    name: str | None
    available_batch_count: int
    disconnected: bool
    battery: Battery
    last_event: MailboxEvent | None


@dataclass(frozen=True, slots=True)
class Config:
    """Server-advertised integration capabilities."""

    poll_interval_seconds: int
