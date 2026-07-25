"""Data structures returned by kiro_usage."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class UsageBreakdown:
    """Usage details for a single billable resource (currently only "Credit")."""

    resource_type: str
    display_name: str
    display_name_plural: str
    current_usage: float
    usage_limit: float
    current_overages: float
    overage_charges: float
    overage_rate: float
    currency: str
    unit: str
    next_date_reset: datetime | None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def percent_used(self) -> float:
        if not self.usage_limit:
            return 0.0
        return self.current_usage / self.usage_limit * 100

    @property
    def is_over_limit(self) -> bool:
        return self.current_overages > 0

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "UsageBreakdown":
        reset_ts = data.get("nextDateReset")
        return cls(
            resource_type=data.get("resourceType", ""),
            display_name=data.get("displayName", ""),
            display_name_plural=data.get("displayNamePlural", ""),
            current_usage=float(data.get("currentUsageWithPrecision", data.get("currentUsage", 0)) or 0),
            usage_limit=float(data.get("usageLimitWithPrecision", data.get("usageLimit", 0)) or 0),
            current_overages=float(
                data.get("currentOveragesWithPrecision", data.get("currentOverages", 0)) or 0
            ),
            overage_charges=float(data.get("overageCharges", 0) or 0),
            overage_rate=float(data.get("overageRate", 0) or 0),
            currency=data.get("currency", "USD"),
            unit=data.get("unit", ""),
            next_date_reset=(
                datetime.fromtimestamp(reset_ts, tz=timezone.utc) if reset_ts else None
            ),
            raw=data,
        )


@dataclass
class KiroUsage:
    """Top-level result of a usage query."""

    subscription_title: str
    subscription_type: str
    next_date_reset: datetime | None
    breakdowns: list[UsageBreakdown]
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "KiroUsage":
        sub = data.get("subscriptionInfo", {})
        reset_ts = data.get("nextDateReset")
        return cls(
            subscription_title=sub.get("subscriptionTitle", ""),
            subscription_type=sub.get("type", ""),
            next_date_reset=(
                datetime.fromtimestamp(reset_ts, tz=timezone.utc) if reset_ts else None
            ),
            breakdowns=[UsageBreakdown.from_api(b) for b in data.get("usageBreakdownList", [])],
            raw=data,
        )

    @property
    def credits(self) -> UsageBreakdown | None:
        """Shortcut to the "Credit" breakdown, which is the only resource type today."""
        for b in self.breakdowns:
            if b.resource_type == "CREDIT":
                return b
        return None
