import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["GEMINI_API_KEY"] = "test-key"
os.environ["GOOGLE_API_KEY"] = "test-key"
os.environ["INGESTION_API_KEY"] = "test-key"
os.environ["WEBHOOK_URL"] = ""
os.environ["INBOUND_WEBHOOK_SECRET"] = ""
os.environ["DEDUPLICATION_THRESHOLD"] = "0.9"
os.environ["HOT_LEAD_THRESHOLD"] = "0.75"

from types import SimpleNamespace
from typing import Any
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.db.database import Base, get_db
from app.main import app
from app.models.gtm_models import Account
from app.schemas.gtm_schemas import BuyingIntentCreate, IntentListResponse
from app.services import llm as llm_service
from tests.contract import AUTH_HEADERS, CREATE_ACCOUNT_URL


class FakeModels:
    def __init__(self):
        self.calls: list[dict[str, Any]] = []
        self.response: Any = None
        self.error: Exception | None = None

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.response


class FakeLLM:
    def __init__(self):
        self.models = FakeModels()

    @property
    def calls(self):
        return self.models.calls

    def respond_intents(self, *pairs):
        parsed = IntentListResponse(
            intents=[BuyingIntentCreate(intent_score=s, intent_category=c) for c, s in pairs]
        )
        self.models.response = SimpleNamespace(parsed=parsed, text=None)

    def respond_text(self, text):
        self.models.response = SimpleNamespace(text=text, parsed=None)

    def respond_raw(self, response):
        self.models.response = response

    def fail(self, exc):
        self.models.error = exc


@pytest.fixture()
def session_factory():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, autocommit=False)
    engine.dispose()


@pytest.fixture()
def db(session_factory):
    session = session_factory()
    yield session
    session.close()


def _make_client(session_factory, raise_server_exceptions=True):
    def override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app, headers=AUTH_HEADERS, raise_server_exceptions=raise_server_exceptions)


@pytest.fixture()
def client(session_factory):
    yield _make_client(session_factory)
    app.dependency_overrides.clear()


@pytest.fixture()
def client_500(session_factory):
    yield _make_client(session_factory, raise_server_exceptions=False)
    app.dependency_overrides.clear()


@pytest.fixture()
def llm(monkeypatch):
    fake = FakeLLM()
    monkeypatch.setattr(llm_service, "get_client", lambda: fake)
    return fake


def make_account(db, name="Acme", domain="acme.com", industry: str | None = "SaaS", employee_count: int | None = 100):
    account = Account(name=name, domain=domain, industry=industry, employee_count=employee_count)
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


@pytest.fixture()
def account_in_db(db):
    return make_account(db)


@pytest.fixture()
def account_id(client):
    response = client.post(CREATE_ACCOUNT_URL, json={"name": "Acme", "domain": "acme.com", "industry": "SaaS"})
    assert response.status_code in (200, 201), response.text
    return response.json()["id"]