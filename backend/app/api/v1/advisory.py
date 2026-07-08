from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.finance import Budget, Transaction
from app.models.user import User
from app.schemas.schemas import AdvisorQuery, AdvisorResponse
from app.services.rag_advisor import ask_advisor

router = APIRouter(prefix="/advisor", tags=["Advisory/LLM Service"])


@router.post("/chat", response_model=AdvisorResponse)
def chat(
    payload: AdvisorQuery,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    month_start = date.today().replace(day=1)
    txns = (
        db.query(Transaction)
        .filter(Transaction.user_id == current_user.id, Transaction.txn_date >= month_start)
        .order_by(Transaction.txn_date.desc())
        .limit(50)
        .all()
    )
    budgets = db.query(Budget).filter(Budget.user_id == current_user.id).all()

    txn_dicts = [
        {"txn_date": str(t.txn_date), "amount": t.amount, "merchant": t.merchant, "category": t.category}
        for t in txns
    ]
    budget_dicts = [{"category": b.category, "monthly_limit": b.monthly_limit} for b in budgets]

    answer = ask_advisor(payload.message, txn_dicts, budget_dicts)
    return AdvisorResponse(answer=answer, used_context=[f"{len(txns)} transactions", f"{len(budgets)} budgets"])
