"""Constants for the Securpost integration."""

from __future__ import annotations

import os
from typing import Final

DOMAIN: Final = "securpost"

API_BASE_URL: Final = os.getenv("SECURPOST_API_BASE_URL", "https://api.securpost.com")
# Authorize URL is opened in the user's browser, not from inside HA.
# When HA runs in docker against a host-side API, API_BASE_URL points at
# host.docker.internal (resolvable in the container) but the browser needs
# a different URL like http://localhost:3000. Override via env when they differ.
OAUTH2_AUTHORIZE: Final = f"{os.getenv('SECURPOST_API_PUBLIC_BASE_URL', API_BASE_URL)}/auth/api/oauth2/authorize"
OAUTH2_TOKEN: Final = f"{API_BASE_URL}/auth/api/oauth2/token"
OAUTH2_CLIENT_ID: Final = "home-assistant"

SCOPES: Final = [
    "openid",
    "profile",
    "email",
    "mailbox:read",
    "events:read",
    "offline_access",
]
