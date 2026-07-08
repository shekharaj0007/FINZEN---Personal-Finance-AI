from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.finance import Budget, Investment, Transaction
from app.models.user import User
from app.schemas.schemas import DashboardSummary
from app.services.forecasting import days_remaining_in_month, forecast_month_end_balance

router = APIRouter(prefix="/analytics", tags=["Analytics & Prediction"])


def _compute_balance(db: Session, user_id) -> float:
    income = db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).filter(
        Transaction.user_id == user_id, Transaction.amount > 0
    ).scalar()
    expenses = db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).filter(
        Transaction.user_id == user_id, Transaction.amount < 0
    ).scalar()
    return float(income) + float(expenses)


def _health_score(savings_rate: float, budget_count: int, has_investments: bool) -> int:
    score = 50
    if savings_rate >= 20:
        score += 25
    elif savings_rate >= 10:
        score += 15
    elif savings_rate > 0:
        score += 5
    if budget_count >= 3:
        score += 10
    if has_investments:
        score += 15
    return min(score, 100)


@router.get("/summary", response_model=DashboardSummary)
def summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    month_start = date.today().replace(day=1)
    uid = current_user.id

    total_income = db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).filter(
        Transaction.user_id == uid, Transaction.amount > 0
    ).scalar()
    total_expenses = abs(db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).filter(
        Transaction.user_id == uid, Transaction.amount < 0
    ).scalar())

    monthly_income = db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).filter(
        Transaction.user_id == uid, Transaction.amount > 0, Transaction.txn_date >= month_start
    ).scalar()
    monthly_expenses = abs(db.query(func.coalesce(func.sum(Transaction.amount), 0.0)).filter(
        Transaction.user_id == uid, Transaction.amount < 0, Transaction.txn_date >= month_start
    ).scalar())

    balance = float(total_income) - total_expenses
    monthly_balance = float(monthly_income) - monthly_expenses
    savings_rate = (monthly_balance / float(monthly_income) * 100) if monthly_income else 0

    budget_count = db.query(Budget).filter(Budget.user_id == uid).count()
    has_inv = db.query(Investment).filter(Investment.user_id == uid).count() > 0

    return DashboardSummary(
        total_income=round(float(total_income), 2),
        total_expenses=round(total_expenses, 2),
        balance=round(balance, 2),
        monthly_income=round(float(monthly_income), 2),
        monthly_expenses=round(monthly_expenses, 2),
        monthly_balance=round(monthly_balance, 2),
        savings_rate=round(savings_rate, 1),
        financial_health_score=_health_score(savings_rate, budget_count, has_inv),
    )


@router.get("/forecast")
def spending_forecast(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    month_start = date.today().replace(day=1)
    txns = (
        db.query(Transaction)
        .filter(Transaction.user_id == current_user.id, Transaction.txn_date >= month_start, Transaction.amount < 0)
        .all()
    )
    if not txns:
        return {"message": "Not enough transactions this month to forecast yet."}

    days_elapsed = max((date.today() - month_start).days, 1)
    daily_totals: dict[str, float] = {}
    for t in txns:
        daily_totals[str(t.txn_date)] = daily_totals.get(str(t.txn_date), 0.0) + abs(t.amount)

    current_balance = _compute_balance(db, current_user.id)
    result = forecast_month_end_balance(current_balance, list(daily_totals.values()), days_remaining_in_month())

    return {
        "projected_month_end_balance": result.projected_month_end_balance,
        "projected_shortfall": result.projected_shortfall,
        "message": result.message,
        "current_balance": current_balance,
    }
