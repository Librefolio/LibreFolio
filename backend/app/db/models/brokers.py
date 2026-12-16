"""Brokers and who can access them.

Part of the ``backend.app.db.models`` package (split from the former ``db/models.py``, lane K8 of 1.5); the
conventions of every model are in the package docstring.
"""

from datetime import date as date_type
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Column,
    Enum,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlmodel import Field, SQLModel

from backend.app.db.models.enums import UserRole
from backend.app.db.utc_datetime import UtcDateTime
from backend.app.utils.datetime_utils import utcnow

# ============================================================================
# BROKER MODELS
# ============================================================================


class Broker(SQLModel, table=True):
    """
    Broker/platform where assets are held.

    Examples: Interactive Brokers, Degiro, Recrowd, etc.

    Flags:
    - allow_cash_overdraft: If True, cash balance can go negative (margin/leveraged trading)
    - allow_asset_shorting: If True, asset quantity can go negative (short selling)
    - is_active: If False, the account is closed in reality (but we keep historical data)
    """

    __tablename__ = "brokers"
    __table_args__ = {"sqlite_autoincrement": True}  # ids leave the backend: never reuse one (plan 34)

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, nullable=False)
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    portal_url: Optional[str] = Field(default=None)
    icon_url: Optional[str] = Field(default=None, description="Custom icon URL for the broker")
    default_import_plugin: Optional[str] = Field(default=None, description="Default BRIM plugin for importing transactions")

    # New flags for advanced trading scenarios
    allow_cash_overdraft: bool = Field(default=False, sa_column_kwargs={"server_default": text("0")}, description="Allow leveraged buying (negative cash balance)")
    allow_asset_shorting: bool = Field(default=False, sa_column_kwargs={"server_default": text("0")}, description="Allow short selling (negative asset quantities)")

    # Account status
    is_active: bool = Field(default=True, sa_column_kwargs={"server_default": text("1")}, description="Whether the broker account is currently active")
    opened_at: Optional[date_type] = Field(default=None, description="Date when the account was opened in reality")

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)

    # The broker's operating profile (project 67, P1): order modes, fees, conversion mode and tax regime, as the canonical
    # JSON text of ``schemas/broker_profile.BrokerOperatingProfile``; NULL = no profile. Added by migration 006. Read and
    # written only through ``stored_operating_profile`` / ``operating_profile_text``, which tolerate a text they cannot read.
    operating_profile: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))


class BrokerUserAccess(SQLModel, table=True):
    """
    Many-to-many relationship between Users and Brokers with role-based access.

    Defines which users can access which brokers and with what permissions.

    share_percentage: Ownership fraction (0.00 to 1.00) used for portfolio aggregation.
    - OWNER: defaults to 1.00 (can be reduced for co-ownership, e.g., joint accounts)
    - EDITOR: defaults to 0.00 (delegated operator, e.g., spouse or financial advisor)
    - VIEWER: defaults to 0.00 (e.g., accountant, read-only)
    - Sum of share_percentage across users for a broker MUST NOT exceed 1.00.
      The backend validates this constraint on add/update operations.
    - Sum CAN be less than 1.00 (e.g., co-owned account where co-owner is not in the system).
    - The API sends and receives this value as-is (0-1 fraction).
      The frontend converts to/from percentage for display purposes.
    """

    __tablename__ = "broker_user_access"
    __table_args__ = (
        UniqueConstraint("user_id", "broker_id", name="uq_broker_user_access"),
        CheckConstraint(
            "share_percentage >= 0 AND share_percentage <= 1",
            name="ck_broker_user_access_share_percentage",
        ),
        CheckConstraint("role IN ('OWNER', 'EDITOR', 'VIEWER')", name="chk_broker_user_access_role"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", ondelete="CASCADE", nullable=False)
    broker_id: int = Field(foreign_key="brokers.id", ondelete="CASCADE", nullable=False, index=True)
    role: UserRole = Field(default=UserRole.VIEWER, sa_type=Enum(UserRole, length=10), sa_column_kwargs={"server_default": text("'VIEWER'")})  # VARCHAR(10), as 001
    share_percentage: Decimal = Field(
        default=Decimal("1"),
        sa_column=Column(Numeric(7, 6), nullable=False, default=1, server_default=text("1")),
        description="Ownership fraction (0.000000 to 1.000000) for portfolio aggregation",
    )

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
