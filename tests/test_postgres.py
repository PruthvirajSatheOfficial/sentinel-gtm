import os
from uuid import uuid4
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models.gtm_models import Account, Signal


@pytest.fixture
def postgres_db():
    url = os.getenv("POSTGRES_TEST_URL")

    if not url:
        pytest.skip("PostgreSQL test database not configured")

    engine = create_engine(url, pool_pre_ping=True)

    try:
        with Session(engine) as db:
            yield db
            db.rollback()
    finally:
        engine.dispose()


def test_account_creation(postgres_db):
    account = Account(
        name="Test Company",
        domain=f"{uuid4().hex}.example.com",
    )

    postgres_db.add(account)
    postgres_db.flush()
    postgres_db.refresh(account)

    assert account.id is not None


def test_duplicate_domain(postgres_db):
    domain = f"{uuid4().hex}.example.com"

    postgres_db.add(Account(name="First", domain=domain))
    postgres_db.flush()

    postgres_db.add(Account(name="Second", domain=domain))

    with pytest.raises(IntegrityError):
        postgres_db.flush()

    postgres_db.rollback()

    assert postgres_db.scalar(
        select(Account).where(Account.domain == domain)
    ) is None


def test_foreign_key_constraint(postgres_db):
    postgres_db.add(
        Signal(
            account_id=-1,
            source="test",
            signal_type="demo_request",
        )
    )

    with pytest.raises(IntegrityError):
        postgres_db.flush()

    postgres_db.rollback()