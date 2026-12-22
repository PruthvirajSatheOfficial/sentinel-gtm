import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.gtm_schemas import ORMModel, normalize_domain


class SignalType(str, Enum):
    website_visit = "website_visit"
    content_download = "content_download"
    pricing_view = "pricing_view"
    demo_request = "demo_request"
    job_posting = "job_posting"
    funding_round = "funding_round"


class SignalIn(BaseModel):
    domain: str
    signal_type: SignalType
    company_name: Optional[str] = Field(default=None, max_length=200)
    title: Optional[str] = Field(default=None, max_length=500)
    external_id: Optional[str] = Field(default=None, max_length=255)
    occurred_at: Optional[datetime.datetime] = None

    @field_validator("occurred_at")
    @classmethod
    def validate_timestamp(cls, value):
        if value is None:
            return value

        if value.tzinfo is None:
            value = value.replace(tzinfo=datetime.timezone.utc)

        if value > datetime.datetime.now(datetime.timezone.utc):
            raise ValueError("Signal timestamp cannot be in the future")

        return value

    @field_validator("domain")
    @classmethod
    def clean_domain(cls, value: str) -> str:
        return normalize_domain(value)

class SignalBatch(BaseModel):
    events: List[SignalIn] = Field(min_length=1, max_length=500)


class Signal(ORMModel):
    id: int
    source: str
    signal_type: str
    title: Optional[str] = None
    occurred_at: datetime.datetime


class IngestResult(BaseModel):
    accepted: int = 0
    duplicates: int = 0
    accounts_created: int = 0
    errors: List[str] = []


class AccountInsight(BaseModel):
    account_id: int
    name: str
    domain: str
    score: int
    is_hot: bool
    signals: List[Signal] = []