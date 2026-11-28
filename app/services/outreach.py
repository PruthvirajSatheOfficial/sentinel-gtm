from app.models.gtm_models import Account, OutreachBrief
from app.services import llm
from app.services.scoring import describe_signals

SYSTEM_PROMPT = (
    "You are a concise B2B GTM sales strategist. Write actionable, personalized outreach briefs "
    "for account executives, grounded only in the given data."
)


def generate_outreach_brief(account: Account) -> OutreachBrief:
    intents = sorted(account.buying_intents, key=lambda intent: intent.intent_score, reverse=True)
    signals = ", ".join(f"{i.intent_category} ({i.intent_score}/100)" for i in intents)
    prompt = (
        f"Account: {account.name}\n"
        f"Domain: {account.domain}\n"
        f"Industry: {account.industry or 'Unknown'}\n"
        f"Recent activity: {describe_signals(account)}\n"
        f"Buying intents: {signals or 'General market research'}\n\n"
        "Include why to reach out now, the key value proposition, and 2-3 discovery questions."
    )
    text = (llm.generate(prompt, system_instruction=SYSTEM_PROMPT).text or "").strip()
    if not text:
        raise llm.LLMError("AI provider returned an empty brief")
    return OutreachBrief(account_id=account.id, brief_content=text)