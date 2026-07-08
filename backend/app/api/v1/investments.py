import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.finance import Investment
from app.models.user import User
from app.schemas.schemas import InvestmentCreate, InvestmentOut

router = APIRouter(prefix="/investments", tags=["Portfolio & Investments"])


@router.get("", response_model=list[InvestmentOut])
def list_investments(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Investment).filter(Investment.user_id == current_user.id).order_by(Investment.purchase_date.desc()).all()


@router.post("", response_model=InvestmentOut, status_code=201)
def create_investment(
    payload: InvestmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inv = Investment(
        id=uuid.uuid4(),
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        name=payload.name,
        type=payload.type,
        amount=payload.amount,
        current_value=payload.current_value or payload.amount,
        notes=payload.notes,
        purchase_date=payload.purchase_date or date.today(),
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv


@router.get("/insights")
def investment_insights(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    investments = db.query(Investment).filter(Investment.user_id == current_user.id).all()
    total_invested = sum(i.amount for i in investments)
    total_value = sum(i.current_value for i in investments)
    allocation: dict[str, float] = {}
    for i in investments:
        allocation[i.type] = allocation.get(i.type, 0) + i.current_value

    recommendations = []
    if total_invested == 0:
        recommendations.append({"title": "Start a SIP", "description": "Begin with ₹5,000/month in an index fund", "priority": "high"})
    elif "equity" not in allocation and total_value > 0:
        recommendations.append({"title": "Diversify into equity", "description": "Consider 60-70% equity for long-term goals", "priority": "medium"})

    return {
        "total_invested": round(total_invested, 2),
        "total_portfolio_value": round(total_value, 2),
        "total_returns": round(total_value - total_invested, 2),
        "allocation": allocation,
        "recommendations": recommendations,
        "tax_hints": [
            {"section": "80C", "instrument": "ELSS", "limit": 150000, "used": min(total_invested, 50000)},
            {"section": "80D", "instrument": "Health Insurance", "limit": 25000, "used": 0},
        ],
        "disclaimer": "Informational only — not SEBI-registered investment advice.",
    }


@router.delete("/{investment_id}")
def delete_investment(
    investment_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inv = db.query(Investment).filter(Investment.id == investment_id, Investment.user_id == current_user.id).first()
    if not inv:
        raise HTTPException(404, "Investment not found")
    db.delete(inv)
    db.commit()
    return {"message": "deleted"}
