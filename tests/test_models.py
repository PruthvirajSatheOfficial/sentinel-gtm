import pytest
from sqlalchemy.exc import IntegrityError

from app.models.gtm_models import Account, BuyingIntent, OutreachBrief
from tests.conftest import make_account


def test_domain_is_unique_at_database_level(db):
    make_account(db, domain="dup.com")
    db.add(Account(name="Other", domain="dup.com"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_intent_score_is_required(db, account_in_db):
    db.add(BuyingIntent(account_id=account_in_db.id, intent_category="CRM"))  # no score
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_deleting_account_cascades_to_children(db, account_in_db):
    db.add(BuyingIntent(account_id=account_in_db.id, intent_category="CRM", intent_score=50))
    db.add(OutreachBrief(account_id=account_in_db.id, brief_content="text"))
    db.commit()

    db.delete(account_in_db)
    db.commit()

    assert db.query(BuyingIntent).count() == 0
    assert db.query(OutreachBrief).count() == 0


def test_created_at_is_set_automatically(db, account_in_db):
    assert account_in_db.created_at is not None
