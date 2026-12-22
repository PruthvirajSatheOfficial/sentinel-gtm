import datetime
from typing import List, Optional
import re
from pydantic import BaseModel, ConfigDict, Field, field_validator

def normalize_domain(value: str) -> str:
    domain = value.strip().lower().split("://")[-1].split("/")[0].removeprefix("www.")

    pattern = r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?"

    if not re.fullmatch(pattern, domain):
        raise ValueError("Invalid domain")

    return domain


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    domain: str
    industry: Optional[str] = Field(default=None, max_length=100)
    employee_count: Optional[int] = Field(default=None, ge=0)

    @field_validator("domain")
    @classmethod
    def clean_domain(cls, value: str) -> str:
        return normalize_domain(value)


class AccountUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    domain: Optional[str] = None
    industry: Optional[str] = None
    employee_count: Optional[int] = Field(default=None, ge=0)

    @field_validator("name", "domain")
    @classmethod
    def not_null(cls, value, info):
        if value is None:
            raise ValueError("Field cannot be null")
        return normalize_domain(value) if info.field_name == "domain" else value


class Account(ORMModel):
    id: int
    name: str
    domain: str
    industry: Optional[str] = None
    employee_count: Optional[int] = None
    created_at: datetime.datetime


class BuyingIntent(ORMModel):
    id: int
    account_id: int
    intent_score: int
    intent_category: str
    created_at: datetime.datetime


class OutreachBrief(ORMModel):
    id: int
    account_id: int
    brief_content: str
    created_at: datetime.datetime


class BuyingIntentCreate(BaseModel):
    intent_score: int = Field(ge=0, le=100)
    intent_category: str


class IntentListResponse(BaseModel):
    intents: List[BuyingIntentCreate]