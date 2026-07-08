"""Seed demo data for FinZen — run after migrations."""
import uuid
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.finance import Budget, Investment, Transaction
from app.models.user import Tenant, User

settings = get_settings()

DEMO_EMAIL = "demo@finzen.app"
DEMO_PASSWORD = "finzen123"


def seed(db: Session) -> dict:
    if db.query(User).filter(User.email == DEMO_EMAIL).first():
        return {"message": "Demo data already exists", "email": DEMO_EMAIL}

    tenant = db.query(Tenant).filter(Tenant.slug == settings.DEFAULT_TENANT).first()
    if not tenant:
        tenant = Tenant(slug=settings.DEFAULT_TENANT, display_name="FinZen Consumer App")
        db.add(tenant)
        db.flush()

    user = User(
        id=uuid.uuid4(),
        tenant_id=tenant.id,
        email=DEMO_EMAIL,
        hashed_password=hash_password(DEMO_PASSWORD),
        full_name="Demo User",
    )
    db.add(user)
    db.flush()

    today = date.today()
    month_start = today.replace(day=1)

    txns = [
        (75000, "Salary Credit", "income", "Salary NEFT", month_start),
        (-8500, "BigBasket", "groceries", "UPI-BIGBASKET", month_start + timedelta(days=2)),
        (-3200, "Uber", "transport", "UPI-UBER", month_start + timedelta(days=5)),
        (-4500, "Amazon", "shopping", "UPI-AMAZON", month_start + timedelta(days=8)),
        (-1200, "Swiggy", "food_dining", "UPI-SWIGGY", month_start + timedelta(days=10)),
        (-2500, "Airtel", "utilities", "AUTO-DEBIT", month_start + timedelta(days=12)),
        (-999, "Netflix", "entertainment", "UPI-NETFLIX", month_start + timedelta(days=15)),
    ]
    for amount, merchant, category, desc, txn_date in txns:
        db.add(Transaction(
            id=uuid.uuid4(), tenant_id=tenant.id, user_id=user.id,
            amount=amount, merchant=merchant, category=category,
            raw_description=desc, source="manual", txn_date=txn_date,
            category_confidence=0.9,
        ))

    for cat, limit in [("food_dining", 8000), ("transport", 5000), ("shopping", 6000), ("groceries", 10000)]:
        db.add(Budget(
            id=uuid.uuid4(), tenant_id=tenant.id, user_id=user.id,
            category=cat, monthly_limit=limit, is_adaptive=True,
        ))

    db.add(Investment(
        id=uuid.uuid4(), tenant_id=tenant.id, user_id=user.id,
        name="Nifty 50 Index Fund", type="mutual_fund", amount=50000, current_value=58000,
    ))
    db.add(Investment(
        id=uuid.uuid4(), tenant_id=tenant.id, user_id=user.id,
        name="PPF Account", type="debt", amount=100000, current_value=112000,
    ))

    db.commit()
    return {"message": "Demo data seeded", "email": DEMO_EMAIL, "password": DEMO_PASSWORD}
