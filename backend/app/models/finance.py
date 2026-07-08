import uuid
from datetime import date, datetime

from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, String, Boolean

from app.db.session import Base
from app.db.types import GUID


class Transaction(Base):
    """A single financial transaction, ingested via the Account Aggregator
    framework, receipt OCR, or manual/voice entry."""

    __tablename__ = "transactions"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(GUID(), index=True, nullable=False)
    user_id = Column(GUID(), ForeignKey("users.id"), index=True, nullable=False)

    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="INR")
    merchant = Column(String(255), nullable=True)
    raw_description = Column(String(512), nullable=True)
    category = Column(String(64), nullable=True, index=True)
    category_confidence = Column(Float, nullable=True)

    source = Column(String(32), default="aa")  # aa | receipt_ocr | manual | voice
    txn_date = Column(Date, default=date.today)
    is_anomaly = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)


class Budget(Base):
    __tablename__ = "budgets"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(GUID(), index=True, nullable=False)
    user_id = Column(GUID(), ForeignKey("users.id"), index=True, nullable=False)

    category = Column(String(64), nullable=False)
    monthly_limit = Column(Float, nullable=False)
    is_adaptive = Column(Boolean, default=True)  # auto-adjusted vs user-fixed
    created_at = Column(DateTime, default=datetime.utcnow)


class Goal(Base):
    """Goal-based budgeting target, e.g. 'save ₹50,000 in 3 months'."""

    __tablename__ = "goals"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(GUID(), index=True, nullable=False)
    user_id = Column(GUID(), ForeignKey("users.id"), index=True, nullable=False)

    name = Column(String(128), nullable=False)
    target_amount = Column(Float, nullable=False)
    target_date = Column(Date, nullable=False)
    saved_so_far = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class Investment(Base):
    """User portfolio holding — mutual funds, equity, debt, etc."""

    __tablename__ = "investments"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(GUID(), index=True, nullable=False)
    user_id = Column(GUID(), ForeignKey("users.id"), index=True, nullable=False)

    name = Column(String(128), nullable=False)
    type = Column(String(32), nullable=False)  # mutual_fund | equity | debt | gold | crypto
    amount = Column(Float, nullable=False)
    current_value = Column(Float, nullable=False)
    notes = Column(String(256), nullable=True)
    purchase_date = Column(Date, default=date.today)
    created_at = Column(DateTime, default=datetime.utcnow)
