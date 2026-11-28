import datetime

from app.core import config
from app.models.gtm_models import Account, Signal

WEIGHTS = {
    "website_visit": 5,
    "content_download": 10,
    "job_posting": 15,
    "pricing_view": 20,
    "funding_round": 25,
    "demo_request": 40,
}
HALF_LIFE_DAYS = 14


def as_utc(value: datetime.datetime) -> datetime.datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=datetime.timezone.utc)
    return value.astimezone(datetime.timezone.utc)


def score_signals(signals: list[Signal]) -> int:
    now = datetime.datetime.now(datetime.timezone.utc)
    total = 0.0
    for signal in signals:
        age = max((now - as_utc(signal.occurred_at)).total_seconds() / 86400, 0)
        total += WEIGHTS.get(signal.signal_type, 0) * 0.5 ** (age / HALF_LIFE_DAYS)
    return min(round(total), 100)


def is_hot(score: int) -> bool:
    return score / 100 >= config.HOT_LEAD_THRESHOLD


def describe_signals(account: Account, limit: int = 10) -> str:
    recent = sorted(account.signals, key=lambda s: as_utc(s.occurred_at), reverse=True)[:limit]
    return "; ".join(f"{s.signal_type}: {s.title or 'no details'}" for s in recent) or "None"