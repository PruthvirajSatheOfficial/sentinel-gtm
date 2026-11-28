from sqlalchemy.orm import Session

from app.models.gtm_models import Account, BuyingIntent
from app.schemas.gtm_schemas import IntentListResponse
from app.services import llm
from app.services.dedup import is_duplicate
from app.services.scoring import describe_signals

SYSTEM_PROMPT = (
    "You are a B2B sales analyst. Generate likely buying intents for a target account. "
    "Do not repeat existing categories. Keep categories short and score each from 0 to 100."
)


def generate_buying_intents(db: Session, account: Account, limit: int = 3) -> list[BuyingIntent]:
    seen = [intent.intent_category for intent in account.buying_intents]
    prompt = (
        f"Account: {account.name}\n"
        f"Domain: {account.domain}\n"
        f"Industry: {account.industry or 'Unknown'}\n"
        f"Employees: {account.employee_count or 'Unknown'}\n"
        f"Recent activity: {describe_signals(account)}\n"
        f"Existing categories: {', '.join(seen) or 'None'}\n"
        f"Create up to {limit} new buying intents."
    )
    response = llm.generate(
        prompt,
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=IntentListResponse,
    )
    if not isinstance(response.parsed, IntentListResponse):
        raise llm.LLMError("AI provider returned an invalid response")

    created = []
    for item in response.parsed.intents:
        category = item.intent_category.strip()
        if len(created) >= limit or not category or is_duplicate(category, seen):
            continue
        seen.append(category)
        created.append(BuyingIntent(account_id=account.id, intent_category=category, intent_score=item.intent_score))

    db.add_all(created)
    db.commit()
    return created