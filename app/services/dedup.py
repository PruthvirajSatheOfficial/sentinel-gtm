from rapidfuzz import fuzz

from app.core import config


def is_duplicate(candidate: str, existing: list[str]) -> bool:
    target = candidate.strip().lower()
    return any(
        fuzz.token_sort_ratio(target, item.strip().lower()) / 100 >= config.DEDUPLICATION_THRESHOLD
        for item in existing
    )