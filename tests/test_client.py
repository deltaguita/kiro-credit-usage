from unittest.mock import patch

import pytest

from kiro_usage import client
from kiro_usage.exceptions import ProfileResolutionError, UsageQueryError

SAMPLE_USAGE_RESPONSE = {
    "nextDateReset": 1785542400.0,
    "subscriptionInfo": {"subscriptionTitle": "KIRO PRO", "type": "Q_DEVELOPER_STANDALONE_PRO"},
    "usageBreakdownList": [
        {
            "resourceType": "CREDIT",
            "displayName": "Credit",
            "displayNamePlural": "Credits",
            "currentUsageWithPrecision": 500.5,
            "usageLimitWithPrecision": 1000.0,
            "currentOveragesWithPrecision": 0.0,
            "overageCharges": 0.0,
            "overageRate": 0.04,
            "currency": "USD",
            "unit": "INVOCATIONS",
        }
    ],
}


def test_list_available_profiles_success():
    with patch("kiro_usage.client.post_json", return_value=(200, {"profiles": [{"arn": "arn:1"}]})) as post_json:
        profiles = client.list_available_profiles("us-east-1", "token")
    assert profiles == [{"arn": "arn:1"}]
    assert post_json.call_args.args[0] == "https://codewhisperer.us-east-1.amazonaws.com/"


def test_default_service_region_is_us_east_1():
    assert client.DEFAULT_SERVICE_REGION == "us-east-1"


def test_resolve_profile_arn_no_profiles():
    with patch("kiro_usage.client.post_json", return_value=(200, {"profiles": []})):
        with pytest.raises(ProfileResolutionError):
            client.resolve_profile_arn("us-east-1", "token")


def test_get_usage_limits_success():
    with patch("kiro_usage.client.post_json", return_value=(200, SAMPLE_USAGE_RESPONSE)):
        data = client.get_usage_limits("us-east-1", "token", "arn:1")
    assert data == SAMPLE_USAGE_RESPONSE


def test_get_usage_limits_failure():
    with patch("kiro_usage.client.post_json", return_value=(403, {"message": "denied"})):
        with pytest.raises(UsageQueryError):
            client.get_usage_limits("us-east-1", "token", "arn:1")
