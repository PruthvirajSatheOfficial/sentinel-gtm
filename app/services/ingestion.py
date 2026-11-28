import datetime

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.models.gtm_models import Account, Signal
from app.schemas.signal_schemas import IngestResult, SignalIn
from app.services.scoring import as_utc, is_hot, score_signals
from app.services.webhook import send_hot_lead_alert


def account_score(db: Session, account_id: int) -> int:
    return score_signals(db.query(Signal).filter(Signal.account_id == account_id).all())


def ingest_signals(db: Session, events: list[SignalIn], source: str, tasks: BackgroundTasks) -> IngestResult:
    result = IngestResult()
    touched: dict[int, tuple[Account, bool]] = {}

    for event in events:
        if event.external_id and db.query(Signal.id).filter(Signal.external_id == event.external_id).first():
            result.duplicates += 1
            continue

        account = db.query(Account).filter(Account.domain == event.domain).first()
        if account is None:
            account = Account(name=event.company_name or event.domain, domain=event.domain)
            db.add(account)
            db.flush()
            result.accounts_created += 1

        if account.id not in touched:
            touched[account.id] = (account, is_hot(account_score(db, account.id)))

        db.add(Signal(
            account_id=account.id,
            source=source,
            signal_type=event.signal_type.value,
            title=event.title,
            external_id=event.external_id or None,
            occurred_at=as_utc(event.occurred_at or datetime.datetime.now(datetime.timezone.utc)),
        ))
        db.flush()
        result.accepted += 1

    alerts = []
    for account, was_hot in touched.values():
        score = account_score(db, account.id)
        if not was_hot and is_hot(score):
            alerts.append({"event": "hot_lead", "account_id": account.id, "domain": account.domain, "score": score})

    db.commit()
    for alert in alerts:
        tasks.add_task(send_hot_lead_alert, alert)
    return result