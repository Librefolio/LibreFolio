"""
The year of operations of the user «Demo» in the mock data (``demo_year.py``).

The mock database holds rows made for tests: deposits of one old day, purchases of the last weeks, transfers and splits
that make its charts jump. ``demo_year`` adds beside them a user of its own whose portfolio looks like a person's: what
the guide's pictures and the public demo show. Everything counts back from the day of the populate, so every rule below
has to hold **whatever day that is**.

Three groups:

- The list of operations, a pure function of the day and of the prices: checked on every day of more than two years,
  against made-up markets, one of them far wilder than the mock's.
- The coupons of the three bonds on 24 awkward days: a small database of their rows alone, read by the app's own report.
  What the bonds are and pay is written here (``BONDS``), never read from ``demo_year``.
- The database, on a few awkward days (a weekend, a month end, the 29th of February): the real populate steps run on a
  file under ``tmp_path``, then ``populate_demo_year``. What was there before is still there, row by row; nobody else sees
  the new brokers; the portfolio, read by the app's own service, raises no notice and has no jump.

The populate and the service read the day from ``date.today()``, which reads ``time.time``: that is what a test moves.
"""

from __future__ import annotations

import ast
import asyncio
import json
import random
import re
import shutil
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from datetime import time as clock_time
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

# Setup test database BEFORE importing app modules
from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

# populate_mock_data configures the test database again when imported and builds a lazy NullPool engine: the import opens
# no connection. Nothing below hands it a session outside tmp_path.
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import Session, SQLModel, create_engine, select

from backend.app.db.models import Asset, AssetProfileUpdate, AssetProviderAssignment, AssetType, Broker, BrokerUserAccess, FxRate, OnboardingStatus, PriceHistory, Transaction, TransactionType, User, UserOnboardingProgress, UserRole, UserSettings
from backend.app.schemas.broker_profile import operating_profile_text, stored_operating_profile
from backend.app.schemas.brokers import BRCreateItem
from backend.app.schemas.common import DateRangeModel
from backend.app.schemas.portfolio.coupon_calendar import PortfolioCouponCalendar
from backend.app.schemas.portfolio.report import PortfolioReportQuery
from backend.app.schemas.transactions.transactions import TXCreateItem
from backend.app.schemas.uploads import UploadScope
from backend.app.services.accounts.onboarding_service import ONBOARDING_FLOW_VERSIONS
from backend.app.services.assets.profile.catalogue import CATALOGUE, normalize_value
from backend.app.services.assets.profile.freshness import voice_freshness
from backend.app.services.assets.profile.store import current_rows_of, read_steps
from backend.app.services.files import static_uploads
from backend.app.services.financial_math.coupon_calendar import CouponStatus
from backend.app.services.financial_math.fees import calculate_fee
from backend.app.services.portfolio.portfolio_service import PortfolioService
from backend.app.services.transactions.transaction_service import TransactionService
from backend.test_scripts.test_db import demo_year, populate_mock_data
from backend.test_scripts.test_db.demo_year import Operation
from backend.test_scripts.test_db.sample_icons import SAMPLE_ICONS

PROJECT_ROOT = Path(__file__).resolve().parents[3]
T = TransactionType
ZERO = Decimal("0")
CENT = Decimal("0.01")

#: Two years and more of possible populate days: every weekday and month end, and a 29th of February.
SWEEP = [date(2026, 12, 1) + timedelta(days=n) for n in range(820)]
ALLOWED_TAGS = {"core", "speculative", "rebalance", "long-term", "fees", "review", "giroconto"}  # KEPT_TAGS of scripts/demo/showcase.mjs
#: Assets some tests need never priced or never bought.
UNTOUCHED = {"NVIDIA Corporation", "Test KRW Stock", "Gold Spot Price", "BTP Italia 2028", "BTP Più Sc Fb33 EUR"}
#: What nobody would write in a note, a name or a profile: a word of the tests, or a year that grows old.
NOT_A_PERSONS = re.compile(r"\btests?\b|\bmock\b|\bfixture\b|hidden|\[|\be2e|20\d\d", re.IGNORECASE)


@dataclass(frozen=True)
class Bond:
    """A bond of «Demo» as it was decided. The months are counted from the month of the populate, which is 0: ``paid`` is
    each coupon received, gross, ``due`` the next one, ``every`` the months between two."""

    currency: str
    nominal: Decimal
    paid: dict[int, Decimal]
    due: int
    every: int
    maturity: int


BONDS = {
    "BTP 3.5%": Bond("EUR", Decimal("4000"), {-8: Decimal("70"), -2: Decimal("70")}, due=4, every=6, maturity=34),
    "US Treasury 4%": Bond("USD", Decimal("3000"), {-11: Decimal("60"), -5: Decimal("60")}, due=1, every=6, maturity=25),
    "BTP Step-up": Bond("EUR", Decimal("3000"), {-10: Decimal("21"), -7: Decimal("21"), -4: Decimal("21"), -1: Decimal("27")}, due=2, every=3, maturity=20),
}
FIXED, TREASURY, STEP_UP = BONDS
BOND_BROKER = "Harbourlane Savings"
#: The calendar month of the three purchases.
BOUGHT = -12


def _coupon_day(today: date, months: int) -> date:
    """The 15th of a month counted from the month of ``today``."""
    month = today.year * 12 + today.month - 1 + months
    return date(month // 12, month % 12 + 1, 15)


def _credited(day: date) -> date:
    """The day a broker writes the coupon of ``day``: the Monday after a weekend."""
    return day + timedelta(days={5: 2, 6: 1}.get(day.weekday(), 0))


# =============================================================================
# THE LIST OF OPERATIONS
# =============================================================================


class Market:
    """Made-up closes: every day for a coin, the weekdays for the rest; ``swing`` is the largest daily move.

    A walk of three years, kept between a quarter and two and a half times its start: the mock begins again from a fixed
    price at every populate, and stays well inside that range.

    A bond does not follow ``swing``, in the wild market either: it is quoted per 100 of nominal, and its real closes are
    ``demo_year``'s own, which never leave the neighbourhood of 100. Here it walks between 97 and 103. A bond at a quarter
    of its value would only break the cash with a price that cannot come.
    """

    START = {"Apple Inc.": 175, "Microsoft Corporation": 375, "Tesla, Inc.": 220, "Bitcoin": 42000, "Ethereum": 2400, "RE Loan Roma": 4800}

    def __init__(self, swing: float) -> None:
        self.closes: dict[str, dict[date, Decimal]] = {}
        first = SWEEP[0] - timedelta(days=600)
        for name in [*self.START, *demo_year.ETF_LAST_CLOSES]:
            rng = random.Random(f"{name}|{swing}")
            level = start = float(self.START.get(name, 100))
            series = self.closes[name] = {}
            for n in range((SWEEP[-1] - first).days + 1):
                day = first + timedelta(days=n)
                if day.weekday() < 5 or name in ("Bitcoin", "Ethereum"):
                    level = min(max(level * (1 + rng.uniform(-swing, swing)), start / 4), start * 2.5)
                    series[day] = Decimal(str(level))
        for name in BONDS:
            rng = random.Random(name)
            level = 100.0
            series = self.closes[name] = {}
            for n in range((SWEEP[-1] - first).days + 1):
                day = first + timedelta(days=n)
                if day.weekday() < 5:
                    level = min(max(level + rng.uniform(-0.5, 0.5), 97), 103)
                    series[day] = Decimal(str(round(level, 4)))

    def price(self, asset: str, day: date) -> Decimal:
        return self.closes[asset][day]  # a KeyError is an operation on a day with no quote

    def rate(self, day: date) -> Decimal:
        assert day.weekday() < 5, f"no exchange rate on {day}"
        return Decimal("1.08") + Decimal(day.toordinal() % 50) / 1000


@pytest.fixture(scope="module", params=[0.03, 0.12], ids=["ordinary", "wild"])
def market(request) -> Market:
    return Market(request.param)


@pytest.fixture(scope="module")
def years(market: Market) -> dict[date, list[Operation]]:
    """The operations of every day of the sweep."""
    return {today: demo_year.demo_operations(today, market.price, market.rate) for today in SWEEP}


def _months(first: date, last: date) -> list[tuple[int, int]]:
    return [(n // 12, n % 12 + 1) for n in range(first.year * 12 + first.month - 1, last.year * 12 + last.month)]


def test_the_number_of_rows_does_not_depend_on_the_day(years):
    counts = {len(operations) for operations in years.values()}
    assert len(counts) == 1, f"the number of operations changes with the day: {sorted(counts)}"
    assert 95 <= counts.pop() <= 120


def test_the_year_covers_the_last_fourteen_months_and_stops_before_today(years):
    for today, operations in years.items():
        days = [operation.date for operation in operations]
        assert days == sorted(days), f"{today}: not in order of date"
        assert today - timedelta(days=440) <= days[0] <= today - timedelta(days=395), f"{today}: starts on {days[0]}"
        assert today - timedelta(days=15) <= days[-1] <= today, f"{today}: ends on {days[-1]}"


def test_every_month_has_its_deposit_and_its_purchase(years):
    for today, operations in years.items():
        first = operations[0].date
        last = max(operation.date for operation in operations if operation.type == T.DEPOSIT)
        for kind in (T.DEPOSIT, T.BUY):
            months = {(operation.date.year, operation.date.month) for operation in operations if operation.type == kind}
            assert set(_months(first, last)) <= months, f"{today}: months without a {kind.value}: {set(_months(first, last)) - months}"
        assert len(_months(first, last)) == 14, f"{today}: {first} → {last}"


def test_each_trade_is_at_the_close_of_its_day(years, market):
    """A bond's close is per 100 of nominal, and its quantity is the nominal."""
    for today, operations in years.items():
        for operation in operations:
            if operation.type not in (T.BUY, T.SELL):
                continue
            base = 100 if operation.asset in BONDS else 1
            # price() raises KeyError on a day with no quote
            assert operation.amount == -(operation.quantity * market.price(operation.asset, operation.date) / base).quantize(CENT), f"{today}: {operation}"


def test_cash_is_never_negative_and_nothing_is_sold_short(years):
    for today, operations in years.items():
        cash: dict[tuple[str, str], Decimal] = defaultdict(Decimal)
        held: dict[tuple[str, str], Decimal] = defaultdict(Decimal)
        for operation in operations:
            cash[operation.broker, operation.currency] += operation.amount
            assert cash[operation.broker, operation.currency] >= 0, f"{today}: {operation} leaves {cash[operation.broker, operation.currency]}"
            if operation.asset is not None:
                held[operation.broker, operation.asset] += operation.quantity
                assert held[operation.broker, operation.asset] >= 0, f"{today}: {operation}"


def test_what_the_year_holds(years):
    for today, operations in years.items():
        kinds = Counter(operation.type for operation in operations)
        assert set(kinds) == {T.DEPOSIT, T.BUY, T.SELL, T.DIVIDEND, T.INTEREST, T.FEE, T.TAX, T.FX_CONVERSION}, f"{today}: {kinds}"
        assert kinds[T.SELL] == 2, f"{today}: {kinds}"
        bought = {operation.asset for operation in operations if operation.type == T.BUY}
        assert bought >= {*demo_year.ETF_LAST_CLOSES, "Bitcoin", "RE Loan Roma"}, f"{today}: {bought}"
        assert not {operation.asset for operation in operations} & UNTOUCHED, today
        sold = {operation.asset for operation in operations if operation.type == T.SELL}
        final = {asset: sum(o.quantity for o in operations if o.asset == asset) for asset in sold}
        assert sorted(quantity == 0 for quantity in final.values()) == [False, True], f"{today}: one position closed, one trimmed: {final}"


def test_income_is_received_on_a_position_held_with_its_tax(years):
    for today, operations in years.items():
        for index, operation in enumerate(operations):
            if operation.type not in (T.DIVIDEND, T.INTEREST):
                continue
            held = sum(o.quantity for o in operations[:index] if o.asset == operation.asset and o.broker == operation.broker)
            assert held > 0, f"{today}: {operation} on nothing held"
            taxes = [o for o in operations if o.parent is operation]
            assert [o.type for o in taxes] == [T.TAX], f"{today}: {operation} has {taxes}"
            assert ZERO < -taxes[0].amount < operation.amount, f"{today}: {taxes}"


def test_a_charge_follows_its_parent_and_costs_what_the_profile_says(years):
    schedules = {}
    for broker in demo_year.DEMO_BROKERS:
        for mode in broker["operating_profile"].order_modes if broker.get("operating_profile") else ():
            for fee in mode.fees:
                schedules[broker["name"], mode.currency, fee.side] = fee
    assert schedules, "barrier: no broker of the year has a fee"
    checked = 0
    for today, operations in years.items():
        for operation in operations:
            if operation.parent is not None:
                assert (operation.broker, operation.asset, operation.date, operation.currency) == (operation.parent.broker, operation.parent.asset, operation.parent.date, operation.parent.currency), f"{today}: {operation}"
                assert operation.type in (T.FEE, T.TAX) and operation.amount < 0 and operation.quantity == 0
            if operation.type not in (T.BUY, T.SELL):
                continue
            fee = schedules.get((operation.broker, operation.currency, "buy" if operation.type == T.BUY else "sell"))
            charged = [-o.amount for o in operations if o.parent is operation]
            if fee is None:
                assert charged == [], f"{today}: {operation} pays a fee no profile has"
                continue
            cap = fee.variable_cap.amount.amount if fee.variable_cap.kind == "amount" else None
            due = calculate_fee(
                notional=abs(operation.amount),
                fixed=Decimal(fee.fixed_fee.amount) if fee.fixed_fee else ZERO,
                rate=Decimal(fee.rate),
                floor=Decimal(fee.variable_floor.amount) if fee.variable_floor else ZERO,
                cap=Decimal(cap) if cap is not None else None,
            ).quantize(CENT)
            assert charged == [due], f"{today}: {operation} pays {charged}, the profile says {due}"
            checked += 1
    assert checked > len(SWEEP), "barrier: the fees were not checked"


def test_an_exchange_is_a_pair_at_the_rate_of_its_day(years, market):
    for today, operations in years.items():
        legs = [operation for operation in operations if operation.type == T.FX_CONVERSION]
        assert legs and len(legs) % 2 == 0, today
        for leg in legs:
            assert leg.partner in legs and leg.partner.partner is leg and leg.partner is not leg, f"{today}: {leg}"
            assert (leg.broker, leg.date) == (leg.partner.broker, leg.partner.date), f"{today}: {leg}"
            if leg.amount < 0:
                assert (leg.currency, leg.partner.currency) == ("EUR", "USD"), f"{today}: {leg}"
                assert leg.partner.amount == (-leg.amount * market.rate(leg.date)).quantize(CENT), f"{today}: {leg}"


def test_the_words_are_a_persons(years):
    operations = [operation for some in years.values() for operation in some]
    descriptions = {operation.description for operation in operations}
    assert all(descriptions) and len(descriptions) >= 10
    assert not [one for one in descriptions if NOT_A_PERSONS.search(one)]
    tags = {tag for operation in operations for tag in (operation.tags or "").split(",") if tag}
    assert tags and tags <= ALLOWED_TAGS


def test_only_the_loans_last_interest_says_the_repayment_is_late(years):
    """The mock has the loan paid back 15 days ago and «Demo» still holds it: the interest received since says why. A
    coupon of a bond says nothing of the kind."""
    for today, operations in years.items():
        late = {operation.asset for operation in operations if re.search(r"\blate\b", operation.description, re.IGNORECASE)}
        assert late == {"RE Loan Roma"}, f"{today}: {late}"
        interests = [operation for operation in operations if operation.type == T.INTEREST and operation.asset == "RE Loan Roma"]
        words = [operation.description for operation in interests]
        assert words == ["Quarterly interest"] * (len(words) - 1) + ["Repayment is late: interest for the extra quarter"] and len(words) > 1, f"{today}: {words}"
        assert interests[-1].date > today - timedelta(days=15), f"{today}: received on {interests[-1].date}, before the repayment was due"


def test_the_bonds_are_bought_once_at_their_nominal(years):
    """All in the calendar month before the oldest coupon received, with the money put there for them."""
    for today, operations in years.items():
        month = _coupon_day(today, BOUGHT).replace(day=1)
        trades = [operation for operation in operations if operation.asset in BONDS and operation.quantity]
        assert sorted(trade.asset for trade in trades) == sorted(BONDS), f"{today}: {trades}"
        for trade in trades:
            bond = BONDS[trade.asset]
            assert (trade.type, trade.broker, trade.currency, trade.quantity) == (T.BUY, BOND_BROKER, bond.currency, bond.nominal), f"{today}: {trade}"
            assert trade.date.replace(day=1) == month and trade.date.weekday() < 5, f"{today}: {trade}"
        savings = [operation for operation in operations if operation.broker == BOND_BROKER and operation.date.replace(day=1) == month]
        assert [one.currency for one in savings if one.type == T.DEPOSIT and one.amount == 10000] == ["EUR"], f"{today}: {savings}"
        assert [one.currency for one in savings if one.type == T.FX_CONVERSION and one.amount > 0] == ["USD"], f"{today}: {savings}"


def test_the_eight_coupons_received(years):
    """On the 15th, or the Monday after a weekend, at the bond's rate on its nominal; 12.5 % of it withheld."""
    late = 0
    for today, operations in years.items():
        received = {(one.asset, one.date): one for one in operations if one.asset in BONDS and one.type in (T.INTEREST, T.DIVIDEND)}
        expected = {(name, _credited(_coupon_day(today, month))): gross for name, bond in BONDS.items() for month, gross in bond.paid.items()}
        assert {key: one.amount for key, one in received.items()} == expected, today
        assert len([one for one in operations if one.asset in BONDS and one.type == T.INTEREST]) == 8, today
        for (name, day), income in received.items():
            assert (income.type, income.broker, income.currency) == (T.INTEREST, BOND_BROKER, BONDS[name].currency), f"{today}: {income}"
            withheld = [-one.amount for one in operations if one.parent is income]
            assert len(withheld) == 1 and withheld[0] == withheld[0].quantize(CENT), f"{today}: {income} has {withheld}"
            assert abs(withheld[0] - income.amount / 8) <= CENT / 2, f"{today}: {withheld} withheld on {income}"
            late += day.day != 15
    assert late > len(SWEEP), "barrier: no coupon fell on a weekend"


def test_no_coupon_of_a_bond_held_is_forgotten(years):
    """The app counts the coupons back from the maturity: one paid after the purchase and not written would show as «not
    recorded», and so would one of the purchase's own month."""
    for today, operations in years.items():
        start = _coupon_day(today, BOUGHT).replace(day=1)
        for name, bond in BONDS.items():
            bought = next((one.date for one in operations if one.asset == name and one.type == T.BUY), None)
            assert bought is not None, f"{today}: no {name}"
            paid = [day for month in range(bond.maturity - 10 * 12, 1, bond.every) if start <= (day := _coupon_day(today, month)) <= today]
            assert paid and paid[0] > bought, f"{today}: {name} pays on {paid[:1]}, bought on {bought}"
            assert [_credited(day) for day in paid] == [one.date for one in operations if one.asset == name and one.type == T.INTEREST], f"{today}: {name}"


def test_the_app_would_accept_every_operation():
    """``TXCreateItem``, the form's own rules on signs and on what each type needs."""
    market = Market(0.03)
    operations = demo_year.demo_operations(SWEEP[0], market.price, market.rate)
    names = sorted({operation.asset for operation in operations if operation.asset})
    for operation in operations:
        TXCreateItem(
            broker_id=1,
            asset_id=names.index(operation.asset) + 1 if operation.asset else None,
            type=operation.type,
            date=operation.date,
            quantity=operation.quantity,
            cash={"code": operation.currency, "amount": operation.amount},
            link_uuid="pair" if operation.partner else None,
            parent_transaction_id=1 if operation.parent else None,
            tags=(operation.tags or "").split(",") if operation.tags else None,
            description=operation.description,
        )


# =============================================================================
# THE BONDS
# =============================================================================

#: What a page of a bond shows, whatever the bond; then what only one of them says.
BOND_VOICES = {
    *("maturity_date", "interest_start_date", "coupon_frequency", "coupon_type", "coupon_rate", "day_count"),
    *("geography", "sector", "description", "issuer_name", "issuer_type", "legal_form", "min_lot"),
}
OWN_VOICES = {
    FIXED: {"coupon_period_rate", "yield_gross", "yield_net", "modified_duration", "withholding_tax", "outstanding_amount"},
    TREASURY: set(),
    STEP_UP: {"coupon_schedule"},
}


def _stored_profiles(today: date) -> dict[str, dict]:
    """Each bond's profile in the form the catalogue stores: it raises on a value the app would refuse."""
    return {bond.name: {key: normalize_value(key, value) for key, value in demo_year.bond_profile(bond, today).items()} for bond in demo_year.DEMO_BONDS}


def _step_on(schedule: list[dict[str, str]], day: date) -> Decimal:
    """The annual rate of the one step that holds ``day``."""
    (rate,) = [step["rate"] for step in schedule if step["from"] <= day.isoformat() <= step["to"]]
    return Decimal(rate)


def test_the_bonds_are_the_three_decided():
    assert demo_year.NOMINAL_BASE == 100
    assert [bond.name for bond in demo_year.DEMO_BONDS] == [FIXED, TREASURY, STEP_UP]
    every = {"quarterly": 3, "semiannual": 6}
    assert [(one.currency, one.nominal, every[one.frequency], one.maturity_in) for one in demo_year.DEMO_BONDS] == [(bond.currency, bond.nominal, bond.every, bond.maturity) for bond in BONDS.values()]
    assert not [name for name in BONDS if NOT_A_PERSONS.search(name)]


def test_a_bond_is_quiet_around_its_nominal():
    """A close per 100 for each day given, from the days alone: never a jump the portfolio's chart would show."""
    for today in SWEEP[::60]:
        days = [day for n in range(3 * 365, -1, -1) if (day := today - timedelta(days=n)).weekday() < 5]
        random.seed(1)
        closes = demo_year.bond_closes(days)
        random.seed(2)
        assert demo_year.bond_closes(iter(days)) == closes, f"{today}: the same days give other closes"
        assert set(closes) == set(BONDS)
        for name, series in closes.items():
            assert [day for day, _ in series] == days, f"{today}: {name}"
            values = [close for _, close in series]
            assert all(isinstance(close, Decimal) for close in values) and 97 <= min(values) and max(values) <= 104, f"{today}: {name} from {min(values)} to {max(values)}"
            assert max(abs(after / before - 1) for before, after in zip(values, values[1:], strict=False)) < CENT, f"{today}: {name} jumps"
            assert len(set(values)) > 20, f"{today}: {name} is flat"


def test_a_bonds_profile_pays_what_was_received():
    """The dates and rates the app counts the coupons from, on every day of the sweep, against the coupons of ``BONDS``."""
    for today in SWEEP:
        lives = {bond.name: bond.life for bond in demo_year.DEMO_BONDS}
        for name, profile in _stored_profiles(today).items():
            bond = BONDS[name]
            assert profile["maturity_date"] == _coupon_day(today, bond.maturity).isoformat(), f"{today}: {name}"
            issued = _coupon_day(today, bond.maturity - lives[name])
            assert profile["interest_start_date"] == issued.isoformat(), f"{today}: {name}"
            # The mock's prices go back three years at most
            assert issued < today - timedelta(days=3 * 365), f"{today}: {name} has a price before its issue on {issued}"
            assert profile["coupon_frequency"] == {3: "quarterly", 6: "semiannual"}[bond.every], f"{today}: {name}"
            if name != STEP_UP:
                assert (profile["coupon_type"], profile["coupon_rate"]) == ("fixed", {FIXED: "0.035", TREASURY: "0.04"}[name]), f"{today}: {name}"
                continue
            assert profile["coupon_type"] == "step_up", today
            schedule = profile["coupon_schedule"]
            # A coupon takes the step of the day before it is paid
            assert {month: _step_on(schedule, _coupon_day(today, month) - timedelta(days=1)) for month in bond.paid} == {-10: Decimal("0.028"), -7: Decimal("0.028"), -4: Decimal("0.028"), -1: Decimal("0.036")}, today
            for month in range(bond.maturity, bond.maturity - lives[name], -bond.every):  # every coupon has its rate, from the issue on
                assert _step_on(schedule, _coupon_day(today, month) - timedelta(days=1)) > 0, today
            assert Decimal(profile["coupon_rate"]) == _step_on(schedule, today), f"{today}: the rate of now is not the schedule's"


def test_a_bonds_profile_says_what_a_page_needs():
    for today in DAYS:
        profiles = _stored_profiles(today)
        for name, profile in profiles.items():
            assert set(profile) >= BOND_VOICES | OWN_VOICES[name], f"{name} lacks {(BOND_VOICES | OWN_VOICES[name]) - set(profile)}"
            assert None not in profile.values(), name
            assert {key: Decimal(weight) for key, weight in profile["sector"].items()} == {"Government Bonds": 1}, name
            assert set(profile["geography"]) == {"USA" if name == TREASURY else "ITA"}, name
            assert (profile["legal_form"], profile["issuer_type"]) == ("bond", "sovereign"), name
            assert BONDS[name].nominal % Decimal(profile["min_lot"]) == 0, f"{name}: less than a lot was bought"
        fixed = profiles[FIXED]
        assert (fixed["coupon_period_rate"], fixed["withholding_tax"]) == ("0.0175", "0.125")
        assert 0 < Decimal(fixed["yield_net"]) < Decimal(fixed["yield_gross"])
        assert 0 < Decimal(fixed["modified_duration"]) < Decimal(BONDS[FIXED].maturity) / 12, "longer than the bond's own life"
        assert fixed["outstanding_amount"]["currency"] == "EUR" and Decimal(fixed["outstanding_amount"]["amount"]) > 0


# =============================================================================
# THE BROKERS
# =============================================================================


def test_the_broker_names_are_new_and_none_holds_another():
    """Names are unique, and some browser tests look for a piece of one."""
    source = Path(populate_mock_data.__file__).read_text(encoding="utf-8")
    today = set(re.findall(r'"name": "([^"]+)"', source[source.index("def populate_brokers") : source.index("def populate_broker_user_access")])) | {"Hidden Admin Broker", "Personal Account"}
    assert len(today) >= 9, f"barrier: the names of today were not read: {today}"
    new = [broker["name"] for broker in demo_year.DEMO_BROKERS]
    assert len(new) == len(set(new)) == 3
    words = {word.lower() for name in today for word in name.split()}
    for name in new:
        assert not {word.lower() for word in name.split()} & words, f"{name} shares a word with a broker of today"
        assert not [other for other in today if name.lower() in other.lower() or other.lower() in name.lower()], name


def test_two_brokers_out_of_three_say_how_they_work():
    """The planner fills orders and fees from the profile: buying mode, fees on both sides, exchange, tax regime."""
    profiles = [broker["operating_profile"] for broker in demo_year.DEMO_BROKERS if broker.get("operating_profile")]
    assert len(profiles) == 2
    for profile in profiles:
        assert profile.order_modes and profile.tax_regime is not None and "conversion_mode" in profile.model_fields_set
        assert stored_operating_profile(operating_profile_text(profile)) == profile
        for mode in profile.order_modes:
            assert sorted(fee.side for fee in mode.fees) == ["buy", "sell"], f"{mode.currency}: {mode.fees}"
    for broker in demo_year.DEMO_BROKERS:
        BRCreateItem.model_validate({key: value for key, value in broker.items() if key != "operating_profile"})
        assert set(broker) <= set(Broker.model_fields), f"keys the broker does not have: {set(broker) - set(Broker.model_fields)}"


# =============================================================================
# THE PRICES OF THE THREE FUNDS
# =============================================================================


def test_the_funds_end_at_the_prices_the_gallery_shows():
    """``OFFLINE_CURRENT_PRICES`` is the price the gallery's cards show for them: the chart has to end there."""
    offline = (PROJECT_ROOT / "frontend/e2e/fixtures/galleryOfflineData.ts").read_text(encoding="utf-8")
    shown = {name: (Decimal(value), currency) for name, value, currency in re.findall(r"displayName: '([^']+)', value: '([^']+)', currency: '([^']+)'", offline)}
    assert len(demo_year.ETF_LAST_CLOSES) == 3
    for name, close in demo_year.ETF_LAST_CLOSES.items():
        assert shown[name][0] == close, name


# =============================================================================
# THE DATABASE
# =============================================================================

#: A Wednesday; a Sunday that is a month end; the 29th of February; the 1st of a month, a Saturday; a 31st of December.
DAYS = [date(2026, 12, 23), date(2027, 1, 31), date(2028, 2, 29), date(2027, 5, 1), date(2027, 12, 31)]


def _set_today(monkeypatch_context, day: date) -> None:
    noon = datetime.combine(day, clock_time(12)).timestamp()
    real, start = time.time, time.time()
    monkeypatch_context.setattr(time, "time", lambda: noon + real() - start)


def _rows(session: Session) -> dict[str, list[tuple]]:
    """Every row of every table, ids included."""
    tables = [name for (name,) in session.exec(text("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"))]
    return {name: [tuple(row) for row in session.exec(text(f'SELECT * FROM "{name}"'))] for name in tables}  # noqa: S608 — names read from the schema


def _as_the_app_reads(path: Path, read: Callable):
    """``read(AsyncSession)``, run to its end on the database at ``path``."""

    async def run():
        engine = create_async_engine(f"sqlite+aiosqlite:///{path}", poolclass=NullPool)
        try:
            async with AsyncSession(engine, expire_on_commit=False) as session:
                return await read(session)
        finally:
            await engine.dispose()

    return asyncio.run(run())


class Seeded:
    """One populated database: what it held before the year, and after."""

    def __init__(self, path: Path, uploads: Path, today: date) -> None:
        self.path, self.uploads, self.today = path, uploads, today
        self.engine = create_engine(f"sqlite:///{path}", poolclass=NullPool)
        SQLModel.metadata.create_all(self.engine)
        with Session(self.engine) as session:
            for step in ("populate_brokers", "populate_broker_user_access", "populate_assets", "populate_asset_provider_assignments", "populate_price_history", "populate_transactions", "populate_wac_test_transactions"):
                getattr(populate_mock_data, step)(session)
            for step in ("populate_asset_events", "link_transactions_to_events", "create_split_transaction", "link_mock_charges", "add_balance_safe_cash_prefunds"):
                getattr(populate_mock_data, step)(session)
            for step in ("date_legacy_profile_rows", "populate_profile_history", "populate_fx_rates", "populate_fx_currency_pair_sources"):
                getattr(populate_mock_data, step)(session)
            populate_mock_data.upload_sample_icons(session)
            self.before = _rows(session)
            demo_year.populate_demo_year(session, today)
            session.commit()
            self.after = _rows(session)

    def session(self) -> Session:
        return Session(self.engine)

    def as_the_app_reads(self, read: Callable):
        return _as_the_app_reads(self.path, read)


@pytest.fixture(scope="module", params=DAYS, ids=str)
def seeded(request, tmp_path_factory) -> Iterator[Seeded]:
    with pytest.MonkeyPatch.context() as patch:
        _set_today(patch, request.param)
        assert date.today() == request.param, "barrier: the day was not moved"
        uploads = tmp_path_factory.mktemp("demo_uploads")
        for module in (static_uploads, populate_mock_data):  # «Demo» gets an avatar: seeded here, never in the lane's folder
            patch.setattr(module, "get_uploads_dir", lambda: uploads)
        yield Seeded(tmp_path_factory.mktemp("demo_year") / "app.db", uploads, request.param)


def _demo(session: Session) -> User:
    return session.exec(select(User).where(User.username == demo_year.DEMO_USER["username"])).one()


def _new_brokers(session: Session) -> list[Broker]:
    return list(session.exec(select(Broker).where(Broker.name.in_([broker["name"] for broker in demo_year.DEMO_BROKERS]))).all())  # type: ignore[attr-defined]


def test_the_rows_of_today_stay_as_they_are(seeded: Seeded):
    """Same ids, same values: the simulated prices depend on the assets' ids, and the tests look for these rows. The one
    thing that moves is the day of the three funds' first profile rows, now that they have a first price. The bonds are new
    assets after the seventeen of today, whose series get no new price but the three funds'."""
    with seeded.session() as session:
        ids = {name: asset_id for asset_id, name in session.exec(select(Asset.id, Asset.display_name))}
        columns = {table: [row[1] for row in session.exec(text(f"PRAGMA table_info({table})"))] for table in ("assets", "price_history", "asset_profile_updates")}
    funds = {ids[name] for name in demo_year.ETF_LAST_CLOSES}
    source, asset, read_on = (columns["asset_profile_updates"].index(name) for name in ("source", "asset_id", "read_on"))

    def comparable(table: str, row: tuple) -> tuple:
        if table == "asset_profile_updates" and row[source] == "legacy" and row[asset] in funds:
            return row[:read_on] + row[read_on + 1 :]
        return row

    assert sum(map(len, seeded.before.values())) > 5000, "barrier: the mock data are not there"
    for table, rows in seeded.before.items():
        now = seeded.after[table][: len(rows)]
        assert [comparable(table, row) for row in now] == [comparable(table, row) for row in rows], f"{table}: rows of today moved or changed"

    def added(table: str, column: str) -> list:
        return [row[columns[table].index(column)] for row in seeded.after[table][len(seeded.before[table]) :]]

    assert len(seeded.before["assets"]) == 17
    assert set(added("assets", "display_name")) == set(BONDS)
    assert min(added("assets", "id")) > max(row[columns["assets"].index("id")] for row in seeded.before["assets"])
    assert set(added("price_history", "asset_id")) == funds | {ids[name] for name in BONDS}, "a series of today has new prices"


def test_nobody_else_reaches_the_new_brokers(seeded: Seeded):
    with seeded.session() as session:
        brokers = _new_brokers(session)
        assert len(brokers) == 3
        access = session.exec(select(BrokerUserAccess).where(BrokerUserAccess.broker_id.in_([broker.id for broker in brokers]))).all()  # type: ignore[attr-defined]
        assert sorted((row.user_id, row.role, row.share_percentage) for row in access) == [(_demo(session).id, UserRole.OWNER, Decimal("1"))] * 3
        assert len(session.exec(select(BrokerUserAccess).where(BrokerUserAccess.user_id == _demo(session).id)).all()) == 3, "Demo sees only its own"


def test_demo_is_an_ordinary_user_past_the_guides(seeded: Seeded):
    with seeded.session() as session:
        demo = _demo(session)
        assert demo.is_active and not demo.is_superuser
        guides = {row.flow: row.status for row in session.exec(select(UserOnboardingProgress).where(UserOnboardingProgress.user_id == demo.id))}
    assert guides == dict.fromkeys(ONBOARDING_FLOW_VERSIONS, OnboardingStatus.COMPLETED)


def test_demo_wears_an_avatar_no_test_user_has(seeded: Seeded):
    assert demo_year.DEMO_AVATAR not in populate_mock_data.USER_AVATARS.values()
    with seeded.session() as session:
        url = session.exec(select(UserSettings.avatar_url).where(UserSettings.user_id == _demo(session).id)).one()
    stored = json.loads((seeded.uploads / f"{url.rsplit('/', 1)[1]}.json").read_text(encoding="utf-8"))
    assert stored["original_name"] == demo_year.DEMO_AVATAR


def test_the_sample_assets_and_the_new_brokers_have_an_uploaded_icon(seeded: Seeded):
    """The address each one stores is of a file that everybody signed in may see, and that is there."""
    icons = {icon.asset or icon.broker: icon for icon in SAMPLE_ICONS}
    with seeded.session() as session:
        assets = {asset.display_name: asset.icon_url for asset in session.exec(select(Asset)).all()}
        brokers = {broker.name: broker.icon_url for broker in _new_brokers(session)}
        demo = _demo(session).id
    assert set(assets) == {icon.asset for icon in SAMPLE_ICONS if icon.asset}, "a sample asset without its drawing, or a drawing without its asset"
    assert set(brokers) < set(icons)
    for name, address in {**assets, **brokers}.items():
        icon = icons[name]
        assert address == icon.address, name
        info = static_uploads.get_upload_info(icon.id) if address else None
        assert info is not None and info.url == address, f"{name}: no uploaded file at {address}"
        assert (info.scope, info.mime_type) == (UploadScope.COMMON, "image/png")
        assert info.uploaded_by_user_id == (demo if icon.broker else static_uploads.SYSTEM_USER_ID)
        assert (seeded.uploads / f"{icon.id}.png").read_bytes() == icon.path.read_bytes()


def test_the_funds_profile_starts_with_their_prices(seeded: Seeded):
    """The rows an older version left are dated on the asset's first day: as for every other asset of the mock."""
    with seeded.session() as session:
        for name in demo_year.ETF_LAST_CLOSES:
            fund = session.exec(select(Asset.id).where(Asset.display_name == name)).one()
            first = session.exec(select(PriceHistory.date).where(PriceHistory.asset_id == fund).order_by(PriceHistory.date)).first()
            dated = session.exec(select(AssetProfileUpdate.read_on).where(AssetProfileUpdate.asset_id == fund, AssetProfileUpdate.source == "legacy")).all()
            assert dated and set(dated) == {first}, name


def test_the_funds_have_a_price_on_every_weekday(seeded: Seeded):
    with seeded.session() as session:
        index = session.exec(select(PriceHistory.date).join(Asset, Asset.id == PriceHistory.asset_id).where(Asset.display_name == "MSCI World Index").order_by(PriceHistory.date)).all()
        assert len(index) > 300, "barrier: the index has no series"
        for name, close in demo_year.ETF_LAST_CLOSES.items():
            fund = session.exec(select(Asset).where(Asset.display_name == name)).one()
            prices = session.exec(select(PriceHistory).where(PriceHistory.asset_id == fund.id).order_by(PriceHistory.date)).all()
            assert [price.date for price in prices] == index, name
            assert prices[-1].close == close, f"{name} ends at {prices[-1].close}"
            assert {price.currency for price in prices} == {fund.currency}, name
        for name in UNTOUCHED - {"BTP Italia 2028", "Gold Spot Price"}:
            assert not session.exec(select(PriceHistory.id).join(Asset, Asset.id == PriceHistory.asset_id).where(Asset.display_name == name)).all(), f"{name} must keep no price"


def test_no_repair_deposit_is_needed(seeded: Seeded):
    """``add_balance_safe_cash_prefunds`` adds a deposit where the cash goes below zero: it finds nothing to add."""
    with seeded.session() as session:
        rows = len(session.exec(select(Transaction.id)).all())
        populate_mock_data.add_balance_safe_cash_prefunds(session)
        assert len(session.exec(select(Transaction.id)).all()) == rows
        ids = [broker.id for broker in _new_brokers(session)]

    async def balances(session: AsyncSession) -> None:
        for broker_id in ids:
            await TransactionService(session)._validate_broker_balances(broker_id)

    seeded.as_the_app_reads(balances)


def test_no_transfer_or_split_and_every_kind_of_asset(seeded: Seeded):
    """What makes a chart jump stays out; the three bonds are the only ones."""
    with seeded.session() as session:
        ids = [broker.id for broker in _new_brokers(session)]
        rows = session.exec(select(Transaction).where(Transaction.broker_id.in_(ids))).all()  # type: ignore[attr-defined]
        assert len(rows) >= 95
        assert not {row.type for row in rows} & {T.TRANSFER, T.ADJUSTMENT, T.CASH_TRANSFER, T.WITHDRAWAL}
        assets = {asset.display_name: asset.asset_type for asset in session.exec(select(Asset).where(Asset.id.in_({row.asset_id for row in rows if row.asset_id}))).all()}  # type: ignore[union-attr]
        assert set(assets.values()) == {AssetType.BOND, AssetType.CRYPTO, AssetType.CROWDFUND, AssetType.ETF, AssetType.STOCK}
        assert {name for name, kind in assets.items() if kind == AssetType.BOND} == set(BONDS)
        # An event of an asset is everybody's: some tests count the transactions linked to one
        assert {row.asset_event_id for row in rows} == {None}


def test_the_exchanges_and_the_charges_are_linked(seeded: Seeded):
    """Both legs of an exchange point at each other; a commission or a tax points at what it was paid for."""
    with seeded.session() as session:
        ids = [broker.id for broker in _new_brokers(session)]
        rows = {row.id: row for row in session.exec(select(Transaction).where(Transaction.broker_id.in_(ids)))}  # type: ignore[attr-defined]
    legs = [row for row in rows.values() if row.type == T.FX_CONVERSION]
    assert legs and all(rows[leg.related_transaction_id].related_transaction_id == leg.id and rows[leg.related_transaction_id].currency != leg.currency for leg in legs)
    parents = {T.FEE: {T.BUY, T.SELL}, T.TAX: {T.INTEREST, T.DIVIDEND}}
    charges = [row for row in rows.values() if row.type in parents]
    assert charges and all(rows[charge.parent_transaction_id].type in parents[charge.type] and rows[charge.parent_transaction_id].asset_id == charge.asset_id for charge in charges)


def test_the_bonds_are_quoted_per_100_on_every_day_of_the_index(seeded: Seeded):
    """No identifier and no price plugin: nothing outside is ever asked about a bond that does not exist."""
    with seeded.session() as session:
        index = session.exec(select(PriceHistory.date).join(Asset, Asset.id == PriceHistory.asset_id).where(Asset.display_name == "MSCI World Index").order_by(PriceHistory.date)).all()
        assert len(index) > 300, "barrier: the index has no series"
        for name, bond in BONDS.items():
            asset = session.exec(select(Asset).where(Asset.display_name == name)).one()
            assert (asset.asset_type, asset.quote_base_quantity, asset.currency) == (AssetType.BOND, 100, bond.currency), name
            identifiers = [getattr(asset, column) for column in Asset.model_fields if column.startswith("identifier_")]
            assert len(identifiers) >= 7 and not any(identifiers), f"{name}: {identifiers}"
            assert not session.exec(select(AssetProviderAssignment.id).where(AssetProviderAssignment.asset_id == asset.id)).all(), name
            prices = session.exec(select(PriceHistory).where(PriceHistory.asset_id == asset.id).order_by(PriceHistory.date)).all()
            assert [price.date for price in prices] == index, name
            assert {price.currency for price in prices} == {bond.currency}, name
            assert all(97 <= price.close <= 104 for price in prices), name
            issued = session.exec(select(AssetProfileUpdate.value).where(AssetProfileUpdate.asset_id == asset.id, AssetProfileUpdate.key == "interest_start_date")).one()
            assert date.fromisoformat(json.loads(issued)) < index[0], f"{name} has a price before its issue"


# =============================================================================
# THE PROFILES
# =============================================================================


def _new_profile_rows(session: Session, seeded: Seeded) -> dict[str, list[AssetProfileUpdate]]:
    """The rows the year adds, by asset, in the store's order; the other rows of today are checked one by one above."""
    names = dict(session.exec(select(Asset.id, Asset.display_name)).all())
    rows = session.exec(select(AssetProfileUpdate).order_by(AssetProfileUpdate.read_on, AssetProfileUpdate.id)).all()
    last = sorted(row.id for row in rows)[len(seeded.before["asset_profile_updates"]) - 1]
    added = defaultdict(list)
    for row in rows:
        if row.id > last:
            added[names[row.asset_id]].append(row)
    return dict(added)


def _now(seeded: Seeded, name: str) -> dict:
    """Voice → value now, as the app reads the profile of ``name``."""
    with seeded.session() as session:
        asset_id = session.exec(select(Asset.id).where(Asset.display_name == name)).one()
    rows = seeded.as_the_app_reads(lambda session: current_rows_of(session, [asset_id]))
    return {key: row.value for key, row in rows[asset_id].items()}


def test_the_new_profile_rows_are_a_suppliers_and_never_of_tomorrow(seeded: Seeded):
    """The public demo reads «Simulated» for a code of ``SUPPLIERS`` and shows any other as it is."""
    script = (PROJECT_ROOT / "frontend/scripts/demo/showcase.mjs").read_text(encoding="utf-8")
    suppliers = set(re.findall(r"'([^']+)'", script[script.index("SUPPLIERS = new Set([") : script.index("]);", script.index("SUPPLIERS = new Set(["))]))
    assert "justetf" in suppliers and len(suppliers) > 20, "barrier: the list was not read"
    with seeded.session() as session:
        added = _new_profile_rows(session, seeded)
        before = {(row.asset_id, row.key) for row in session.exec(select(AssetProfileUpdate))}
    assert before and set(added) == {demo_year.WORLD, demo_year.APPLE, *BONDS}
    for name, rows in added.items():
        for row in rows:
            assert row.source in suppliers and row.user_id is None, f"{name}: {row}"
            assert row.read_on <= seeded.today and (row.source_date or row.read_on) <= seeded.today, f"{name}: {row}"
            assert row.created_at.date() == row.read_on, f"{name}: {row}"
            assert json.loads(row.value) == normalize_value(row.key, json.loads(row.value)), f"{name}: {row} is not as the store writes it"
            if CATALOGUE[row.key].shape.value == "text":
                assert not NOT_A_PERSONS.search(json.loads(row.value)), f"{name}: {row}"
        written = Counter((row.key, row.read_on) for row in rows)
        assert set(written.values()) == {1}, f"{name}: written twice {[key for key, times in written.items() if times > 1]}"
        latest: dict[str, str | None] = {}
        for row in rows:
            assert latest.get(row.key) != row.value, f"{name}: {row} says again what was there"
            latest[row.key] = row.value


def test_what_changes_at_every_read_was_read_this_month(seeded: Seeded):
    """The app marks a volatile voice as old after 30 days."""
    volatile = {key for key, voice in CATALOGUE.items() if voice.volatile}
    with seeded.session() as session:
        ids = {name: session.exec(select(Asset.id).where(Asset.display_name == name)).one() for name in (demo_year.WORLD, demo_year.APPLE, *BONDS)}
    fresh = seeded.as_the_app_reads(lambda session: voice_freshness(session, list(ids.values()), today=seeded.today))
    assert {key for voices in fresh.values() for key in voices} >= {"fund_size", "market_cap", "yield_gross", "yield_net", "modified_duration"}
    assert not [(asset_id, key) for asset_id, voices in fresh.items() for key, voice in voices.items() if voice.stale]
    with seeded.session() as session:
        for name, rows in _new_profile_rows(session, seeded).items():
            latest = {row.key: row.read_on for row in rows if row.key in volatile}
            assert all(day >= seeded.today - timedelta(days=30) for day in latest.values()), f"{name}: {latest}"


def test_the_fund_has_a_whole_profile(seeded: Seeded):
    name, now = demo_year.WORLD, _now(seeded, demo_year.WORLD)
    voices = {"index_name", "fund_provider", "replication", "fund_domicile", "fund_currency", "distribution_policy", "inception_date", "management_fee", "legal_form"}
    assert voices <= set(now), f"it lacks {voices - set(now)}"
    assert (now["distribution_policy"], now["legal_form"]) == ("accumulating", "ucits_fund"), "not what its name says"
    assert Decimal(now["management_fee"]) <= Decimal(now["ter"]), "the management fee is a part of the TER"

    # Its TER and size keep the history of today; its sectors are known from the first price on
    with seeded.session() as session:
        assert not {row.key for row in _new_profile_rows(session, seeded)[name]} & {"ter", "fund_size"}
        fund = session.exec(select(Asset.id).where(Asset.display_name == name)).one()
        first = session.exec(select(PriceHistory.date).where(PriceHistory.asset_id == fund).order_by(PriceHistory.date)).first()
    assert date.fromisoformat(now["inception_date"]) <= first, "a price before the fund was born"
    steps = seeded.as_the_app_reads(lambda session: read_steps(session, [fund], DateRangeModel(start=first, end=seeded.today), ["sector"]))[fund]["sector"]
    assert (steps[0].date, steps[-1].through) == (first, seeded.today)
    for step in [*steps, SimpleNamespace(date="now", value=now["sector"])]:
        assert Decimal(step.value.get("Other", 0)) < 1, f"{step.date}: {step.value}"


def test_apple_says_its_size_and_its_last_year(seeded: Seeded):
    """Three figures, and nothing else of its profile moves."""
    with seeded.session() as session:
        assert {row.key for row in _new_profile_rows(session, seeded).get(demo_year.APPLE, [])} == {"market_cap", "revenue", "net_income"}
    now = _now(seeded, demo_year.APPLE)
    assert {now[key]["currency"] for key in ("market_cap", "revenue", "net_income")} == {"USD"}
    assert 0 < Decimal(now["net_income"]["amount"]) < Decimal(now["revenue"]["amount"]) < Decimal(now["market_cap"]["amount"])
    assert {key: Decimal(weight) for key, weight in now["sector"].items()} == {"Technology": Decimal("0.85"), "Other": Decimal("0.15")}
    assert {key: Decimal(weight) for key, weight in now["geography"].items()} == {"USA": 1}


def test_the_bonds_profiles_are_in_the_database(seeded: Seeded):
    for name, profile in _stored_profiles(seeded.today).items():
        assert _now(seeded, name) == profile, name


# =============================================================================
# THE COUPON CALENDAR
# =============================================================================

COUPONS_ONLY = PortfolioReportQuery(include_summary=False, include_history=False, include_allocation_history=False, include_coupon_calendar=True)

#: Month ends and year ends, the 1st, the 15th to the 17th of a month, weekends, the 29th of February and the day after.
COUPON_DAYS = [
    *(date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 15), date(2027, 1, 31), date(2027, 2, 1), date(2027, 2, 15), date(2027, 2, 16), date(2027, 2, 28)),
    *(date(2027, 3, 17), date(2027, 4, 17), date(2027, 5, 15), date(2027, 5, 16), date(2027, 5, 17), date(2027, 6, 1), date(2027, 8, 15), date(2027, 9, 30)),
    *(date(2027, 10, 31), date(2027, 12, 31), date(2028, 1, 1), date(2028, 2, 29), date(2028, 3, 1), date(2028, 7, 15), date(2028, 10, 16), date(2028, 12, 31)),
]


def _check_the_calendar(calendar: PortfolioCouponCalendar, today: date) -> None:
    """Eight coupons collected, none forgotten, the next ones known: what the Dashboard's calendar shows for «Demo»."""
    assert calendar.today == today
    assert (calendar.without_calendar, calendar.unmatched_income, calendar.missing_fx_pairs) == ([], 0, [])
    assert {bond.name for bond in calendar.bonds} == set(BONDS)
    states = Counter(day.status for bond in calendar.bonds for day in bond.payment_days)
    assert states[CouponStatus.COLLECTED] == 8 and states[CouponStatus.NOT_RECORDED] == 0, states

    for shown in calendar.bonds:
        bond = BONDS[shown.name]
        assert shown.past_known and shown.amounts_missing == [], f"{shown.name}: {shown.amounts_missing}"
        assert (shown.currency, shown.maturity_date) == (bond.currency, _coupon_day(today, bond.maturity)), shown.name
        assert [(span.through, span.nominal) for span in shown.held] == [(None, bond.nominal)], shown.name
        assert shown.redemption.expected == bond.nominal, shown.name

        collected = [day for day in shown.payment_days if day.status is CouponStatus.COLLECTED]
        assert {day.pay_date: day.collected for day in collected} == {_coupon_day(today, month): gross for month, gross in bond.paid.items()}, shown.name
        for day in collected:
            assert day.expected == day.collected, f"{shown.name}: {day.pay_date} pays {day.expected}, {day.collected} received"
            assert abs(day.collected_net - day.collected * Decimal("0.875")) <= CENT / 2, f"{shown.name}: {day}"
        bought = shown.held[0].start
        assert all(day.pay_date < bought for day in shown.payment_days if day.status is CouponStatus.NOT_HELD), shown.name
        ahead = [day for day in shown.payment_days if day.status is CouponStatus.EXPECTED]
        assert [day.pay_date for day in ahead] == [_coupon_day(today, month) for month in range(bond.due, bond.maturity + 1, bond.every)], shown.name
        assert ahead[0].is_next and all(day.expected and day.expected_report for day in ahead), shown.name

    soon = min(day.pay_date for bond in calendar.bonds for day in bond.payment_days if day.status is CouponStatus.EXPECTED)
    assert today < soon <= today + timedelta(days=61), soon
    assert calendar.next_12_months.unknown == 0


@pytest.fixture(scope="module")
def empty_database(tmp_path_factory) -> Path:
    """The tables, once: a day of the test below starts from a copy."""
    path = tmp_path_factory.mktemp("demo_coupons") / "empty.db"
    engine = create_engine(f"sqlite:///{path}", poolclass=NullPool)
    SQLModel.metadata.create_all(engine)
    engine.dispose()
    return path


@pytest.fixture(scope="module")
def quiet_market() -> Market:
    return Market(0.03)


@pytest.mark.parametrize("today", COUPON_DAYS, ids=str)
def test_the_coupon_calendar_whatever_the_day(today: date, empty_database: Path, quiet_market: Market, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The bonds and their rows alone, without the rest of the mock: a day costs a fraction of a whole populate."""
    _set_today(monkeypatch, today)
    assert date.today() == today, "barrier: the day was not moved"
    path = shutil.copy(empty_database, tmp_path / "app.db")
    engine = create_engine(f"sqlite:///{path}", poolclass=NullPool)
    weekdays = [day for n in range(460, -1, -1) if (day := today - timedelta(days=n)).weekday() < 5]
    with Session(engine) as session:
        user = User(username="coupons", email="coupons@example.com", hashed_password="-")
        data = next(broker for broker in demo_year.DEMO_BROKERS if broker["name"] == BOND_BROKER)
        broker = Broker(**{**data, "operating_profile": operating_profile_text(data["operating_profile"])})
        session.add_all([user, broker, *(FxRate(date=day, base="EUR", quote="USD", rate=quiet_market.rate(day), source="ECB") for day in weekdays)])
        session.flush()
        session.add(BrokerUserAccess(user_id=user.id, broker_id=broker.id, role=UserRole.OWNER, share_percentage=Decimal("1")))
        assets = demo_year.create_bonds(session, today, weekdays)
        operations = [one for one in demo_year.demo_operations(today, quiet_market.price, quiet_market.rate) if one.asset in BONDS]
        demo_year.write_operations(session, operations, {BOND_BROKER: broker}, assets)
        session.commit()
        user_id = user.id
    engine.dispose()

    report = _as_the_app_reads(path, lambda session: PortfolioService(session).get_report(user_id=user_id, query=COUPONS_ONLY))
    _check_the_calendar(report.coupon_calendar, today)


def test_the_coupon_calendar_of_demo(seeded: Seeded):
    """The same in the whole mock: its real prices and rates, and the bonds beside everything else «Demo» holds."""
    with seeded.session() as session:
        demo_id = _demo(session).id
    report = seeded.as_the_app_reads(lambda session: PortfolioService(session).get_report(user_id=demo_id, query=COUPONS_ONLY))
    _check_the_calendar(report.coupon_calendar, seeded.today)


# =============================================================================
# THE PORTFOLIO
# =============================================================================


def test_the_portfolio_the_app_shows(seeded: Seeded):
    """No notice, a holding in every month, little cash, no jump: read from the service the Dashboard asks."""
    with seeded.session() as session:
        demo_id = _demo(session).id
    query = PortfolioReportQuery(include_summary=True, include_history=True, include_allocation_history=True)
    report = seeded.as_the_app_reads(lambda session: PortfolioService(session).get_report(user_id=demo_id, query=query))

    assert report.data_quality.issues == []
    assert report.data_quality.data_quality_status == "ok"

    nav = report.summary.net_worth.amount
    assert Decimal("37000") < nav < Decimal("45000"), nav
    assert report.summary.cash_total.amount / nav < Decimal("0.15"), f"cash {report.summary.cash_total.amount} of {nav}"

    steps = report.history
    assert steps[-1].date == seeded.today or steps[-1].through == seeded.today
    invested = {(day.year, day.month) for step in steps if step.market_value.amount > 0 for day in (step.date, step.through or step.date)}
    missing = [month for month in _months(steps[0].date, seeded.today) if month not in invested]
    assert not missing, f"months with nothing held: {missing}"
    for previous, step in zip(steps, steps[1:], strict=False):
        move = (1 + step.twrr) / (1 + previous.twrr) - 1
        assert abs(move) <= Decimal("0.025"), f"{step.date}: {move:.2%}"

    # Every holding has a sector (a coin has no country)
    sectors = [step for step in report.allocation_history.sector if step.date >= steps[0].date + timedelta(days=5)]
    assert sectors
    assert not [step.date for step in sectors if "Unknown" in {item.name for item in step.components if item.amount}]


def test_the_return_check_of_the_populate_reads_demo(seeded: Seeded, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture):
    """It stops the populate on a return no portfolio has: Demo's too, or its prices could go wild unseen."""
    monkeypatch.setattr(populate_mock_data, "get_settings", lambda: SimpleNamespace(DATABASE_URL=f"sqlite:///{seeded.path}"))
    found = asyncio.run(populate_mock_data.validate_portfolio_math_async())
    printed = capsys.readouterr().out
    assert found == 0, printed
    assert demo_year.DEMO_USER["username"] in re.findall(r"👤 (\w+)", printed), printed


@pytest.mark.parametrize(("username", "day", "stops"), [("Demo", 3, False), ("Demo", 40, True), ("e2e_test_admin", 3, True)])
def test_the_first_month_of_demo_does_not_stop_the_populate(seeded: Seeded, monkeypatch: pytest.MonkeyPatch, username: str, day: int, stops: bool):
    """Demo is invested from its second day: 2 % in three days is more than 1 000 % a year, and on such a day nobody could
    create the mock data. From the thirtieth day on, and for the admin always, such a return still stops it."""
    start = date(2027, 1, 4)
    line = [SimpleNamespace(date=start, annualized=ZERO), SimpleNamespace(date=start + timedelta(days=day), annualized=Decimal("12"))]
    with seeded.session() as session:
        wild = session.exec(select(User.id).where(User.username == username)).one()

    class Service:
        def __init__(self, _session) -> None: ...

        async def get_summary(self, user_id: int):
            return SimpleNamespace(twrr_percent=ZERO, mwrr_annualized_percent=ZERO)

        async def get_history_steps(self, user_id: int, date_from: date | None, date_to: date | None):
            return SimpleNamespace(history=[], mwrr_line=line if user_id == wild else line[:1])

    monkeypatch.setattr(populate_mock_data, "get_settings", lambda: SimpleNamespace(DATABASE_URL=f"sqlite:///{seeded.path}"))
    monkeypatch.setattr(populate_mock_data, "PortfolioService", Service)
    assert asyncio.run(populate_mock_data.validate_portfolio_math_async()) == (1 if stops else 0)


def test_the_populate_writes_the_year_after_everything_else():
    """Anything written after it would take ids that depend on the year; the two checks of the populate read it."""
    tree = ast.parse(Path(populate_mock_data.__file__).read_text(encoding="utf-8"))
    main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
    calls = sorted((node.lineno, node.func.id) for node in ast.walk(main) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name))
    order = [name for _, name in calls]
    year = order.index("populate_demo_year")
    writers = [name for name in order if name.startswith(("populate_", "create_", "link_", "date_legacy_", "add_balance", "configure_", "upload_"))]
    assert len(writers) > 15 and writers[-1] == "populate_demo_year", writers
    assert {"validate_all_balances_async", "validate_portfolio_math_async"} <= set(order[year:]), order[year:]
