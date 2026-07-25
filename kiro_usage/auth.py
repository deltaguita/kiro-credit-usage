"""
Authentication for kiro_usage.

Currently supports only accounts logged into Kiro via **AWS IAM Identity Center**
(Enterprise SSO). Kiro also supports GitHub, Google, AWS Builder ID, and external
identity providers (e.g. Microsoft Entra ID, Okta) — those are NOT verified to
work with this library yet. See README for details.

This module never writes to disk. It only reads the SSO token cache that
kiro-cli / the Kiro IDE already created at ~/.aws/sso/cache/, and exchanges it
for a fresh access token via the public AWS SSO OIDC `CreateToken` API.
"""
import json
import os
from dataclasses import dataclass

from .exceptions import NotLoggedInError, TokenRefreshError, UnsupportedAuthMethodError
from .http import post_json

DEFAULT_CACHE_DIR = os.path.join(os.path.expanduser("~"), ".aws", "sso", "cache")
DEFAULT_TOKEN_FILENAME = "kiro-auth-token.json"

SUPPORTED_AUTH_METHODS = {"IdC"}


@dataclass
class Credentials:
    region: str
    client_id: str
    client_secret: str
    refresh_token: str


def _load_json(path: str) -> dict:
    with open(path, "r") as f:
        return json.load(f)


def load_cached_credentials(
    cache_dir: str = DEFAULT_CACHE_DIR,
    token_filename: str = DEFAULT_TOKEN_FILENAME,
) -> Credentials:
    """Read the cached IdC SSO token and its matching client registration.

    Raises:
        NotLoggedInError: if the token cache doesn't exist.
        UnsupportedAuthMethodError: if the cached credentials use an auth method
            other than AWS IAM Identity Center.
    """
    token_path = os.path.join(cache_dir, token_filename)
    if not os.path.exists(token_path):
        raise NotLoggedInError(
            f"No cached Kiro credentials found at {token_path}. "
            "Log in first with `kiro-cli login` or the Kiro IDE."
        )

    token_data = _load_json(token_path)

    auth_method = token_data.get("authMethod")
    if auth_method not in SUPPORTED_AUTH_METHODS:
        raise UnsupportedAuthMethodError(
            f"Cached credentials use authMethod={auth_method!r}, which this library "
            f"hasn't been verified to support (only {SUPPORTED_AUTH_METHODS} so far). "
            "See README for details and consider opening an issue with your setup."
        )

    client_id_hash = token_data.get("clientIdHash")
    if not client_id_hash:
        raise UnsupportedAuthMethodError(
            "Cached token has no clientIdHash — unexpected token format."
        )

    client_path = os.path.join(cache_dir, f"{client_id_hash}.json")
    if not os.path.exists(client_path):
        raise NotLoggedInError(f"Client credential file not found: {client_path}")

    client_data = _load_json(client_path)

    region = token_data.get("region", "us-east-1")
    client_id = client_data.get("clientId")
    client_secret = client_data.get("clientSecret")
    refresh_token = token_data.get("refreshToken")

    if not (client_id and client_secret and refresh_token):
        raise NotLoggedInError(
            "Cached credentials are missing clientId/clientSecret/refreshToken."
        )

    return Credentials(
        region=region,
        client_id=client_id,
        client_secret=client_secret,
        refresh_token=refresh_token,
    )


def refresh_access_token(creds: Credentials) -> str:
    """Exchange the cached refresh token for a fresh access token.

    Uses the public, documented AWS SSO OIDC `CreateToken` API (refresh_token grant):
    https://docs.aws.amazon.com/singlesignon/latest/OIDCAPIReference/API_CreateToken.html

    Raises:
        TokenRefreshError: if the exchange fails (e.g. expired refresh token —
            re-run `kiro-cli login`).
    """
    url = f"https://oidc.{creds.region}.amazonaws.com/token"
    payload = {
        "clientId": creds.client_id,
        "clientSecret": creds.client_secret,
        "grantType": "refresh_token",
        "refreshToken": creds.refresh_token,
    }
    status, resp = post_json(url, payload)
    if status != 200 or "accessToken" not in resp:
        raise TokenRefreshError(
            f"Failed to refresh access token (HTTP {status}): {resp}. "
            "Try running `kiro-cli login` again."
        )
    return resp["accessToken"]


def get_access_token(
    cache_dir: str = DEFAULT_CACHE_DIR,
    token_filename: str = DEFAULT_TOKEN_FILENAME,
) -> str:
    """Convenience wrapper: load cached credentials and refresh them in one call."""
    creds = load_cached_credentials(cache_dir, token_filename)
    return refresh_access_token(creds)
