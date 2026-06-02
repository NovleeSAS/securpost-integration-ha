"""OAuth2 config flow for Securpost."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, final, override

from homeassistant.config_entries import SOURCE_REAUTH
from homeassistant.helpers import config_entry_oauth2_flow

from . import register_pkce_implementation
from .const import DOMAIN, SCOPES

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant.config_entries import ConfigFlowResult

_LOGGER = logging.getLogger(__name__)


@final
class SecurpostOAuth2FlowHandler(
    config_entry_oauth2_flow.AbstractOAuth2FlowHandler, domain=DOMAIN
):
    """Handle the OAuth2 flow for Securpost."""

    DOMAIN = DOMAIN
    VERSION = 1

    @property
    @override
    def logger(self) -> logging.Logger:
        """Return the logger HA's OAuth2 flow helper should use."""
        return _LOGGER

    @property
    @override
    def extra_authorize_data(self) -> dict[str, Any]:
        """Add Securpost OAuth scopes to the authorization request."""
        return {"scope": " ".join(SCOPES)}

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Register the hardcoded PKCE impl before HA looks one up.

        On a fresh install there's no config entry yet, so async_setup has not run and
        no OAuth impl is registered — without this, HA falls back to the
        application_credentials prompt.
        """
        register_pkce_implementation(self.hass)
        return await super().async_step_user(user_input)

    async def async_step_reauth(
        self,
        entry_data: Mapping[str, Any],  # noqa: ARG002
    ) -> ConfigFlowResult:
        """Start reauth after the API rejected the stored token."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm reauth, then re-run the OAuth flow to mint a fresh token."""
        if user_input is None:
            return self.async_show_form(step_id="reauth_confirm")
        return await self.async_step_user()

    @override
    async def async_oauth_create_entry(self, data: dict[str, Any]) -> ConfigFlowResult:
        """Finish OAuth: update the existing entry on reauth, else create it."""
        if self.source == SOURCE_REAUTH:
            return self.async_update_reload_and_abort(
                self._get_reauth_entry(), data=data
            )
        return self.async_create_entry(title="Securpost", data=data)
