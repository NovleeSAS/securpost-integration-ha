"""The Securpost integration."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import (
    config_entry_oauth2_flow,
    config_validation as cv,
)

from .api.client import SecurpostApiClient, SecurpostApiError, SecurpostAuthError
from .const import DOMAIN, OAUTH2_AUTHORIZE, OAUTH2_CLIENT_ID, OAUTH2_TOKEN
from .coordinator import SecurpostDataCoordinator

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.device_registry import DeviceEntry
    from homeassistant.helpers.typing import ConfigType

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.EVENT]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type SecurpostConfigEntry = ConfigEntry[SecurpostDataCoordinator]


def register_pkce_implementation(hass: HomeAssistant) -> None:
    """Register the hardcoded PKCE OAuth2 implementation for this integration."""
    config_entry_oauth2_flow.async_register_implementation(
        hass,
        DOMAIN,
        config_entry_oauth2_flow.LocalOAuth2ImplementationWithPkce(
            hass, DOMAIN, OAUTH2_CLIENT_ID, OAUTH2_AUTHORIZE, OAUTH2_TOKEN, ""
        ),
    )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:  # noqa: ARG001
    """Register the built-in PKCE OAuth implementation."""
    register_pkce_implementation(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SecurpostConfigEntry) -> bool:
    """Set up Securpost from a config entry."""
    implementation = (
        await config_entry_oauth2_flow.async_get_config_entry_implementation(
            hass, entry
        )
    )
    session = config_entry_oauth2_flow.OAuth2Session(hass, entry, implementation)

    client = SecurpostApiClient(oauth_session=session)

    # Inner try translates API failures into HA's flow-control exceptions; the outer
    # one closes the HTTP pool on any failure, so a failed setup never leaks it.
    try:
        try:
            capabilities = await client.get_config()
            coordinator = SecurpostDataCoordinator(hass, client, entry, capabilities)
            await coordinator.async_config_entry_first_refresh()
        except SecurpostAuthError as err:
            msg = f"Securpost rejected the access token: {err}"
            raise ConfigEntryAuthFailed(msg) from err
        except SecurpostApiError as err:
            msg = f"Could not fetch Securpost capabilities: {err}"
            raise ConfigEntryNotReady(msg) from err
        entry.runtime_data = coordinator
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except BaseException:
        await client.aclose()
        raise
    return True


async def async_remove_config_entry_device(
    hass: HomeAssistant,  # noqa: ARG001
    entry: SecurpostConfigEntry,
    device_entry: DeviceEntry,
) -> bool:
    """Let the user delete a HA device once the API no longer reports the mailbox."""
    return not any(
        domain == DOMAIN and device_id in entry.runtime_data.data.devices
        for domain, device_id in device_entry.identifiers
    )


async def async_unload_entry(hass: HomeAssistant, entry: SecurpostConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        await entry.runtime_data.client.aclose()
    return unload_ok
