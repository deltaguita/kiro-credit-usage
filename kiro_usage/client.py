"""
Client for the AWS CodeWhisperer Runtime API operations that back
https://app.kiro.dev/settings/account.

`GetUsageLimits` and `ListAvailableProfiles` are internal operations used by
Kiro's own clients (kiro-cli, the Kiro IDE) — they are NOT documented as public
AWS APIs. This module was built by inspecting the kiro-cli binary. AWS could
change or restrict these operations at any time without notice.
"""
from typing import Any

from .exceptions import ProfileResolutionError, UsageQueryError
from .http import post_json

SERVICE_TARGET_PREFIX = "AmazonCodeWhispererService"


def _endpoint(region: str) -> str:
    return f"https://codewhisperer.{region}.amazonaws.com/"


def _headers(access_token: str, operation: str) -> dict:
    return {
        "Authorization": f"Bearer {access_token}",
        "X-Amz-Target": f"{SERVICE_TARGET_PREFIX}.{operation}",
        "Content-Type": "application/x-amz-json-1.0",
    }


def list_available_profiles(region: str, access_token: str) -> list[dict[str, Any]]:
    """Call ListAvailableProfiles to discover this account's CodeWhisperer profiles."""
    status, resp = post_json(
        _endpoint(region),
        {"maxResults": 10},
        _headers(access_token, "ListAvailableProfiles"),
    )
    if status != 200:
        raise ProfileResolutionError(f"ListAvailableProfiles failed (HTTP {status}): {resp}")
    return resp.get("profiles", [])


def resolve_profile_arn(region: str, access_token: str) -> str:
    """Return the first available profile ARN for this account.

    Raises:
        ProfileResolutionError: if no profile is available.
    """
    profiles = list_available_profiles(region, access_token)
    if not profiles:
        raise ProfileResolutionError("This account has no available CodeWhisperer profiles.")
    return profiles[0]["arn"]


def get_usage_limits(region: str, access_token: str, profile_arn: str) -> dict[str, Any]:
    """Call GetUsageLimits — the API that powers the Kiro account usage page."""
    status, resp = post_json(
        _endpoint(region),
        {"profileArn": profile_arn, "resourceType": "CREDIT"},
        _headers(access_token, "GetUsageLimits"),
    )
    if status != 200:
        raise UsageQueryError(f"GetUsageLimits failed (HTTP {status}): {resp}")
    return resp
