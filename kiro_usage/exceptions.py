"""Exceptions raised by kiro_usage."""


class KiroUsageError(Exception):
    """Base class for all errors raised by this library."""


class NotLoggedInError(KiroUsageError):
    """No cached Kiro/AWS IdC SSO credentials were found on this machine."""


class UnsupportedAuthMethodError(KiroUsageError):
    """The cached credentials use an auth method this library doesn't support yet.

    Currently only AWS IAM Identity Center (Enterprise SSO) has been verified to
    work. See README for details.
    """


class TokenRefreshError(KiroUsageError):
    """Failed to exchange the refresh token for a new access token."""


class ProfileResolutionError(KiroUsageError):
    """Failed to resolve a CodeWhisperer profile ARN for this account."""


class UsageQueryError(KiroUsageError):
    """The GetUsageLimits API call failed."""
