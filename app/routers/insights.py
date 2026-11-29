from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, selectinload

from app.db.database import get_db
from app.models.gtm_models import Account
from app.routers.dependencies import get_account_or_404
from app.schemas.signal_schemas import AccountInsight
from app.services.scoring import as_utc, is_hot, score_signals

router = APIRouter(prefix="/insights", tags=["Insights"])


def build_insight(account: Account, include_signals: bool = False) -> AccountInsight:
    score = score_signals(account.signals)
    recent = sorted(account.signals, key=lambda s: as_utc(s.occurred_at), reverse=True)[:20]
    return AccountInsight(
        account_id=account.id,
        name=account.name,
        domain=account.domain,
        score=score,
        is_hot=is_hot(score),
        signals=recent if include_signals else [],
    )


@router.get("/hot-leads", response_model=List[AccountInsight])
def hot_leads(limit: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    accounts = db.query(Account).options(selectinload(Account.signals)).all()
    insights = [build_insight(account) for account in accounts]
    return sorted((i for i in insights if i.is_hot), key=lambda i: i.score, reverse=True)[:limit]


@router.get("/accounts/{account_id}", response_model=AccountInsight)
def account_insight(account: Account = Depends(get_account_or_404)):
    return build_insight(account, include_signals=True)