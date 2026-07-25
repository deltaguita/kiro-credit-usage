from kiro_usage.models import KiroUsage, UsageBreakdown

SAMPLE_RESPONSE = {
    "nextDateReset": 1785542400.0,
    "subscriptionInfo": {"subscriptionTitle": "KIRO PRO", "type": "Q_DEVELOPER_STANDALONE_PRO"},
    "usageBreakdownList": [
        {
            "resourceType": "CREDIT",
            "displayName": "Credit",
            "displayNamePlural": "Credits",
            "currentUsageWithPrecision": 1200.0,
            "usageLimitWithPrecision": 1000.0,
            "currentOveragesWithPrecision": 200.0,
            "overageCharges": 8.0,
            "overageRate": 0.04,
            "currency": "USD",
            "unit": "INVOCATIONS",
        }
    ],
}


def test_usage_breakdown_from_api():
    b = UsageBreakdown.from_api(SAMPLE_RESPONSE["usageBreakdownList"][0])
    assert b.resource_type == "CREDIT"
    assert b.current_usage == 1200.0
    assert b.usage_limit == 1000.0
    assert b.percent_used == 120.0
    assert b.is_over_limit is True


def test_usage_breakdown_percent_used_zero_limit():
    b = UsageBreakdown.from_api({"usageLimitWithPrecision": 0, "currentUsageWithPrecision": 5})
    assert b.percent_used == 0.0


def test_kiro_usage_from_api():
    usage = KiroUsage.from_api(SAMPLE_RESPONSE)
    assert usage.subscription_title == "KIRO PRO"
    assert usage.credits is not None
    assert usage.credits.current_usage == 1200.0
    assert usage.next_date_reset is not None


def test_kiro_usage_credits_missing():
    usage = KiroUsage.from_api({"usageBreakdownList": []})
    assert usage.credits is None
