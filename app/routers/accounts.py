from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import require_api_key
from app.db.database import get_db
from app.models.gtm_models import Account
from app.routers.dependencies import get_account_or_404
from app.schemas import gtm_schemas as schemas

router = APIRouter(prefix="/accounts", tags=["Accounts"])


def commit_account(db: Session, account: Account) -> Account:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Account with this domain already exists")
    db.refresh(account)
    return account


@router.post("/create", response_model=schemas.Account, status_code=201, dependencies=[Depends(require_api_key)])
def create_account(payload: schemas.AccountCreate, db: Session = Depends(get_db)):
    account = Account(**payload.model_dump())
    db.add(account)
    return commit_account(db, account)


@router.get("/", response_model=List[schemas.Account])
def list_accounts(skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    return db.query(Account).order_by(Account.id).offset(skip).limit(limit).all()


@router.get("/{account_id}", response_model=schemas.Account)
def get_account(account: Account = Depends(get_account_or_404)):
    return account


@router.put("/{account_id}", response_model=schemas.Account, dependencies=[Depends(require_api_key)])
def update_account(
    payload: schemas.AccountUpdate,
    account: Account = Depends(get_account_or_404),
    db: Session = Depends(get_db),
):
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(account, key, value)
    return commit_account(db, account)


@router.delete("/{account_id}", status_code=204, dependencies=[Depends(require_api_key)])
def delete_account(account: Account = Depends(get_account_or_404), db: Session = Depends(get_db)):
    db.delete(account)
    db.commit()