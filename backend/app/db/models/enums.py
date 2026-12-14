"""Enumerations of the database models, and the currency validator the models share.

Part of the ``backend.app.db.models`` package (split from the former ``db/models.py``, lane K8 of 1.5); the
conventions of every model are in the package docstring.
"""

from enum import StrEnum
from typing import Any, Optional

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

    4. SERVICE LAYER (backend/app/services/assets/):
       - crud_list.py, list_assets(): Add condition for new filter
       - crud.py, create_assets_bulk(): Pass new field to Asset()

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
