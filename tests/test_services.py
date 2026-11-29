from types import SimpleNamespace
from app.models.gtm_models import BuyingIntent, OutreachBrief
from app.services.buying import generate_buying_intents
from app.services.outreach import generate_outreach_brief
from tests.conftest import make_account
import pytest
from app.services.llm import LLMError

def test_intents_are_saved_with_category_and_score(llm, db, account_in_db):
    llm.respond_intents(("Sales automation", 70), ("Security tooling", 40))
    created = generate_buying_intents(db, account_in_db)

    assert len(created) == 2
    rows = db.query(BuyingIntent).order_by(BuyingIntent.id).all()
    assert [(r.intent_category, r.intent_score) for r in rows] == [
        ("Sales automation", 70),
        ("Security tooling", 40),
    ]
    assert all(r.account_id == account_in_db.id for r in rows)


def test_existing_categories_are_not_duplicated(llm, db, account_in_db):
    db.add(BuyingIntent(account_id=account_in_db.id, intent_category="Sales Automation", intent_score=50))
    db.commit()
    db.refresh(account_in_db)

    llm.respond_intents(("  sales automation ", 80), ("Data analytics", 60))  # case/whitespace variant
    created = generate_buying_intents(db, account_in_db)

    assert [c.intent_category for c in created] == ["Data analytics"]
    assert db.query(BuyingIntent).count() == 2


def test_duplicates_inside_one_response_are_collapsed(llm, db, account_in_db):
    llm.respond_intents(("CRM migration", 60), ("crm migration", 55), ("Hiring SDRs", 30))
    created = generate_buying_intents(db, account_in_db)
    assert sorted(c.intent_category for c in created) == ["CRM migration", "Hiring SDRs"]


def test_unparseable_model_output_creates_nothing(llm, db, account_in_db):
    llm.respond_raw(SimpleNamespace(parsed=None, text="garbage"))
    with pytest.raises(LLMError):
        generate_buying_intents(db, account_in_db)
    assert db.query(BuyingIntent).count() == 0


def test_prompt_contains_account_details_and_existing_categories(llm, db, account_in_db):
    db.add(BuyingIntent(account_id=account_in_db.id, intent_category="Cloud migration", intent_score=50))
    db.commit()
    db.refresh(account_in_db)
    llm.respond_intents(("New thing", 10))

    generate_buying_intents(db, account_in_db)

    prompt = llm.calls[0]["contents"]
    assert "Acme" in prompt and "acme.com" in prompt and "SaaS" in prompt
    assert "cloud migration" in prompt.lower()


def test_intent_generation_requests_structured_json(llm, db, account_in_db):
    llm.respond_intents(("X", 10))
    generate_buying_intents(db, account_in_db)
    config = llm.calls[0]["config"]
    assert config.response_mime_type == "application/json"
    assert config.response_schema is not None



def test_brief_text_is_stripped_and_tied_to_account(llm, account_in_db):
    llm.respond_text("  ## Brief\nHello  ")
    brief = generate_outreach_brief(account_in_db)
    assert isinstance(brief, OutreachBrief)
    assert brief.account_id == account_in_db.id
    assert brief.brief_content == "## Brief\nHello"


def test_brief_prompt_includes_intents(llm, db, account_in_db):
    db.add(BuyingIntent(account_id=account_in_db.id, intent_category="Cloud migration", intent_score=50))
    db.commit()
    db.refresh(account_in_db)
    llm.respond_text("ok")

    generate_outreach_brief(account_in_db)

    prompt = llm.calls[0]["contents"]
    assert "Acme" in prompt and "Cloud migration" in prompt


def test_brief_prompt_falls_back_when_no_intents(llm, account_in_db):
    llm.respond_text("ok")
    generate_outreach_brief(account_in_db)
    assert "General market research" in llm.calls[0]["contents"]


def test_brief_prompt_handles_missing_optional_fields(llm, db):
    account = make_account(db, name="Bare", domain="bare.io", industry=None, employee_count=None)
    llm.respond_text("ok")
    generate_outreach_brief(account)
    assert "Unknown" in llm.calls[0]["contents"]
