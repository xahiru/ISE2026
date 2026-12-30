"""Deterministic risk policy for deciding when email-link verification is required."""

from decimal import Decimal
from app.config import get_settings


class RiskTierPolicy:
    """Simple, explainable strategy. Larger transfers require fresh email proof."""

    def requires_email_verification(
        self, amount: Decimal, projected_daily_total: Decimal, threshold: Decimal | None = None
    ) -> bool:
        configured_threshold = threshold if threshold is not None else get_settings().transfer_email_verification_threshold
        return amount >= configured_threshold or projected_daily_total >= configured_threshold