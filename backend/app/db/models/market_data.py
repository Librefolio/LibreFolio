"""Prices, asset events, FX rates and FX conversion routes.

Part of the ``backend.app.db.models`` package (split from the former ``db/models.py``, lane K8 of 1.5); the
conventions of every model are in the package docstring.
"""

import json
from datetime import date as date_type
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import field_validator
from sqlalchemy import (
    CheckConstraint,
    Column,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlmodel import Field, SQLModel

from backend.app.db.models.enums import AssetEventType, _validate_currency_field
from backend.app.db.real_decimal import RealDecimal
from backend.app.db.utc_datetime import UtcDateTime
from backend.app.utils.datetime_utils import utcnow

# ============================================================================
# PRICE AND FX MODELS
# ============================================================================


class PriceHistory(SQLModel, table=True):
    """
    Daily price points for assets.

    Daily-point policy:
    - Exactly one record per (asset_id, date)
    - No intraday data
    - Upsert behavior: updates replace existing record for that day
    - For today: multiple updates allowed
    - For past dates: insert if missing, avoid overwrites
    """

    __tablename__ = "price_history"
    __table_args__ = (UniqueConstraint("asset_id", "date", name="uq_price_history_asset_date"),)

    id: Optional[int] = Field(default=None, primary_key=True)

    asset_id: int = Field(foreign_key="assets.id", ondelete="CASCADE", nullable=False)
    date: date_type = Field(nullable=False)

    open: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 12)))
    high: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 12)))
    low: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 12)))
    close: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 12)))
    volume: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 0)))

    currency: str = Field(nullable=False)  # ISO 4217
    source_plugin_key: str = Field(nullable=False)
    # When the row last changed, not when it was last read: a live quote equal to today's row stamps nothing (MF-FA).
    # It feeds the price fingerprint (COUNT + MAX(fetched_at)) of the portfolio engine and report caches.
    fetched_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)

    @field_validator("currency", mode="before")
    @classmethod
    def validate_currency(cls, v: Any) -> str:
        """Validate currency against ISO 4217."""
        return _validate_currency_field(v)


class AssetEvent(SQLModel, table=True):
    """
    Asset-level events that affect pricing or generate distributions.

    Source of truth: provider configuration (provider_params) or external API.
    Persisted in DB by sync layer for efficient querying.

    Events are NOT transactions — they describe what happens to the asset globally,
    not what happens in a user's portfolio. The portfolio reads these events
    for display, smart assistant suggestions, and ex-date price adjustments.

    No UniqueConstraint: auto-generated and manual events can coexist on the
    same (asset_id, date, type). Dedup is managed by provider_assignment_id
    (NULL = manual, non-NULL = auto-generated).
    """

    __tablename__ = "asset_events"
    __table_args__ = (
        Index("idx_asset_event_asset_date", "asset_id", "date"),
        Index("idx_asset_event_asset_type_date", "asset_id", "type", "date"),
        Index("idx_asset_event_provider_assignment", "provider_assignment_id"),
        {"sqlite_autoincrement": True},  # ids leave the backend: never reuse one (plan 34)
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    asset_id: int = Field(foreign_key="assets.id", ondelete="CASCADE", nullable=False)
    date: date_type = Field(nullable=False)
    type: AssetEventType = Field(sa_type=Enum(AssetEventType, length=None), nullable=False)  # VARCHAR, as 001 declares it
    # W-B60: read back as the decimal written, as Transaction.amount. Same DDL, NUMERIC(18, 6).
    value: Decimal = Field(sa_column=Column(RealDecimal(18, 6), nullable=False))
    currency: str = Field(nullable=False)
    provider_assignment_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey("asset_provider_assignments.id", ondelete="CASCADE"),
            nullable=True,
        ),
        description="FK to provider config that generated this event. NULL = user-created manual event.",
    )
    notes: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)

    @field_validator("currency", mode="before")
    @classmethod
    def validate_currency(cls, v: Any) -> str:
        return _validate_currency_field(v)


class FxRate(SQLModel, table=True):
    """
    Daily foreign exchange rates.

    Daily-point policy:
    - Exactly one record per (date, base, quote)
    - No intraday data
    - Interpretation: 1 base = rate * quote
    - Reverse rate computed as 1/rate in services
    - Upsert behavior: same as PriceHistory

    Example: date='2025-01-15', base='EUR', quote='USD', rate=1.09
    Means: 1 EUR = 1.09 USD

    Important: To prevent duplicates (EUR/USD and USD/EUR both existing),
    we enforce base < quote alphabetically via CHECK constraint.
    Always store the pair in alphabetical order.
    """

    __tablename__ = "fx_rates"
    __table_args__ = (
        UniqueConstraint("date", "base", "quote", name="uq_fx_rates_date_base_quote"),
        CheckConstraint("base < quote", name="ck_fx_rates_base_less_than_quote"),
        Index("idx_fx_rates_base_quote_date", "base", "quote", "date"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)

    date: date_type = Field(nullable=False)
    base: str = Field(nullable=False)  # ISO 4217
    quote: str = Field(nullable=False)  # ISO 4217
    rate: Decimal = Field(sa_column=Column(RealDecimal(24, 10), nullable=False))

    source: str = Field(default="ECB")
    fetched_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)

    @field_validator("base", "quote", mode="before")
    @classmethod
    def validate_currencies(cls, v: Any) -> str:
        """Validate base/quote against ISO 4217."""
        return _validate_currency_field(v)


class FxConversionRoute(SQLModel, table=True):
    """
    Configuration table: conversion routes for FX currency pairs.

    Each route describes HOW to obtain the rate for a currency pair.
    Routes are stored as a chain of steps (chain_steps JSON):
    - 1-step chain = direct conversion (e.g., EUR→USD via ECB)
    - Multi-step chain = indirect conversion (e.g., RON→EUR→USD via ECB+ECB)

    The pair (base, quote) is always in alphabetical order (base < quote),
    consistent with fx_rates table.

    Priority field allows fallback routes:
    - priority=1: Primary route (used by default)
    - priority=2: Fallback route (if primary fails)
    - priority=3+: Additional fallbacks

    chain_steps JSON format:
    - 1-step: [{"from": "EUR", "to": "USD", "provider": "ECB"}]
    - Multi-step: [{"from": "RON", "to": "EUR", "provider": "ECB"},
                    {"from": "EUR", "to": "USD", "provider": "ECB"}]
    - MANUAL: [{"from": "NOK", "to": "SEK", "provider": "MANUAL"}]
    """

    __tablename__ = "fx_conversion_routes"
    __table_args__ = (
        UniqueConstraint("base", "quote", "priority", name="uq_route_base_quote_priority"),
        CheckConstraint("base < quote", name="ck_route_base_less_than_quote"),
        {"sqlite_autoincrement": True},  # ids leave the backend: never reuse one (plan 34)
    )

    id: Optional[int] = Field(default=None, primary_key=True)

    base: str = Field(nullable=False, min_length=3, max_length=3, sa_type=String)  # VARCHAR, as 001 declares it
    quote: str = Field(nullable=False, min_length=3, max_length=3, sa_type=String)

    priority: int = Field(default=1, ge=1, sa_column_kwargs={"server_default": text("1")}, description="Priority level (1=primary, 2=fallback, etc.)")

    chain_steps: str = Field(
        sa_column=Column(Text, nullable=False),
        description="JSON array of conversion steps [{from, to, provider}, ...]",
    )

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)

    @field_validator("base", "quote", mode="before")
    @classmethod
    def validate_currencies(cls, v: Any) -> str:
        """Validate base/quote against ISO 4217."""
        return _validate_currency_field(v)

    @property
    def parsed_steps(self) -> list[dict]:
        """Parse chain_steps JSON string into a list of dicts."""
        return json.loads(self.chain_steps)

    @property
    def is_chain(self) -> bool:
        """True if this route has more than 1 step (multi-step chain)."""
        return len(self.parsed_steps) > 1

    @property
    def providers_used(self) -> set[str]:
        """Configured provider membership, including MANUAL; not ordered fetch provenance."""
        return {step["provider"] for step in self.parsed_steps}
