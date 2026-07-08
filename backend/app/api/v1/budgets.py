import uuid
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.finance import Budget, Goal, Transaction
from app.models.user import User
from app.schemas.schemas import BudgetCreate, BudgetOut, GoalCreate, GoalOut
from app.services.explainability import explain_budget_alert

router = APIRouter(tags=["Budgets, Goals & Insights"])


@router.post("/budgets", response_model=BudgetOut, status_code=201)
def create_budget(payload: BudgetCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    budget = Budget(
        id=uuid.uuid4(),
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        category=payload.category,
        monthly_limit=payload.monthly_limit,
        is_adaptive=payload.is_adaptive,
    )
    db.add(budget)
    db.commit()
    db.refresh(budget)
    return budget


@router.get("/budgets", response_model=list[BudgetOut])
def list_budgets(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Budget).filter(Budget.user_id == current_user.id).all()


@router.get("/budgets/alerts")
def budget_alerts(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Adaptive Budgeting: real-time per-category spend vs limit, with a
    plain-language, explainable reason attached to every alert."""
    budgets = db.query(Budget).filter(Budget.user_id == current_user.id).all()
    alerts = []
    month_start = date.today().replace(day=1)

    for b in budgets:
        spent = (
            db.query(func.coalesce(func.sum(Transaction.amount), 0.0))
            .filter(
                Transaction.user_id == current_user.id,
                Transaction.category == b.category,
                Transaction.txn_date >= month_start,
            )
            .scalar()
        )
        spent = abs(spent)
        if spent >= 0.8 * b.monthly_limit:
            explanation = explain_budget_alert(b.category, spent, b.monthly_limit)
            alerts.append({"category": b.category, **explanation.__dict__})

    return {"alerts": alerts}


@router.post("/goals", response_model=GoalOut, status_code=201)
def create_goal(payload: GoalCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    goal = Goal(
        id=uuid.uuid4(),
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        name=payload.name,
        target_amount=payload.target_amount,
        target_date=payload.target_date,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


@router.get("/goals", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Goal).filter(Goal.user_id == current_user.id).all()


@router.get("/insights/forecast")
def spending_forecast_legacy(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Deprecated — use GET /analytics/forecast. Kept for backward compatibility."""
    from app.api.v1.analytics import spending_forecast
    return spending_forecast(db=db, current_user=current_user)
