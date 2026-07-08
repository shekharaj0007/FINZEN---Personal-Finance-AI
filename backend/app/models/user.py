import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, String

from app.db.session import Base
from app.db.types import GUID


class Tenant(Base):
    """A licensed partner (bank/NBFC) in the white-label B2B2C model, or the
    default consumer app itself. Every row in the system is scoped to one."""

    __tablename__ = "tenants"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    slug = Column(String(64), unique=True, nullable=False, index=True)
    display_name = Column(String(128), nullable=False)
    is_white_label = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(GUID(), index=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(128), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
