from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.core import config
from app.core.security import require_api_key
from app.db.database import get_db
from app.models.gtm_models import Account
from app.routers.dependencies import get_account_or_404
from app.schemas.gtm_schemas import BuyingIntent
from app.services.buying import generate_buying_intents
from app.services.webhook import send_hot_lead_alert

router = APIRouter(prefix="/buying_intents", tags=["Buying Intents"])


@router.get("/{account_id}", response_model=List[BuyingIntent])
def get_buying_intents(account: Account = Depends(get_account_or_404)):
    return account.buying_intents


@router.post("/{account_id}", response_model=List[BuyingIntent], dependencies=[Depends(require_api_key)])
def create_buying_intents(
    background_tasks: BackgroundTasks,
    account: Account = Depends(get_account_or_404),
    db: Session = Depends(get_db),
):
    intents = generate_buying_intents(db, account)
    for intent in intents:
        if intent.intent_score / 100 >= config.HOT_LEAD_THRESHOLD:
            background_tasks.add_task(
                send_hot_lead_alert,
                {
                    "event": "hot_lead",
                    "account_id": account.id,
                    "domain": account.domain,
                    "intent_category": intent.intent_category,
                    "intent_score": intent.intent_score,
                },
            )
    return intents