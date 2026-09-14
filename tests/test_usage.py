from unittest.mock import patch

from kiro_usage import get_usage
from kiro_usage.auth import Credentials


def _credentials() -> Credentials:
    return Credentials(
        region="eu-west-1",
        client_id="client-id",
        client_secret="client-secret",
        refresh_token="refresh-token",
    )


def test_get_usage_separates_sso_and_service_regions():
    credentials = _credentials()
    with (
        patch("kiro_usage.load_cached_credentials", return_value=credentials),
        patch("kiro_usage.refresh_access_token", return_value="access-token") as refresh,
        patch("kiro_usage.resolve_profile_arn", return_value="profile-arn") as resolve,
        patch("kiro_usage.get_usage_limits", return_value={"usageBreakdownList": []}) as usage,
    ):
        result = get_usage()

    assert result.breakdowns == []
    refresh.assert_called_once_with(credentials)
    resolve.assert_called_once_with("us-east-1", "access-token")
    usage.assert_called_once_with("us-east-1", "access-token", "profile-arn")
    assert credentials.region == "eu-west-1"


def test_get_usage_region_overrides_service_only():
    credentials = _credentials()
    with (
        patch("kiro_usage.load_cached_credentials", return_value=credentials),
        patch("kiro_usage.refresh_access_token", return_value="access-token"),
        patch("kiro_usage.resolve_profile_arn", return_value="profile-arn") as resolve,
        patch("kiro_usage.get_usage_limits", return_value={"usageBreakdownList": []}) as usage,
    ):
        get_usage(region="ap-southeast-1")

    resolve.assert_called_once_with("ap-southeast-1", "access-token")
    usage.assert_called_once_with("ap-southeast-1", "access-token", "profile-arn")
    assert credentials.region == "eu-west-1"
