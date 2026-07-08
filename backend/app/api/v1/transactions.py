import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.finance import Transaction
from app.models.user import User
from app.schemas.schemas import TransactionCreate, TransactionOut
from app.services.categorization import categorizer
from app.services.forecasting import detect_anomaly

router = APIRouter(prefix="/transactions", tags=["Ingestion & Categorization"])


@router.post("", response_model=TransactionOut, status_code=201)
def create_transaction(
    payload: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Manual/voice-logged transaction. AA-sourced transactions land via the
    Celery ingestion task instead (see workers/tasks.py)."""
    result = categorizer.categorize(payload.merchant, payload.raw_description)

    history = [
        t.amount
        for t in db.query(Transaction)
        .filter(Transaction.user_id == current_user.id, Transaction.category == result.category)
        .limit(100)
        .all()
    ]
    is_anomaly = detect_anomaly(abs(payload.amount), [abs(a) for a in history])

    txn = Transaction(
        id=uuid.uuid4(),
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        amount=payload.amount,
        merchant=payload.merchant,
        raw_description=payload.raw_description,
        category=result.category,
        category_confidence=result.confidence,
        source=payload.source,
        txn_date=payload.txn_date or __import__("datetime").date.today(),
        is_anomaly=is_anomaly,
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


@router.get("", response_model=list[TransactionOut])
def list_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = 50,
):
    return (
        db.query(Transaction)
        .filter(Transaction.user_id == current_user.id)
        .order_by(Transaction.txn_date.desc())
        .limit(limit)
        .all()
    )
