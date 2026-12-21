"""Assets, their provider assignments and their profile (plan 68).

Part of the ``backend.app.db.models`` package (split from the former ``db/models.py``, lane K8 of 1.5); the
conventions of every model are in the package docstring.
"""

from datetime import date as date_type
from datetime import datetime
from typing import Any, List, Optional

from pydantic import field_validator
from sqlalchemy import (
    JSON,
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
from sqlalchemy.ext.compiler import compiles
from sqlmodel import Field, SQLModel

from backend.app.db.models.enums import AssetType, ProviderInputType, _validate_currency_field
from backend.app.db.utc_datetime import UtcDateTime
from backend.app.utils.asset.identifier import normalize_other_identifiers
from backend.app.utils.datetime_utils import utcnow


class _JsonList(JSON):
    """JSON in and out, as ``JSON``; declared ``VARCHAR(100)``, as ``001_initial`` creates ``assets.identifier_other``."""

    cache_ok = True


@compiles(_JsonList, "sqlite")
def _compile_json_list(_type: _JsonList, _compiler: Any, **_kw: Any) -> str:
    return "VARCHAR(100)"


# ============================================================================
# ASSET MODELS
# ============================================================================


class Asset(SQLModel, table=True):
    """
    Asset definition - core metadata container.

    This model stores fundamental asset information independent of pricing logic.
    Provider-specific identification and valuation is handled via asset_provider_assignments table.

    Identifier columns:
    - One column per IdentifierType enum value (identifier_isin, identifier_ticker, etc.)
    - Allows direct search without JOIN to asset_provider_assignments
    - An asset can have multiple identifiers (e.g., both ISIN and TICKER)

    Provider assignments:
    - Use asset_provider_assignments table (1-to-1 relationship)
    - Each asset can have at most one provider for pricing data
    - Provider handles both current and historical data fetching
    - Provider assignment includes identifier, identifier_type, and provider_params

    The description, the countries and the sectors are the asset's profile (``AssetProfileUpdate``, plan 68); the old
    ``classification_params`` column is dropped by migration 006 (D7b).

    Notes:
    - display_name must be unique to avoid user confusion
    """

    __tablename__ = "assets"
    __table_args__ = (
        UniqueConstraint("display_name", name="uq_assets_display_name"),
        Index("ix_assets_identifier_isin", "identifier_isin"),
        Index("ix_assets_identifier_ticker", "identifier_ticker"),
        {"sqlite_autoincrement": True},  # ids leave the backend: never reuse one (plan 34)
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    display_name: str = Field(nullable=False)

    currency: str = Field(nullable=False, description="Asset original currency")  # ISO 4217
    icon_url: Optional[str] = Field(default=None, description="URL to asset icon (local or remote)")

    asset_type: AssetType = Field(default=AssetType.OTHER, sa_type=Enum(AssetType, length=32))  # VARCHAR(32), as 001 declares it
    quote_base_quantity: Optional[int] = Field(default=1, sa_column_kwargs={"server_default": text("1")}, description="How many units the raw market quote refers to (e.g. 100 for bonds quoted on base 100)")

    active: bool = Field(default=True)
    is_benchmark: bool = Field(
        default=False,
        sa_column_kwargs={"server_default": text("0")},
        description="Asset is offered as a comparison benchmark in risk and chart selectors. Shared across users; independent from asset_type, so any asset can serve as a benchmark and INDEX assets are not forced to",
    )
    user_url: Optional[str] = Field(default=None, description="User-defined URL (notes, external dashboard, etc.)")

    # Identifier columns - one per IdentifierType enum value
    # Allows direct search without JOIN to asset_provider_assignments
    identifier_isin: Optional[str] = Field(default=None, max_length=12, description="ISIN code (12 chars)")
    identifier_ticker: Optional[str] = Field(default=None, max_length=20, description="Ticker symbol")
    identifier_cusip: Optional[str] = Field(default=None, max_length=9, description="CUSIP code (9 chars)")
    identifier_sedol: Optional[str] = Field(default=None, max_length=7, description="SEDOL code (7 chars)")
    identifier_figi: Optional[str] = Field(default=None, max_length=12, description="FIGI code (12 chars)")
    identifier_uuid: Optional[str] = Field(default=None, max_length=36, description="UUID for custom assets")
    identifier_other: Optional[List[str]] = Field(default=None, sa_column=Column(_JsonList), description="JSON list of other/soft identifiers (technical codes without a dedicated column + soft broker labels); additive across imports")

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)

    @field_validator("currency", mode="before")
    @classmethod
    def validate_currency(cls, v: Any) -> str:
        """Validate currency against ISO 4217."""
        return _validate_currency_field(v)

    @field_validator("identifier_isin", mode="before")
    @classmethod
    def validate_identifier_isin(cls, v: Any) -> Optional[str]:
        """Validate and normalize ISIN."""
        if v is None or v == "":
            return None
        v = str(v).strip().upper()
        if len(v) != 12:
            raise ValueError("ISIN must be 12 characters")
        return v

    @field_validator("identifier_ticker", mode="before")
    @classmethod
    def validate_identifier_ticker(cls, v: Any) -> Optional[str]:
        """Normalize ticker to uppercase."""
        if v is None or v == "":
            return None
        return str(v).strip().upper()

    @field_validator("identifier_other", mode="before")
    @classmethod
    def validate_identifier_other(cls, v: Any) -> Optional[List[str]]:
        """Coerce str/list/None into a clean, de-duplicated soft-identifier list."""
        return normalize_other_identifiers(v)


# ============================================================================
# ASSET PROVIDER ASSIGNMENT
# ============================================================================


class AssetProviderAssignment(SQLModel, table=True):
    """
    Asset provider assignment (1-to-1 relationship).

    This table assigns pricing providers to assets. Each asset can have
    at most one provider assigned for fetching current and historical prices.

    Fields:
    - identifier: How the provider identifies this asset (ticker, ISIN, UUID, URL, etc.)
    - identifier_type: Type of identifier (TICKER, ISIN, UUID, OTHER, etc.)
    - provider_params: JSON configuration specific to the provider

    Provider types and their configurations:

    1. yfinance (Yahoo Finance):
       - identifier: Stock ticker (e.g., "AAPL", "MSFT")
       - identifier_type: TICKER or ISIN
       - provider_params: {} or {"some_config": "value"}

    2. cssscraper (Custom CSS-based web scraper):
       - identifier: Full URL to scrape
       - identifier_type: URL
       - provider_params: {"selector": ".price", "currency": "EUR"}

    3. scheduled_investment (Synthetic yield calculator):
       - identifier: Auto-generated UUID
       - identifier_type: AUTO_GENERATED
       - provider_params: FAScheduledInvestmentSchedule JSON

    Notes:
    - provider_params validation is done by plugin's validate_params method
    - Each provider may support different identifier types
    - Relationship is 1-to-1 (one asset = one provider)
    """

    __tablename__ = "asset_provider_assignments"
    __table_args__ = (UniqueConstraint("asset_id", name="uq_asset_provider_asset_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)

    asset_id: int = Field(
        foreign_key="assets.id",
        ondelete="CASCADE",
        nullable=False,
        unique=True,
        description="Asset ID (1-to-1 relationship)",
    )
    provider_code: str = Field(
        max_length=50,
        nullable=False,
        description="Provider code (yfinance, cssscraper, scheduled_investment, etc.)",
    )
    identifier: Optional[str] = Field(
        default=None,
        nullable=True,
        description="Asset identifier for this provider (ticker, ISIN, UUID, URL, etc.). NULL for AUTO_GENERATED providers.",
    )
    identifier_type: ProviderInputType = Field(sa_type=Enum(ProviderInputType, length=20), nullable=False, description="Provider input type (TICKER, ISIN, URL, AUTO_GENERATED, COINGECKO_ID)")
    provider_params: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="JSON configuration for provider (validated by plugin)",
    )
    last_fetch_at: Optional[datetime] = Field(default=None, description="Last fetch attempt timestamp (NULL = never fetched)", sa_type=UtcDateTime)

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)


# ============================================================================
# ASSET PROFILE (plan 68)
# ============================================================================


class AssetProfileUpdate(SQLModel, table=True):
    """One change of one voice of an asset's profile: its TER, its countries, the maturity of a bond… (plan 68, §3.1).

    A new value is a new row, written only when it differs from the voice's value now; a source's reading of the same
    day as the voice's last row, by that same source, overwrites that row instead (87 B8, one datum per day)
    (``services/assets/profile/store.py``). «Now» is the voice's last row in (``read_on``, ``id``) order, the order of
    its steps. A row can be deleted, to
    forget a change (``DELETE /assets/profile``), and every row goes with its asset.

    - ``key``: the voice, one of the profile catalogue (``services/assets/profile/catalogue.py``). Plain text with no
      CHECK: a new voice is a catalogue entry, with no migration; the catalogue checks what is written.
    - ``value``: the voice's stored form as JSON text (``catalogue.normalize_value``); NULL is a value left empty on
      purpose.
    - ``source``: the enricher's code, ``user`` for a value written by hand, ``legacy`` for the value copied from
      ``classification_params`` by migration 006.
    - ``user_id``: who wrote a ``user`` row; NULL for a source, and once that account is deleted.
    - ``read_on``: the day the value is **true from**, in the scheduler's time zone. A value read by a source, or written by
      hand without a day, takes today (never before the voice's row now); a value by hand may say a past day (PF-M1,
      ``ProfileWrite.since``): the row then sits inside the history. No migration: the column always meant this.
    - ``source_date``: the day the source says its data are of («data at 30/09»), when it says one.
    """

    __tablename__ = "asset_profile_updates"
    __table_args__ = (
        # The profile read: one asset, some voices, up to a day (store.py), and «now» of one voice. Proof in 006.
        Index("ix_asset_profile_updates_asset_key_read_on", "asset_id", "key", "read_on"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    asset_id: int = Field(sa_column=Column(Integer, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False))
    key: str = Field(sa_column=Column(String, nullable=False))
    value: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    source: str = Field(sa_column=Column(String, nullable=False))
    user_id: Optional[int] = Field(default=None, sa_column=Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
    read_on: date_type = Field(nullable=False)
    source_date: Optional[date_type] = Field(default=None, nullable=True)
    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)


class AssetEnrichers(SQLModel, table=True):
    """The enrichers of one asset (plan 68, §3.1): which plugins read its profile, in which order, and how they last did.

    - ``config``: a JSON object, plugin code → the binding that plugin reads (identifier type, identifier, parameters).
      The order of its keys is the priority, so it is stored as written and never re-sorted. Only the user writes it.
    - ``state``: a JSON object, plugin code → when it last read this asset and with what outcome. Only the reads that
      save write it (the weekly job, «Aggiorna», the read after a save): two columns, so neither overwrites the other.
    """

    __tablename__ = "asset_enrichers"

    asset_id: int = Field(sa_column=Column(Integer, ForeignKey("assets.id", ondelete="CASCADE"), primary_key=True))
    config: str = Field(default="{}", sa_column=Column(Text, nullable=False, server_default=text("'{}'")))
    state: str = Field(default="{}", sa_column=Column(Text, nullable=False, server_default=text("'{}'")))
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
