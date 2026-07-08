import uuid
from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field


# ---- Auth ----
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str | None = None


class UserOut(BaseModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str | None
    is_active: bool

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---- Transactions ----
class TransactionCreate(BaseModel):
    amount: float
    merchant: str | None = None
    raw_description: str | None = None
    txn_date: date | None = None
    source: str = "manual"


class TransactionOut(BaseModel):
    id: uuid.UUID
    amount: float
    merchant: str | None
    category: str | None
    category_confidence: float | None
    source: str
    txn_date: date
    is_anomaly: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ---- Budgets & Goals ----
class BudgetOut(BaseModel):
    id: uuid.UUID
    category: str
    monthly_limit: float
    is_adaptive: bool

    class Config:
        from_attributes = True


class GoalCreate(BaseModel):
    name: str
    target_amount: float
    target_date: date


class GoalOut(BaseModel):
    id: uuid.UUID
    name: str
    target_amount: float
    target_date: date
    saved_so_far: float

    class Config:
        from_attributes = True


# ---- Advisory chat ----
class AdvisorQuery(BaseModel):
    message: str


class AdvisorResponse(BaseModel):
    answer: str
    used_context: list[str] = []


# ---- Investments ----
class InvestmentCreate(BaseModel):
    name: str
    type: str = "mutual_fund"
    amount: float
    current_value: float | None = None
    notes: str | None = None
    purchase_date: date | None = None


class InvestmentOut(BaseModel):
    id: uuid.UUID
    name: str
    type: str
    amount: float
    current_value: float
    notes: str | None
    purchase_date: date

    class Config:
        from_attributes = True


class BudgetCreate(BaseModel):
    category: str
    monthly_limit: float
    is_adaptive: bool = True


# ---- Analytics ----
class DashboardSummary(BaseModel):
    total_income: float
    total_expenses: float
    balance: float
    monthly_income: float
    monthly_expenses: float
    monthly_balance: float
    savings_rate: float
    financial_health_score: int
