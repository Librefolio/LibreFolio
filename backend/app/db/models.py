"""
Database models for LibreFolio.

All models use SQLModel (SQLAlchemy 2.x) with the following conventions:
- Decimal columns: RealDecimal(18, 6) for amounts and event values (W-B60), RealDecimal(22, 10) for quantities,
  RealDecimal(24, 12) for prices and the per-unit cost basis, RealDecimal(24, 0) for the volume and RealDecimal(24, 10)
  for the FX rate (W-B63), read back as the decimal written (C-97, db/real_decimal.py); the one plain Numeric left is
  the owner's share of a broker (Numeric(7, 6)). The scale of a RealDecimal is its SQL declaration only, no limit
  (DF-8, 15/12/2026): a value keeps every decimal place it has, within 15 significant digits (db/precision.py)
- Timestamps in UTC (created_at, updated_at, fetched_at), written by utcnow() and stored without an offset:
  every datetime field declares sa_type=UtcDateTime (db/utc_datetime.py, D-UTC, 1.4): the text the plain DateTime
  column always stored, read back as an aware UTC datetime, a naive value refused on write. SQLModel >= 0.0.48 would
  otherwise map the field to its own UTCDateTime, which stores the offset
- Daily-point policy: one record per day for prices and FX rates
- Foreign keys enforced with PRAGMA foreign_keys=ON
- Currency fields validated against ISO 4217 via Currency.validate_code()
"""

import json
from datetime import date as date_type
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, List, Optional

from pydantic import field_validator
from sqlalchemy import (
    JSON,
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    event,
    func,
    text,
)
from sqlmodel import Field, Relationship, SQLModel

from backend.app.db.real_decimal import RealDecimal
from backend.app.db.utc_datetime import UtcDateTime
from backend.app.utils.asset.identifier import normalize_other_identifiers
from backend.app.utils.datetime_utils import utcnow

# =============================================================================
# CURRENCY VALIDATION HELPER
# =============================================================================


def _validate_currency_field(v: Any) -> Optional[str]:
    """
    Validate currency field using cached Currency.validate_code().

    This helper is used by @field_validator in SQLModel classes.
    It allows None values for Optional[str] fields.
    """
    if v is None:
        return v
    # Import here to avoid circular imports
    from backend.app.schemas.common import Currency  # noqa: PLC0415 — avoid circular import

    return Currency.validate_code(v)


# ============================================================================
# ENUMS
# ============================================================================


class ProviderInputType(StrEnum):
    """
    Describes the kind of identifier input a provider expects.

    This is NOT the same as IdentifierType (which describes asset record columns).
    ProviderInputType tells the frontend what the provider needs as input:

    - TICKER: A stock ticker symbol (e.g., AAPL)
    - ISIN: An ISIN code (e.g., IE00B4L5Y983)
    - URL: A full URL to scrape (e.g., https://example.com/price)
    - AUTO_GENERATED: No user input needed — identifier is auto-generated (e.g., UUID)
    - COINGECKO_ID: CoinGecko's own code for a coin, no official identifier (e.g., «bitcoin»; project 76, P3).
      Named after CoinGecko on purpose (developer, 19/11): a generic name stays free for the future

    Mapping to stored IdentifierType:
    - TICKER → IdentifierType.TICKER
    - ISIN → IdentifierType.ISIN
    - URL → IdentifierType.OTHER
    - AUTO_GENERATED → IdentifierType.UUID
    - COINGECKO_ID → IdentifierType.OTHER
    """

    TICKER = "TICKER"
    ISIN = "ISIN"
    URL = "URL"
    AUTO_GENERATED = "AUTO_GENERATED"
    COINGECKO_ID = "COINGECKO_ID"


class IdentifierType(StrEnum):
    """
    Asset identifier type.

    Usage: Specify which type of identifier is stored in the 'identifier' field.

    - ISIN: International Securities Identification Number (e.g., US0378331005 for Apple)
    - TICKER: Stock ticker symbol (e.g., AAPL, MSFT)
    - CUSIP: Committee on Uniform Securities Identification Procedures (US/Canada)
    - SEDOL: Stock Exchange Daily Official List (UK)
    - FIGI: Financial Instrument Global Identifier (Bloomberg standard)
    - UUID: Universal Unique Identifier (for custom/synthetic assets)
    - OTHER: Any other identifier type not listed above

    Impact: Used for data validation and plugin selection. Some plugins may only
    work with specific identifier types (e.g., Yahoo Finance prefers TICKER).

    ⚠️  DEPENDENT SCHEMAS - If you add/remove values, update these files:

    1. DATABASE SCHEMA:
       - a new incremental Alembic migration (./dev.py db migrate "..."), never
         001_initial.py: the assets table has already shipped
         → Add column: identifier_{value.lower()} in assets table
         → Add index if frequently searched (ISIN, TICKER have indexes)

    2. SQLMODEL (this file):
       - Asset class below
         → Add field: identifier_{value.lower()}: Optional[str]
         → Add validator if needed (e.g., ISIN requires 12 chars)

    3. PYDANTIC SCHEMAS (backend/app/schemas/assets/assets.py):
       - FAAssetCreateItem: Add identifier_{value.lower()} field
       - FAAssetPatchItem: Add identifier_{value.lower()} field
       - FAinfoResponse: Add identifier_{value.lower()} field
       - FAAinfoFiltersRequest: Add filter field (exact or partial match)

    4. SERVICE LAYER (backend/app/services/assets/crud.py):
       - list_assets(): Add condition for new filter
       - create_assets_bulk(): Pass new field to Asset()

    5. BRIM PROVIDER (backend/app/services/brim/candidates.py):
       - search_asset_candidates(): Add search priority if relevant

    6. TESTS:
       - test_identifier_columns_match_enum() will FAIL automatically
         if Asset.identifier_{value.lower()} is missing

    Run: pytest backend/test_scripts/test_db/db_schema_validate.py::test_identifier_columns_match_enum -v
    """

    ISIN = "ISIN"
    TICKER = "TICKER"
    CUSIP = "CUSIP"
    SEDOL = "SEDOL"
    FIGI = "FIGI"
    UUID = "UUID"
    OTHER = "OTHER"


# Asset type classification.
#
# Usage: Categorize assets by their nature for reporting and analysis.
#
# - STOCK: Individual company shares (e.g., Apple, Microsoft)
# - ETF: Exchange Traded Fund with mixed or unstated content (e.g., balanced, multi-asset)
# - BOND: Fixed income securities (government or corporate bonds)
# - CRYPTO: Cryptocurrencies (e.g., Bitcoin, Ethereum)
# - FUND: Mutual funds or investment funds
# - HOLD: Assets without automatic market pricing (art, collectibles, unlisted companies)
# - CROWDFUND: Peer-to-peer or business crowdfunding loans (e.g., Mintos); the residual of its family
# - COMMODITY: Physical goods and their direct exposures (gold, oil, agricultural)
# - REAL_ESTATE: Property exposure (REITs, listed real estate vehicles)
# - INDEX: Market indices and benchmarks (e.g., S&P 500, MSCI World) — no transactions allowed
# - OTHER: Any other asset type not listed above
#
# Subtypes answer a single question: *which base type does this instrument contain?*
# The second level is therefore not a parallel taxonomy — it is the set of base types.
# Two families have one, ETF and CROWDFUND; their plain values stay the residual for
# mixed or unstated content.
#
# - ETF_STOCK / ETF_BOND / ETF_COMMODITY / ETF_REAL_ESTATE / ETF_CRYPTO: named after
#   the base type they hold; plain ETF remains the residual for mixed content.
# - ETF_MONETARY: money-market funds. The one subtype with **no** base-type counterpart,
#   because cash itself is an account balance, not an asset that is bought.
# - CROWDFUND_REAL_ESTATE: crowdfunding loans backed by property projects (e.g., Recrowd).
#   It contains REAL_ESTATE, but it is shocked in stress scenarios as the loan it is.
#
# Impact:
# - INDEX forbids transactions (rule in ``services/assets/type_rules.py``, enforced by the
#   transaction batch); every other value is behaviourally inert in the backend.
# - The family of a type (``ETF_*`` -> ETF, ``CROWDFUND_*`` -> CROWDFUND, any other is its
#   own) is ``asset_type_family`` in ``services/assets/type_rules.py``; the bulk asset edit
#   warns when a change crosses families.
# - Drives portfolio breakdown and allocation analysis, where subtypes roll up to the
#   base type they contain rather than to their family.
# - Supplies the `asset_class` buckets of stress scenarios. A type absent from a
#   scenario's bucket_shocks is shocked by zero **silently**, which is why the enum and
#   those tables are guarded by a dedicated coverage test.
# - Selects the icon and the localized label in the UI.
#
class AssetType(StrEnum):
    """Asset type classification (the full description is in the comment above the class)."""

    STOCK = "STOCK"
    ETF = "ETF"
    BOND = "BOND"
    CRYPTO = "CRYPTO"
    FUND = "FUND"
    CROWDFUND = "CROWDFUND"
    HOLD = "HOLD"
    COMMODITY = "COMMODITY"
    REAL_ESTATE = "REAL_ESTATE"
    INDEX = "INDEX"
    OTHER = "OTHER"

    ETF_STOCK = "ETF_STOCK"
    ETF_BOND = "ETF_BOND"
    ETF_COMMODITY = "ETF_COMMODITY"
    ETF_REAL_ESTATE = "ETF_REAL_ESTATE"
    ETF_CRYPTO = "ETF_CRYPTO"
    ETF_MONETARY = "ETF_MONETARY"

    CROWDFUND_REAL_ESTATE = "CROWDFUND_REAL_ESTATE"


class AssetEventType(StrEnum):
    """
    Types of asset-level events that affect price or generate distributions.

    These events live in the asset domain (not portfolio/transaction domain):
    - DIVIDEND: Cash distribution from equity/ETF (ex-date price drop)
    - INTEREST: Interest payment from debt/loan (ex-date price drop)
    - PRICE_ADJUSTMENT: Non-cash value change (write-down, haircut, re-rating)
    - SPLIT: Stock/unit split (changes quantity, not total value)
    - MATURITY_SETTLEMENT: Asset reaches maturity — final capital return, no further calculations
    """

    DIVIDEND = "DIVIDEND"
    INTEREST = "INTEREST"
    PRICE_ADJUSTMENT = "PRICE_ADJUSTMENT"
    SPLIT = "SPLIT"
    MATURITY_SETTLEMENT = "MATURITY_SETTLEMENT"


class TransactionType(StrEnum):
    """
    Unified transaction types for all asset and cash operations.

    This enum represents all possible transaction types in the unified
    transaction table. Each type has specific rules for quantity and amount signs.

    == Asset transactions (quantity != 0) ==

    - BUY: Purchase asset with cash
      Signs: quantity > 0, amount < 0
      Example: Buy 10 shares of AAPL for €1500

    - SELL: Sell asset for cash
      Signs: quantity < 0, amount > 0
      Example: Sell 5 shares of MSFT for €1500

    - TRANSFER: Asset transfer between brokers
      Signs: quantity +/-, amount = 0
      Requires: related_transaction_id (links to paired transfer)
      Example: Transfer 100 shares from Broker A to Broker B

    - ADJUSTMENT: Manual asset quantity correction (splits, gifts, etc.)
      Signs: quantity +/-, amount = 0
      related_transaction_id: only on pairs stored before 22/10/2026; a new pair is refused (use TRANSFER)
      Example: Stock split 2:1 adds 100 shares

    - REWARD: Reward received in units of an asset (staking, rewards, airdrop): income in kind
      Signs: quantity > 0, amount = 0; cost_basis_override = per-unit value at receipt
      Counts as a DIVIDEND of that value reinvested the same day in a BUY: it opens a lot at
      that value and the value is income; no cash moves and no capital is contributed
      Example: Receive 20 ADA of staking rewards worth €10

    == Cash-only transactions (quantity = 0) ==

    - DIVIDEND: Dividend payment received
      Signs: quantity = 0, amount > 0
      Example: Receive €50 dividend from AAPL

    - INTEREST: Interest payment received
      Signs: quantity = 0, amount > 0
      Example: Monthly interest from crowdfunding loan

    - DEPOSIT: Add cash to broker account
      Signs: quantity = 0, amount > 0
      Example: Transfer €1000 to broker

    - WITHDRAWAL: Remove cash from broker account
      Signs: quantity = 0, amount < 0
      Example: Withdraw €500 from broker

    - FEE: Fee or commission payment
      Signs: quantity = 0, amount < 0
      Example: €5 custody fee

    - TAX: Tax payment
      Signs: quantity = 0, amount < 0
      Example: €100 capital gains tax

    - FX_CONVERSION: Currency exchange
      Signs: quantity = 0, amount +/-
      Requires: related_transaction_id (links to paired conversion)
      Example: Convert €1000 to $1090

    - CASH_TRANSFER: Wire transfer / bonifico between brokers
      Signs: quantity = 0, amount +/- (nonzero)
      Requires: related_transaction_id (links to paired cash transfer)
      Example: Transfer €5000 from IBKR to Fineco

    Impact:
    - TRANSFER, FX_CONVERSION and CASH_TRANSFER require related_transaction_id
    - Validation ensures sign rules are followed
    - All calculations based on the trade date: the day the operation was made (B-52)
    """

    # The order is the one every type list of the UI shows (86): OpenAPI carries it to the client's TX_TYPES.
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"
    BUY = "BUY"
    SELL = "SELL"
    DIVIDEND = "DIVIDEND"
    INTEREST = "INTEREST"
    REWARD = "REWARD"
    FEE = "FEE"
    TAX = "TAX"
    ADJUSTMENT = "ADJUSTMENT"
    TRANSFER = "TRANSFER"
    FX_CONVERSION = "FX_CONVERSION"
    CASH_TRANSFER = "CASH_TRANSFER"


class UserRole(StrEnum):
    """
    User role for broker access control.

    - OWNER: Full access (CRUD broker, manage access, delete broker)
    - EDITOR: Modify broker and transactions, can only remove self
    - VIEWER: Read-only access
    """

    OWNER = "OWNER"
    EDITOR = "EDITOR"
    VIEWER = "VIEWER"


class OnboardingFlow(StrEnum):
    """Independent onboarding flows tracked per user."""

    WELCOME = "welcome"
    INTRO_TOUR = "intro_tour"
    TRANSACTIONS_PAGE_GUIDE = "transactions_page_guide"
    TRANSACTION_CREATE_GUIDE = "transaction_create_guide"
    TRANSACTION_BULK_GUIDE = "transaction_bulk_guide"
    IMPORT_GUIDE = "import_guide"
    BROKER_PAGE_GUIDE = "broker_page_guide"
    BROKER_GUIDE = "broker_guide"
    BROKER_DETAIL_GUIDE = "broker_detail_guide"
    FX_PAGE_GUIDE = "fx_page_guide"
    FX_GUIDE = "fx_guide"
    FX_DETAIL_GUIDE = "fx_detail_guide"
    ASSET_PAGE_GUIDE = "asset_page_guide"
    ASSET_GUIDE = "asset_guide"
    ASSET_DETAIL_GUIDE = "asset_detail_guide"
    TOOLS_PAGE_GUIDE = "tools_page_guide"


class OnboardingStatus(StrEnum):
    """Persisted lifecycle state for one onboarding flow."""

    PENDING = "pending"
    COMPLETED = "completed"
    SKIPPED = "skipped"


class AccountTokenPurpose(StrEnum):
    """What an account token is for: a token of one purpose is never accepted for another."""

    INVITE = "invite"
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFICATION = "email_verification"
    ADMIN_SETUP = "admin_setup"
    #: The owner of a managed instance moves to the address the host put in ``LIBREFOLIO_ADMIN_EMAIL`` (A5-1b): the link is
    #: emailed to the NEW address, and the change happens only when it is clicked.
    EMAIL_CHANGE = "email_change"


# ============================================================================
# USER MODELS
# ============================================================================


class User(SQLModel, table=True):
    """
    User account for multi-tenancy support.

    Each user can have multiple brokers with different access levels.
    """

    __tablename__ = "users"
    __table_args__ = {"sqlite_autoincrement": True}  # ids leave the backend: never reuse one (plan 34)

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, nullable=False, min_length=3, max_length=50)
    email: str = Field(unique=True, nullable=False)
    hashed_password: str = Field(nullable=False)
    is_active: bool = Field(default=True)
    is_superuser: bool = Field(default=False)

    # Lifetime login counter — incremented on every successful login, unconditionally.
    # Kept independent from the donation-popup logic below for future/generic use.
    login_count: int = Field(default=0, nullable=False)
    # Donation-popup trigger bookkeeping (see services/accounts/donation_popup_service.py).
    donation_popup_last_shown_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    donation_popup_logins_since_shown: int = Field(default=0, nullable=False)

    # Session version of the account, carried by the session JWT as `sv`: raising it (user_service.end_sessions)
    # ends every session issued before.
    session_version: int = Field(default=0, nullable=False)
    # When the email address was verified; NULL for the accounts that existed before migration 005.
    email_verified_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    # The release whose changelog this user last saw.
    last_seen_version: Optional[str] = Field(default=None, max_length=40, nullable=True)
    # The account that owns this (managed) instance: the paying administrator (A5-1b, migration 005, step 1). At most one account
    # holds it (``ux_users_instance_owner``, partial). Never in an API schema: only ``user_service.account_protection`` and
    # ``instance_owner`` read it. Set by the managed bootstrap and the startup sync, never in another profile.
    is_instance_owner: bool = Field(default=False, nullable=False, sa_column_kwargs={"server_default": text("0")})

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)


# Email addresses are unique regardless of case (P18, migration 005, step 6). SQLite's lower() folds A–Z only, so letters outside
# ASCII compare as written; user_service.email_fold() is the same rule in Python.
Index("ux_users_email_lower", func.lower(User.__table__.c.email), unique=True)  # type: ignore[attr-defined]
# At most one instance owner (A5-1b, migration 005, step 1). The query that reads it, ``SELECT id FROM users WHERE is_instance_owner = 1``,
# plans ``SEARCH users USING COVERING INDEX ux_users_instance_owner`` (pinned by test_migration_005_release_1_3).
Index("ux_users_instance_owner", User.__table__.c.is_instance_owner, unique=True, sqlite_where=text("is_instance_owner = 1"))  # type: ignore[attr-defined]


class UserSettings(SQLModel, table=True):
    """
    User preferences and settings.

    One-to-one relationship with User.
    """

    __tablename__ = "user_settings"
    __table_args__ = (UniqueConstraint("user_id", name="uq_user_settings_user_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", nullable=False, unique=True)

    base_currency: str = Field(default="EUR", max_length=3)  # ISO 4217
    language: str = Field(default="en", max_length=5)  # e.g., "en", "it", "fr", "es"
    avatar_url: Optional[str] = Field(default=None, max_length=500)  # URL to user avatar image

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    # The interface preferences the user chose, as JSON (schemas.settings.UIPreferences: theme, chart_line_shape); NULL or an
    # absent key follows the key's global default. Added last by migration 005 (step 8), which moved ``theme`` into it.
    # Read and written only through settings_service, which tolerates a value it cannot read.
    ui_preferences: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))

    @field_validator("base_currency", mode="before")
    @classmethod
    def validate_base_currency(cls, v: Any) -> str:
        """Validate base_currency against ISO 4217."""
        return _validate_currency_field(v)


class UserOnboardingProgress(SQLModel, table=True):
    """Versioned onboarding state for one user and one independent flow."""

    __tablename__ = "user_onboarding_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "flow", name="uq_user_onboarding_progress_user_flow"),
        CheckConstraint(
            "status IN ('pending', 'completed', 'skipped')",
            name="ck_user_onboarding_progress_status",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_user_onboarding_progress_version",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    flow: OnboardingFlow = Field(sa_column=Column(String(50), nullable=False))
    status: OnboardingStatus = Field(
        default=OnboardingStatus.PENDING,
        sa_column=Column(String(20), nullable=False),
    )
    version: int = Field(default=1, ge=1, nullable=False)

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    completed_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    skipped_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)


class UserOnboardingStepProgress(SQLModel, table=True):
    """Versioned onboarding state for one step inside a step-managed flow."""

    __tablename__ = "user_onboarding_step_progress"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "flow",
            "step_id",
            name="uq_user_onboarding_step_progress_user_flow_step",
        ),
        CheckConstraint(
            "status IN ('pending', 'completed', 'skipped')",
            name="ck_user_onboarding_step_progress_status",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_user_onboarding_step_progress_version",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(
        sa_column=Column(
            Integer,
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    flow: OnboardingFlow = Field(sa_column=Column(String(50), nullable=False))
    step_id: str = Field(sa_column=Column(String(100), nullable=False))
    status: OnboardingStatus = Field(
        default=OnboardingStatus.PENDING,
        sa_column=Column(String(20), nullable=False),
    )
    version: int = Field(default=1, ge=1, nullable=False)

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    completed_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    skipped_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)


class AccountToken(SQLModel, table=True):
    """A single-use account link: an invitation, a password reset, an email verification or the admin setup.

    Only the SHA-256 of the token is stored; the token itself is shown once to whoever asked for it
    (``services/accounts/token_service.py``). ``user_id`` is the account the token acts on, and its
    tokens go with it; an invitation has none, its account does not exist yet.
    """

    __tablename__ = "account_tokens"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_account_tokens_token_hash"),
        CheckConstraint(
            "purpose IN ('invite', 'password_reset', 'email_verification', 'admin_setup', 'email_change')",
            name="ck_account_tokens_purpose",
        ),
        Index("ix_account_tokens_purpose_expires_at", "purpose", "expires_at"),
        Index("ix_account_tokens_user_id", "user_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    purpose: AccountTokenPurpose = Field(sa_column=Column(String(32), nullable=False))
    token_hash: str = Field(sa_column=Column(String(64), nullable=False))
    user_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
    )
    email: Optional[str] = Field(default=None, nullable=True)
    grants_admin: bool = Field(default=False, nullable=False)
    created_by_user_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    expires_at: datetime = Field(nullable=False, sa_type=UtcDateTime)
    consumed_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    revoked_at: Optional[datetime] = Field(default=None, nullable=True, sa_type=UtcDateTime)
    consumed_by_user_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )


class GlobalSetting(SQLModel, table=True):
    """
    System-wide settings.

    Key-value store for global configuration.
    Only administrators can modify these settings.

    Predefined keys:
    - session_ttl_hours: Session cookie TTL in hours (int, default: 24)
    - max_file_upload_mb: Max file upload size in MB (int, default: 10)
    - registration_mode: Who may create an account: open, invite or disabled (string, default: invite on a new install)
    """

    __tablename__ = "global_settings"

    key: str = Field(primary_key=True, max_length=100)
    value: str = Field(...)  # Stored as string, converted based on value_type
    value_type: str = Field(max_length=20)  # "string", "int", "bool", "json"
    description: Optional[str] = Field(default=None)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id", nullable=True)


class PluginSystemSetting(SQLModel, table=True):
    """A plugin setting of the whole instance (``scope = system``), written by an administrator.

    One row per field, named by ``family`` (``asset``, ``fx``), ``plugin_code`` and ``field_key``. A plain value is
    JSON in ``value_json``; a secret is encrypted in ``secret_ciphertext``, with the id of the key that encrypted it in
    ``key_id`` (``services/plugin_settings/crypto.py``): a row holds exactly one of the two. An environment variable
    set for the field wins over the row. Rows of fields that no plugin declares any more stay, ignored.
    """

    __tablename__ = "plugin_system_settings"
    __table_args__ = (
        UniqueConstraint("family", "plugin_code", "field_key", name="uq_plugin_system_settings_field"),
        CheckConstraint("(value_json IS NULL) <> (secret_ciphertext IS NULL)", name="ck_plugin_system_settings_one_value"),
        CheckConstraint("(secret_ciphertext IS NULL) = (key_id IS NULL)", name="ck_plugin_system_settings_key_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    family: str = Field(sa_column=Column(String(16), nullable=False))
    plugin_code: str = Field(sa_column=Column(String(64), nullable=False))
    field_key: str = Field(sa_column=Column(String(64), nullable=False))
    value_json: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    secret_ciphertext: Optional[bytes] = Field(default=None, sa_column=Column(LargeBinary, nullable=True))
    key_id: Optional[str] = Field(default=None, sa_column=Column(String(32), nullable=True))
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_by_user_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )


class PluginCallCounter(SQLModel, table=True):
    """How many calls a plugin (or a shared group, ``family="group"``) made to its external service (project 76, U1).

    One row per ``family`` and ``plugin_code``. Five calendar windows aligned in UTC — minute, hour, day, ISO week, month
    — each with the start of the window its count belongs to (``<window>_since``, epoch seconds) and the count.
    ``services/platform/call_counter.py`` writes it, one atomic statement per call, and reads it for the settings page.
    """

    __tablename__ = "plugin_call_counters"

    family: str = Field(sa_column=Column(String(16), primary_key=True, nullable=False))
    plugin_code: str = Field(sa_column=Column(String(64), primary_key=True, nullable=False))
    minute_since: int = Field(sa_column=Column(Integer, nullable=False))
    minute_count: int = Field(sa_column=Column(Integer, nullable=False))
    hour_since: int = Field(sa_column=Column(Integer, nullable=False))
    hour_count: int = Field(sa_column=Column(Integer, nullable=False))
    day_since: int = Field(sa_column=Column(Integer, nullable=False))
    day_count: int = Field(sa_column=Column(Integer, nullable=False))
    week_since: int = Field(sa_column=Column(Integer, nullable=False))
    week_count: int = Field(sa_column=Column(Integer, nullable=False))
    month_since: int = Field(sa_column=Column(Integer, nullable=False))
    month_count: int = Field(sa_column=Column(Integer, nullable=False))
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime, nullable=False)


class PluginUserSetting(SQLModel, table=True):
    """A plugin setting of one user (``scope = user``): a preference, or a personal secret, written by that user only.

    The same columns as ``PluginSystemSetting``, plus ``user_id``: the rows go with the account. Nobody else reads
    them through the API, an administrator included. The encryption binds a secret to its row, ``user_id`` included,
    so a ciphertext copied to another user's row does not decrypt.
    """

    __tablename__ = "plugin_user_settings"
    __table_args__ = (
        UniqueConstraint("user_id", "family", "plugin_code", "field_key", name="uq_plugin_user_settings_field"),
        CheckConstraint("(value_json IS NULL) <> (secret_ciphertext IS NULL)", name="ck_plugin_user_settings_one_value"),
        CheckConstraint("(secret_ciphertext IS NULL) = (key_id IS NULL)", name="ck_plugin_user_settings_key_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(sa_column=Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False))
    family: str = Field(sa_column=Column(String(16), nullable=False))
    plugin_code: str = Field(sa_column=Column(String(64), nullable=False))
    field_key: str = Field(sa_column=Column(String(64), nullable=False))
    value_json: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    secret_ciphertext: Optional[bytes] = Field(default=None, sa_column=Column(LargeBinary, nullable=True))
    key_id: Optional[str] = Field(default=None, sa_column=Column(String(32), nullable=True))
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)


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
    allow_cash_overdraft: bool = Field(default=False, description="Allow leveraged buying (negative cash balance)")
    allow_asset_shorting: bool = Field(default=False, description="Allow short selling (negative asset quantities)")

    # Account status
    is_active: bool = Field(default=True, description="Whether the broker account is currently active")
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
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", nullable=False)
    broker_id: int = Field(foreign_key="brokers.id", nullable=False, index=True)
    role: UserRole = Field(default=UserRole.VIEWER)
    share_percentage: Decimal = Field(
        default=Decimal("1"),
        sa_column=Column(Numeric(7, 6), nullable=False, default=1),
        description="Ownership fraction (0.000000 to 1.000000) for portfolio aggregation",
    )

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)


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

    asset_type: AssetType = Field(default=AssetType.OTHER)
    quote_base_quantity: Optional[int] = Field(default=1, description="How many units the raw market quote refers to (e.g. 100 for bonds quoted on base 100)")

    active: bool = Field(default=True)
    is_benchmark: bool = Field(
        default=False,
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
    identifier_other: Optional[List[str]] = Field(default=None, sa_column=Column(JSON), description="JSON list of other/soft identifiers (technical codes without a dedicated column + soft broker labels); additive across imports")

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
# TRANSACTION MODEL (UNIFIED)
# ============================================================================


class Transaction(SQLModel, table=True):
    """
    Unified transaction record for all asset and cash movements.

    This is the single source of truth for all financial operations.
    Replaces the old Transaction + CashMovement dual-table model.

    Key design decisions:
    - quantity and amount use signed values (+ in, - out)
    - Both default to 0 and are NOT NULL for easier SUM calculations
    - currency is required only when amount != 0
    - related_transaction_id links paired transactions (transfers, FX)
    - parent_transaction_id links a charge (FEE, TAX) to the transaction it belongs to, one-way
    - tags stored as comma-separated string for simple queries

    Field semantics:
    - quantity: Asset delta (positive = buy/in, negative = sell/out)
    - amount: Cash delta (positive = receive, negative = spend)
    - date: Trade date (the day the operation was made, not the day its cash settles; B-52)

    Relationship rules:
    - TRANSFER: quantity != 0, amount = 0, related_transaction_id REQUIRED
    - FX_CONVERSION: quantity = 0, amount != 0, related_transaction_id REQUIRED
    - ADJUSTMENT: quantity != 0, amount = 0, related_transaction_id only on pairs stored before 22/10/2026 (a new
      pair of ADJUSTMENTs is refused: a move of units between brokers is a TRANSFER)
    - FEE, TAX: parent_transaction_id OPTIONAL, the transaction the charge belongs to (project 66)
    """

    __tablename__ = "transactions"
    __table_args__ = (
        Index("idx_transactions_broker_date", "broker_id", "date", "id"),
        Index("idx_transactions_asset_date", "asset_id", "date"),
        Index("idx_transactions_related", "related_transaction_id"),
        # Partial: only linked charges (project 66, migration 006 step charge_links).
        Index("idx_transactions_parent", "parent_transaction_id", sqlite_where=text("parent_transaction_id IS NOT NULL")),
        Index("idx_transactions_asset_event", "asset_event_id"),
        {"sqlite_autoincrement": True},  # ids leave the backend: never reuse one (plan 34)
    )

    id: Optional[int] = Field(default=None, primary_key=True)

    broker_id: int = Field(foreign_key="brokers.id", nullable=False)
    asset_id: Optional[int] = Field(
        default=None,
        sa_column=Column(Integer, ForeignKey("assets.id"), nullable=True),
        description="Asset ID, NULL for pure cash transactions",
    )

    type: TransactionType = Field(nullable=False)
    date: date_type = Field(nullable=False, description="Trade date: the day the operation was made")

    # Signed values: + in, - out. Default 0, NOT NULL for SUM calculations
    quantity: Decimal = Field(
        default=Decimal("0"),
        sa_column=Column(RealDecimal(22, 10), nullable=False, default=0),
        description="Asset quantity delta (+ in, - out)",
    )
    amount: Decimal = Field(
        default=Decimal("0"),
        # W-B60: a REAL read back as the decimal written; a plain Numeric read it through '%.6f', the double's noise
        # in the decimals from about 11 integer digits (123456789012.345 read 123456789012.345001). Same DDL.
        sa_column=Column(RealDecimal(18, 6), nullable=False, default=0),
        description="Cash amount delta (+ in, - out)",
    )
    currency: Optional[str] = Field(default=None, max_length=3, description="ISO 4217 currency code, required if amount != 0")

    # Link for paired transactions (TRANSFER, FX_CONVERSION)
    # BIDIRECTIONAL: Both transactions point to each other (A->B and B->A)
    # Uses DEFERRABLE INITIALLY DEFERRED FK - constraint checked only at COMMIT
    # This allows creating both records in the same transaction without FK violations
    related_transaction_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey("transactions.id", deferrable=True, initially="DEFERRED"),
            nullable=True,
        ),
        description="Links to paired transaction (for TRANSFER, FX_CONVERSION). Bidirectional.",
    )

    # Link of a charge to its parent (project 66, issue #25): a FEE or a TAX points at the BUY, SELL, DIVIDEND,
    # INTEREST, DEPOSIT or WITHDRAWAL it belongs to; the parent knows nothing. ONE-WAY, unlike related_transaction_id,
    # which stays the link of the three pairs. DEFERRABLE INITIALLY DEFERRED like it: a batch that deletes a parent and
    # its charges does not depend on their order. Read and written only through services/transactions/charges.py
    # (from lot R2 of project 66).
    parent_transaction_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey("transactions.id", deferrable=True, initially="DEFERRED"),
            nullable=True,
        ),
        description="The transaction this FEE or TAX belongs to. One-way: the parent does not point back.",
    )

    # Relationship for ORM access (post_update=True for bidirectional self-reference)
    # This tells SQLAlchemy to INSERT first with NULL, then UPDATE to set the link
    related_transaction: Optional["Transaction"] = Relationship(
        sa_relationship_kwargs={
            "foreign_keys": "[Transaction.related_transaction_id]",
            "remote_side": "[Transaction.id]",
            "post_update": True,
        }
    )

    # User-defined tags for filtering and grouping
    tags: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="Comma-separated tags (e.g., 'tag1,tag2,tag3')",
    )

    description: Optional[str] = Field(default=None, sa_column=Column(Text))

    # Frozen cost basis for TRANSFER_IN transactions.
    # IMPORTANT: this is a PER-UNIT value (weighted-average cost per single unit),
    # NOT a total. The portfolio engine and lot analysis multiply it by quantity to
    # obtain the total cost basis. If a source reports a TOTAL countervalue, divide
    # it by quantity before storing here.
    # When set, this value is used as acquisition price instead of calculating
    # from source broker history. Enables "snapshot" architecture for transfers:
    # - Backend calculates PMC on source broker at transfer time
    # - Saves it here so destination broker never needs to query source history
    # - Can be manually overridden (e.g., Exit Tax, inheritances use market value)
    cost_basis_override: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(RealDecimal(24, 12), nullable=True),
        description="Frozen PER-UNIT cost basis (WAC per single unit) for TRANSFER_IN / opening ADJUSTMENT. Multiplied by quantity to get the total cost basis. Overrides calculated cost basis.",
    )

    # Currency code for cost_basis_override (ISO 4217).
    # Always set together with cost_basis_override (both null or both non-null).
    cost_basis_currency: Optional[str] = Field(default=None, max_length=3, description="Currency code for cost_basis_override.")

    # Link to AssetEvent (global asset-level event realized in this portfolio).
    # NULL = stand-alone transaction. When set, validates that
    # asset_id == asset_event.asset_id (via service layer DB lookup) and
    # that transaction type is "event_compatible" (DIVIDEND, INTEREST, ADJUSTMENT).
    # ondelete=RESTRICT: event cannot be deleted while referenced by transactions.
    # This is consistent with Asset↔Transaction integrity policy (preserves user data).
    asset_event_id: Optional[int] = Field(
        default=None,
        sa_column=Column(
            Integer,
            ForeignKey("asset_events.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        description="FK to AssetEvent this transaction realizes. RESTRICT on delete.",
    )

    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)

    @field_validator("currency", "cost_basis_currency", mode="before")
    @classmethod
    def validate_currency(cls, v: Any) -> Optional[str]:
        """Validate currency against ISO 4217. Allows None."""
        return _validate_currency_field(v)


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

    asset_id: int = Field(foreign_key="assets.id", nullable=False)
    date: date_type = Field(nullable=False)

    open: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 12)))
    high: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 12)))
    low: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 12)))
    close: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 12)))
    volume: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 0)))
    adjusted_close: Optional[Decimal] = Field(default=None, sa_column=Column(RealDecimal(24, 12)))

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
    asset_id: int = Field(foreign_key="assets.id", nullable=False)
    date: date_type = Field(nullable=False)
    type: AssetEventType = Field(nullable=False)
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

    base: str = Field(nullable=False, min_length=3, max_length=3)
    quote: str = Field(nullable=False, min_length=3, max_length=3)

    priority: int = Field(default=1, ge=1, description="Priority level (1=primary, 2=fallback, etc.)")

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
    identifier_type: ProviderInputType = Field(nullable=False, description="Provider input type (TICKER, ISIN, URL, AUTO_GENERATED, COINGECKO_ID)")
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
    - ``read_on``: the day the value was read or written, in the scheduler's time zone, never before the voice's row
      now: the day it holds from.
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


# ============================================================================
# EVENT LISTENERS
# ============================================================================


@event.listens_for(Broker, "before_update")
@event.listens_for(Asset, "before_update")
@event.listens_for(Transaction, "before_update")
@event.listens_for(AssetProviderAssignment, "before_update")
@event.listens_for(FxConversionRoute, "before_update")
@event.listens_for(UserSettings, "before_update")
@event.listens_for(BrokerUserAccess, "before_update")
@event.listens_for(AssetEnrichers, "before_update")
def receive_before_update(_mapper, _connection, target):
    """Update updated_at timestamp on update."""
    target.updated_at = utcnow()
