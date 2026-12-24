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
- A model declares what the migrations create (type, ON DELETE, CHECK, server default): they create every real install,
  and test_models_match_migrations.py fails on any drift between create_all and upgrade head
- Currency fields validated against ISO 4217 via Currency.validate_code()

The models live in one module per domain (lane K8 of 1.5 split the former ``db/models.py``): ``enums``,
``users``, ``settings``, ``brokers``, ``assets``, ``transactions``, ``market_data``, and the event ``listeners``. Import
every name from this package, as before: it holds them all. A new model goes in the module of its domain and is
added here.
"""

from backend.app.db.models import listeners  # noqa: F401, E402 — registers the before_update listeners on import
from backend.app.db.models.assets import (
    Asset,
    AssetEnrichers,
    AssetProfileUpdate,
    AssetProviderAssignment,
)
from backend.app.db.models.brokers import (
    Broker,
    BrokerUserAccess,
)
from backend.app.db.models.enums import (
    AccountTokenPurpose,
    AssetEventType,
    AssetType,
    IdentifierType,
    OnboardingFlow,
    OnboardingStatus,
    ProviderInputType,
    TransactionType,
    UserRole,
    _validate_currency_field,
)
from backend.app.db.models.market_data import (
    AssetEvent,
    FxConversionRoute,
    FxRate,
    PriceHistory,
)
from backend.app.db.models.settings import (
    GlobalSetting,
    PluginCallCounter,
    PluginSystemSetting,
    PluginUserSetting,
)
from backend.app.db.models.transactions import (
    Transaction,
)
from backend.app.db.models.users import (
    AccountToken,
    User,
    UserIdentity,
    UserOnboardingProgress,
    UserOnboardingStepProgress,
    UserSettings,
)

__all__ = [  # noqa: RUF022 — grouped by module, in the order of the former db/models.py
    "_validate_currency_field",
    "ProviderInputType",
    "IdentifierType",
    "AssetType",
    "AssetEventType",
    "TransactionType",
    "UserRole",
    "OnboardingFlow",
    "OnboardingStatus",
    "AccountTokenPurpose",
    "User",
    "UserIdentity",
    "UserSettings",
    "UserOnboardingProgress",
    "UserOnboardingStepProgress",
    "AccountToken",
    "GlobalSetting",
    "PluginSystemSetting",
    "PluginCallCounter",
    "PluginUserSetting",
    "Broker",
    "BrokerUserAccess",
    "Asset",
    "AssetProviderAssignment",
    "AssetProfileUpdate",
    "AssetEnrichers",
    "Transaction",
    "PriceHistory",
    "AssetEvent",
    "FxRate",
    "FxConversionRoute",
]
