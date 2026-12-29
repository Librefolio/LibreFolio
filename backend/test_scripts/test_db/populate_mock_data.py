#!/usr/bin/env python3
"""
Database mock data population script for LibreFolio.

This script populates the database with comprehensive MOCK data
for testing purposes (especially useful for frontend development).
The data demonstrates all features of the unified transaction schema.

⚠️  WARNING: This is MOCK DATA for testing only!
    - Brokers: Interactive Brokers, Degiro, Recrowd
    - Assets: AAPL, MSFT, TSLA, CHIP, MWRD, etc.
    - Transactions: Buy, sell, dividends, deposits, etc.
    - FX Rates: Last 30 days for USD, GBP, CHF, JPY

⚠️  DATABASE BEHAVIOR:
    - If database already has data → script ABORTS with error
    - Use --force flag to DELETE and recreate database
    - Example: python -m backend.test_scripts.test_db.populate_mock_data --force

Usage:
    python -m backend.test_scripts.test_db.populate_mock_data
    python -m backend.test_scripts.test_db.populate_mock_data --force  # Delete and recreate
    dev.py test db populate
    dev.py test db populate --force  # Delete and recreate
"""

# Setup test database BEFORE importing app modules
from backend.test_scripts.brim_samples import SampleDir
from backend.test_scripts.test_db_config import initialize_test_database, setup_test_database

setup_test_database()

# Get database path from config
import argparse
import asyncio
import hashlib
import json
import math
import random
import shutil
import traceback
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from sqlalchemy import create_engine, func, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import Session, delete, select

from backend.app.config import PROJECT_ROOT, get_data_dir, get_settings
from backend.app.db import (
    Asset,
    AssetEvent,
    AssetEventType,
    AssetProviderAssignment,
    AssetType,
    # DON'T import sync_engine - it was created before setup_test_database()!
    Broker,
    BrokerUserAccess,
    FxConversionRoute,
    FxRate,
    IdentifierType,
    OnboardingStatus,
    PriceHistory,
    ProviderInputType,
    Transaction,
    TransactionType,
    User,
    UserOnboardingProgress,
    UserRole,
    UserSettings,
)
from backend.app.db.models import AssetProfileUpdate, GlobalSetting, UserOnboardingStepProgress
from backend.app.schemas.settings import GLOBAL_SETTINGS_DEFAULTS
from backend.app.services.accounts.auth_service import hash_password
from backend.app.services.accounts.onboarding_service import ONBOARDING_FLOW_STEPS, ONBOARDING_FLOW_VERSIONS
from backend.app.services.accounts.user_service import first_session_version
from backend.app.services.assets.profile.catalogue import ProfileValueError, normalize_value
from backend.app.services.brim.storage import save_uploaded_file
from backend.app.services.files.static_uploads import SYSTEM_USER_ID, get_uploads_dir, save_upload, seed_default_avatars
from backend.app.services.financial_math.returns import annualizes
from backend.app.services.fx_providers.manual.plugin import MANUAL_PRIORITY
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.app.services.transactions.charges import charge_link_issue
from backend.app.services.transactions.transaction_batch_context import BalanceValidationError
from backend.app.services.transactions.transaction_service import TransactionService
from backend.app.utils.datetime_utils import utcnow
from backend.test_scripts.test_db.demo_year import DEMO_USER, populate_demo_year
from backend.test_scripts.test_db.sample_icons import SAMPLE_ICONS

# Create engine AFTER setup_test_database() has set DATABASE_URL
# This ensures we use the test database, not the production one
_settings = get_settings()
engine = create_engine(
    _settings.DATABASE_URL,
    echo=False,
    poolclass=NullPool,
)

# Annual volatility per asset type — used for realistic daily price noise
_ANNUAL_VOL = {
    "STOCK": 0.25,
    "CRYPTO": 0.65,
    # A crowdfunding loan barely moves, but it must not be *perfectly* flat: a zero
    # volatility with a flat drift yields an identical return every day, hence zero
    # return variance, a singular covariance matrix and undefined beta/correlation.
    # Risk analytics would then answer "undefined" on a held asset — the very state
    # this dataset exists to avoid.
    "CROWDFUND": 0.04,
    "INDEX": 0.15,
}
_DEFAULT_VOL = 0.25
_INITIAL_DEPOSIT_DATE = date(2025, 9, 30)
_MARKET_ACTIVITY_LOOKBACK_DAYS = 365


def _earliest_transaction_date(session: Session) -> date:
    """Return the earliest transaction date currently in the DB.

    Used to determine how far back price history and FX rates need to reach.
    Returns today - 30 as a safe fallback if the table is empty.
    """
    result = session.exec(select(func.min(Transaction.date))).first()
    return result if result else date.today() - timedelta(days=30)


def _seed_market_start_date() -> date:
    """Return the earliest date market data must cover for deterministic seeds."""
    today = date.today()
    earliest_seed_date = min(_INITIAL_DEPOSIT_DATE, today - timedelta(days=_MARKET_ACTIVITY_LOOKBACK_DAYS))
    return earliest_seed_date - timedelta(days=7)


def _get_latest_price_on_or_before(session: Session, asset_id: int, as_of: date) -> PriceHistory | None:
    """Return the latest simulated close for an asset on or before a date."""
    stmt = select(PriceHistory).where(PriceHistory.asset_id == asset_id, PriceHistory.date <= as_of, PriceHistory.close.is_not(None)).order_by(PriceHistory.date.desc())
    return session.exec(stmt).first()


def _derive_market_amount(
    session: Session,
    tx_type: TransactionType,
    asset: Asset | None,
    tx_date: date,
    currency: str,
    quantity: Decimal,
    fallback_amount: Decimal,
    fee: Decimal | None = None,
) -> Decimal:
    """Price market transactions off simulated history when the quote currency matches."""
    if tx_type not in {TransactionType.BUY, TransactionType.SELL} or asset is None:
        return fallback_amount

    price_row = _get_latest_price_on_or_before(session, asset.id, tx_date)
    if price_row is None or price_row.currency != currency:
        return fallback_amount

    gross = (abs(quantity) * price_row.close).quantize(Decimal("0.01"))
    fee_amount = (fee or Decimal("0")).quantize(Decimal("0.01"))

    if tx_type == TransactionType.BUY:
        return -(gross + fee_amount)
    return gross - fee_amount


def _seed_auto_cost_basis(session: Session, tx: Transaction) -> Decimal:
    """The cost basis Auto mode writes on ``tx``: the WAC of its (broker, asset) position on its date.

    The app computes it when the row is committed, over the position's rows up to that date
    except the row itself. The seed needs it only for positions built by BUYs in the cost-basis
    currency, so any other row fails loudly here instead of being guessed.
    """
    rows = session.exec(
        select(Transaction)
        .where(
            Transaction.broker_id == tx.broker_id,
            Transaction.asset_id == tx.asset_id,
            Transaction.date <= tx.date,
            Transaction.id != tx.id,
            Transaction.quantity != 0,
        )
        .order_by(Transaction.date, Transaction.id)  # type: ignore[arg-type]
    ).all()
    quantity = Decimal("0")
    cost = Decimal("0")
    for row in rows:
        if row.type != TransactionType.BUY or row.currency != tx.cost_basis_currency:
            raise RuntimeError(f"Auto cost basis for #{tx.id}: unsupported {row.type.value} #{row.id} in {row.currency}")
        quantity += row.quantity
        cost -= row.amount
    if quantity <= 0:
        raise RuntimeError(f"Auto cost basis for #{tx.id}: no position to take the WAC from")
    return cost / quantity


def _stable_seed(*parts: object) -> int:
    """Return a deterministic RNG seed independent from Python hash randomization."""
    payload = "|".join(str(part) for part in parts).encode("utf-8")
    return int(hashlib.sha256(payload).hexdigest()[:16], 16)


def seed_missing_global_settings(session: Session) -> None:
    """Create the global-settings rows that are missing, as the server does at startup (no route does it any more)."""
    created = 0
    for key, config in GLOBAL_SETTINGS_DEFAULTS.items():
        if session.get(GlobalSetting, key) is None:
            session.add(GlobalSetting(key=key, value=config["value"], value_type=config["type"], description=config.get("description"), updated_at=utcnow()))
            created += 1
    session.commit()
    print(f"  ✅ Global settings defaults present ({created} created)")


def open_lane_registration(session: Session) -> None:
    """Registration open on the test database: the API and E2E tests register accounts of their own.

    A new install starts by invitation (decision 36), and the server's startup seeding creates only the rows that are
    missing: the row written here is the one it keeps.
    """
    key = "registration_mode"
    default = GLOBAL_SETTINGS_DEFAULTS[key]
    row = session.get(GlobalSetting, key)
    if row is None:
        session.add(GlobalSetting(key=key, value="open", value_type=default["type"], description=default.get("description"), updated_at=utcnow()))
    else:
        row.value = "open"
        row.updated_at = utcnow()
        session.add(row)
    session.commit()
    print("  ✅ Registration open on the test database (registration_mode = open)")


def cleanup_all_tables(session: Session):
    """Delete all existing data from all tables (in correct order for FK constraints)."""
    print("\n🗑️  Cleaning up existing data...")
    print("-" * 60)

    try:
        # Delete in order: child tables first, then parent tables
        # This respects foreign key constraints
        tables_to_clean = [
            Transaction,
            AssetEvent,
            PriceHistory,
            AssetProviderAssignment,
            BrokerUserAccess,  # Must be before Broker
            FxRate,
            FxConversionRoute,
            Asset,
            Broker,
        ]

        for model in tables_to_clean:
            # Count existing rows
            count_before = len(session.exec(select(model)).all())

            if count_before > 0:
                # Delete all rows from this table
                session.exec(delete(model))
                print(f"  ✅ Cleared {model.__tablename__} ({count_before} rows)")
            else:
                print(f"  ℹ️  {model.__tablename__} already empty")

        session.commit()
        print("  ✅ All tables cleaned")

    except Exception as e:
        print(f"  ❌ Error during cleanup: {e}")
        session.rollback()
        raise


#: The user of the short sale (SH-5): a broker of its own, so no other test user's figures move.
SHORT_USER = {"username": "e2e_user_short", "email": "short@test.example.com", "password": "E2eShortPass123!"}
SHORT_BROKER = "Margin Account (short sales)"


def populate_short_position(session: Session, today: date) -> None:
    """Write «e2e_user_short», its margin broker, two assets owned and one still sold short.

    The only position below zero of the mock data: the pictures and the checks of short sales read it.
    """
    print("\n📉 Creating the short-selling fixture...")
    print("-" * 60)

    user = User(username=SHORT_USER["username"], email=SHORT_USER["email"], hashed_password=hash_password(SHORT_USER["password"]), is_active=True, is_superuser=False, session_version=first_session_version())
    broker = Broker(name=SHORT_BROKER, description="Margin account with short selling allowed", allow_cash_overdraft=False, allow_asset_shorting=True)
    session.add(user)
    session.add(broker)
    session.commit()
    session.add(BrokerUserAccess(user_id=user.id, broker_id=broker.id, role=UserRole.OWNER, share_percentage=Decimal("1")))
    session.commit()
    _grandfather_onboarding_for_test_users(session, [user])

    # (asset name, type, signed quantity, days ago): a SELL with nothing held opens the short.
    rows = [
        (None, TransactionType.DEPOSIT, Decimal("0"), 90),
        ("Apple Inc.", TransactionType.BUY, Decimal("6"), 80),
        ("Microsoft Corporation", TransactionType.BUY, Decimal("3"), 70),
        ("Tesla, Inc.", TransactionType.SELL, Decimal("-4"), 45),
    ]
    for name, tx_type, quantity, days_ago in rows:
        asset = session.exec(select(Asset).where(Asset.display_name == name)).first() if name else None
        tx_date = today - timedelta(days=days_ago)
        amount = _derive_market_amount(session, tx_type, asset, tx_date, "USD", quantity, Decimal("4000.00"))
        session.add(Transaction(broker_id=broker.id, asset_id=asset.id if asset else None, type=tx_type, date=tx_date, quantity=quantity, amount=amount, currency="USD"))
        print(f"  ✅ {tx_type.value} {name or 'cash'}: {quantity} / {amount} USD")
    session.commit()


def add_balance_safe_cash_prefunds(session: Session):
    """Insert deterministic prefunds for any broker/currency cash walk that goes negative."""
    print("\n🛡️ Checking cash prefund safety...")
    print("-" * 60)

    brokers = session.exec(select(Broker)).all()
    created: list[tuple[str, str, Decimal, date]] = []

    for broker in brokers:
        if broker.allow_cash_overdraft:
            continue

        txs = session.exec(
            select(Transaction)
            .where(
                Transaction.broker_id == broker.id,
                Transaction.currency.is_not(None),
                Transaction.amount.is_not(None),
            )
            .order_by(Transaction.date, Transaction.id)
        ).all()

        balances: dict[str, Decimal] = defaultdict(Decimal)
        min_balances: dict[str, Decimal] = defaultdict(Decimal)
        min_dates: dict[str, date] = {}

        for tx in txs:
            if tx.currency is None or tx.amount is None:
                continue
            balances[tx.currency] += tx.amount
            if balances[tx.currency] < min_balances[tx.currency]:
                min_balances[tx.currency] = balances[tx.currency]
                min_dates[tx.currency] = tx.date

        for currency, min_balance in min_balances.items():
            if min_balance >= 0:
                continue

            prefund_amount = (-min_balance).quantize(Decimal("0.01"))
            prefund_date = min_dates[currency] - timedelta(days=1)
            session.add(
                Transaction(
                    broker_id=broker.id,
                    asset_id=None,
                    type=TransactionType.DEPOSIT,
                    date=prefund_date,
                    quantity=Decimal("0"),
                    amount=prefund_amount,
                    currency=currency,
                    description="[balance-safe] Auto-prefund after market repricing",
                    tags="balance-safe,auto-prefund",
                )
            )
            created.append((broker.name, currency, prefund_amount, prefund_date))

    session.commit()

    if not created:
        print("  ✅ No automatic cash prefunds needed")
        return

    for broker_name, currency, amount, prefund_date in created:
        print(f"  ✅ Auto-prefund {broker_name} {currency}: +{amount} on {prefund_date}")


def populate_brokers(session: Session):
    """Create broker records with BRIM plugin assignments."""
    print("\n🏦 Creating Brokers...")
    print("-" * 60)

    brokers = [
        {
            "name": "Interactive Brokers",
            "description": "Low-cost global broker with multi-currency support",
            "portal_url": "https://www.interactivebrokers.com",
            "default_import_plugin": "broker_ibkr",
            "allow_cash_overdraft": False,
            "allow_asset_shorting": False,
        },
        {
            "name": "DEGIRO",
            "description": "European low-cost broker",
            "portal_url": "https://www.degiro.com",
            "default_import_plugin": "broker_degiro",
            "allow_cash_overdraft": False,
            "allow_asset_shorting": False,
        },
        {
            "name": "Directa SIM",
            "description": "Italian online broker for stocks, ETFs, and bonds",
            "portal_url": "https://www.directa.it",
            "default_import_plugin": "broker_directa",
            "allow_cash_overdraft": False,
            "allow_asset_shorting": False,
        },
        {
            "name": "eToro",
            "description": "Social trading platform with stocks and CFDs",
            "portal_url": "https://www.etoro.com",
            "default_import_plugin": "broker_etoro",
            "allow_cash_overdraft": False,
            "allow_asset_shorting": False,
        },
        {
            "name": "Coinbase",
            "description": "Cryptocurrency exchange for Bitcoin and altcoins",
            "portal_url": "https://www.coinbase.com",
            "default_import_plugin": "broker_coinbase",
            "allow_cash_overdraft": False,
            "allow_asset_shorting": False,
        },
        {
            "name": "Recrowd",
            "description": "Real estate crowdfunding platform",
            "portal_url": "https://www.recrowd.com",
            "default_import_plugin": "broker_generic_csv",
            "allow_cash_overdraft": False,
            "allow_asset_shorting": False,
        },
        {
            "name": "Charles Schwab",
            "description": "US full-service broker for stocks, ETFs, and options",
            "portal_url": "https://www.schwab.com",
            "default_import_plugin": "broker_schwab",
            "allow_cash_overdraft": False,
            "allow_asset_shorting": False,
        },
    ]

    for broker_data in brokers:
        broker = Broker(**broker_data)
        session.add(broker)
        plugin = broker_data.get("default_import_plugin", "N/A")
        print(f"  ✅ {broker.name} (BRIM: {plugin})")

    session.commit()


def _grandfather_onboarding_for_test_users(session: Session, users: list[User]) -> None:
    """Ensure every canonical E2E user is terminal (completed) on all onboarding flows.

    Alembic revision 004_release_1_2_0_schema grandfathers *existing* users out
    of onboarding entirely: `welcome` is seeded completed, and every guide and step
    is seeded skipped, on the assumption that onboarding is only for genuinely new
    signups. On a fresh test DB the migration runs before this script
    creates the canonical E2E users, so it has nobody to grandfather yet: these
    long-lived, reused fixtures would otherwise start with zero onboarding rows and
    get lazily marked pending — indistinguishable from a brand-new signup — the first
    time anything touches onboarding state, redirecting every unrelated E2E spec that
    logs in as one of them to the welcome flow.

    This mirrors that migration's *intent* for the canonical users only, but uses
    completed rather than skipped: these fixtures did go through the flows in earlier
    E2E runs, so completed is the truthful status for them, whereas skipped is the
    truthful status for a real user who was never offered anything. Insert a completed
    row, at that flow's current version, for any (user_id, flow) pair that is missing,
    and repair one that was left pending/skipped by a previous partial run. It never
    touches rows for a user_id outside `users`, so a genuinely new user created later
    by an onboarding spec is left alone and still starts pending, exactly like a real
    signup.

    Step-managed flows (Import, Bulk) get the same treatment for every registered
    step. Their guides are driven by step rows, not by the flow row: without seeded
    step rows the runtime ensure inserts them pending, the Import guide then starts
    for a canonical user whose flow row says completed, and its coachmark covers the
    wizard of specs that are not about onboarding.
    """
    user_ids = [u.id for u in users if u.id is not None]
    if not user_ids:
        return

    existing_rows = {(row.user_id, row.flow): row for row in session.exec(select(UserOnboardingProgress).where(UserOnboardingProgress.user_id.in_(user_ids))).all()}  # type: ignore[union-attr]
    existing_steps = {(row.user_id, row.flow, row.step_id): row for row in session.exec(select(UserOnboardingStepProgress).where(UserOnboardingStepProgress.user_id.in_(user_ids))).all()}  # type: ignore[union-attr]

    inserted = 0
    repaired = 0
    steps_inserted = 0
    steps_repaired = 0
    for user_id in user_ids:
        for flow, current_version in ONBOARDING_FLOW_VERSIONS.items():
            row = existing_rows.get((user_id, flow))
            now = utcnow()
            if row is None:
                session.add(
                    UserOnboardingProgress(
                        user_id=user_id,
                        flow=flow,
                        status=OnboardingStatus.COMPLETED,
                        version=current_version,
                        created_at=now,
                        updated_at=now,
                        completed_at=now,
                    )
                )
                inserted += 1
            elif row.status != OnboardingStatus.COMPLETED or row.version != current_version:
                row.status = OnboardingStatus.COMPLETED
                row.version = current_version
                row.updated_at = now
                row.completed_at = now
                row.skipped_at = None
                session.add(row)
                repaired += 1
            for step_id in ONBOARDING_FLOW_STEPS.get(flow, ()):
                step = existing_steps.get((user_id, flow, step_id))
                if step is None:
                    session.add(
                        UserOnboardingStepProgress(
                            user_id=user_id,
                            flow=flow,
                            step_id=step_id,
                            status=OnboardingStatus.COMPLETED,
                            version=current_version,
                            created_at=now,
                            updated_at=now,
                            completed_at=now,
                        )
                    )
                    steps_inserted += 1
                elif step.status != OnboardingStatus.COMPLETED or step.version != current_version:
                    step.status = OnboardingStatus.COMPLETED
                    step.version = current_version
                    step.updated_at = now
                    step.completed_at = now
                    step.skipped_at = None
                    session.add(step)
                    steps_repaired += 1

    if inserted or repaired or steps_inserted or steps_repaired:
        session.commit()
    print(f"  ✅ Onboarding grandfathered for {len(user_ids)} canonical test user(s): {inserted} row(s) inserted, {repaired} row(s) repaired; {steps_inserted} step row(s) inserted, {steps_repaired} step row(s) repaired")


def populate_broker_user_access(session: Session):  # noqa: C901 — sequential fixture seeding steps
    """
    Associate all brokers with test users.

    This is required for brokers to be visible in the UI.
    - e2e_test_admin gets OWNER access to all brokers
    - e2e_test_user gets EDITOR access to half, VIEWER to others
    """
    print("\n👥 Creating Broker User Access...")
    print("-" * 60)

    # All test users we need (must match test-users.ts and test_runner.py)
    test_user_defs = [
        ("e2e_test_admin", "e2eadmin@test.example.com", "E2eAdminPass123!", True),
        ("e2e_test_user", "e2e@test.example.com", "E2eTestPass123!", False),
        ("e2e_test_user2", "e2e2@test.example.com", "E2eTestPass456!", False),
        ("e2e_user_alice", "alice@test.example.com", "AlicePass123!", False),
        ("e2e_user_bob", "bob@test.example.com", "BobPass123!", False),
        ("e2e_user_carol", "carol@test.example.com", "CarolPass123!", False),
        ("e2e_user_dave", "dave@test.example.com", "DavePass123!", False),
        ("e2e_user_eve", "eve@test.example.com", "EvePass123!", False),
        # "Free" users — NOT assigned to any broker, useful for search tests
        ("e2e_user_frank", "frank@test.example.com", "FrankPass123!", False),
        ("e2e_user_grace", "grace@test.example.com", "GracePass123!", False),
        # Gallery empty-state user — NO broker access, used to photograph dashboard empty state
        ("e2e_test_empty", "empty@test.example.com", "E2eEmptyPass123!", False),
    ]

    # Create any missing users
    for uname, email, pwd, is_admin in test_user_defs:
        existing = session.exec(select(User).where(User.username == uname)).first()
        if not existing:
            u = User(
                username=uname,
                email=email,
                hashed_password=hash_password(pwd),
                is_active=True,
                is_superuser=is_admin,
                session_version=first_session_version(),
            )
            session.add(u)
            print(f"  ✅ Created user: {uname}{' (admin)' if is_admin else ''}")
    session.commit()

    # Grandfather all canonical test users into onboarding as completed — see
    # _grandfather_onboarding_for_test_users() for why this can't be left to the
    # migration or to runtime lazy-ensure on a fresh test DB.
    canonical_usernames = [uname for uname, _email, _pwd, _is_admin in test_user_defs]
    canonical_users = session.exec(select(User).where(User.username.in_(canonical_usernames))).all()  # type: ignore[union-attr]
    _grandfather_onboarding_for_test_users(session, canonical_users)

    # Now fetch all users
    admin = session.exec(select(User).where(User.username == "e2e_test_admin")).first()
    user = session.exec(select(User).where(User.username == "e2e_test_user")).first()

    # Get all brokers
    brokers = session.exec(select(Broker)).all()

    if not brokers:
        print("  ⚠️  No brokers found to assign")
        return

    # Also find additional test users
    user2 = session.exec(select(User).where(User.username == "e2e_test_user2")).first()
    alice = session.exec(select(User).where(User.username == "e2e_user_alice")).first()
    bob = session.exec(select(User).where(User.username == "e2e_user_bob")).first()
    carol = session.exec(select(User).where(User.username == "e2e_user_carol")).first()
    dave = session.exec(select(User).where(User.username == "e2e_user_dave")).first()
    eve = session.exec(select(User).where(User.username == "e2e_user_eve")).first()

    # Assign brokers to admin as OWNER
    # First broker: shared ownership (admin 40%) to demo sharing feature with multiple owners
    # Other brokers: admin 100%
    if admin:
        for i, broker in enumerate(brokers):
            if i == 0:
                # First broker: admin gets 40% to leave room for co-ownership demo
                share = Decimal("0.4")
            else:
                share = Decimal("1")
            access = BrokerUserAccess(
                user_id=admin.id,
                broker_id=broker.id,
                role=UserRole.OWNER,
                share_percentage=share,
            )
            session.add(access)
            pct = int(share * 100)
            print(f"  ✅ {admin.username} → {broker.name} (OWNER, {pct}%)")

    # Assign e2e_test_user with mixed roles
    if user:
        for i, broker in enumerate(brokers):
            if i == 0:
                # First broker: co-owner with 30%
                role = UserRole.OWNER
                share = Decimal("0.3")
            elif i % 2 == 0:
                role = UserRole.EDITOR
                share = Decimal("0")
            else:
                role = UserRole.VIEWER
                share = Decimal("0")
            access = BrokerUserAccess(
                user_id=user.id,
                broker_id=broker.id,
                role=role,
                share_percentage=share,
            )
            session.add(access)
            pct_label = f"{int(share * 100)}%" if share > 0 else "0%"
            print(f"  ✅ {user.username} → {broker.name} ({role.value}, {pct_label})")

    # e2e_test_user2: VIEWER on first broker
    if user2 and brokers:
        access = BrokerUserAccess(
            user_id=user2.id,
            broker_id=brokers[0].id,
            role=UserRole.VIEWER,
            share_percentage=Decimal("0"),
        )
        session.add(access)
        print(f"  ✅ {user2.username} → {brokers[0].name} (VIEWER, 0%)")

    # alice: OWNER 20% on first broker, EDITOR on second
    if alice and len(brokers) >= 2:
        access1 = BrokerUserAccess(
            user_id=alice.id,
            broker_id=brokers[0].id,
            role=UserRole.OWNER,
            share_percentage=Decimal("0.2"),
        )
        session.add(access1)
        print(f"  ✅ {alice.username} → {brokers[0].name} (OWNER, 20%)")
        access2 = BrokerUserAccess(
            user_id=alice.id,
            broker_id=brokers[1].id,
            role=UserRole.EDITOR,
            share_percentage=Decimal("0"),
        )
        session.add(access2)
        print(f"  ✅ {alice.username} → {brokers[1].name} (EDITOR, 0%)")

    # bob: EDITOR on first broker, VIEWER on third
    if bob and len(brokers) >= 3:
        access1 = BrokerUserAccess(
            user_id=bob.id,
            broker_id=brokers[0].id,
            role=UserRole.EDITOR,
            share_percentage=Decimal("0"),
        )
        session.add(access1)
        print(f"  ✅ {bob.username} → {brokers[0].name} (EDITOR, 0%)")
        access2 = BrokerUserAccess(
            user_id=bob.id,
            broker_id=brokers[2].id,
            role=UserRole.VIEWER,
            share_percentage=Decimal("0"),
        )
        session.add(access2)
        print(f"  ✅ {bob.username} → {brokers[2].name} (VIEWER, 0%)")

    # carol: VIEWER on first broker
    if carol and brokers:
        access = BrokerUserAccess(
            user_id=carol.id,
            broker_id=brokers[0].id,
            role=UserRole.VIEWER,
            share_percentage=Decimal("0"),
        )
        session.add(access)
        print(f"  ✅ {carol.username} → {brokers[0].name} (VIEWER, 0%)")

    # dave: EDITOR on second broker
    if dave and len(brokers) >= 2:
        access = BrokerUserAccess(
            user_id=dave.id,
            broker_id=brokers[1].id,
            role=UserRole.EDITOR,
            share_percentage=Decimal("0"),
        )
        session.add(access)
        print(f"  ✅ {dave.username} → {brokers[1].name} (EDITOR, 0%)")

    # eve: VIEWER on first and second broker
    if eve and len(brokers) >= 2:
        access1 = BrokerUserAccess(
            user_id=eve.id,
            broker_id=brokers[0].id,
            role=UserRole.VIEWER,
            share_percentage=Decimal("0"),
        )
        session.add(access1)
        print(f"  ✅ {eve.username} → {brokers[0].name} (VIEWER, 0%)")
        access2 = BrokerUserAccess(
            user_id=eve.id,
            broker_id=brokers[1].id,
            role=UserRole.VIEWER,
            share_percentage=Decimal("0"),
        )
        session.add(access2)
        print(f"  ✅ {eve.username} → {brokers[1].name} (VIEWER, 0%)")

    # ── Coinbase (index 4): Rich multi-user demo for gallery screenshots ──
    # Commit first to ensure all records from the loop above are persisted.
    session.commit()

    # Helper: upsert broker access (find existing or create new)
    def _upsert_access(user_obj, broker_obj, role, share_pct):
        existing = session.exec(
            select(BrokerUserAccess).where(
                BrokerUserAccess.user_id == user_obj.id,
                BrokerUserAccess.broker_id == broker_obj.id,
            )
        ).first()
        if existing:
            existing.role = role
            existing.share_percentage = share_pct
            session.add(existing)
            pct = int(share_pct * 100)
            print(f"  🔄 {user_obj.username} → {broker_obj.name} ({role.value}, {pct}%) [updated]")
        else:
            access = BrokerUserAccess(
                user_id=user_obj.id,
                broker_id=broker_obj.id,
                role=role,
                share_percentage=share_pct,
            )
            session.add(access)
            pct = int(share_pct * 100)
            print(f"  ✅ {user_obj.username} → {broker_obj.name} ({role.value}, {pct}%)")

    # Admin already has 100% ownership from the loop above.
    # Reduce admin to 40% and add co-owners + editors + viewers.
    coinbase_broker = brokers[4] if len(brokers) > 4 else None
    if coinbase_broker and admin:
        _upsert_access(admin, coinbase_broker, UserRole.OWNER, Decimal("0.4"))

        if user:
            _upsert_access(user, coinbase_broker, UserRole.OWNER, Decimal("0.3"))

        if alice:
            _upsert_access(alice, coinbase_broker, UserRole.OWNER, Decimal("0.2"))

        if bob:
            _upsert_access(bob, coinbase_broker, UserRole.EDITOR, Decimal("0"))

        if carol:
            _upsert_access(carol, coinbase_broker, UserRole.VIEWER, Decimal("0"))

        if dave:
            _upsert_access(dave, coinbase_broker, UserRole.EDITOR, Decimal("0"))

        if eve:
            _upsert_access(eve, coinbase_broker, UserRole.VIEWER, Decimal("0"))

        if user2:
            _upsert_access(user2, coinbase_broker, UserRole.VIEWER, Decimal("0"))

    session.commit()


#: The key of a mock asset's 1.3-style classification (the JSON the old ``classification_params`` column held). It is
#: not a column any more (plan 68, D7b): ``populate_assets`` takes it out of the dict before building the ``Asset`` and
#: writes its parts as the ``legacy`` profile rows migration 006 copies from that column on an upgrade.
LEGACY_CLASSIFICATION_KEY = "legacy_classification"

#: The parts of a 1.3 classification and the profile voices migration 006 copies them to (plan 68, A4).
_LEGACY_PROFILE_PARTS = (("short_description", "description"), ("geographic_area", "geography"), ("sector_area", "sector"))


def _legacy_profile_rows(asset: Asset, classification: str | None) -> list[AssetProfileUpdate]:
    """The ``legacy`` profile rows of an asset's 1.3-style ``classification`` (JSON text), as migration 006 writes them
    on an upgrade.

    Mirrors migration 006 (plan 68, A4): a freshly populated database is created at the head, so the copy never ran
    on these rows, and since D2 the portfolio engine reads countries and sectors from the profile only. A value the
    catalogue refuses is skipped with a line, as the migration does.
    """
    params = json.loads(classification, parse_float=Decimal) if classification else {}
    rows = []
    for part, voice in _LEGACY_PROFILE_PARTS:
        raw = params.get(part)
        if raw is None:
            continue
        value = raw if part == "short_description" else {key: str(weight) for key, weight in raw.get("distribution", {}).items()}
        try:
            stored = normalize_value(voice, value)
        except ProfileValueError as error:
            print(f"  ⚠️  {asset.display_name}: {voice} not copied to the profile ({error.reason})")
            continue
        if stored is not None:
            # The populate day for now: date_legacy_profile_rows moves it to the asset's first day once prices and
            # transactions are in, as migration 006 dates them (A4b)
            rows.append(AssetProfileUpdate(asset_id=asset.id, key=voice, value=json.dumps(stored, ensure_ascii=False, separators=(",", ":")), source="legacy", read_on=date.today()))
    return rows


def date_legacy_profile_rows(session: Session) -> None:
    """The ``legacy`` profile rows on their asset's first day, as migration 006 dates them (plan 68, A4b): the earliest of
    the day of its ``created_at``, its first price and its first transaction; with neither, the day of ``created_at``.
    Run after every step that writes prices or transactions. A row of a source or of a user is never moved."""
    first_days = session.exec(text("""
            SELECT a.id,
                   min(date(a.created_at),
                       coalesce((SELECT min(p.date) FROM price_history p WHERE p.asset_id = a.id), '9999-12-31'),
                       coalesce((SELECT min(t.date) FROM transactions t WHERE t.asset_id = a.id), '9999-12-31'))
            FROM assets a
            WHERE a.id IN (SELECT DISTINCT asset_id FROM asset_profile_updates WHERE source = 'legacy')
            """)).all()
    for asset_id, day in first_days:
        session.exec(text("UPDATE asset_profile_updates SET read_on = :day WHERE asset_id = :asset AND source = 'legacy'").bindparams(day=str(day)[:10], asset=asset_id))
    session.commit()
    print(f"  ✅ legacy profile rows of {len(first_days)} assets dated on their first day")


#: The fund whose profile has a history of its own (plan 68, E12): the gallery's «Profilo» tab, «Ultime variazioni» and
#: «Storia del dato» read it. No test reads its profile; the offline gallery reads only its name and price.
PROFILE_HISTORY_FUND = "Amundi Core MSCI World UCITS ETF Acc"


def populate_profile_history(session: Session) -> None:
    """A fund's profile with a history (plan 68, E12), as the enrichers and a user would have written it, dated on its
    first price day and after: the TER read by justETF, corrected by hand, then read again; the fund size read three
    times; the fund's enrichers (justETF, then Borsa Italiana) with the state of a read this morning, so «Aggiorna» says
    when and the fund size is confirmed. The enrichers are bound but not served on a lane (``LIBREFOLIO_ENRICHERS_ENABLED``
    is ``mockenrich`` there): nothing ever reads them. Run after ``date_legacy_profile_rows``."""
    from backend.app.db.models import AssetEnrichers  # noqa: PLC0415 — the bindings' table, read only by this step

    print("\n🧾 Profile history of one fund...")
    fund = session.exec(select(Asset).where(Asset.display_name == PROFILE_HISTORY_FUND)).one()
    user = session.exec(select(User).where(User.username == "e2e_test_user")).one()
    first_price = session.exec(text("SELECT min(date) FROM price_history WHERE asset_id = :asset").bindparams(asset=fund.id)).one()[0]
    today = date.today()
    # Its first price day (the seed's prices go back up to three years); never later than 120 days ago, before the steps below
    first = min(date.fromisoformat(str(first_price)[:10]) if first_price else today, today - timedelta(days=120))

    def row(key: str, value: object, source: str, day: date, user_id: int | None = None) -> AssetProfileUpdate:
        # Written on the day it is true from: the «Latest changes» panel orders by writing time, and the history says
        # «written by hand on …» only when the two days differ, which would change the gallery's shots every day
        written = datetime.fromisoformat(f"{day.isoformat()}T12:00:00+00:00")
        return AssetProfileUpdate(asset_id=fund.id, key=key, value=json.dumps(normalize_value(key, value)), source=source, user_id=user_id, read_on=day, source_date=None if source == "user" else day, created_at=written)

    session.add_all(
        [
            row("ter", "0.0020", "justetf", first),
            row("ter", "0.0018", "user", today - timedelta(days=60), user_id=user.id),
            row("ter", "0.0017", "justetf", today - timedelta(days=30)),
            row("fund_size", {"amount": "412000000", "currency": "EUR"}, "justetf", today - timedelta(days=90)),
            row("fund_size", {"amount": "468000000", "currency": "EUR"}, "justetf", today - timedelta(days=45)),
            row("fund_size", {"amount": "523000000", "currency": "EUR"}, "justetf", today - timedelta(days=7)),
        ]
    )
    read_at = datetime.combine(today, datetime.min.time()).replace(hour=3).isoformat() + "+00:00"
    config = {"justetf": {"identifier_type": "ISIN", "identifier": fund.identifier_isin}, "borsa_italiana": {"identifier_type": "ISIN", "identifier": fund.identifier_isin}}
    state = {
        "justetf": {"read_at": read_at, "status": "ok", "error_code": None, "retry_after": None, "voices": 2, "confirmed": {"ter": read_at, "fund_size": read_at}},
        "borsa_italiana": {"read_at": read_at, "status": "not_found", "error_code": None, "retry_after": None, "voices": 0, "confirmed": {}},
    }
    session.add(AssetEnrichers(asset_id=fund.id, config=json.dumps(config), state=json.dumps(state)))
    session.commit()
    print(f"  ✅ {PROFILE_HISTORY_FUND}: TER and fund size with a history, bound to justETF and Borsa Italiana")


def populate_assets(session: Session):
    """Create asset records."""
    print("\n📈 Creating Assets...")
    print("-" * 60)

    assets = [
        # US Stocks (USD)
        {
            "display_name": "Apple Inc.",
            "currency": "USD",
            "asset_type": AssetType.STOCK,
            "identifier_ticker": "AAPL",
            "user_url": "https://investor.apple.com",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Technology company",
                    "geographic_area": {"distribution": {"USA": 1.0}},
                    "sector_area": {"distribution": {"Technology": 0.85, "Services": 0.15}},
                }
            ),
        },
        {
            "display_name": "Microsoft Corporation",
            "currency": "USD",
            "asset_type": AssetType.STOCK,
            "identifier_ticker": "MSFT",
            "user_url": "https://www.microsoft.com/en-us/investor",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Software and cloud computing",
                    "geographic_area": {"distribution": {"USA": 1.0}},
                    "sector_area": {"distribution": {"Technology": 0.70, "Cloud": 0.30}},
                }
            ),
        },
        {
            "display_name": "Tesla, Inc.",
            "currency": "USD",
            "asset_type": AssetType.STOCK,
            "identifier_ticker": "TSLA",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Electric vehicles and clean energy",
                    "geographic_area": {"distribution": {"USA": 0.50, "CHN": 0.25, "DEU": 0.25}},
                    "sector_area": {"distribution": {"Consumer Discretionary": 0.70, "Energy": 0.30}},
                }
            ),
        },
        # ETFs (EUR)
        # NOTE (I-bis #13.6, 2026-04-22): rimossi "Vanguard FTSE All-World UCITS ETF"
        # e "iShares Core S&P 500 UCITS ETF" dal mock. Rationale: Vanguard ha un
        # provider yfinance instabile e avevamo comunque abbastanza ETF di esempio
        # (Amundi Core MSCI World, Amundi MSCI Semiconductors). Tutte le transazioni
        # e i price history associati sono stati cascade-removed.
        # Crowdfunding Loans (EUR)
        {
            "display_name": "RE Loan Milano",
            "currency": "EUR",
            "asset_type": AssetType.CROWDFUND,
            # Marked inactive — fixture for testing the "inactive asset" UI state.
            "active": False,
            "legacy_classification": json.dumps(
                {
                    "short_description": "Real estate development loan in Milan (closed position)",
                    "geographic_area": {"distribution": {"ITA": 1.0}},
                    "sector_area": {"distribution": {"Real Estate": 1.0}},
                }
            ),
        },
        {
            "display_name": "RE Loan Roma",
            "currency": "EUR",
            "asset_type": AssetType.CROWDFUND,
            "legacy_classification": json.dumps(
                {
                    "short_description": "Residential project in Rome",
                    "geographic_area": {"distribution": {"ITA": 1.0}},
                    "sector_area": {"distribution": {"Real Estate": 1.0}},
                }
            ),
        },
        # Cryptocurrencies (USD) for Coinbase
        {
            "display_name": "Bitcoin",
            "currency": "USD",
            "asset_type": AssetType.CRYPTO,
            "identifier_ticker": "BTC-USD",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Digital gold, store of value",
                    "sector_area": {"distribution": {"Other": 1.0}},
                }
            ),
        },
        {
            "display_name": "Ethereum",
            "currency": "USD",
            "asset_type": AssetType.CRYPTO,
            "identifier_ticker": "ETH-USD",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Smart contract platform",
                    "sector_area": {"distribution": {"Other": 1.0}},
                }
            ),
        },
        # Assets WITHOUT transactions — for testing delete success flow
        {
            "display_name": "NVIDIA Corporation",
            "currency": "USD",
            "asset_type": AssetType.STOCK,
            "identifier_ticker": "NVDA",
            "legacy_classification": json.dumps(
                {
                    "short_description": "GPU and AI computing leader",
                    "geographic_area": {"distribution": {"USA": 1.0}},
                    "sector_area": {"distribution": {"Technology": 1.0}},
                }
            ),
        },
        {
            "display_name": "Amundi Core MSCI World UCITS ETF Acc",
            "currency": "EUR",
            "asset_type": AssetType.ETF,
            "identifier_isin": "IE000BI8OT95",
            "identifier_ticker": "MWRD",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Global developed markets ETF (accumulating) — served via JustETF",
                    "geographic_area": {"distribution": {"USA": 0.65, "DEU": 0.08, "GBR": 0.08, "JPN": 0.07, "FRA": 0.06, "CHN": 0.06}},
                    "sector_area": {"distribution": {"Other": 1.0}},
                }
            ),
        },
        # INDEX assets — benchmarks, no transactions allowed
        {
            "display_name": "S&P 500",
            "currency": "USD",
            "asset_type": AssetType.INDEX,
            "identifier_ticker": "^GSPC",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Standard & Poor's 500 — US large-cap benchmark index",
                    "geographic_area": {"distribution": {"USA": 1.0}},
                    "sector_area": {"distribution": {"Other": 1.0}},
                }
            ),
        },
        {
            "display_name": "MSCI World Index",
            "currency": "USD",
            "asset_type": AssetType.INDEX,
            "identifier_ticker": "URTH",
            "legacy_classification": json.dumps(
                {
                    "short_description": "MSCI World Index — global developed markets benchmark",
                    "geographic_area": {
                        "distribution": {
                            "USA": 0.70,
                            "JPN": 0.06,
                            "GBR": 0.04,
                            "FRA": 0.03,
                            "DEU": 0.03,
                            "CAN": 0.04,
                            "CHE": 0.03,
                            "AUS": 0.03,
                            "NLD": 0.02,
                            "SWE": 0.02,
                        }
                    },
                }
            ),
        },
        # Scheduled Investment — bond with interest schedule
        {
            "display_name": "BTP Italia 2028",
            "currency": "EUR",
            "asset_type": AssetType.BOND,
            "user_url": "https://www.dt.mef.gov.it/it/debito_pubblico/titoli_di_stato/",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Italian government inflation-linked bond maturing 2028",
                    "geographic_area": {"distribution": {"ITA": 1.0}},
                    "sector_area": {"distribution": {"Government Bonds": 1.0}},
                }
            ),
        },
        # CSS Scraper — gold spot price
        {
            "display_name": "Gold Spot Price",
            "currency": "USD",
            "asset_type": AssetType.OTHER,
            "user_url": "https://www.kitco.com/charts/livegold.html",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Gold spot price (XAU/USD) via web scraping",
                    "sector_area": {"distribution": {"Basic Materials": 1.0}},
                }
            ),
        },
        # JustETF — live-quote provider (ISIN-based). Used to validate F.2/F.3 current-price
        # persistence (bootstrap + intra-day extend) through a non-yfinance plugin.
        {
            "display_name": "Amundi MSCI Semiconductors UCITS ETF Acc",
            "currency": "EUR",
            "asset_type": AssetType.ETF,
            "identifier_isin": "LU1900066033",
            "identifier_ticker": "CHIP",
            "user_url": "https://www.justetf.com/it/etf-profile.html?isin=LU1900066033",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Semiconductors sector ETF tracking MSCI World Semiconductors & Semiconductor Equipment index",
                    "geographic_area": {"distribution": {"USA": 0.80, "TWN": 0.08, "KOR": 0.04, "JPN": 0.03, "NLD": 0.03, "DEU": 0.02}},
                    "sector_area": {"distribution": {"Technology": 1.0}},
                }
            ),
        },
        # JustETF — USD-denominated variant. Tests multi-currency provider_params flow:
        # currency="USD" → history works, current price NOT_SUPPORTED (gettex is EUR-only).
        {
            "display_name": "iShares Core MSCI World UCITS ETF USD (Acc)",
            "currency": "USD",
            "asset_type": AssetType.ETF,
            "identifier_isin": "IE00B4L5Y983",
            "identifier_ticker": "IWDA",
            "user_url": "https://www.justetf.com/it/etf-profile.html?isin=IE00B4L5Y983",
            "legacy_classification": json.dumps(
                {
                    "short_description": "iShares Core MSCI World — global developed markets ETF, USD share class",
                    "geographic_area": {
                        "distribution": {
                            "USA": 0.70,
                            "JPN": 0.06,
                            "GBR": 0.04,
                            "FRA": 0.03,
                            "DEU": 0.03,
                            "CAN": 0.04,
                            "CHE": 0.03,
                            "AUS": 0.03,
                            "NLD": 0.02,
                            "SWE": 0.02,
                        }
                    },
                    "sector_area": {"distribution": {"Technology": 0.25, "Financials": 0.15, "Health Care": 0.12, "Industrials": 0.12, "Consumer Discretionary": 0.11, "Other": 0.25}},
                }
            ),
        },
        # CSS Scraper — Italian government bond (BTP) from Borsa Italiana. Sourced from the
        # existing backend test (test_css_scraper_current_price). Validates the F.2/F.3
        # current-price persist flow against a provider that has no history support.
        {
            "display_name": "BTP Più Sc Fb33 EUR",
            "currency": "EUR",
            "asset_type": AssetType.BOND,
            "user_url": "https://www.borsaitaliana.it/borsa/obbligazioni/mot/btp/scheda/IT0005634800.html?lang=en",
            "legacy_classification": json.dumps(
                {
                    "short_description": "Italian government bond (BTP Più, maturity Feb 2033) — current price scraped from Borsa Italiana",
                    "geographic_area": {"distribution": {"ITA": 1.0}},
                    "sector_area": {"distribution": {"Government Bonds": 1.0}},
                }
            ),
        },
        # Test KRW Stock — no EUR/KRW or USD/KRW pair configured → triggers missing pair scenario
        {
            "display_name": "Test KRW Stock",
            "currency": "KRW",
            "asset_type": AssetType.STOCK,
            "legacy_classification": json.dumps(
                {
                    "short_description": "Test asset in KRW for WAC FX missing pair scenario",
                    "geographic_area": {"distribution": {"KOR": 1.0}},
                    "sector_area": {"distribution": {"Technology": 1.0}},
                }
            ),
        },
    ]

    classified: list[tuple[Asset, str]] = []
    for asset_data in assets:
        classification = asset_data.pop(LEGACY_CLASSIFICATION_KEY, None)
        asset = Asset(**asset_data)
        # Mirror migration 003, which seeds is_benchmark from asset_type == INDEX.
        # That UPDATE runs at migration time, against a database these rows do not yet
        # exist in, so a freshly populated dataset would otherwise carry zero benchmarks
        # and leave the comparison analytic with nothing to compare against.
        if asset.asset_type == AssetType.INDEX:
            asset.is_benchmark = True
        session.add(asset)
        if classification:
            classified.append((asset, classification))
        print(f"  ✅ {asset.display_name} ({asset.currency})")

    session.commit()

    # Their countries, sectors and description in the profile, as migration 006 copies them (plan 68, A4 and D2)
    profile_rows = [row for asset, classification in classified for row in _legacy_profile_rows(asset, classification)]
    session.add_all(profile_rows)
    session.commit()
    print(f"  ✅ {len(profile_rows)} legacy profile rows")

    # The modified duration of one bond, as the Borsa Italiana enricher reads it (plan 70, RN-25): the rates scenario of
    # its Risk tab reads it. The other seeded bond, BTP Più, keeps none: its tab says the profile has no duration.
    bond = session.exec(select(Asset).where(Asset.display_name == "BTP Italia 2028")).one()
    session.add(AssetProfileUpdate(asset_id=bond.id, key="modified_duration", value=json.dumps(normalize_value("modified_duration", "2.15")), source="borsa_italiana", read_on=date.today()))
    session.commit()
    print("  ✅ BTP Italia 2028: modified duration 2.15 years in the profile")


def populate_asset_provider_assignments(session: Session):
    """Assign data providers to assets that need price fetching."""
    print("\n🔌 Assigning Asset Providers...")
    print("-" * 60)

    # Map assets to their provider configs
    provider_configs = [
        ("Apple Inc.", "yfinance", "AAPL", IdentifierType.TICKER, None),
        ("Microsoft Corporation", "yfinance", "MSFT", IdentifierType.TICKER, None),
        ("Tesla, Inc.", "yfinance", "TSLA", IdentifierType.TICKER, None),
        ("Bitcoin", "yfinance", "BTC-USD", IdentifierType.TICKER, None),
        ("Ethereum", "yfinance", "ETH-USD", IdentifierType.TICKER, None),
        # Assets without transactions (for testing delete success flow)
        ("NVIDIA Corporation", "yfinance", "NVDA", IdentifierType.TICKER, None),
        # Amundi Core MSCI World ETF via JustETF (ISIN-based) — yfinance has issues
        # reaching this instrument so we route it through the JustETF live-quote plugin.
        ("Amundi Core MSCI World UCITS ETF Acc", "justetf", "IE000BI8OT95", IdentifierType.ISIN, None),
        # INDEX benchmarks (price tracking only, no transactions)
        ("S&P 500", "yfinance", "^GSPC", IdentifierType.TICKER, None),
        ("MSCI World Index", "yfinance", "URTH", IdentifierType.TICKER, None),
        # Scheduled Investment — BTP Italia with interest schedule.
        # Schema: FAScheduledInvestmentSchedule (see schemas/assets/scheduled_investment.py). Periods
        # must be contiguous + non-overlapping. `asset_events` is optional.
        # Config: DAILY maturation + generate_interest=False → smooth growing line
        # (no auto-coupon reset). Useful for visual regression testing and to
        # exercise the daily loop of _generate_schedule_values without touching
        # the reset path.
        (
            "BTP Italia 2028",
            "scheduled_investment",
            None,
            ProviderInputType.AUTO_GENERATED,
            {
                "initial_value": {"code": "EUR", "amount": 10000},
                "interest_type": "SIMPLE",
                "day_count": "ACT/365",
                "schedule": [
                    {
                        "start_date": "2024-01-15",
                        "end_date": "2028-01-15",
                        "annual_rate": 0.035,
                        "maturation_frequency": "DAILY",
                        "generate_interest": False,
                    }
                ],
            },
        ),
        # CSS Scraper — Gold spot price
        (
            "Gold Spot Price",
            "css_scraper",
            "https://www.kitco.com/charts/livegold.html",
            ProviderInputType.URL,
            {
                # Kitco updated the markup — the old "#sp-last" selector no longer
                # resolves. This deeply-nested selector targets the current-price
                # <h3> in the live quote card (captured 2026-04-22).
                "current_css_selector": "#__next > div > main > div.mx-auto.box-border.w-full.max-w-full.px-5.md\\:w-\\[975px\\].md\\:px-\\[15px\\].desktop\\:w-\\[1290px\\] > div.block.md\\:gap-\\[15px\\].tablet\\:grid.tablet\\:grid-cols-\\[300px_1fr\\].tablet\\:grid-rows-\\[auto_auto\\].desktop\\:grid-cols-\\[300px_1fr_300px\\] > div.tablet\\:col-start-1.tablet\\:row-start-1 > div.relative.mb-\\[30px\\].rounded-lg.border.border-\\[\\#E5E5E5\\].px-\\[15px\\].pb-\\[17px\\].pt-\\[10px\\].leading-5 > div:nth-child(1) > div.border-b.border-ktc-borders > div.mb-2.text-right > h3",
                "currency": "USD",
                "decimal_format": "us",
            },
        ),
        # JustETF — Amundi MSCI Semiconductors UCITS ETF Acc (ISIN-based provider).
        # Useful to verify F.2 bootstrap + F.3 intra-day extend through a live-quote
        # provider that is neither yfinance nor a raw URL scraper.
        (
            "Amundi MSCI Semiconductors UCITS ETF Acc",
            "justetf",
            "LU1900066033",
            ProviderInputType.ISIN,
            None,
        ),
        # JustETF — USD variant. Exercises multi-currency provider_params:
        # history fetched in USD, current price NOT_SUPPORTED (EUR-only limitation).
        (
            "iShares Core MSCI World UCITS ETF USD (Acc)",
            "justetf",
            "IE00B4L5Y983",
            ProviderInputType.ISIN,
            {"currency": "USD"},
        ),
        # CSS Scraper — Italian BTP quote from Borsa Italiana (no history support,
        # only current price). Directly mirrors test_css_scraper_current_price so the
        # selector + decimal format are known to work.
        (
            "BTP Più Sc Fb33 EUR",
            "css_scraper",
            "https://www.borsaitaliana.it/borsa/obbligazioni/mot/btp/scheda/IT0005634800.html?lang=en",
            ProviderInputType.URL,
            {
                "current_css_selector": ".summary-value strong",
                "currency": "EUR",
                "decimal_format": "us",
            },
        ),
    ]

    for display_name, provider_code, identifier, id_type, params in provider_configs:
        asset = session.exec(select(Asset).where(Asset.display_name == display_name)).first()

        if asset:
            assignment = AssetProviderAssignment(
                asset_id=asset.id,
                provider_code=provider_code,
                identifier=identifier,
                identifier_type=id_type,
                provider_params=json.dumps(params) if params else None,
            )
            session.add(assignment)
            print(f"  ✅ {display_name} → {provider_code} ({identifier})")

    session.commit()


def populate_transactions(session: Session):
    """Create unified transaction records (deposits, buys, sells, dividends, etc.)."""
    print("\n📊 Creating Transactions...")
    print("-" * 60)

    # Get brokers and assets
    ib = session.exec(select(Broker).where(Broker.name == "Interactive Brokers")).first()
    degiro = session.exec(select(Broker).where(Broker.name == "DEGIRO")).first()
    directa = session.exec(select(Broker).where(Broker.name == "Directa SIM")).first()
    etoro = session.exec(select(Broker).where(Broker.name == "eToro")).first()
    coinbase = session.exec(select(Broker).where(Broker.name == "Coinbase")).first()
    recrowd = session.exec(select(Broker).where(Broker.name == "Recrowd")).first()

    apple = session.exec(select(Asset).where(Asset.display_name == "Apple Inc.")).first()
    msft = session.exec(select(Asset).where(Asset.display_name == "Microsoft Corporation")).first()
    tesla = session.exec(select(Asset).where(Asset.display_name == "Tesla, Inc.")).first()
    loan1 = session.exec(select(Asset).where(Asset.display_name == "RE Loan Milano")).first()
    loan2 = session.exec(select(Asset).where(Asset.display_name == "RE Loan Roma")).first()
    btc = session.exec(select(Asset).where(Asset.display_name == "Bitcoin")).first()
    eth = session.exec(select(Asset).where(Asset.display_name == "Ethereum")).first()
    jpy_stock = session.exec(select(Asset).where(Asset.display_name == "Test KRW Stock")).first()

    today = date.today()

    transactions = [
        # 2025-09-30: Initial deposits — placed in the PAST before BRIM dup-test
        # so the portfolio history starts with a realistic NAV and all subsequent
        # transactions are proper intermediate cash flows for MWRR calculations.
        {
            "broker": ib,
            "asset": None,
            "type": TransactionType.DEPOSIT,
            "quantity": Decimal("0"),
            "amount": Decimal("15000.00"),
            "currency": "EUR",
            "tx_date": _INITIAL_DEPOSIT_DATE,
            "days_ago": 0,  # unused (tx_date takes precedence)
            "description": "Initial EUR funding from bank",
        },
        {
            "broker": ib,
            "asset": None,
            "type": TransactionType.DEPOSIT,
            "quantity": Decimal("0"),
            "amount": Decimal("10000.00"),
            "currency": "USD",
            "tx_date": _INITIAL_DEPOSIT_DATE,
            "days_ago": 0,
            "description": "Initial USD funding from bank",
        },
        {
            "broker": degiro,
            "asset": None,
            "type": TransactionType.DEPOSIT,
            "quantity": Decimal("0"),
            "amount": Decimal("10000.00"),
            "currency": "EUR",
            "tx_date": _INITIAL_DEPOSIT_DATE,
            "days_ago": 0,
            "description": "Initial deposit",
        },
        {
            "broker": recrowd,
            "asset": None,
            "type": TransactionType.DEPOSIT,
            "quantity": Decimal("0"),
            "amount": Decimal("15000.00"),
            "currency": "EUR",
            "tx_date": _INITIAL_DEPOSIT_DATE,
            "days_ago": 0,
            "description": "P2P lending capital",
        },
        # Day -28: Buy AAPL on Interactive Brokers
        {
            "broker": ib,
            "asset": apple,
            "type": TransactionType.BUY,
            "quantity": Decimal("15.0"),
            "amount": Decimal("-2633.50"),  # 15 * 175.50 + 1.00 fee
            "currency": "USD",
            "days_ago": 28,
            "fee": Decimal("1.00"),
            "description": "Initial AAPL purchase",
        },
        # Day -20: Invest in loan 1 on Recrowd
        {
            "broker": recrowd,
            "asset": loan1,
            "type": TransactionType.BUY,
            "quantity": Decimal("1.0"),
            "amount": Decimal("-10000.00"),
            "currency": "EUR",
            "days_ago": 20,
            "description": "P2P lending - Milano Centro",
        },
        # Day -18: Buy MSFT on Interactive Brokers
        {
            "broker": ib,
            "asset": msft,
            "type": TransactionType.BUY,
            "quantity": Decimal("10.0"),
            "amount": Decimal("-3803.50"),  # 10 * 380.25 + 1.00 fee
            "currency": "USD",
            "days_ago": 18,
            "fee": Decimal("1.00"),
            "description": "Diversification into MSFT",
        },
        # Day -15: Invest in loan 2 on Recrowd
        {
            "broker": recrowd,
            "asset": loan2,
            "type": TransactionType.BUY,
            "quantity": Decimal("1.0"),
            "amount": Decimal("-5000.00"),
            "currency": "EUR",
            "days_ago": 15,
            "description": "P2P lending - Roma Parioli",
        },
        # Day -8: Receive dividend from AAPL, gross: 15 shares x 0.25 USD. Its 30% withholding (1.13 USD) is a TAX linked
        # to it (link_mock_charges): 2.62 USD net in cash.
        {
            "broker": ib,
            "asset": apple,
            "type": TransactionType.DIVIDEND,
            "quantity": Decimal("0"),
            "amount": Decimal("3.75"),
            "currency": "USD",
            "days_ago": 8,
            "description": "Q4 dividend payment",
        },
        # Day -5: Sell some AAPL (taking profit)
        {
            "broker": ib,
            "asset": apple,
            "type": TransactionType.SELL,
            "quantity": Decimal("-5.0"),  # Negative for sell
            "amount": Decimal("910.00"),  # 5 * 182.00; the 1.00 USD commission is a FEE linked to it (link_mock_charges)
            "currency": "USD",
            "days_ago": 5,
            "description": "Taking profits",
        },
        # Day -1: Interest payment from loan 1, gross. Its 26% withholding (24.89 EUR) is a TAX linked to it
        # (link_mock_charges): 70.83 EUR net in cash. Dated a day ago so the row, with its
        # charge badge, is on the first screen of the transactions list (gallery shot `transactions/list`).
        {
            "broker": recrowd,
            "asset": loan1,
            "type": TransactionType.INTEREST,
            "quantity": Decimal("0"),
            "amount": Decimal("95.72"),
            "currency": "EUR",
            "days_ago": 1,
            "description": "Monthly interest payment",
        },
        # Day -1: Fee transaction
        {
            "broker": ib,
            "asset": None,
            "type": TransactionType.FEE,
            "quantity": Decimal("0"),
            "amount": Decimal("-5.00"),
            "currency": "USD",
            "days_ago": 1,
            "description": "Monthly platform fee",
        },
        # Day -4 / -4: a FEE and a TAX *attached to an asset*.
        #
        # Every other FEE/TAX in this file has `asset: None` — they are account-level
        # charges, and the FIFO engine has nothing to attach them to. That left
        # `allocated_fees`/`allocated_taxes` at zero for every lot in the database, so
        # LotCustodyModal's whole net-cost section (`{#if lotHasNetCosts}`: gross vs net
        # P&L, net return) was unreachable by any test — verified by scanning the lots
        # of Interactive Brokers and finding none that qualified.
        #
        # These two hang off Apple, which IB holds in several lots, and are dated inside
        # the lots' lifetime so `_allocate_cost_pools` has fragments to spread them over.
        # Amounts are small on purpose: they must not turn any balance negative.
        {
            "broker": ib,
            "asset": apple,
            "type": TransactionType.FEE,
            "quantity": Decimal("0"),
            "amount": Decimal("-3.20"),
            "currency": "USD",
            "days_ago": 4,
            "description": "AAPL custody fee (asset-attached, feeds lot cost allocation)",
        },
        {
            "broker": ib,
            "asset": apple,
            "type": TransactionType.TAX,
            "quantity": Decimal("0"),
            "amount": Decimal("-1.13"),
            "currency": "USD",
            "days_ago": 4,
            "description": "AAPL financial transaction tax (asset-attached, feeds lot cost allocation)",
        },
        # --- Directa SIM transactions ---
        # 2025-09-30: Initial deposit to Directa (EUR)
        {
            "broker": directa,
            "asset": None,
            "type": TransactionType.DEPOSIT,
            "quantity": Decimal("0"),
            "amount": Decimal("8000.00"),
            "currency": "EUR",
            "tx_date": _INITIAL_DEPOSIT_DATE,
            "days_ago": 0,
            "description": "Bonifico da conto corrente",
        },
        # 2025-09-30: USD deposit to Directa (for US stock purchases)
        {
            "broker": directa,
            "asset": None,
            "type": TransactionType.DEPOSIT,
            "quantity": Decimal("0"),
            "amount": Decimal("2000.00"),
            "currency": "USD",
            "tx_date": _INITIAL_DEPOSIT_DATE,
            "days_ago": 0,
            "description": "Cambio EUR/USD per acquisti US",
        },
        # Day -22: Buy Tesla on Directa
        {
            "broker": directa,
            "asset": tesla,
            "type": TransactionType.BUY,
            "quantity": Decimal("8.0"),
            "amount": Decimal("-1840.00"),  # 8 * 230.00; the 5.00 USD commission is a FEE linked to it (link_mock_charges)
            "currency": "USD",
            "days_ago": 22,
            "description": "Acquisto TSLA",
        },
        # Day -10: Buy Apple on Directa in EUR (WAC FX test — EUR != asset ccy USD)
        {
            "broker": directa,
            "asset": apple,
            "type": TransactionType.BUY,
            "quantity": Decimal("5.0"),
            "amount": Decimal("-875.00"),  # 5 * 175.00 EUR
            "currency": "EUR",
            "days_ago": 10,
            "description": "AAPL Directa EUR - WAC FX test",
        },
        # Day -4: Buy Apple on Directa in EUR (second lot for WAC FX)
        {
            "broker": directa,
            "asset": apple,
            "type": TransactionType.BUY,
            "quantity": Decimal("3.0"),
            "amount": Decimal("-540.00"),  # 3 * 180.00 EUR
            "currency": "EUR",
            "days_ago": 4,
            "description": "AAPL Directa EUR - WAC FX test 2",
        },
        # Day -6: Buy Test KRW Stock on Directa in EUR (EUR → KRW conversion needed, no pair configured)
        {
            "broker": directa,
            "asset": jpy_stock,
            "type": TransactionType.BUY,
            "quantity": Decimal("10.0"),
            "amount": Decimal("-500.00"),  # 10 * 50.00 EUR
            "currency": "EUR",
            "days_ago": 6,
            "description": "Test KRW stock - missing FX pair scenario",
        },
        # --- eToro transactions ---
        # 2025-09-30: Initial deposit to eToro
        {
            "broker": etoro,
            "asset": None,
            "type": TransactionType.DEPOSIT,
            "quantity": Decimal("0"),
            "amount": Decimal("3000.00"),
            "currency": "USD",
            "tx_date": _INITIAL_DEPOSIT_DATE,
            "days_ago": 0,
            "description": "Initial deposit via PayPal",
        },
        # Day -20: Buy Apple on eToro
        {
            "broker": etoro,
            "asset": apple,
            "type": TransactionType.BUY,
            "quantity": Decimal("5.0"),
            "amount": Decimal("-890.00"),  # 5 * 178.00
            "currency": "USD",
            "days_ago": 20,
            "description": "Copy trade - AAPL",
        },
        # --- Coinbase transactions ---
        # 2025-09-30: Initial deposit to Coinbase
        {
            "broker": coinbase,
            "asset": None,
            "type": TransactionType.DEPOSIT,
            "quantity": Decimal("0"),
            "amount": Decimal("15000.00"),
            "currency": "USD",
            "tx_date": _INITIAL_DEPOSIT_DATE,
            "days_ago": 0,
            "description": "Bank transfer for crypto purchase",
        },
        # Day -26: Buy Bitcoin on Coinbase
        {
            "broker": coinbase,
            "asset": btc,
            "type": TransactionType.BUY,
            "quantity": Decimal("0.15"),
            "amount": Decimal("-6450.00"),  # 0.15 * 43000
            "currency": "USD",
            "days_ago": 26,
            "description": "BTC purchase",
        },
        # Day -24: Buy Ethereum on Coinbase
        {
            "broker": coinbase,
            "asset": eth,
            "type": TransactionType.BUY,
            "quantity": Decimal("0.8"),
            "amount": Decimal("-2000.00"),  # 0.8 * 2500
            "currency": "USD",
            "days_ago": 24,
            "description": "ETH purchase",
        },
        # Day -7: Staking reward on Coinbase, as the Coinbase import saves it: an ADJUSTMENT
        # bringing the coins in with no cash, its cost basis written in Auto mode (the WAC of
        # the Coinbase ETH position that day, resolved after the loop). An INTEREST cannot carry
        # a quantity: the API rejects it, so the app can never produce one.
        {
            "broker": coinbase,
            "asset": eth,
            "type": TransactionType.ADJUSTMENT,
            "quantity": Decimal("0.002"),
            "amount": Decimal("0"),
            "currency": "USD",
            "cost_basis": "auto",
            "cost_basis_currency": "USD",
            "days_ago": 7,
            "description": "ETH staking reward",
        },
    ]

    auto_cost_basis_txs: list[Transaction] = []
    for tx_data in transactions:
        # Auto-tag transactions for visual demo of the multi-tag filter on
        # the /transactions page. Tags are stored as a CSV string per-row
        # (Transaction.tags) and exposed as List[str] via the API. Mapping:
        # - BUY  → 'core' for stocks/ETFs, 'speculative' for crypto/loans
        # - SELL → 'rebalance'
        # - DIVIDEND/INTEREST → 'long-term'
        # - FEE/TAX → 'fees'
        # Some rows get an extra 'review' tag deterministically (every 4th)
        # to give the multi-select something to combine.
        auto_tags: list[str] = []
        ttype = tx_data["type"]
        asset = tx_data.get("asset")
        if ttype == TransactionType.BUY:
            asset_kind = getattr(asset, "asset_type", None) if asset else None
            if asset_kind in ("CRYPTO", "P2P_LOAN"):
                auto_tags.append("speculative")
            else:
                auto_tags.append("core")
        elif ttype == TransactionType.SELL:
            auto_tags.append("rebalance")
        elif ttype in (TransactionType.DIVIDEND, TransactionType.INTEREST):
            auto_tags.append("long-term")
        elif ttype in (TransactionType.FEE, TransactionType.TAX):
            auto_tags.append("fees")
        if (tx_data.get("days_ago", 0) % 4) == 0 and ttype != TransactionType.DEPOSIT:
            auto_tags.append("review")
        tags_csv = ",".join(auto_tags) if auto_tags else None

        tx_date = tx_data.get("tx_date") or (today - timedelta(days=tx_data["days_ago"]))

        amount = _derive_market_amount(
            session=session,
            tx_type=tx_data["type"],
            asset=tx_data.get("asset"),
            tx_date=tx_date,
            currency=tx_data["currency"],
            quantity=tx_data["quantity"],
            fallback_amount=tx_data["amount"],
            fee=tx_data.get("fee"),
        )

        tx = Transaction(
            broker_id=tx_data["broker"].id,
            asset_id=tx_data["asset"].id if tx_data["asset"] else None,
            type=tx_data["type"],
            date=tx_date,
            quantity=tx_data["quantity"],
            amount=amount,
            currency=tx_data["currency"],
            description=tx_data["description"],
            tags=tags_csv,
            cost_basis_currency=tx_data.get("cost_basis_currency"),
        )
        session.add(tx)
        if tx_data.get("cost_basis") == "auto":
            auto_cost_basis_txs.append(tx)

        tx_emoji = {
            TransactionType.DEPOSIT: "💰",
            TransactionType.BUY: "🛒",
            TransactionType.SELL: "💸",
            TransactionType.DIVIDEND: "💵",
            TransactionType.INTEREST: "📈",
            TransactionType.FEE: "📋",
        }.get(tx_data["type"], "📊")

        asset_name = tx_data["asset"].display_name if tx_data["asset"] else "Cash"
        print(f"  {tx_emoji} {tx_data['type'].value}: {asset_name} ({amount} {tx_data['currency']})")

    # Auto mode is resolved once every row above exists, from the dates — not the list order.
    session.flush()
    for tx in auto_cost_basis_txs:
        tx.cost_basis_override = _seed_auto_cost_basis(session, tx)
        print(f"  🧮 Auto cost basis for {tx.type.value} #{tx.id}: {tx.cost_basis_override} {tx.cost_basis_currency} per unit")

    session.commit()

    # --- Standalone delete-safe transactions (for E2E delete tests) ---
    # Tagged 'delete-safe' so tests can locate them easily.

    # 9a.1: DEPOSIT on IB (OWNER) — safe to delete, no balance impact
    tx_del_deposit = Transaction(
        broker_id=ib.id,
        asset_id=None,
        type=TransactionType.DEPOSIT,
        date=today - timedelta(days=2),
        quantity=Decimal("0"),
        amount=Decimal("100.00"),
        currency="EUR",
        description="[delete-safe] Small deposit for delete test",
        tags="delete-safe",
    )
    session.add(tx_del_deposit)

    # 9a.2: FEE on Directa (EDITOR) — safe to delete, small negative cash.
    # Nothing consumes it since V-25 (13/10); kept for the table's composition — see 9c.
    tx_del_fee = Transaction(
        broker_id=directa.id,
        asset_id=None,
        type=TransactionType.FEE,
        date=today - timedelta(days=2),
        quantity=Decimal("0"),
        amount=Decimal("-5.50"),
        currency="EUR",
        description="[delete-safe] Platform fee for delete test",
        tags="delete-safe,fees",
    )
    session.add(tx_del_fee)
    session.commit()
    print(f"  🗑️ delete-safe standalone: DEPOSIT #{tx_del_deposit.id}, FEE #{tx_del_fee.id}")

    # --- Linked transactions (TRANSFER + FX_CONVERSION) ---
    # These require related_transaction_id (bidirectional FK).
    # We create them after the main commit so IDs are available.

    # 1. TRANSFER pair: Move 5 AAPL shares from IB → DEGIRO
    tx_transfer_out = Transaction(
        broker_id=ib.id,
        asset_id=apple.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=12),
        quantity=Decimal("-5"),
        amount=Decimal("0"),
        currency="USD",
        description="Transfer AAPL IB ↔ DEGIRO",
        tags="rebalance",
    )
    tx_transfer_in = Transaction(
        broker_id=degiro.id,
        asset_id=apple.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=12),
        quantity=Decimal("5"),
        amount=Decimal("0"),
        currency="USD",
        description="Transfer AAPL IB ↔ DEGIRO",
        tags="rebalance",
        cost_basis_override=Decimal("175.00"),
        cost_basis_currency="USD",
    )
    session.add(tx_transfer_out)
    session.add(tx_transfer_in)
    session.flush()  # Assign IDs
    tx_transfer_out.related_transaction_id = tx_transfer_in.id
    tx_transfer_in.related_transaction_id = tx_transfer_out.id
    session.commit()
    print(f"  🔗 TRANSFER pair: AAPL IB→DEGIRO (#{tx_transfer_out.id} ↔ #{tx_transfer_in.id})")

    # 2. TRANSFER pair: Move 0.1 BTC from Coinbase → IB
    tx_btc_out = Transaction(
        broker_id=coinbase.id,
        asset_id=btc.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=8),
        quantity=Decimal("-0.1"),
        amount=Decimal("0"),
        currency="USD",
        description="Transfer BTC Coinbase ↔ IB",
        tags="rebalance",
    )
    tx_btc_in = Transaction(
        broker_id=ib.id,
        asset_id=btc.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=8),
        quantity=Decimal("0.1"),
        amount=Decimal("0"),
        currency="USD",
        description="Transfer BTC Coinbase ↔ IB",
        tags="rebalance",
        cost_basis_override=Decimal("65000.00"),
        cost_basis_currency="USD",
    )
    session.add(tx_btc_out)
    session.add(tx_btc_in)
    session.flush()
    tx_btc_out.related_transaction_id = tx_btc_in.id
    tx_btc_in.related_transaction_id = tx_btc_out.id
    session.commit()
    print(f"  🔗 TRANSFER pair: BTC Coinbase→IB (#{tx_btc_out.id} ↔ #{tx_btc_in.id})")

    # 3. FX_CONVERSION pair: Convert 1000 EUR → ~1090 USD at IB
    tx_fx_sell = Transaction(
        broker_id=ib.id,
        asset_id=None,
        type=TransactionType.FX_CONVERSION,
        date=today - timedelta(days=15),
        quantity=Decimal("0"),
        amount=Decimal("-1000"),
        currency="EUR",
        description="FX conversion EUR→USD",
    )
    tx_fx_buy = Transaction(
        broker_id=ib.id,
        asset_id=None,
        type=TransactionType.FX_CONVERSION,
        date=today - timedelta(days=15),
        quantity=Decimal("0"),
        amount=Decimal("1090"),
        currency="USD",
        description="FX conversion EUR→USD",
    )
    session.add(tx_fx_sell)
    session.add(tx_fx_buy)
    session.flush()
    tx_fx_sell.related_transaction_id = tx_fx_buy.id
    tx_fx_buy.related_transaction_id = tx_fx_sell.id
    session.commit()
    print(f"  🔗 FX_CONVERSION pair: EUR→USD at IB (#{tx_fx_sell.id} ↔ #{tx_fx_buy.id})")

    # 4. Cash transfer (giroconto): WITHDRAWAL from DEGIRO → DEPOSIT to IB (€2000)
    tx_cash_out = Transaction(
        broker_id=degiro.id,
        asset_id=None,
        type=TransactionType.WITHDRAWAL,
        date=today - timedelta(days=20),
        quantity=Decimal("0"),
        amount=Decimal("-2000"),
        currency="EUR",
        description="Cash transfer DEGIRO ↔ IB",
        tags="giroconto",
    )
    tx_cash_in = Transaction(
        broker_id=ib.id,
        asset_id=None,
        type=TransactionType.DEPOSIT,
        date=today - timedelta(days=20),
        quantity=Decimal("0"),
        amount=Decimal("2000"),
        currency="EUR",
        description="Cash transfer DEGIRO ↔ IB",
        tags="giroconto",
    )
    session.add(tx_cash_out)
    session.add(tx_cash_in)
    session.flush()
    tx_cash_out.related_transaction_id = tx_cash_in.id
    tx_cash_in.related_transaction_id = tx_cash_out.id
    session.commit()
    print(f"  🔗 CASH TRANSFER pair: €2000 DEGIRO→IB (#{tx_cash_out.id} ↔ #{tx_cash_in.id})")

    # ── 4 Asymmetric TRANSFER pairs for broker-access visibility testing ──
    # Mapping for e2e_test_user roles:
    #   i=0  IB        → OWNER (30%)
    #   i=1  DEGIRO     → VIEWER
    #   i=2  Directa    → EDITOR
    #   i=3  eToro      → VIEWER
    #   i=4  Coinbase   → EDITOR
    #   i=5  Recrowd    → VIEWER
    #   --   Hidden Admin Broker → no access
    # NOTE: Asym-d (IB↔Hidden) handled later in link_transactions_to_events

    # (a) IB (OWNER) ↔ Directa (EDITOR) → full access (min=EDITOR)
    tx_asym_a_out = Transaction(
        broker_id=ib.id,
        asset_id=apple.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=5),
        quantity=Decimal("-3"),
        amount=Decimal("0"),
        currency="USD",
        description="[Asym-a] AAPL IB ↔ Directa (OWNER↔EDITOR=full)",
        tags="access-test",
    )
    tx_asym_a_in = Transaction(
        broker_id=directa.id,
        asset_id=apple.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=5),
        quantity=Decimal("3"),
        amount=Decimal("0"),
        currency="USD",
        description="[Asym-a] AAPL IB ↔ Directa (OWNER↔EDITOR=full)",
        tags="access-test",
        cost_basis_override=Decimal("175.00"),
        cost_basis_currency="USD",
    )
    session.add(tx_asym_a_out)
    session.add(tx_asym_a_in)
    session.flush()
    tx_asym_a_out.related_transaction_id = tx_asym_a_in.id
    tx_asym_a_in.related_transaction_id = tx_asym_a_out.id
    session.commit()
    print(f"  🔗 [Asym-a] TRANSFER AAPL IB(OWNER)→Directa(EDITOR) = FULL (#{tx_asym_a_out.id} ↔ #{tx_asym_a_in.id})")

    # (b) IB (OWNER) ↔ Coinbase (EDITOR) → full access (min=EDITOR)
    tx_asym_b_out = Transaction(
        broker_id=ib.id,
        asset_id=btc.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=4),
        quantity=Decimal("-0.05"),
        amount=Decimal("0"),
        currency="USD",
        description="[Asym-b] BTC IB ↔ Coinbase (OWNER↔EDITOR=full)",
        tags="access-test",
    )
    tx_asym_b_in = Transaction(
        broker_id=coinbase.id,
        asset_id=btc.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=4),
        quantity=Decimal("0.05"),
        amount=Decimal("0"),
        currency="USD",
        description="[Asym-b] BTC IB ↔ Coinbase (OWNER↔EDITOR=full)",
        tags="access-test",
        cost_basis_override=Decimal("65000.00"),
        cost_basis_currency="USD",
    )
    session.add(tx_asym_b_out)
    session.add(tx_asym_b_in)
    session.flush()
    tx_asym_b_out.related_transaction_id = tx_asym_b_in.id
    tx_asym_b_in.related_transaction_id = tx_asym_b_out.id
    session.commit()
    print(f"  🔗 [Asym-b] TRANSFER BTC IB(OWNER)→Coinbase(EDITOR) = FULL (#{tx_asym_b_out.id} ↔ #{tx_asym_b_in.id})")

    # (c) IB (OWNER) ↔ DEGIRO (VIEWER) → viewer only (min=VIEWER)
    tx_asym_c_out = Transaction(
        broker_id=ib.id,
        asset_id=msft.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=3),
        quantity=Decimal("-2"),
        amount=Decimal("0"),
        currency="USD",
        description="[Asym-c] MSFT IB ↔ DEGIRO (OWNER↔VIEWER=view-only)",
        tags="access-test",
    )
    tx_asym_c_in = Transaction(
        broker_id=degiro.id,
        asset_id=msft.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=3),
        quantity=Decimal("2"),
        amount=Decimal("0"),
        currency="USD",
        description="[Asym-c] MSFT IB ↔ DEGIRO (OWNER↔VIEWER=view-only)",
        tags="access-test",
        cost_basis_override=Decimal("420.00"),
        cost_basis_currency="USD",
    )
    session.add(tx_asym_c_out)
    session.add(tx_asym_c_in)
    session.flush()
    tx_asym_c_out.related_transaction_id = tx_asym_c_in.id
    tx_asym_c_in.related_transaction_id = tx_asym_c_out.id
    session.commit()
    print(f"  🔗 [Asym-c] TRANSFER MSFT IB(OWNER)→DEGIRO(VIEWER) = VIEW-ONLY (#{tx_asym_c_out.id} ↔ #{tx_asym_c_in.id})")

    # (d) Asym-d: IB↔Hidden — handled in link_transactions_to_events (hidden broker created later)

    # 9b. delete-safe TRANSFER pair: Coinbase (EDITOR) → IB (OWNER) — both editable
    # Coinbase has 0.802 ETH from the BUY and the staking ADJUSTMENT, so sending 0.001 out is safe.
    tx_del_pair_out = Transaction(
        broker_id=coinbase.id,
        asset_id=eth.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=1),
        quantity=Decimal("-0.001"),
        amount=Decimal("0"),
        currency="USD",
        description="[delete-safe] ETH Coinbase ↔ IB",
        tags="delete-safe,access-test",
    )
    tx_del_pair_in = Transaction(
        broker_id=ib.id,
        asset_id=eth.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=1),
        quantity=Decimal("0.001"),
        amount=Decimal("0"),
        currency="USD",
        description="[delete-safe] ETH Coinbase ↔ IB",
        tags="delete-safe,access-test",
        cost_basis_override=Decimal("3500.00"),
        cost_basis_currency="USD",
    )
    session.add(tx_del_pair_out)
    session.add(tx_del_pair_in)
    session.flush()
    tx_del_pair_out.related_transaction_id = tx_del_pair_in.id
    tx_del_pair_in.related_transaction_id = tx_del_pair_out.id
    session.commit()
    print(f"  🗑️🔗 delete-safe TRANSFER ETH IB↔Coinbase (#{tx_del_pair_out.id} ↔ #{tx_del_pair_in.id})")

    # 9c. delete-consume TRANSFER pair: a SECOND paired row, same shape, created to be
    # destroyed (single-use until V-25, see the end of this note).
    #
    # The pair above is read by specs that need it to still be there: tx-delete's A2
    # asserts it survives a cancelled delete, tx-bulk-suggest-ux raises when it cannot
    # find it, tx-crud-full and tx-split-promote pick it up too. tx-delete's A2-confirm
    # used to delete *that* pair, which made two things true at once: it raced with A2
    # over the only paired row available, and it left the database without one for every
    # spec the runner happened to schedule afterwards.
    #
    # Its description deliberately does NOT contain "delete-safe", so the finders that
    # look for that substring keep landing on the pair above and ignore this one.
    #
    # No longer consumed. A2-confirm deleted this pair, and A1-confirm the FEE of 9a.2, until
    # V-25 (13/10): both now delete rows they create on a disposable account, and no spec reads
    # either row by name. They stay anyway: specs that take "the first paired row" or the first
    # rows of a page land on whatever sorts first, and removing these would move them onto other
    # rows — tx-picker-pagination already broke once on a table with fewer rows.
    tx_del_consume_out = Transaction(
        broker_id=coinbase.id,
        asset_id=eth.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=1),
        quantity=Decimal("-0.001"),
        amount=Decimal("0"),
        currency="USD",
        description="[delete-consume] ETH Coinbase ↔ IB (single-use)",
        tags="delete-consume",
    )
    tx_del_consume_in = Transaction(
        broker_id=ib.id,
        asset_id=eth.id,
        type=TransactionType.TRANSFER,
        date=today - timedelta(days=1),
        quantity=Decimal("0.001"),
        amount=Decimal("0"),
        currency="USD",
        description="[delete-consume] ETH Coinbase ↔ IB (single-use)",
        tags="delete-consume",
        cost_basis_override=Decimal("3500.00"),
        cost_basis_currency="USD",
    )
    session.add(tx_del_consume_out)
    session.add(tx_del_consume_in)
    session.flush()
    tx_del_consume_out.related_transaction_id = tx_del_consume_in.id
    tx_del_consume_in.related_transaction_id = tx_del_consume_out.id
    session.commit()
    print(f"  🗑️🔗 delete-consume TRANSFER ETH IB↔Coinbase, single-use (#{tx_del_consume_out.id} ↔ #{tx_del_consume_in.id})")

    # --- Balance-safe BUY to cover promote-test ADJUSTMENT qty on Apple/IB ---
    # Without this, the promote-test ADJUSTMENT qty=-2 causes Apple to go
    # negative on IB (BUY+15 - SELL5 - TRANSFER5 - Asym-a3 - Asym-d1 - ADJ2 = -1).
    tx_balance_safe_buy = Transaction(
        broker_id=ib.id,
        asset_id=apple.id,
        type=TransactionType.BUY,
        date=today - timedelta(days=9),
        quantity=Decimal("5"),
        amount=Decimal("-900.00"),
        currency="USD",
        description="[balance-safe] Extra AAPL buy to cover promote-test adjustments",
        tags="balance-safe,core",
    )
    session.add(tx_balance_safe_buy)
    session.commit()
    print(f"  🛡️ balance-safe BUY AAPL #{tx_balance_safe_buy.id} (qty=+5 on IB, day -9)")

    # --- Standalone transactions for promote-suggest E2E tests ---
    # Tagged 'promote-test' so tests can locate them.

    # Pre-fund Coinbase with EUR to cover the WITHDRAWAL below (avoid balance violation)
    tx_coinbase_prefund = Transaction(
        broker_id=coinbase.id,
        asset_id=None,
        type=TransactionType.DEPOSIT,
        date=today - timedelta(days=15),
        quantity=Decimal("0"),
        amount=Decimal("1000.00"),
        currency="EUR",
        description="[balance-safe] Pre-fund Coinbase EUR for promote-test withdrawals",
        tags="balance-safe,promote-test",
    )
    session.add(tx_coinbase_prefund)
    session.commit()
    print(f"  🛡️ balance-safe DEPOSIT EUR #{tx_coinbase_prefund.id} (Coinbase, day -15)")

    # CASH_TRANSFER promote candidate pair (same currency, diff broker, opposite amounts)
    # Both brokers must be EDITOR+ for e2e_test_user: Coinbase (EDITOR) + IB (OWNER)
    tx_prom_withdrawal = Transaction(
        broker_id=coinbase.id,
        asset_id=None,
        type=TransactionType.WITHDRAWAL,
        date=today - timedelta(days=10),
        quantity=Decimal("0"),
        amount=Decimal("-500.00"),
        currency="EUR",
        description="[promote-test] Withdrawal for cash transfer test",
        tags="promote-test",
    )
    tx_prom_deposit = Transaction(
        broker_id=ib.id,
        asset_id=None,
        type=TransactionType.DEPOSIT,
        date=today - timedelta(days=10),
        quantity=Decimal("0"),
        amount=Decimal("500.00"),
        currency="EUR",
        description="[promote-test] Deposit for cash transfer test",
        tags="promote-test",
    )

    # TRANSFER promote candidate pair (same asset, diff broker, opposite qty)
    tx_prom_adj_out = Transaction(
        broker_id=ib.id,
        asset_id=apple.id,
        type=TransactionType.ADJUSTMENT,
        date=today - timedelta(days=8),
        quantity=Decimal("-2"),
        amount=Decimal("0"),
        currency="USD",
        description="[promote-test] Adjustment out for transfer test",
        tags="promote-test",
    )
    tx_prom_adj_in = Transaction(
        broker_id=directa.id,
        asset_id=apple.id,
        type=TransactionType.ADJUSTMENT,
        date=today - timedelta(days=8),
        quantity=Decimal("2"),
        amount=Decimal("0"),
        currency="USD",
        description="[promote-test] Adjustment in for transfer test",
        tags="promote-test",
        cost_basis_override=Decimal("175.00"),
        cost_basis_currency="USD",
    )

    session.add_all([tx_prom_withdrawal, tx_prom_deposit, tx_prom_adj_out, tx_prom_adj_in])
    session.commit()
    print(f"  💡 promote-test standalone: W#{tx_prom_withdrawal.id} (Coinbase/EDITOR), D#{tx_prom_deposit.id} (IB/OWNER), Adj-#{tx_prom_adj_out.id}, Adj+#{tx_prom_adj_in.id}")

    # --- Promote-test-access-fail: pair that SHOULD FAIL for e2e_test_user ---
    # Directa (EDITOR for test_user) + DEGIRO (VIEWER for test_user) → promote hidden
    tx_access_fail_w = Transaction(
        broker_id=directa.id,
        asset_id=None,
        type=TransactionType.WITHDRAWAL,
        date=today - timedelta(days=9),
        quantity=Decimal("0"),
        amount=Decimal("-200.00"),
        currency="EUR",
        description="[promote-test-access-fail] Withdrawal on EDITOR broker",
        tags="promote-test-access-fail",
    )
    tx_access_fail_d = Transaction(
        broker_id=degiro.id,
        asset_id=None,
        type=TransactionType.DEPOSIT,
        date=today - timedelta(days=9),
        quantity=Decimal("0"),
        amount=Decimal("200.00"),
        currency="EUR",
        description="[promote-test-access-fail] Deposit on VIEWER broker",
        tags="promote-test-access-fail",
    )
    session.add_all([tx_access_fail_w, tx_access_fail_d])
    session.commit()
    print(f"  🚫 promote-test-access-fail: W#{tx_access_fail_w.id} (Directa/EDITOR), D#{tx_access_fail_d.id} (DEGIRO/VIEWER)")

    # --- Suggest-discoverable: standalone TX for backend suggest → 💡 import flow ---
    # These are designed so that only ONE of each pair is loaded into the BulkModal grid
    # (via tag filtering or manual selection). The backend suggest should find the other.
    # Tagged 'suggest-discover' for easy identification.

    # Balance-safe: Coinbase needs Apple shares to cover Pair B's ADJUSTMENT qty=-1.5
    tx_disc_balance_apple_coinbase = Transaction(
        broker_id=coinbase.id,
        asset_id=apple.id,
        type=TransactionType.BUY,
        date=today - timedelta(days=15),
        quantity=Decimal("3"),
        amount=Decimal("-540.00"),
        currency="USD",
        description="[balance-safe] Apple buy on Coinbase for suggest-discover Adj",
        tags="balance-safe,suggest-discover",
    )
    session.add(tx_disc_balance_apple_coinbase)
    session.flush()

    # Pair A: Cash Transfer discoverable — user loads the WITHDRAWAL, backend finds DEPOSIT
    tx_disc_w = Transaction(
        broker_id=ib.id,
        asset_id=None,
        type=TransactionType.WITHDRAWAL,
        date=today - timedelta(days=4),
        quantity=Decimal("0"),
        amount=Decimal("-750.00"),
        currency="EUR",
        description="[suggest-discover] Withdrawal for backend suggest test",
        tags="suggest-discover,suggest-discover-loaded",
    )
    tx_disc_d = Transaction(
        broker_id=directa.id,
        asset_id=None,
        type=TransactionType.DEPOSIT,
        date=today - timedelta(days=3),
        quantity=Decimal("0"),
        amount=Decimal("750.00"),
        currency="EUR",
        description="[suggest-discover] Deposit partner (discoverable by backend)",
        tags="suggest-discover,suggest-discover-hidden",
    )

    # Pair B: Asset Transfer discoverable — user loads ADJ-OUT, backend finds ADJ-IN
    tx_disc_adj_out = Transaction(
        broker_id=coinbase.id,
        asset_id=apple.id,
        type=TransactionType.ADJUSTMENT,
        date=today - timedelta(days=6),
        quantity=Decimal("-1.5"),
        amount=Decimal("0"),
        currency="USD",
        description="[suggest-discover] Adj out for backend suggest test",
        tags="suggest-discover,suggest-discover-loaded",
    )
    tx_disc_adj_in = Transaction(
        broker_id=ib.id,
        asset_id=apple.id,
        type=TransactionType.ADJUSTMENT,
        date=today - timedelta(days=5),
        quantity=Decimal("1.5"),
        amount=Decimal("0"),
        currency="USD",
        description="[suggest-discover] Adj in partner (discoverable by backend)",
        tags="suggest-discover,suggest-discover-hidden",
        cost_basis_override=Decimal("175.00"),
        cost_basis_currency="USD",
    )

    # Pair C: FX Conversion discoverable — user loads WITHDRAWAL EUR, backend finds DEPOSIT USD (same broker, diff currency)
    tx_disc_fx_w = Transaction(
        broker_id=ib.id,
        asset_id=None,
        type=TransactionType.WITHDRAWAL,
        date=today - timedelta(days=7),
        quantity=Decimal("0"),
        amount=Decimal("-1000.00"),
        currency="EUR",
        description="[suggest-discover] FX sell side for backend suggest test",
        tags="suggest-discover,suggest-discover-loaded",
    )
    tx_disc_fx_d = Transaction(
        broker_id=ib.id,
        asset_id=None,
        type=TransactionType.DEPOSIT,
        date=today - timedelta(days=7),
        quantity=Decimal("0"),
        amount=Decimal("1080.00"),
        currency="USD",
        description="[suggest-discover] FX buy side partner (discoverable by backend)",
        tags="suggest-discover,suggest-discover-hidden",
    )

    # Pre-fund IB with EUR to cover the FX WITHDRAWAL (avoid balance violation)
    tx_disc_prefund = Transaction(
        broker_id=ib.id,
        asset_id=None,
        type=TransactionType.DEPOSIT,
        date=today - timedelta(days=20),
        quantity=Decimal("0"),
        amount=Decimal("2000.00"),
        currency="EUR",
        description="[balance-safe] Pre-fund IB EUR for suggest-discover tests",
        tags="balance-safe,suggest-discover",
    )

    session.add_all([tx_disc_prefund, tx_disc_w, tx_disc_d, tx_disc_adj_out, tx_disc_adj_in, tx_disc_fx_w, tx_disc_fx_d])
    session.commit()
    print("  💡 suggest-discover pairs:")
    print(f"      Cash Transfer: W#{tx_disc_w.id} (IB/loaded) ↔ D#{tx_disc_d.id} (Directa/hidden)")
    print(f"      Asset Transfer: Adj-#{tx_disc_adj_out.id} (Coinbase/loaded) ↔ Adj+#{tx_disc_adj_in.id} (IB/hidden)")
    print(f"      FX Conversion: W#{tx_disc_fx_w.id} (IB-EUR/loaded) ↔ D#{tx_disc_fx_d.id} (IB-USD/hidden)")


def populate_wac_test_transactions(session: Session):
    """Create transactions that produce a meaningful WAC for E2E testing.

    Scenario: Apple on Interactive Brokers
    - BUY 10 @ $150 (2026-04-01) → cost $1500
    - BUY 5 @ $180 (2026-04-15) → cost $900
    - TRANSFER 3 with cost_basis_override $160 (2026-05-01)

    Expected WAC at 2026-05-01 = (1500 + 900) / 15 = $160/share
    The TRANSFER uses this as override, demonstrating both auto and manual WAC.
    """
    print("\n📊 Creating WAC Test Transactions...")
    print("-" * 60)

    ib = session.exec(select(Broker).where(Broker.name == "Interactive Brokers")).first()
    apple = session.exec(select(Asset).where(Asset.display_name == "Apple Inc.")).first()

    if not ib or not apple:
        print("  ⚠️  IB or Apple not found — skipping WAC test data")
        return

    today = date.today()

    # Balance-safe: ensure IB has enough USD cash before the BUYs
    tx_wac_prefund = Transaction(
        broker_id=ib.id,
        asset_id=None,
        type=TransactionType.DEPOSIT,
        date=today - timedelta(days=60),
        quantity=Decimal("0"),
        amount=Decimal("3000.00"),
        currency="USD",
        description="[balance-safe] Pre-fund IB USD for WAC test buys",
        tags="balance-safe,wac-test",
    )
    session.add(tx_wac_prefund)
    session.commit()

    # BUY 10 shares @ $150
    tx_wac_buy1 = Transaction(
        broker_id=ib.id,
        asset_id=apple.id,
        type=TransactionType.BUY,
        date=today - timedelta(days=50),
        quantity=Decimal("10"),
        amount=Decimal("-1500.00"),
        currency="USD",
        description="[wac-test] BUY AAPL 10@150",
        tags="wac-test",
    )

    # BUY 5 shares @ $180
    tx_wac_buy2 = Transaction(
        broker_id=ib.id,
        asset_id=apple.id,
        type=TransactionType.BUY,
        date=today - timedelta(days=36),
        quantity=Decimal("5"),
        amount=Decimal("-900.00"),
        currency="USD",
        description="[wac-test] BUY AAPL 5@180",
        tags="wac-test",
    )

    # ADJUSTMENT -3 shares: units leaving without a value (N78-1, the developer's decision of 21/10/2026)
    tx_wac_transfer = Transaction(
        broker_id=ib.id,
        asset_id=apple.id,
        type=TransactionType.ADJUSTMENT,
        date=today - timedelta(days=20),
        quantity=Decimal("-3"),
        amount=Decimal("0"),
        currency="USD",
        description="[wac-test] ADJUSTMENT AAPL -3, no value",
        tags="wac-test",
    )

    session.add_all([tx_wac_buy1, tx_wac_buy2, tx_wac_transfer])
    session.commit()
    print(f"  🛡️ WAC prefund DEPOSIT #{tx_wac_prefund.id}: +$3000 USD (day -60)")
    print(f"  📈 WAC test BUY #{tx_wac_buy1.id}: 10@$150 (day -50)")
    print(f"  📈 WAC test BUY #{tx_wac_buy2.id}: 5@$180 (day -36)")
    print(f"  📈 WAC test ADJ #{tx_wac_transfer.id}: -3, no value (day -20)")


def _daily_variation(
    asset_id: int,
    price_date: date,
    variation_raw: float,
    noise_range: float,
    correlation_plan: dict[int, tuple[int, float]],
    guide_ids: set[int],
    guide_noise: dict[int, dict[date, float]],
) -> Decimal:
    """Own the whole per-day noise policy for one asset.

    Records the day's normalized noise when this asset guides another, and blends it
    with its guide's when this asset follows one:

        u_dep = c * u_guide + sqrt(1 - c^2) * u_idio    ->    corr(u_dep, u_guide) = c

    The coefficient is the target correlation itself, and the variance is preserved
    exactly (c^2/3 + (1-c^2)/3 = 1/3), so the dependent's volatility does not move.
    The one-factor form sqrt(c)*u_guide + sqrt(1-c)*u_idio yields sqrt(c) instead,
    because here the guide is an asset rather than a latent factor: both preserve
    variance, only one hits the target.

    An asset with no role gets back the exact expression it had. Normalizing and
    rescaling a float is not the identity, and a 1-ULP drift would become a different
    decimal string, hence a different price and a different transaction amount.
    """
    if asset_id in guide_ids:
        guide_noise.setdefault(asset_id, {})[price_date] = variation_raw / noise_range

    plan = correlation_plan.get(asset_id)
    if plan is None:
        return Decimal(str(variation_raw))

    guide_id, rho = plan
    guide_u = guide_noise.get(guide_id, {}).get(price_date)
    if guide_u is None:
        return Decimal(str(variation_raw))

    blended_u = rho * guide_u + math.sqrt(1.0 - rho * rho) * (variation_raw / noise_range)
    return Decimal(str(blended_u * noise_range))


def populate_price_history(session: Session):
    """Create price history for market-priced assets.

    Covers from the deterministic seed start date (minus a 7-day buffer) to
    today, so mock transactions can be priced off the simulated market before
    they are inserted into the database.

    Uses a geometric drift model:
      price[t+1] = price[t] × (1 + drift + noise)
    where `drift` is calibrated so the series ends near end_price, and `noise`
    is drawn from Uniform(−2σ, +2σ) with σ = annual_vol / √252 per asset type.
    Seeds are deterministic per (asset_id, date) for reproducibility.
    """
    print("\n📈 Creating Price History...")
    print("-" * 60)

    # Get assets
    apple = session.exec(select(Asset).where(Asset.display_name == "Apple Inc.")).first()
    msft = session.exec(select(Asset).where(Asset.display_name == "Microsoft Corporation")).first()
    tesla = session.exec(select(Asset).where(Asset.display_name == "Tesla, Inc.")).first()
    btc = session.exec(select(Asset).where(Asset.display_name == "Bitcoin")).first()
    eth = session.exec(select(Asset).where(Asset.display_name == "Ethereum")).first()
    loan1 = session.exec(select(Asset).where(Asset.display_name == "RE Loan Milano")).first()
    loan2 = session.exec(select(Asset).where(Asset.display_name == "RE Loan Roma")).first()
    sp500 = session.exec(select(Asset).where(Asset.display_name == "S&P 500")).first()
    msci = session.exec(select(Asset).where(Asset.display_name == "MSCI World Index")).first()

    today = date.today()

    start_date = max(_seed_market_start_date(), today - timedelta(days=3 * 365))
    total_calendar_days = (today - start_date).days + 1

    print(f"  📅 Coverage: {start_date} → {today} ({total_calendar_days} calendar days)")

    # Daily growth factors of the equity assets, keyed by date. The benchmark indices
    # are derived from these instead of being drawn independently: an index that does
    # not track the market it indexes yields a beta near zero against every portfolio,
    # which is a number on screen that means nothing.
    equity_factors: dict[date, list[float]] = {}

    # Correlation injection between held assets. With every asset drawing independent
    # noise, no pair of the portfolio clears 0.14: the correlation matrix is 49 nearly
    # white cells, and the panel that exists to reveal "these two are the same product
    # bought twice" has nothing to reveal. Each dependent below reuses its guide's
    # normalized daily noise:
    #
    #     u_dep = c * u_guide + sqrt(1 - c^2) * u_idio     ->   corr(u_dep, u_guide) = c
    #
    # The coefficient is the target correlation itself. The one-factor form
    # sqrt(c)*u_guide + sqrt(1-c)*u_idio yields sqrt(c) instead, because here the guide
    # is an asset rather than a latent factor: both preserve variance, only one hits
    # the target. Pairs are chosen for contrast, not coverage — a matrix where
    # everything correlates with everything is empty in the opposite way.
    #
    # Only the dependent's series changes. Guides and unrelated assets keep the exact
    # expression they had, so their prices stay byte-identical: normalizing and
    # rescaling a float is not the identity.
    correlation_plan: dict[int, tuple[int, float]] = {}
    if loan1 and loan2:
        # Two real-estate loans from the same originator: above the redundancy
        # threshold, the case the heatmap exists to surface.
        correlation_plan[loan2.id] = (loan1.id, 0.93)
    if btc and eth:
        # Two crypto assets: visibly linked, deliberately below the redundancy
        # threshold, so the matrix shows a gradient instead of a binary.
        correlation_plan[eth.id] = (btc.id, 0.70)
    guide_ids = {guide_id for guide_id, _ in correlation_plan.values()}
    guide_noise: dict[int, dict[date, float]] = {}

    # Format: (asset, currency, start_price, end_price, asset_type_key, source, skip_weekends)
    price_configs = [
        (apple, "USD", Decimal("175.00"), Decimal("185.00"), "STOCK", "yfinance", True),
        (msft, "USD", Decimal("375.00"), Decimal("390.00"), "STOCK", "yfinance", True),
        (tesla, "USD", Decimal("220.00"), Decimal("245.00"), "STOCK", "yfinance", True),
        (btc, "USD", Decimal("42000.00"), Decimal("45000.00"), "CRYPTO", "yfinance", False),
        (eth, "USD", Decimal("2400.00"), Decimal("2650.00"), "CRYPTO", "yfinance", False),
        # Crowdfunding loans. Held assets, so risk analytics intersect their calendar
        # with everyone else's: a single nominal point used to clamp the joint window
        # to its own date, leaving every analytic below its minimum observation count.
        # The series ends at the nominal value the single point used to carry.
        (loan1, "EUR", Decimal("9600.00"), Decimal("10000.00"), "CROWDFUND", "manual_seed", True),
        (loan2, "EUR", Decimal("4800.00"), Decimal("5000.00"), "CROWDFUND", "manual_seed", True),
        # Benchmarks. An asset flagged is_benchmark without a price series is an offer
        # the app cannot honour: the comparison analytic would still refuse to produce
        # a beta. The flag and the series have to ship together. Built in a second pass
        # below, because an index has to track the market it indexes.
    ]

    for asset, currency, start_price, end_price, asset_type_key, source, skip_weekends in price_configs:
        if not asset:
            continue

        annual_vol = _ANNUAL_VOL.get(asset_type_key, _DEFAULT_VOL)
        daily_vol = annual_vol / math.sqrt(252)  # per trading day

        # Collect trading-day sequence for this asset
        trading_days = [start_date + timedelta(days=i) for i in range(total_calendar_days) if not skip_weekends or (start_date + timedelta(days=i)).weekday() < 5]

        n = len(trading_days)
        if n == 0:
            continue

        # Drift per trading day so the final price arrives near end_price
        drift_per_day = float(end_price / start_price) ** (1.0 / n) - 1.0

        price = start_price
        count = 0

        for price_date in trading_days:
            random.seed(_stable_seed("price", asset.id, price_date.isoformat()))
            # Uniform ≈ ±2σ noise (simple, deterministic-friendly)
            noise_range = 2.0 * daily_vol
            variation_raw = random.uniform(-noise_range, noise_range)
            variation = _daily_variation(
                asset.id,
                price_date,
                variation_raw,
                noise_range,
                correlation_plan,
                guide_ids,
                guide_noise,
            )
            daily_factor = Decimal(str(1.0 + drift_per_day)) + variation
            price = max(price * daily_factor, Decimal("0.01"))  # never go negative
            if asset_type_key == "STOCK":
                equity_factors.setdefault(price_date, []).append(float(daily_factor))

            ph = PriceHistory(
                asset_id=asset.id,
                date=price_date,
                open=price * Decimal("0.998"),
                high=price * Decimal("1.01"),
                low=price * Decimal("0.99"),
                close=price,
                volume=Decimal(str(random.randint(1_000_000, 10_000_000))),
                currency=currency,
                source_plugin_key=source,
            )
            session.add(ph)
            count += 1

        print(f"  ✅ {asset.display_name}: {count} price points ({start_date} → {today})")

    _populate_benchmark_indices(session, [sp500, msci], equity_factors)

    session.commit()


def _populate_benchmark_indices(
    session: Session,
    indices: list,
    equity_factors: dict,
):
    """Create price series for the benchmark indices.

    Each index is a blend of the equity assets' own daily growth factors plus a small
    idiosyncratic tracking noise, so the series is genuinely correlated with the
    portfolio that holds those equities. Drawing it independently instead yields a
    beta near zero against every portfolio — a number on screen that means nothing.

    An asset flagged is_benchmark without a price series is an offer the app cannot
    honour: the comparison analytic refuses to produce a beta. Flag and series ship
    together.
    """
    # (asset, start_price, end_price, annual tracking vol)
    index_configs = [
        (indices[0], Decimal("5800.00"), Decimal("6400.00"), 0.03),
        (indices[1], Decimal("3600.00"), Decimal("3950.00"), 0.02),
    ]

    for asset, start_price, end_price, tracking_vol in index_configs:
        if not asset:
            continue

        trading_days = sorted(d for d in equity_factors if d.weekday() < 5)
        n = len(trading_days)
        if n == 0:
            continue

        daily_tracking = tracking_vol / math.sqrt(252)

        # Raw path from the averaged equity factors, then tilted so it lands on
        # end_price. The tilt is a constant per-day multiplier: it moves the level,
        # not the shape, so the co-movement with the constituents survives intact.
        raw = [1.0]
        for price_date in trading_days:
            random.seed(_stable_seed("index", asset.id, price_date.isoformat()))
            factors = equity_factors[price_date]
            blended = sum(factors) / len(factors)
            blended += random.uniform(-daily_tracking, daily_tracking)
            raw.append(raw[-1] * max(blended, 0.5))

        tilt = (float(end_price / start_price) / raw[-1]) ** (1.0 / n)

        count = 0
        for i, price_date in enumerate(trading_days, start=1):
            random.seed(_stable_seed("index_vol", asset.id, price_date.isoformat()))
            price = max(start_price * Decimal(str(raw[i] * tilt**i)), Decimal("0.01"))
            ph = PriceHistory(
                asset_id=asset.id,
                date=price_date,
                open=price * Decimal("0.998"),
                high=price * Decimal("1.01"),
                low=price * Decimal("0.99"),
                close=price,
                volume=Decimal(str(random.randint(1_000_000, 10_000_000))),
                currency="USD",
                source_plugin_key="yfinance",
            )
            session.add(ph)
            count += 1

        print(f"  ✅ {asset.display_name}: {count} price points ({trading_days[0]} → {trading_days[-1]})")


def populate_asset_events(session: Session):
    """Create asset events for testing event markers on charts.

    Inserts manual events (provider_assignment_id=None) for:
    - Apple: quarterly dividends
    - Loan Milano: monthly interest + one haircut
    - Loan Roma: maturity settlement
    """
    print("\n📅 Creating Asset Events...")
    print("-" * 60)

    today = date.today()

    apple = session.exec(select(Asset).where(Asset.display_name == "Apple Inc.")).first()
    loan1 = session.exec(select(Asset).where(Asset.display_name == "RE Loan Milano")).first()
    loan2 = session.exec(select(Asset).where(Asset.display_name == "RE Loan Roma")).first()

    events_data = []

    # Apple — quarterly dividends (USD)
    if apple:
        for days_ago, amount in [(3, "0.25"), (90, "0.24"), (180, "0.24"), (270, "0.25")]:
            events_data.append(
                AssetEvent(
                    asset_id=apple.id,
                    date=today - timedelta(days=days_ago),
                    type=AssetEventType.DIVIDEND,
                    value=Decimal(amount),
                    currency="USD",
                    notes="Quarterly dividend" if days_ago > 7 else "Recent dividend (test event picker)",
                )
            )

    # VWCE removed from mock data (I-bis #13.6): no distribution events.

    # Loan Milano — monthly interest + haircut
    if loan1:
        for days_ago, amount in [(30, "25.00"), (60, "25.00"), (90, "25.00"), (120, "25.50")]:
            events_data.append(
                AssetEvent(
                    asset_id=loan1.id,
                    date=today - timedelta(days=days_ago),
                    type=AssetEventType.INTEREST,
                    value=Decimal(amount),
                    currency="EUR",
                    notes="Monthly interest",
                )
            )
        events_data.append(
            AssetEvent(
                asset_id=loan1.id,
                date=today - timedelta(days=45),
                type=AssetEventType.PRICE_ADJUSTMENT,
                value=Decimal("-200.00"),
                currency="EUR",
                notes="Haircut Q3 — collateral revaluation",
            )
        )

    # Loan Roma — maturity settlement
    if loan2:
        events_data.append(
            AssetEvent(
                asset_id=loan2.id,
                date=today - timedelta(days=15),
                type=AssetEventType.MATURITY_SETTLEMENT,
                value=Decimal("10000.00"),
                currency="EUR",
                notes="Final capital return at maturity",
            )
        )

    for evt in events_data:
        session.add(evt)
        print(f"  ✅ Asset #{evt.asset_id} — {evt.type.value} {evt.value} {evt.currency} ({evt.date})")

    session.commit()
    print(f"\n  📊 Total: {len(events_data)} events created")


def link_transactions_to_events(session: Session):  # noqa: C901 — sequential fixture linking with early returns
    """
    Link a few existing DIVIDEND/INTEREST transactions to their corresponding AssetEvent.

    This produces fixture data needed to test the RESTRICT-aware delete flow on
    AssetEvent (Phase 7 Part 1):
    - The linked AssetEvent cannot be deleted (event delete / asset market-data wipe)
      and the response must include the referencing transaction id in
      `accessible_transactions` (since the referencing tx belongs to a broker
      the test user can access).

    Strategy: take the most recent manual Apple DIVIDEND event and link the
    Apple DIVIDEND transaction (Interactive Brokers, ~8 days ago) to it.
    """
    print("\n🔗 Linking sample transactions to AssetEvents...")
    print("-" * 60)

    apple = session.exec(select(Asset).where(Asset.display_name == "Apple Inc.")).first()
    if apple is None:
        print("  ⚠️  Apple asset not found — skipping link step")
        return

    # Pick the most recent manual DIVIDEND event for Apple (provider_assignment_id IS NULL)
    apple_div_event = session.exec(
        select(AssetEvent)
        .where(
            AssetEvent.asset_id == apple.id,
            AssetEvent.type == AssetEventType.DIVIDEND,
            AssetEvent.provider_assignment_id.is_(None),  # type: ignore[union-attr]
        )
        .order_by(AssetEvent.date.desc())  # type: ignore[union-attr]
    ).first()

    if apple_div_event is None:
        print("  ⚠️  No manual DIVIDEND event for Apple — skipping link step")
        return

    # Pick a DIVIDEND transaction on Apple (any broker)
    apple_div_tx = session.exec(
        select(Transaction)
        .where(
            Transaction.asset_id == apple.id,
            Transaction.type == TransactionType.DIVIDEND,
        )
        .order_by(Transaction.date.desc())  # type: ignore[union-attr]
    ).first()

    if apple_div_tx is None:
        print("  ⚠️  No DIVIDEND transaction for Apple — skipping link step")
        return

    apple_div_tx.asset_event_id = apple_div_event.id
    session.add(apple_div_tx)
    session.commit()

    print(f"  ✅ Linked Transaction #{apple_div_tx.id} (DIVIDEND, {apple_div_tx.date}) → AssetEvent #{apple_div_event.id} (Apple DIVIDEND, {apple_div_event.date})")
    print("\n  🧪 Testing tip — RESTRICT-aware delete:")
    print(f"     • Open Asset detail for 'Apple Inc.' (asset_id={apple.id})")
    print(f"     • In the Events tab, try to delete event #{apple_div_event.id}")
    print("     • Backend must respond status='in_use' with")
    print(f"       accessible_transactions=[{apple_div_tx.id}], hidden=0")
    print("     • UI must show a warning toast and keep the row visible.")

    # ------------------------------------------------------------------
    # Phase 7 Part 3 (Block D): link an INTEREST tx (bond) to its event
    # ------------------------------------------------------------------
    loan1 = session.exec(select(Asset).where(Asset.display_name.like("%Loan%"))).first()  # type: ignore[union-attr]
    if loan1 is not None:
        loan_int_event = session.exec(
            select(AssetEvent)
            .where(
                AssetEvent.asset_id == loan1.id,
                AssetEvent.type == AssetEventType.INTEREST,
            )
            .order_by(AssetEvent.date.desc())  # type: ignore[union-attr]
        ).first()
        loan_int_tx = session.exec(
            select(Transaction)
            .where(
                Transaction.asset_id == loan1.id,
                Transaction.type == TransactionType.INTEREST,
            )
            .order_by(Transaction.date.desc())  # type: ignore[union-attr]
        ).first()
        if loan_int_event is not None and loan_int_tx is not None:
            loan_int_tx.asset_event_id = loan_int_event.id
            session.add(loan_int_tx)
            session.commit()
            print(f"  ✅ Linked Transaction #{loan_int_tx.id} (INTEREST, {loan_int_tx.date}) → AssetEvent #{loan_int_event.id} ({loan1.display_name} INTEREST, {loan_int_event.date})")
        else:
            print("  ⚠️  Skipped bond INTEREST link — tx or event missing")

    # ------------------------------------------------------------------
    # Phase 7 Part 3 (Block D): add an admin-only broker with a DIVIDEND
    # transaction linked to an Apple DIVIDEND event. This transaction MUST be
    # hidden from `e2e_test_user` — the broker has no BrokerUserAccess row for
    # them — so the RESTRICT-aware delete breakdown reports
    # `hidden_transactions_count >= 1`.
    # ------------------------------------------------------------------
    # Prefer the explicit e2e_test_admin user (is_admin flag is not persisted
    # because the User model field is `is_superuser`, not `is_admin` — this
    # is an existing fixture quirk; we look up by username instead).
    admin = session.exec(select(User).where(User.username == "e2e_test_admin")).first()
    if admin is None:
        admin = session.exec(select(User).where(User.is_superuser == True)).first()  # noqa: E712
    if admin is None:
        print("  ⚠️  No admin user found — skipping hidden-broker fixture")
        return

    hidden_broker = session.exec(select(Broker).where(Broker.name == "Hidden Admin Broker")).first()
    if hidden_broker is None:
        hidden_broker = Broker(
            name="Hidden Admin Broker",
            description="Admin-only broker — invisible to e2e_test_user",
            allow_cash_overdraft=True,
            allow_asset_shorting=True,
        )
        session.add(hidden_broker)
        session.commit()
        session.refresh(hidden_broker)

    has_access = session.exec(
        select(BrokerUserAccess).where(
            BrokerUserAccess.user_id == admin.id,
            BrokerUserAccess.broker_id == hidden_broker.id,
        )
    ).first()
    if has_access is None:
        session.add(
            BrokerUserAccess(
                user_id=admin.id,
                broker_id=hidden_broker.id,
                role=UserRole.OWNER,
                share_percentage=Decimal("1.0"),
            )
        )
        session.commit()

    # Use ANOTHER Apple DIVIDEND event (different date) so the Apple event
    # detail page shows two linked events when both hidden+visible txs exist.
    other_apple_events = session.exec(
        select(AssetEvent)
        .where(
            AssetEvent.asset_id == apple.id,
            AssetEvent.type == AssetEventType.DIVIDEND,
            AssetEvent.id != apple_div_event.id,
        )
        .order_by(AssetEvent.date.desc())  # type: ignore[union-attr]
    ).first()

    target_event = other_apple_events or apple_div_event
    today = date.today()

    hidden_tx = Transaction(
        broker_id=hidden_broker.id,
        asset_id=apple.id,
        type=TransactionType.DIVIDEND,
        date=today - timedelta(days=10),
        quantity=Decimal("0"),
        amount=Decimal("7.50"),
        currency="USD",
        description="Apple dividend (admin-only broker, hidden from e2e_test_user)",
        asset_event_id=target_event.id,
    )
    session.add(hidden_tx)
    session.commit()

    print(f"  ✅ Created hidden broker #{hidden_broker.id} with DIVIDEND tx #{hidden_tx.id}")
    print(f"     → linked to AssetEvent #{target_event.id} (Apple DIVIDEND, {target_event.date})")
    print("     🧪 Deleting that event while logged in as e2e_test_user must")
    print("        report `hidden_transactions_count >= 1`.")

    # ── Asym-d: IB (OWNER) ↔ Hidden Admin Broker (no access) → partner invisible ──
    ib = session.exec(select(Broker).where(Broker.name == "Interactive Brokers")).first()
    apple_for_asym = session.exec(select(Asset).where(Asset.display_name == "Apple Inc.")).first()
    if ib and apple_for_asym:
        tx_asym_d_out = Transaction(
            broker_id=ib.id,
            asset_id=apple_for_asym.id,
            type=TransactionType.TRANSFER,
            date=today - timedelta(days=2),
            quantity=Decimal("-1"),
            amount=Decimal("0"),
            currency="USD",
            description="[Asym-d] AAPL IB ↔ HiddenBroker (OWNER↔none=locked)",
            tags="access-test",
        )
        tx_asym_d_in = Transaction(
            broker_id=hidden_broker.id,
            asset_id=apple_for_asym.id,
            type=TransactionType.TRANSFER,
            date=today - timedelta(days=2),
            quantity=Decimal("1"),
            amount=Decimal("0"),
            currency="USD",
            description="[Asym-d] AAPL IB ↔ HiddenBroker (OWNER↔none=locked)",
            tags="access-test",
            cost_basis_override=Decimal("175.00"),
            cost_basis_currency="USD",
        )
        session.add(tx_asym_d_out)
        session.add(tx_asym_d_in)
        session.flush()
        tx_asym_d_out.related_transaction_id = tx_asym_d_in.id
        tx_asym_d_in.related_transaction_id = tx_asym_d_out.id
        session.commit()
        print(f"  🔗 [Asym-d] TRANSFER AAPL IB(OWNER)→Hidden(none) = LOCKED (#{tx_asym_d_out.id} ↔ #{tx_asym_d_in.id})")

    # ── Asym-e: CASH_TRANSFER IB (OWNER) → Hidden (none) — user is SENDER ──
    if ib:
        tx_asym_e_out = Transaction(
            broker_id=ib.id,
            asset_id=None,
            type=TransactionType.CASH_TRANSFER,
            date=today - timedelta(days=3),
            quantity=Decimal("0"),
            amount=Decimal("-500"),
            currency="EUR",
            description="[Asym-e] CASH IB→Hidden (OWNER→none=locked, sender)",
            tags="access-test",
        )
        tx_asym_e_in = Transaction(
            broker_id=hidden_broker.id,
            asset_id=None,
            type=TransactionType.CASH_TRANSFER,
            date=today - timedelta(days=3),
            quantity=Decimal("0"),
            amount=Decimal("500"),
            currency="EUR",
            description="[Asym-e] CASH IB→Hidden (OWNER→none=locked, sender)",
            tags="access-test",
        )
        session.add(tx_asym_e_out)
        session.add(tx_asym_e_in)
        session.flush()
        tx_asym_e_out.related_transaction_id = tx_asym_e_in.id
        tx_asym_e_in.related_transaction_id = tx_asym_e_out.id
        session.commit()
        print(f"  🔗 [Asym-e] CASH_TRANSFER EUR IB(OWNER)→Hidden(none) = LOCKED sender (#{tx_asym_e_out.id} ↔ #{tx_asym_e_in.id})")

    # ── Asym-f: CASH_TRANSFER Hidden (none) → IB (OWNER) — user is RECEIVER ──
    if ib:
        tx_asym_f_in = Transaction(
            broker_id=ib.id,
            asset_id=None,
            type=TransactionType.CASH_TRANSFER,
            date=today - timedelta(days=4),
            quantity=Decimal("0"),
            amount=Decimal("1000"),
            currency="EUR",
            description="[Asym-f] CASH Hidden→IB (none→OWNER=locked, receiver)",
            tags="access-test",
        )
        tx_asym_f_out = Transaction(
            broker_id=hidden_broker.id,
            asset_id=None,
            type=TransactionType.CASH_TRANSFER,
            date=today - timedelta(days=4),
            quantity=Decimal("0"),
            amount=Decimal("-1000"),
            currency="EUR",
            description="[Asym-f] CASH Hidden→IB (none→OWNER=locked, receiver)",
            tags="access-test",
        )
        session.add(tx_asym_f_in)
        session.add(tx_asym_f_out)
        session.flush()
        tx_asym_f_in.related_transaction_id = tx_asym_f_out.id
        tx_asym_f_out.related_transaction_id = tx_asym_f_in.id
        session.commit()
        print(f"  🔗 [Asym-f] CASH_TRANSFER EUR Hidden(none)→IB(OWNER) = LOCKED receiver (#{tx_asym_f_in.id} ↔ #{tx_asym_f_out.id})")


#: The linked charges of the mock: (parent's broker, parent's description, charge type, amount, charge description).
#: Each charge stands on its own row instead of inside its parent's amount (a trade's commission, an income's withholding):
#: the parent is gross, so every cash balance is the same as with the charge folded in. A commission on a purchase and on
#: a sale, a tax on a dividend and on an interest, on three brokers; the list shows a badge on each parent.
MOCK_LINKED_CHARGES: list[tuple[str, str, TransactionType, Decimal, str]] = [
    ("Directa SIM", "Acquisto TSLA", TransactionType.FEE, Decimal("-5.00"), "Commissione acquisto TSLA"),
    ("Interactive Brokers", "Taking profits", TransactionType.FEE, Decimal("-1.00"), "Commission on AAPL sale"),
    ("Interactive Brokers", "Q4 dividend payment", TransactionType.TAX, Decimal("-1.13"), "US withholding tax 30% on AAPL dividend"),
    ("Recrowd", "Monthly interest payment", TransactionType.TAX, Decimal("-24.89"), "Withholding tax 26% on loan interest"),
]


def link_mock_charges(session: Session) -> None:
    """Write the charges of ``MOCK_LINKED_CHARGES``, each linked to its parent as the product links one.

    The link is ``parent_transaction_id`` (one-way, the parent knows nothing). Every link goes through
    ``charge_link_issue``, the rules the batch checks (a fee or a tax, the parent's broker and asset, no pair): a mock
    the product would refuse stops the populate. The charge takes the parent's date and currency.
    """
    print("\n🧾 Linking charges to their transactions...")
    print("-" * 60)

    for broker_name, parent_description, charge_type, amount, description in MOCK_LINKED_CHARGES:
        parent = session.exec(select(Transaction).join(Broker, Broker.id == Transaction.broker_id).where(Broker.name == broker_name, Transaction.description == parent_description)).one()
        charge = Transaction(
            broker_id=parent.broker_id,
            asset_id=parent.asset_id,
            type=charge_type,
            date=parent.date,
            quantity=Decimal("0"),
            amount=amount,
            currency=parent.currency,
            description=description,
            tags="fees",
            parent_transaction_id=parent.id,
        )
        issue = charge_link_issue(charge, parent, parent.id)
        if issue is not None:
            raise RuntimeError(f"mock charge {description!r} → #{parent.id}: {issue[0]} ({issue[1]})")
        session.add(charge)
        print(f"  🧾 {charge_type.value} {amount} {parent.currency} → {parent.type.value} #{parent.id} ({broker_name})")

    session.commit()


def create_split_transaction(session: Session):
    """Inject a 2:1 forward SPLIT on the isolated eToro AAPL lot so the split marker
    (◆) is visible/testable in the FIFO lots chart (LotWacPriceChart).

    A split is modelled as an ADJUSTMENT transaction linked to an AssetEvent of type
    SPLIT. The two engines read it differently and MUST stay consistent:
      • the FIFO lot engine (financial_math/fifo) multiplies the fragment quantity by AssetEvent.value (ratio),
      • the portfolio engine (financial_math/portfolio) adds the transaction quantity to the WAC pool (increment).
    So for a 2:1 split of an N-share open position: value=2 AND tx quantity=+N. eToro
    holds a single, isolated AAPL lot (no sells/transfers) which keeps N stable, so the
    injected split does not desync the ratio-based vs increment-based engines.
    """
    print("\n🪓 Creating SPLIT test transaction (eToro AAPL 2:1)...")
    print("-" * 60)

    apple = session.exec(select(Asset).where(Asset.display_name == "Apple Inc.")).first()
    if apple is None:
        print("  ⚠️  Apple asset not found — skipping split fixture")
        return

    etoro_buy = session.exec(
        select(Transaction).where(
            Transaction.asset_id == apple.id,
            Transaction.type == TransactionType.BUY,
            Transaction.description == "Copy trade - AAPL",
        )
    ).first()
    if etoro_buy is None:
        print("  ⚠️  eToro AAPL buy not found — skipping split fixture")
        return

    split_date = etoro_buy.date + timedelta(days=8)

    # Net open quantity on the eToro broker at the split date (isolated single lot ⇒ 5).
    broker_txs = session.exec(
        select(Transaction).where(
            Transaction.asset_id == apple.id,
            Transaction.broker_id == etoro_buy.broker_id,
            Transaction.date <= split_date,
        )
    ).all()
    open_qty = Decimal("0")
    for tx in broker_txs:
        if tx.type == TransactionType.BUY:
            open_qty += tx.quantity or Decimal("0")
        elif tx.type == TransactionType.SELL:
            open_qty -= tx.quantity or Decimal("0")
    if open_qty <= 0:
        print("  ⚠️  eToro AAPL open quantity ≤ 0 — skipping split fixture")
        return

    split_event = AssetEvent(
        asset_id=apple.id,
        date=split_date,
        type=AssetEventType.SPLIT,
        value=Decimal("2"),  # 2:1 forward split
        currency=etoro_buy.currency or "USD",
        notes="2:1 forward split (test marker)",
    )
    session.add(split_event)
    session.flush()

    split_tx = Transaction(
        broker_id=etoro_buy.broker_id,
        asset_id=apple.id,
        type=TransactionType.ADJUSTMENT,
        date=split_date,
        quantity=open_qty,  # +N so the portfolio increment matches the FIFO ×2 ratio
        amount=Decimal("0"),
        currency=etoro_buy.currency or "USD",
        asset_event_id=split_event.id,
        cost_basis_override=Decimal("0"),  # split adds no cost; also satisfies the qty>0 integrity check
        cost_basis_currency=etoro_buy.currency or "USD",  # invariant: set together with cost_basis_override
        description="[split-test] AAPL 2:1 split on eToro",
    )
    session.add(split_tx)
    session.commit()

    print(f"  ✅ SPLIT AssetEvent #{split_event.id} (value=2) + ADJUSTMENT #{split_tx.id} (+{open_qty} AAPL on broker #{etoro_buy.broker_id}, {split_date})")
    print("\n  🧪 Testing tip — split marker (◆):")
    print(f"     • Open Asset detail for 'Apple Inc.' (asset_id={apple.id}) → tab Posizioni → Analizza Lotti")
    print(f"     • In 'PMC / Prezzo di mercato' the eToro lot shows a ◆ split marker on {split_date}")


def populate_fx_rates(session: Session):
    """Populate FX rates from the earliest transaction date to today.

    Uses the same geometric-drift approach as populate_price_history:
    each day's rate = prev_rate × (1 + drift + small_noise), ensuring the
    series reaches end_rate by today with realistic intra-day variation.
    FX rates have very low volatility (~0.5% annual for major pairs).
    """
    print("\n💱 Creating FX Rates...")
    print("-" * 60)

    today = date.today()

    # Cover full transaction span so FX conversions work for historical dates
    earliest = _earliest_transaction_date(session)
    start_date = max(earliest - timedelta(days=7), today - timedelta(days=3 * 365))
    total_calendar_days = (today - start_date).days + 1
    print(f"  📅 Coverage: {start_date} → {today} ({total_calendar_days} calendar days)")

    # Daily vol for FX (major pairs ≈ 0.5% annual → ~0.03% daily)
    fx_daily_noise = 0.003  # ±0.3% max per day, realistic for major FX pairs

    # Base rates (approximate)
    fx_configs = [
        # Core pairs (existing)
        ("EUR", "USD", Decimal("1.08"), Decimal("1.12")),
        ("EUR", "GBP", Decimal("0.85"), Decimal("0.88")),
        ("CHF", "EUR", Decimal("0.92"), Decimal("0.95")),
        ("EUR", "JPY", Decimal("158.00"), Decimal("165.00")),
        # Leg rates for same-provider chains (ECB, base=EUR)
        ("AUD", "EUR", Decimal("0.58"), Decimal("0.62")),  # AUD/GBP chain via EUR
        ("CAD", "EUR", Decimal("0.67"), Decimal("0.70")),  # CAD/EUR direct route
        # Leg rates for same-provider chains (FED, base=USD)
        ("BRL", "USD", Decimal("0.18"), Decimal("0.20")),  # BRL/INR chain via USD
        ("INR", "USD", Decimal("0.012"), Decimal("0.013")),  # BRL/INR chain via USD
        ("GBP", "USD", Decimal("1.26"), Decimal("1.30")),  # CAD/GBP chain via USD
        ("CAD", "USD", Decimal("0.73"), Decimal("0.76")),  # CAD/GBP chain via USD
        # Leg rates for cross-provider chains
        ("EUR", "RON", Decimal("4.90"), Decimal("5.00")),  # RON/USD chain (ECB leg)
        ("EUR", "PLN", Decimal("4.25"), Decimal("4.35")),  # GBP/PLN chain (ECB leg)
        ("EUR", "HUF", Decimal("390.00"), Decimal("400.00")),  # CHF/HUF chain (ECB leg)
        ("EUR", "SEK", Decimal("11.20"), Decimal("11.50")),  # SEK/USD chain (ECB leg)
        ("CHF", "USD", Decimal("1.10"), Decimal("1.14")),  # KRW/CHF chain (SNB leg)
    ]

    for base, quote, start_rate, end_rate in fx_configs:
        # Ensure alphabetical order for storage
        if base > quote:
            base, quote = quote, base
            start_rate, end_rate = 1 / end_rate, 1 / start_rate

        # Weekday sequence (FX markets closed on weekends)
        trading_days = [start_date + timedelta(days=i) for i in range(total_calendar_days) if (start_date + timedelta(days=i)).weekday() < 5]

        n = len(trading_days)
        if n == 0:
            continue

        drift_per_day = float(end_rate / start_rate) ** (1.0 / n) - 1.0
        rate = start_rate
        count = 0

        for rate_date in trading_days:
            random.seed(_stable_seed("fx", base, quote, rate_date.isoformat()))
            variation = Decimal(str(random.uniform(-fx_daily_noise, fx_daily_noise)))
            daily_factor = Decimal(str(1.0 + drift_per_day)) + variation
            rate = max(rate * daily_factor, Decimal("0.0001"))

            fx_rate = FxRate(date=rate_date, base=base, quote=quote, rate=rate, source="ECB")
            session.add(fx_rate)
            count += 1

        print(f"  ✅ {base}/{quote}: {count} rates")

    session.commit()


def populate_fx_currency_pair_sources(session: Session):
    """Configure FX conversion routes for currency pairs."""
    print("\n⚙️  Configuring FX Conversion Routes...")
    print("-" * 60)

    # Common currency pairs that ECB should handle (1-step direct routes)
    # Note: base < quote (alphabetical ordering enforced by CHECK constraint)
    eur_direct_routes = [
        ("EUR", "USD", [{"from": "EUR", "to": "USD", "provider": "ECB"}]),
        ("EUR", "GBP", [{"from": "EUR", "to": "GBP", "provider": "ECB"}]),
        ("CHF", "EUR", [{"from": "CHF", "to": "EUR", "provider": "ECB"}]),
        ("EUR", "JPY", [{"from": "EUR", "to": "JPY", "provider": "ECB"}]),
        ("AUD", "EUR", [{"from": "AUD", "to": "EUR", "provider": "ECB"}]),
        ("CAD", "EUR", [{"from": "CAD", "to": "EUR", "provider": "ECB"}]),
    ]

    # ── Deterministic sync fixtures ──
    #
    # Two routes that always work and two that always fail, on currencies no
    # other fixture touches. They exist so the sync flow can be tested without
    # a network: MOCKFX returns a fixed rate for every date, MOCKFX_FAIL always
    # raises, and neither can be asked of a real provider on demand.
    #
    # They live *here*, in the baseline, rather than being created by the spec
    # that uses them, and the reason is measured. `populate_mock_data --force`
    # truncates `fx_conversion_routes` wholesale, and the frontend recovery net
    # runs it whenever a spec destroys a baseline row — so a pair created by a
    # test vanished mid-run, twice, and the symptom was a row "not found" or a
    # sync where every pair suddenly failed. A fixture that belongs to the
    # baseline is *restored* by that net instead of being removed by it.
    eur_direct_routes.extend(
        [
            ("EUR", "TRY", [{"from": "EUR", "to": "TRY", "provider": "MOCKFX"}]),
            ("EUR", "THB", [{"from": "EUR", "to": "THB", "provider": "MOCKFX"}]),
            ("EUR", "PHP", [{"from": "EUR", "to": "PHP", "provider": "MOCKFX"}]),
            ("EUR", "TWD", [{"from": "EUR", "to": "TWD", "provider": "MOCKFX"}]),
            ("EUR", "MYR", [{"from": "EUR", "to": "MYR", "provider": "MOCKFX"}]),
            ("EUR", "ILS", [{"from": "EUR", "to": "ILS", "provider": "MOCKFX"}]),
            ("EUR", "KRW", [{"from": "EUR", "to": "KRW", "provider": "MOCKFX_FAIL"}]),
            ("EUR", "INR", [{"from": "EUR", "to": "INR", "provider": "MOCKFX_FAIL"}]),
            ("EUR", "HUF", [{"from": "EUR", "to": "HUF", "provider": "MOCKFX_FAIL"}]),
        ]
    )

    for base, quote, steps in eur_direct_routes:
        route = FxConversionRoute(
            base=base,
            quote=quote,
            priority=1,
            chain_steps=json.dumps(steps),
        )
        session.add(route)
        print(f"  ✅ {base}/{quote} → ECB (1-step, priority=1)")

    # ── Multi-step chains: same provider ──

    # CHF→JPY via EUR, both legs ECB (ECB has EUR as base, covers CHF and JPY)
    chain_routes = []

    chain_routes.append(
        FxConversionRoute(
            base="CHF",
            quote="JPY",
            priority=1,
            chain_steps=json.dumps(
                [
                    {"from": "CHF", "to": "EUR", "provider": "ECB"},
                    {"from": "EUR", "to": "JPY", "provider": "ECB"},
                ]
            ),
        )
    )
    print("  🔗 CHF/JPY → CHAIN:ECB+ECB (2-step via EUR)")

    # AUD→GBP via EUR, both legs ECB
    chain_routes.append(
        FxConversionRoute(
            base="AUD",
            quote="GBP",
            priority=1,
            chain_steps=json.dumps(
                [
                    {"from": "AUD", "to": "EUR", "provider": "ECB"},
                    {"from": "EUR", "to": "GBP", "provider": "ECB"},
                ]
            ),
        )
    )
    print("  🔗 AUD/GBP → CHAIN:ECB+ECB (2-step via EUR)")

    # BRL→INR via USD, both legs FED (FED has USD as base, covers BRL and INR)
    chain_routes.append(
        FxConversionRoute(
            base="BRL",
            quote="INR",
            priority=1,
            chain_steps=json.dumps(
                [
                    {"from": "BRL", "to": "USD", "provider": "FED"},
                    {"from": "USD", "to": "INR", "provider": "FED"},
                ]
            ),
        )
    )
    print("  🔗 BRL/INR → CHAIN:FED+FED (2-step via USD)")

    # ── Multi-step chains: cross-provider ──

    # RON→USD: ECB (RON→EUR) + FED (EUR→USD) — classic cross-provider
    chain_routes.append(
        FxConversionRoute(
            base="RON",
            quote="USD",
            priority=1,
            chain_steps=json.dumps(
                [
                    {"from": "RON", "to": "EUR", "provider": "ECB"},
                    {"from": "EUR", "to": "USD", "provider": "FED"},
                ]
            ),
        )
    )
    print("  🔗 RON/USD → CHAIN:ECB+FED (2-step via EUR, cross-provider)")

    # PLN→GBP: ECB (PLN→EUR) + BOE (EUR→GBP) — ECB + BOE cross-provider
    chain_routes.append(
        FxConversionRoute(
            base="GBP",
            quote="PLN",
            priority=1,
            chain_steps=json.dumps(
                [
                    {"from": "PLN", "to": "EUR", "provider": "ECB"},
                    {"from": "EUR", "to": "GBP", "provider": "BOE"},
                ]
            ),
        )
    )
    print("  🔗 GBP/PLN → CHAIN:ECB+BOE (2-step via EUR, cross-provider)")

    # HUF→CHF: ECB (HUF→EUR) + SNB (EUR→CHF) — ECB + SNB cross-provider
    chain_routes.append(
        FxConversionRoute(
            base="CHF",
            quote="HUF",
            priority=1,
            chain_steps=json.dumps(
                [
                    {"from": "HUF", "to": "EUR", "provider": "ECB"},
                    {"from": "EUR", "to": "CHF", "provider": "SNB"},
                ]
            ),
        )
    )
    print("  🔗 CHF/HUF → CHAIN:ECB+SNB (2-step via EUR, cross-provider)")

    # SEK→USD: ECB (SEK→EUR) + FED (EUR→USD) — ECB + FED cross-provider
    chain_routes.append(
        FxConversionRoute(
            base="SEK",
            quote="USD",
            priority=1,
            chain_steps=json.dumps(
                [
                    {"from": "SEK", "to": "EUR", "provider": "ECB"},
                    {"from": "EUR", "to": "USD", "provider": "FED"},
                ]
            ),
        )
    )
    print("  🔗 SEK/USD → CHAIN:ECB+FED (2-step via EUR, cross-provider)")

    # ── Additional same-provider chains ──

    # CAD→GBP via USD, both legs FED (FED has USD as base, covers CAD and GBP)
    chain_routes.append(
        FxConversionRoute(
            base="CAD",
            quote="GBP",
            priority=1,
            chain_steps=json.dumps(
                [
                    {"from": "CAD", "to": "USD", "provider": "FED"},
                    {"from": "USD", "to": "GBP", "provider": "FED"},
                ]
            ),
        )
    )
    print("  🔗 CAD/GBP → CHAIN:FED+FED (2-step via USD)")

    for cr in chain_routes:
        session.add(cr)

    # ── MANUAL-only pair for testing ──
    manual_route = FxConversionRoute(
        base="NOK",
        quote="SEK",
        priority=MANUAL_PRIORITY,
        chain_steps=json.dumps([{"from": "NOK", "to": "SEK", "provider": "MANUAL"}]),
    )
    session.add(manual_route)
    print(f"  ✅ NOK/SEK → MANUAL (priority={MANUAL_PRIORITY}) — manual-only pair")

    session.commit()
    total = len(eur_direct_routes) + len(chain_routes) + 1  # direct + chains + manual
    print(f"\n  📊 Configured {total} conversion routes ({len(eur_direct_routes)} direct + {len(chain_routes)} chains + 1 manual)")


#: The default avatar of each test user. «Demo» takes its own in ``demo_year.py``: it is created later.
USER_AVATARS = {
    "e2e_test_admin": "men_01.png",
    "e2e_test_user": "woman_01.png",
    "e2e_test_user2": "men_02.png",
    "e2e_user_alice": "woman_02.png",
    "e2e_user_bob": "men_03.png",
    "e2e_user_carol": "woman_03.png",
    "e2e_user_dave": "men_04.png",
    "e2e_user_eve": "woman_04.png",
    "e2e_user_frank": "men_05.png",
    "e2e_user_grace": "woman_05.png",
}


def _default_avatar_ids() -> dict[str, str]:
    """The default avatars in custom-uploads, seeded if missing: file name → file id."""
    # Ensure avatars are seeded (normally happens at server startup)
    seeded = seed_default_avatars()
    if seeded > 0:
        print(f"  📁 Seeded {seeded} default avatar images")

    # Build a map: original_name → file_id
    avatar_map: dict[str, str] = {}
    for meta_path in get_uploads_dir().glob("*.json"):
        try:
            meta = json.loads(meta_path.read_text())
            name = meta.get("original_name", "")
            if name.startswith("men_") or name.startswith("woman_"):
                avatar_map[name] = meta["id"]
        except (json.JSONDecodeError, KeyError):
            continue
    return avatar_map


def _set_avatar(session: Session, user: User, filename: str, avatar_map: dict[str, str]) -> None:
    """Give ``user`` the default avatar ``filename``, in their settings."""
    file_id = avatar_map.get(filename)
    if not file_id:
        print(f"  ⚠️  {filename} not found in uploads for {user.username}")
        return

    avatar_url = f"/api/v1/uploads/file/{file_id}"
    settings = session.exec(select(UserSettings).where(UserSettings.user_id == user.id)).first()
    if settings:
        settings.avatar_url = avatar_url
    else:
        settings = UserSettings(user_id=user.id, avatar_url=avatar_url)
    session.add(settings)
    print(f"  ✅ {user.username} avatar → {filename} ({avatar_url})")


def configure_user_avatars(session: Session):
    """
    Set avatars for all test users from the seeded default avatars.

    The seed_default_avatars() function copies avatar PNGs into custom-uploads/.
    We call it here to ensure avatars exist even when running without server.
    Then we find the file_id by scanning metadata JSON files for the avatar images.
    Assigns avatars to all 8 test users:
    - e2e_test_admin → men_01.png
    - e2e_test_user → woman_01.png
    - e2e_test_user2 → men_02.png
    - e2e_user_alice → woman_02.png
    - e2e_user_bob → men_03.png
    - e2e_user_carol → woman_03.png
    - e2e_user_dave → men_04.png
    - e2e_user_eve → woman_04.png
    """
    print("\n🖼️  Configuring user avatars...")
    print("-" * 60)

    avatar_map = _default_avatar_ids()
    for username, avatar_filename in USER_AVATARS.items():
        user = session.exec(select(User).where(User.username == username)).first()
        if not user:
            print(f"  ⚠️  User '{username}' not found, skipping avatar")
            continue
        _set_avatar(session, user, avatar_filename, avatar_map)


def clean_data_dirs():
    """Remove all files from custom-uploads and broker_reports subdirs."""
    data_dir = get_data_dir()
    dirs_to_clean = [
        data_dir / "custom-uploads",
        data_dir / "broker_reports" / "uploaded",
        data_dir / "broker_reports" / "parsed",
        data_dir / "broker_reports" / "failed",
    ]

    print("\n🧹 Cleaning data directories...")
    print("-" * 60)
    for d in dirs_to_clean:
        if d.exists():
            count = sum(1 for f in d.iterdir() if f.is_file())
            for f in d.iterdir():
                if f.is_file():
                    f.unlink()
                elif f.is_dir():
                    shutil.rmtree(f)
            print(f"  ✅ Cleaned {d.relative_to(data_dir)} ({count} files)")
        else:
            d.mkdir(parents=True, exist_ok=True)
            print(f"  ✅ Created {d.relative_to(data_dir)} (empty)")


def reset_broker_reports(data_dir: Path, db_path: Path) -> int:
    """Empty the broker report folders that belong to the database being replaced.

    A broker's uploaded reports live on disk under ``broker_reports/<status>/broker_<id>/``,
    keyed by the broker's id, while the broker row lives in the database. Recreating the
    database leaves files whose owner no longer exists; broker ids are reused, so the
    next broker with that id lists them, and ``--with-reports`` piles up another copy of
    every sample at each run. The runner's ``db create`` clears the same store
    (``_reset_test_file_store``); ``--force`` deletes the database here, so it clears it here.

    Only ``uploaded``, ``parsed`` and ``failed`` are emptied. ``.locks`` (a running server
    may hold them), ``custom-uploads`` (``--clean``'s job), the database and anything else
    are left alone, and nothing happens unless ``db_path`` lies inside ``data_dir`` once
    both are resolved (``/tmp`` is a link to ``/private/tmp`` on macOS). A symlink is
    removed as a link, never followed. Returns the number of files removed.
    """
    root = data_dir.resolve()
    if not db_path.resolve().is_relative_to(root):
        print(f"  ⚠️  Broker reports left untouched: the database {db_path} is not under {data_dir}")
        return 0

    removed = 0
    for status in ("uploaded", "parsed", "failed"):
        folder = root / "broker_reports" / status
        if not folder.resolve().is_relative_to(root):
            print(f"  ⚠️  Broker reports left untouched: {folder} leads outside {data_dir}")
            continue
        if not folder.is_dir():
            folder.mkdir(parents=True, exist_ok=True)
            continue
        for entry in folder.iterdir():
            if entry.is_symlink() or not entry.is_dir():
                entry.unlink()
                removed += 1
            else:
                removed += sum(1 for path in entry.rglob("*") if path.is_symlink() or not path.is_dir())
                shutil.rmtree(entry)
    return removed


def upload_sample_icons(session: Session):
    """Give the sample assets, and the broker that has no site, an uploaded icon each. Those of «Demo»'s brokers come with them."""
    print("\n🎨 Uploading the sample icons...")
    print("-" * 60)
    now = utcnow()
    owners = {**{asset.display_name: asset for asset in session.exec(select(Asset)).all()}, **{broker.name: broker for broker in session.exec(select(Broker)).all()}}
    for icon in SAMPLE_ICONS:
        owner = owners.get(icon.asset or icon.broker)
        if owner is not None:
            owner.icon_url = icon.upload(SYSTEM_USER_ID, now)
            session.add(owner)
            print(f"  ✅ {icon.file} → {icon.asset or icon.broker}")
    session.commit()


def upload_static_resources(session: Session):  # noqa: C901 — sequential fixture upload steps
    """Upload static resource files (avatars + preview samples) to custom-uploads."""

    print("\n📁 Uploading static resources...")
    print("-" * 60)

    # Seed default avatar images
    count = seed_default_avatars()
    if count > 0:
        print(f"  ✅ Seeded {count} default avatar images")
    else:
        print("  ℹ️  Avatars already seeded (marker exists)")

    preview_samples_dir = PROJECT_ROOT / "backend" / "staticResources" / "FilePreviewSamples"
    uploads_dir = get_uploads_dir()
    existing_original_names: set[str] = set()

    for meta_path in uploads_dir.glob("*.json"):
        try:
            meta = json.loads(meta_path.read_text())
            original_name = meta.get("original_name")
            if isinstance(original_name, str) and original_name:
                existing_original_names.add(original_name)
        except (json.JSONDecodeError, OSError):
            continue

    admin = session.exec(select(User).where(User.username == "e2e_test_admin")).first()
    uploader_id = admin.id if admin else 0

    def upload_preview_sample(original_name: str, content: bytes, description: str, mime_type: str | None = None) -> None:
        if original_name in existing_original_names:
            print(f"  ℹ️  Preview sample already seeded: {original_name}")
            return

        file_info = save_upload(
            content=content,
            original_filename=original_name,
            user_id=uploader_id,
            description=description,
            mime_type=mime_type,
        )
        existing_original_names.add(original_name)
        print(f"  ✅ Preview sample → {original_name} (id: {file_info.id[:8]}…)")

    if preview_samples_dir.exists():
        allowed_preview_exts = {".pdf", ".xls", ".xlsx", ".png", ".jpg", ".jpeg", ".webp"}
        for sample_path in sorted(preview_samples_dir.iterdir()):
            if not sample_path.is_file() or sample_path.name.startswith("."):
                continue
            if sample_path.suffix.lower() not in allowed_preview_exts:
                print(f"  ℹ️  Skipping unsupported preview seed file: {sample_path.name}")
                continue

            upload_preview_sample(
                sample_path.name,
                sample_path.read_bytes(),
                description="Static preview sample",
                mime_type=None,
            )
    else:
        print("  ⚠️  FilePreviewSamples directory not found")

    markdown_preview = """# LibreFolio Preview Markdown Sample

## Overview

This file exercises the **markdown preview renderer** with multiple block types.

### Bullet list

- Portfolio snapshot
- Broker imports
- Static resource previews
- Mobile-friendly workflows

### Numbered list

1. Open preview
2. Switch between raw and rendered
3. Check long content scrolling

### Blockquote

> Preview should be readable first, fancy second.

### Table

| Type | Purpose | Status |
| ---- | ------- | ------ |
| PDF | Embedded document preview | Ready |
| XLSX | Spreadsheet-style grid preview | Ready |
| Markdown | Raw + rendered toggle | Ready |

### Code block

```python
def fifo_cost(lots):
    return sum(lot["qty"] * lot["price"] for lot in lots)
```

### Inline code

Use `./dev.py test front-utility files` to validate the files page.

### LaTeX samples

Inline math: $E = mc^2$

Block math:

$$
\\sigma = \\sqrt{\\frac{1}{N}\\sum_{i=1}^{N}(x_i - \\mu)^2}
$$
"""

    text_preview = """LibreFolio plain text preview sample

This file is intentionally unformatted.
It exists to validate the raw text viewer.

Sections:
- Preview metadata
- Large text scrolling
- Copy-to-clipboard action
- Line numbering

Notes:
* Static Resources tab should preview this inline.
* Markdown preview uses a separate rich sample.
"""

    upload_preview_sample(
        "preview_markdown_sample.md",
        markdown_preview.encode("utf-8"),
        description="Generated markdown preview sample",
        mime_type="text/markdown",
    )
    upload_preview_sample(
        "preview_notes_sample.txt",
        text_preview.encode("utf-8"),
        description="Generated text preview sample",
        mime_type="text/plain",
    )

    # Note: the real brokers get no icon here on purpose: without an icon_url the app shows their own site's, which
    # makes better-looking screenshots. The invented ones have a drawing (`sample_icons.py`).


def upload_broker_reports(session: Session):
    """Upload sample BRIM report files using the real save_uploaded_file service.

    This creates proper UUID-named files with JSON sidecar metadata inside
    broker-specific subdirectories, exactly matching the structure produced
    by the real API endpoint POST /import/upload.

    Result:
        broker_reports/uploaded/broker_{id}/{uuid}.csv   (data file)
        broker_reports/uploaded/broker_{id}/{uuid}.json  (metadata sidecar)
    """
    print("\n📄 Uploading broker report samples...")
    print("-" * 60)

    samples_dir = SampleDir()
    if not samples_dir.exists():
        print("  ⚠️  Sample reports directory not found")
        return

    # Map broker names to sample report files (supports list for multiple files)
    report_map: dict[str, list[str]] = {
        "Interactive Brokers": ["ibkr-trades-export.csv", "generic_simple.csv", "generic_with_assets.csv"],
        "DEGIRO": ["degiro-export.csv"],
        "Directa SIM": ["directa-export.csv"],
        "eToro": ["etoro-export.csv"],
        "Coinbase": ["coinbase-export.csv"],
        "Charles Schwab": ["schwab-export.csv"],
    }

    # Get admin user for uploaded_by_user_id
    admin = session.exec(select(User).where(User.username == "e2e_test_admin")).first()
    admin_id = admin.id if admin else None

    brokers = session.exec(select(Broker)).all()

    for broker in brokers:
        sample_filenames = report_map.get(broker.name, [])
        for sample_filename in sample_filenames:
            sample_path = samples_dir / sample_filename
            if not sample_path.exists():
                print(f"  ⚠️  Sample not found: {sample_filename}")
                continue

            # Use the real service function (UUID + sidecar JSON + broker subfolder)
            content = sample_path.read_bytes()
            file_info = save_uploaded_file(
                content=content,
                original_filename=sample_filename,
                user_id=admin_id,
                broker_id=broker.id,
            )
            print(f"  ✅ {broker.name} → {sample_filename} (id: {file_info.file_id[:8]}…)")


async def validate_all_balances_async() -> int:
    """Validate cash and asset balances using the real TransactionService.

    Opens an async session against the same DB and runs
    TransactionService._validate_broker_balances for each broker.
    Respects broker flags (allow_cash_overdraft, allow_asset_shorting).
    """
    settings = get_settings()
    async_url = settings.DATABASE_URL.replace("sqlite:///", "sqlite+aiosqlite:///")
    async_eng = create_async_engine(async_url, echo=False, poolclass=NullPool)

    violations: list[str] = []

    async with AsyncSession(async_eng, expire_on_commit=False) as session:
        result = await session.execute(select(Broker))
        brokers = list(result.scalars().all())

        for broker in brokers:
            svc = TransactionService(session)
            try:
                await svc._validate_broker_balances(broker.id)
            except BalanceValidationError as e:
                violations.append(f"[broker_id={e.broker_id}] {e}")

    await async_eng.dispose()

    if violations:
        print(f"\n  ⚠️  {len(violations)} balance violations found:")
        for v in violations:
            print(f"    ❌ {v}")
    else:
        print(f"  ✅ 0 balance violations — all {len(brokers)} brokers pass balance walk")

    return len(violations)


def populate_scheduler_mock_log() -> None:
    """Write a mock scheduler_jobs.jsonl with diverse test entries.

    Deletes any existing file first. Entries cover:
    - current_price: ok, partial (1 error), error (all failed)
    - history_sync: ok with assets + FX, partial with mixed results
    """
    log_path = Path(get_data_dir()) / "logs" / "scheduler_jobs.jsonl"
    if log_path.exists():
        log_path.unlink()
    log_path.parent.mkdir(parents=True, exist_ok=True)

    now = datetime.now().astimezone()
    # All entries dated YESTERDAY so the scheduler triggers a fresh sync on first run
    yesterday = now - timedelta(days=1)
    entries = [
        # 1) current_price — all ok (yesterday morning)
        {
            "ts": yesterday.replace(hour=6, minute=5).isoformat(),
            "job": "current_price",
            "duration_s": 3.21,
            "status": "ok",
            "summary": {"ok": 3, "err": 0},
            "items": [
                {"asset_id": 1, "name": "Apple Inc.", "ok": True},
                {"asset_id": 2, "name": "Microsoft Corporation", "ok": True},
                {"asset_id": 3, "name": "Tesla Inc.", "ok": True},
            ],
        },
        # 2) current_price — partial (yesterday noon)
        {
            "ts": yesterday.replace(hour=12, minute=10).isoformat(),
            "job": "current_price",
            "duration_s": 5.87,
            "status": "partial",
            "summary": {"ok": 2, "err": 1},
            "items": [
                {"asset_id": 1, "name": "Apple Inc.", "ok": True},
                {"asset_id": 2, "name": "Microsoft Corporation", "ok": True},
                {"asset_id": 3, "name": "Tesla Inc.", "ok": False, "error": "Provider timeout after 30s: yfinance returned empty response for TSLA"},
            ],
        },
        # 3) current_price — error (yesterday evening)
        {
            "ts": yesterday.replace(hour=18, minute=0).isoformat(),
            "job": "current_price",
            "duration_s": 31.02,
            "status": "error",
            "summary": {"ok": 0, "err": 3},
            "items": [
                {"asset_id": 1, "name": "Apple Inc.", "ok": False, "error": "ConnectionError: Unable to reach provider endpoint"},
                {"asset_id": 2, "name": "Microsoft Corporation", "ok": False, "error": "ConnectionError: Unable to reach provider endpoint"},
                {"asset_id": 3, "name": "Tesla Inc.", "ok": False, "error": "ConnectionError: Unable to reach provider endpoint"},
            ],
        },
        # 4) history_sync — ok with assets + FX (yesterday 06:00)
        {
            "ts": yesterday.replace(hour=6, minute=0).isoformat(),
            "job": "history_sync",
            "duration_s": 12.45,
            "status": "ok",
            "summary": {"assets_ok": 3, "assets_err": 0, "fx_ok": 3, "fx_err": 0},
            "assets": [
                {"asset_id": 1, "name": "Apple Inc.", "status": "ok", "provider": "yfinance", "prices_changed": 5, "events_changed": 1},
                {"asset_id": 2, "name": "Microsoft Corporation", "status": "ok", "provider": "yfinance", "prices_changed": 5, "events_changed": 0},
                {"asset_id": 3, "name": "Tesla Inc.", "status": "ok", "provider": "yfinance", "prices_changed": 5, "events_changed": 2},
            ],
            "fx": [
                {"pair": "EUR-USD", "base": "EUR", "quote": "USD", "status": "ok", "provider": "ecb", "points_changed": 5},
                {"pair": "EUR-GBP", "base": "EUR", "quote": "GBP", "status": "ok", "provider": "ecb", "points_changed": 5},
                {"pair": "EUR-CHF", "base": "EUR", "quote": "CHF", "status": "ok", "provider": "snb", "points_changed": 5},
            ],
        },
        # 5) history_sync — partial with mixed results (yesterday 23:00)
        {
            "ts": yesterday.replace(hour=23, minute=0).isoformat(),
            "job": "history_sync",
            "duration_s": 18.73,
            "status": "partial",
            "summary": {"assets_ok": 2, "assets_err": 1, "fx_ok": 2, "fx_err": 1},
            "assets": [
                {"asset_id": 1, "name": "Apple Inc.", "status": "ok", "provider": "yfinance", "prices_changed": 3, "events_changed": 0},
                {"asset_id": 2, "name": "Microsoft Corporation", "status": "ok", "provider": "yfinance", "prices_changed": 3, "events_changed": 1},
                {"asset_id": 3, "name": "Tesla Inc.", "status": "error", "provider": "yfinance", "prices_changed": 0, "events_changed": 0, "errors": ["HTTPError 429: Too Many Requests — rate limited by Yahoo Finance API"]},
            ],
            "fx": [
                {"pair": "EUR-USD", "base": "EUR", "quote": "USD", "status": "ok", "provider": "ecb", "points_changed": 3},
                {"pair": "EUR-GBP", "base": "EUR", "quote": "GBP", "status": "ok", "provider": "ecb", "points_changed": 3},
                {"pair": "EUR-JPY", "base": "EUR", "quote": "JPY", "status": "error", "provider": "boe", "points_changed": 0, "errors": ["Provider returned empty dataset for date range"]},
            ],
        },
    ]

    with open(log_path, "w", encoding="utf-8") as f:
        for entry in entries:
            f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")

    # Write mock scheduler_state.json with last runs = yesterday
    # This ensures the scheduler triggers both jobs on first startup
    state_path = Path(get_data_dir()) / "scheduler_state.json"
    state_data = {
        "current_price": {
            "last_run_at": yesterday.replace(hour=18, minute=0).isoformat(),
            "last_duration_s": 5.87,
            "last_status": "partial",
            "last_items_ok": 2,
            "last_items_err": 1,
            "last_error": None,
        },
        "history_sync": {
            "last_run_at": yesterday.replace(hour=23, minute=0).isoformat(),
            "last_duration_s": 18.73,
            "last_status": "partial",
            "last_items_ok": 4,
            "last_items_err": 2,
            "last_error": None,
        },
    }
    state_path.write_text(json.dumps(state_data, indent=2))

    print(f"\n📋 Mock scheduler log: {len(entries)} entries → {log_path}")
    print(f"📋 Mock scheduler state → {state_path}")


async def validate_portfolio_math_async() -> int:
    """Validate portfolio return sanity for the admin's portfolio and for Demo's.

    Calls get_summary() and get_history() for each of them across all their brokers
    (no date filter) and checks:
      1. no TWRR/MWRR point exceeds ±1000% annualized
      2. the global summary TWRR/MWRR stays within a realistic range (``CHECKS``)

    Annualized returns > 10× indicate either:
      - Price history gaps (backward-fill from a distant date)
      - Transactions placed at dates without matching price data

    Returns the number of anomalies found, including realism-range violations.
    """
    settings = get_settings()
    async_url = settings.DATABASE_URL.replace("sqlite:///", "sqlite+aiosqlite:///")
    async_eng = create_async_engine(async_url, echo=False, poolclass=NullPool)

    MAX_RETURN = Decimal("10.0")  # 1000% annualized
    # The admin's cash of one old day dilutes every purchase. Demo's money is invested from its second day and for over a
    # year, on simulated prices that change with the day of the populate: its bound is wider, and its first month is not
    # read annualized (``annualizes``, the app's own floor). Otherwise, on an unlucky day, nobody could create the test data.
    CHECKS = {"e2e_test_admin": (Decimal("0.20"), False), DEMO_USER["username"]: (Decimal("0.35"), True)}

    found = 0
    async with AsyncSession(async_eng, expire_on_commit=False) as session:
        for username, (bound, skip_first_month) in CHECKS.items():
            user = (await session.execute(select(User).where(User.username == username))).scalars().first()
            if not user:
                print(f"  ⚠️  {username} not found — skipping its MWRR validation")
                continue
            print(f"  👤 {username}")
            found += await _validate_returns_of(session, user.id, MAX_RETURN, bound, skip_first_month)

    await async_eng.dispose()
    return found


async def _validate_returns_of(session: AsyncSession, user_id: int, max_return: Decimal, realism_bound: Decimal, skip_first_month: bool) -> int:  # noqa: C901 — flat anomaly checks + reporting
    """The anomalies in one user's returns, printed and counted."""
    anomalies: list[str] = []
    svc = PortfolioService(session)
    summary = await svc.get_summary(user_id=user_id)
    # The history in steps (D-P4): TWRR in the steps, the MWRR on the line of true points
    history_steps = await svc.get_history_steps(user_id=user_id, date_from=None, date_to=None)
    history = history_steps.history

    if summary.twrr_percent is not None and abs(summary.twrr_percent) > max_return:
        anomalies.append(f"    summary: TWRR = {summary.twrr_percent} (> {max_return}× = 1 000 %)")
    if summary.mwrr_annualized_percent is not None and abs(summary.mwrr_annualized_percent) > max_return:
        anomalies.append(f"    summary: MWRR = {summary.mwrr_annualized_percent} (> {max_return}× = 1 000 %)")

    for point in history:
        if point.twrr is not None and abs(point.twrr) > max_return:
            anomalies.append(f"    {point.date}: TWRR = {point.twrr} (> {max_return}× = 1 000 %)")
    for line_point in history_steps.mwrr_line:
        if skip_first_month and not annualizes((line_point.date - history_steps.mwrr_line[0].date).days):
            continue
        if line_point.annualized is not None and abs(line_point.annualized) > max_return:
            anomalies.append(f"    {line_point.date}: MWRR = {line_point.annualized} (> {max_return}× = 1 000 %)")

    if anomalies:
        print(f"\n  ⚠️  {len(anomalies)} return anomalies found (annualized rate > {max_return}×):")
        for a in anomalies:
            print(a)
        print("\n  💡 Likely cause: price_history or fx_rates do not cover all transaction dates.")
        print("     Check market-data coverage and the price/fx seed horizon.")
    else:
        print(f"  ✅ Portfolio math sanity check passed — 0 anomalies (threshold: {max_return}× = 1 000 %)")

    realism_violations: list[str] = []
    if summary.twrr_percent is not None and abs(summary.twrr_percent) > realism_bound:
        realism_violations.append(f"    summary: TWRR = {summary.twrr_percent} (outside ±{realism_bound} realistic range)")
    if summary.mwrr_annualized_percent is not None and abs(summary.mwrr_annualized_percent) > realism_bound:
        realism_violations.append(f"    summary: MWRR = {summary.mwrr_annualized_percent} (outside ±{realism_bound} realistic range)")

    if realism_violations:
        print(f"\n  ⚠️  {len(realism_violations)} realism violations found (target range: ±{realism_bound}):")
        for violation in realism_violations:
            print(violation)
        print("     Failing fast because the seed must stay within the agreed realism range.")
    else:
        print(f"  ✅ Global TWRR/MWRR stay within the realism range ±{realism_bound}")

    return len(anomalies) + len(realism_violations)


def main():  # noqa: C901 — sequential populate step driver
    """Populate database with mock data for testing."""
    # Parse arguments
    parser = argparse.ArgumentParser(description="Populate database with mock data")
    parser.add_argument("--force", action="store_true", help="Delete existing database (and the broker reports on disk that belong to it) and create fresh one")
    parser.add_argument("--clean", action="store_true", help="Clean all files from custom-uploads and broker_reports before populating")
    parser.add_argument("--with-static", action="store_true", help="Upload static resources (avatars, broker icons)")
    parser.add_argument("--with-reports", action="store_true", help="Upload sample broker report files")
    args = parser.parse_args()

    print("=" * 60)
    print("LibreFolio Database - Mock Data Population")
    print("=" * 60)
    print("\n⚠️  Populating database with MOCK DATA for testing...")
    print("This data is for development/testing purposes only.\n")

    settings = get_settings()
    db_url = settings.DATABASE_URL

    if db_url.startswith("sqlite:///"):
        db_path = Path(db_url.replace("sqlite:///", ""))
        if not db_path.is_absolute():
            db_path = Path.cwd() / db_path
    else:
        print("❌ Error: This script only works with SQLite databases")
        return 1

    # Clean data dirs if requested (before anything else)
    if args.clean:
        clean_data_dirs()

    # Check if database file exists
    if db_path.exists() and db_path.stat().st_size > 0:
        if args.force:
            print(f"⚠️  Database file exists: {db_path}")
            print(f"     Size: {db_path.stat().st_size} bytes")
            print("\n🗑️  --force flag detected: Deleting database file...")
            db_path.unlink()
            # Also remove SQLite WAL/SHM journal files to avoid disk I/O errors
            for suffix in ("-shm", "-wal"):
                journal = db_path.with_name(db_path.name + suffix)
                if journal.exists():
                    journal.unlink()
                    print(f"  🗑️  Removed journal file: {journal.name}")
            print("  ✅ Database deleted\n")
        else:
            print("❌ Error: Database file already exists!")
            print(f"     Path: {db_path}")
            print(f"     Size: {db_path.stat().st_size} bytes")
            print("\n💡 Solutions:")
            print("  1. Use --force flag to delete and recreate:")
            print("     python -m backend.test_scripts.test_db.populate_mock_data --force")
            print("  2. Delete database manually:")
            print(f"     rm {db_path}")
            return 1

    # The broker reports on disk belong to the database --force replaces, existing or not.
    if args.force:
        removed = reset_broker_reports(get_data_dir(), db_path)
        print(f"🧹 Broker reports reset: {removed} file(s) removed\n")

    # Create fresh database
    print("\n🔧 Initializing database...")
    if not initialize_test_database():
        return 1
    print()

    with Session(engine) as session:
        try:
            cleanup_all_tables(session)
            seed_missing_global_settings(session)
            open_lane_registration(session)

            populate_brokers(session)
            populate_broker_user_access(session)  # Associate brokers with test users
            populate_assets(session)
            populate_asset_provider_assignments(session)
            populate_price_history(session)
            populate_transactions(session)
            populate_wac_test_transactions(session)
            populate_asset_events(session)
            link_transactions_to_events(session)
            create_split_transaction(session)
            link_mock_charges(session)  # after every other transaction: the ids before it stay as they were
            add_balance_safe_cash_prefunds(session)
            date_legacy_profile_rows(session)  # after every price and transaction (A4b)
            populate_profile_history(session)  # after the legacy rows are dated (E12)
            populate_fx_rates(session)
            populate_fx_currency_pair_sources(session)
            upload_sample_icons(session)  # before the avatars and the samples: the newest file comes first in the lists
            configure_user_avatars(session)
            populate_scheduler_mock_log()

            # Optional: upload static resources (avatars, broker icons)
            if args.with_static:
                upload_static_resources(session)

            # Optional: upload broker report samples
            if args.with_reports:
                upload_broker_reports(session)

            populate_short_position(session, date.today())

            # Last of all: the ids of the rows above stay as they are, and the simulated prices depend on them
            populate_demo_year(session, date.today())

            print("\n💾 Committing all data to database...")
            session.commit()
            print("✅ Data committed successfully")

            # Balance validation via service layer (async)
            print("\n📊 Running balance validation on all brokers...")
            violation_count = asyncio.run(validate_all_balances_async())
            if violation_count > 0:
                print(f"\n❌ FATAL: {violation_count} balance violations found!")
                print("   Fix populate_mock_data.py before running E2E tests.")
                return 1

            # Portfolio math validation: ensure MWRR values are sane
            print("\n📐 Validating portfolio math (MWRR sanity check)...")
            mwrr_violations = asyncio.run(validate_portfolio_math_async())
            if mwrr_violations > 0:
                print(f"\n❌ FATAL: {mwrr_violations} MWRR anomalies found in generated data!")
                print("   This typically means price_history or fx_rates do not cover")
                print("   all transaction dates. Fix populate_price_history() / populate_fx_rates().")
                return 1

            print("\n" + "=" * 60)
            print("✅ Mock data population completed successfully!")
            print("=" * 60)

            # Verify data persistence
            print("\n🔍 Verifying data persistence...")
            counts = {
                "brokers": len(session.exec(select(Broker)).all()),
                "broker_user_access": len(session.exec(select(BrokerUserAccess)).all()),
                "assets": len(session.exec(select(Asset)).all()),
                "asset_providers": len(session.exec(select(AssetProviderAssignment)).all()),
                "asset_events": len(session.exec(select(AssetEvent)).all()),
                "transactions": len(session.exec(select(Transaction)).all()),
                "price_history": len(session.exec(select(PriceHistory)).all()),
                "fx_rates": len(session.exec(select(FxRate)).all()),
                "fx_pair_sources": len(session.exec(select(FxConversionRoute)).all()),
            }

            print("\n📊 Summary:")
            for name, count in counts.items():
                print(f"  • {count} {name.replace('_', ' ')}")

            total_records = sum(counts.values())
            if total_records == 0:
                print("\n❌ WARNING: No data found in database after population!")
                return 1

            print(f"\n✅ Total records: {total_records}")

            # Integrity check: cost_basis_override must be set for TRANSFER(qty>0) and ADJUSTMENT(qty>0)
            print("\n🔍 Checking cost_basis_override integrity...")
            bad_txs = session.exec(
                select(Transaction).where(
                    Transaction.cost_basis_override.is_(None),  # type: ignore[union-attr]
                    Transaction.quantity > 0,
                    Transaction.type.in_([TransactionType.TRANSFER, TransactionType.ADJUSTMENT]),  # type: ignore[union-attr]
                )
            ).all()
            if bad_txs:
                print(f"\n❌ INTEGRITY ERROR: {len(bad_txs)} transactions with qty>0 missing cost_basis_override:")
                for tx in bad_txs:
                    print(f"    #{tx.id} {tx.type.value} qty={tx.quantity} asset_id={tx.asset_id} broker_id={tx.broker_id} — {tx.description}")
                return 1
            else:
                print("  ✅ All TRANSFER/ADJUSTMENT(qty>0) have cost_basis_override set")

            return 0

        except Exception as e:
            print(f"\n❌ Error: {e}")

            traceback.print_exc()
            session.rollback()
            return 1


if __name__ == "__main__":
    exit(main())
