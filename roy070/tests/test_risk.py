from decimal import Decimal
from app.services.risk import RiskTierPolicy


def test_risk_policy_requires_email_at_threshold():
    policy = RiskTierPolicy()
    threshold = Decimal("1000.00")
    assert policy.requires_email_verification(Decimal("1000.00"), Decimal("1000.00"), threshold)


def test_risk_policy_does_not_require_email_below_threshold():
    policy = RiskTierPolicy()
    threshold = Decimal("1000.00")
    assert not policy.requires_email_verification(Decimal("500.00"), Decimal("700.00"), threshold)


def test_risk_policy_requires_email_when_daily_total_reaches_threshold():
    policy = RiskTierPolicy()
    threshold = Decimal("1000.00")
    assert policy.requires_email_verification(Decimal("100.00"), Decimal("1000.00"), threshold)
