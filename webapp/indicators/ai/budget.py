"""Spend guards: a hard monthly rupee cap and a per-user rolling daily request limit."""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.db.models import Sum
from django.utils import timezone

from ..models import AiUsage


class AiUnavailable(Exception):
    """Raised when a request must be refused; `status` and `detail` map straight to the HTTP response."""

    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


def cost_inr(prompt_tokens: int, completion_tokens: int) -> float:
    return (
        prompt_tokens * settings.AI_INPUT_INR_PER_1M + completion_tokens * settings.AI_OUTPUT_INR_PER_1M
    ) / 1_000_000


def month_spend_inr() -> float:
    start = timezone.localtime().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    total = AiUsage.objects.filter(created_at__gte=start).aggregate(total=Sum('cost_inr'))['total']
    return float(total or 0)


def used_today(user) -> int:
    since = timezone.now() - timedelta(days=1)
    return AiUsage.objects.filter(user=user, created_at__gte=since).count()


def remaining_today(user) -> int:
    return max(0, settings.AI_USER_DAILY_LIMIT - used_today(user))


def budget_exhausted() -> bool:
    return month_spend_inr() >= settings.AI_MONTHLY_BUDGET_INR


def ensure_request_allowed(user) -> None:
    if budget_exhausted():
        raise AiUnavailable(429, "This month's AI budget has been used. Ask the Atlas returns next month.")
    if remaining_today(user) <= 0:
        raise AiUnavailable(429, f'Daily limit of {settings.AI_USER_DAILY_LIMIT} questions reached. Try again tomorrow.')
