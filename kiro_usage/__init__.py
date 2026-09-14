"""
kiro_usage — Query your Kiro credit usage programmatically.

Basic usage:

    from kiro_usage import get_usage

    usage = get_usage()
    print(usage.credits.current_usage, "/", usage.credits.usage_limit)

This reuses the AWS IAM Identity Center (IdC) SSO session already created by
`kiro-cli login` or the Kiro IDE — no separate login is required. See the
README for supported login methods and important caveats before relying on
this in production.
"""
from .auth import (
    DEFAULT_CACHE_DIR,
    DEFAULT_TOKEN_FILENAME,
    load_cached_credentials,
    refresh_access_token,
)
from .client import DEFAULT_SERVICE_REGION, get_usage_limits, resolve_profile_arn
from .exceptions import (
    KiroUsageError,
    NotLoggedInError,
    ProfileResolutionError,
    TokenRefreshError,
    UnsupportedAuthMethodError,
    UsageQueryError,
)
from .models import KiroUsage, UsageBreakdown

__all__ = [
    "get_usage",
    "KiroUsage",
    "UsageBreakdown",
    "KiroUsageError",
    "NotLoggedInError",
    "UnsupportedAuthMethodError",
    "TokenRefreshError",
    "ProfileResolutionError",
    "UsageQueryError",
]

__version__ = "0.1.0"


def get_usage(
    cache_dir: str = DEFAULT_CACHE_DIR,
    token_filename: str = DEFAULT_TOKEN_FILENAME,
    region: str | None = None,
) -> KiroUsage:
    """Fetch current Kiro credit usage for the logged-in account on this machine.

    Args:
        cache_dir: Directory containing the AWS SSO token cache
            (default: ~/.aws/sso/cache).
        token_filename: Name of the cached Kiro token file within cache_dir
            (default: "kiro-auth-token.json").
        region: Override the CodeWhisperer service region. Defaults to
            ``us-east-1``; this does not change the SSO/OIDC region recorded in
            the cached credentials.

    Returns:
        A KiroUsage object with subscription info and usage breakdowns.

    Raises:
        NotLoggedInError: no cached credentials found — run `kiro-cli login` first.
        UnsupportedAuthMethodError: the account uses a login method other than
            AWS IAM Identity Center (not yet verified to work).
        TokenRefreshError: the refresh token exchange failed.
        ProfileResolutionError: couldn't resolve a CodeWhisperer profile.
        UsageQueryError: the GetUsageLimits API call failed.
    """
    creds = load_cached_credentials(cache_dir, token_filename)
    service_region = region or DEFAULT_SERVICE_REGION

    access_token = refresh_access_token(creds)
    profile_arn = resolve_profile_arn(service_region, access_token)
    data = get_usage_limits(service_region, access_token, profile_arn)
    return KiroUsage.from_api(data)
