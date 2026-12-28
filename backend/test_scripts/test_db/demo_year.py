"""
A year of operations for the user «Demo»: the mock data a person could have written.

``populate_mock_data`` holds rows made for tests: deposits of one old day, purchases of the last weeks, transfers and
splits that make its charts jump. The guide's pictures and the public demo want a portfolio that looks lived in. It stands
beside those rows, on a user and three brokers of its own that nobody else can open, so no test sees it by accident.

- ``demo_operations`` is the year: a pure function of the day it is counted back from and of the prices. Fourteen monthly
  cycles, so the number of rows is the same whatever the day. It decides how much to spend, never how many units to buy:
  the units are what the money buys at the close of the day, rounded down, so the cash cannot go below zero.
- ``fund_closes`` prices the three funds the mock leaves without a history. They move with the mock's own MSCI World
  Index, and end at the prices the gallery shows on their cards.
- ``populate_demo_year`` writes it all. It runs after every other step: the ids of the rows of today do not move, and the
  simulated prices depend on the assets' ids.

Names, amounts and fees are invented.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_DOWN, Decimal

from sqlmodel import Session, select

from backend.app.db import Asset, Broker, BrokerUserAccess, FxRate, PriceHistory, Transaction, TransactionType, User, UserRole
from backend.app.schemas.broker_profile import BrokerOperatingProfile, operating_profile_text
from backend.app.services.accounts.auth_service import hash_password
from backend.app.services.accounts.user_service import first_session_version
from backend.app.services.financial_math.fees import calculate_fee
from backend.app.services.transactions.charges import charge_link_issue
from backend.test_scripts.test_db.sample_icons import SAMPLE_ICONS

#: As ``TEST_DEMO`` of ``frontend/e2e/fixtures/test-users.ts``.
DEMO_USER = {"username": "Demo", "email": "demo@test.example.com", "password": "E2eDemoPass123!"}
#: The default avatar of «Demo», which no test user wears: the side menu of its pictures shows a face, as the others do.
DEMO_AVATAR = "woman_06.png"


def _profile(conversion_mode: str, tax_regime: str, *order_modes: dict) -> BrokerOperatingProfile:
    return BrokerOperatingProfile.model_validate({"profile_version": 1, "order_modes": list(order_modes), "conversion_mode": conversion_mode, "tax_regime": tax_regime})


def _order_mode(currency: str, capability: dict, rate: str, minimum: str, maximum: str) -> dict:
    """One currency of a profile, with the ids the broker form writes; the same fee on both sides."""
    mode_id = f"mode:{currency}"
    fee = {"capability_id": mode_id, "rate": rate, "variable_floor": {"amount": minimum, "currency": currency}, "variable_cap": {"kind": "amount", "amount": {"amount": maximum, "currency": currency}}}
    return {"currency": currency, "capability": {"capability_id": mode_id, **capability}, "fees": [{"fee_schedule_id": f"fee:{currency}:{side}", "side": side, **fee} for side in ("buy", "sell")]}


#: The brokers of «Demo». Two say how they work: the planner copies their order mode, fees, exchange and tax regime.
DEMO_BROKERS: list[dict] = [
    {
        "name": "Harbourlane Savings",
        "description": "Monthly savings plan and a few shares",
        "default_import_plugin": "broker_generic_csv",
        "allow_cash_overdraft": False,
        "allow_asset_shorting": False,
        "operating_profile": _profile(
            "manual",
            "declarative",
            _order_mode("EUR", {"kind": "monetary_amount", "order_amount_step": {"amount": "1", "currency": "EUR"}}, rate="0.0015", minimum="1", maximum="9"),
            _order_mode("USD", {"kind": "whole_quantity", "quantity_unit": "asset_unit", "quantity_step": "1"}, rate="0.001", minimum="1", maximum="12"),
        ),
    },
    {
        "name": "Blockvale Wallet",
        "description": "A small slice in crypto",
        "default_import_plugin": "broker_generic_csv",
        "allow_cash_overdraft": False,
        "allow_asset_shorting": False,
        "operating_profile": _profile(
            "automatic",
            "administered",
            _order_mode("USD", {"kind": "monetary_amount", "order_amount_step": {"amount": "1", "currency": "USD"}}, rate="0.005", minimum="0.5", maximum="25"),
        ),
    },
    {
        "name": "Brickvale Loans",
        "description": "Property loans, interest every quarter",
        "default_import_plugin": "broker_generic_csv",
        "allow_cash_overdraft": False,
        "allow_asset_shorting": False,
    },
]
SAVINGS, COINS, LOANS = (broker["name"] for broker in DEMO_BROKERS)

WORLD = "Amundi Core MSCI World UCITS ETF Acc"
CHIPS = "Amundi MSCI Semiconductors UCITS ETF Acc"
WORLD_USD = "iShares Core MSCI World UCITS ETF USD (Acc)"
APPLE, MICROSOFT, TESLA = "Apple Inc.", "Microsoft Corporation", "Tesla, Inc."
BITCOIN, ETHEREUM = "Bitcoin", "Ethereum"
LOAN = "RE Loan Roma"
INDEX = "MSCI World Index"

#: The last close of each fund: the price its card shows in the gallery (``galleryOfflineData.ts``).
ETF_LAST_CLOSES = {WORLD: Decimal("152.40"), CHIPS: Decimal("98.75"), WORLD_USD: Decimal("118.30")}

#: How much each fund climbs in a year beside the index's moves, as a logarithm, and how much of those moves it forgets in a day.
_YEARLY_PACE = {WORLD: 0.14, CHIPS: 0.20, WORLD_USD: 0.14}
_PULL = 0.06

#: The index of the mock moves like a handful of shares: a fund of a thousand companies takes this part of its daily move.
_SWING = 0.65

#: The smallest piece of an asset one buys: whole shares, the thousandths of a savings plan, the decimals of a coin.
_PIECE = {APPLE: "1", MICROSOFT: "1", TESLA: "1", BITCOIN: "0.00001", ETHEREUM: "0.0001"}
_THOUSANDTH = "0.001"

_CENT = Decimal("0.01")
_ZERO = Decimal("0")
CYCLES = 14
#: The last day a cycle can start on: with a weekend and two weekdays after it, it is still the same month in February.
_LAST_START = 24


@dataclass(eq=False)
class Operation:
    """One transaction to be: ``parent`` is the operation a charge belongs to, ``partner`` the other leg of an exchange."""

    broker: str
    type: TransactionType
    date: date
    amount: Decimal
    currency: str
    description: str
    tags: str | None = None
    asset: str | None = None
    quantity: Decimal = _ZERO
    parent: Operation | None = field(default=None, repr=False)
    partner: Operation | None = field(default=None, repr=False)


Price = Callable[[str, date], Decimal]
Rate = Callable[[date], Decimal]


def _weekday(day: date) -> date:
    """``day``, or the Monday after a weekend."""
    return day + timedelta(days=max(0, 7 - day.weekday()) if day.weekday() > 4 else 0)


def _next_weekday(day: date) -> date:
    return _weekday(day + timedelta(days=1))


def cycle_starts(today: date) -> list[date]:
    """The first day of each monthly cycle, the oldest first: a weekday, the last one about a week before ``today``."""
    anchor = today - timedelta(days=7)
    month = anchor.year * 12 + anchor.month - 1
    return [_weekday(date((month - back) // 12, (month - back) % 12 + 1, min(anchor.day, _LAST_START))) for back in reversed(range(CYCLES))]


class _Ledger:
    """The operations as they are written, at the closes and rates of their days."""

    def __init__(self, price: Price, rate: Rate) -> None:
        self.price, self.rate = price, rate
        self.operations: list[Operation] = []
        self.fees = {(broker["name"], mode.currency, fee.side): fee for broker in DEMO_BROKERS if "operating_profile" in broker for mode in broker["operating_profile"].order_modes for fee in mode.fees}

    def write(self, operation: Operation) -> Operation:
        self.operations.append(operation)
        return operation

    def deposit(self, broker: str, day: date, amount: str, description: str) -> None:
        self.write(Operation(broker=broker, type=TransactionType.DEPOSIT, date=day, amount=Decimal(amount), currency="EUR", description=description))

    def exchange(self, broker: str, day: date, euros: str, description: str) -> Decimal:
        """Euros into dollars at the rate of the day; the dollars received."""
        dollars = (Decimal(euros) * self.rate(day)).quantize(_CENT)
        paid = self.write(Operation(broker=broker, type=TransactionType.FX_CONVERSION, date=day, amount=-Decimal(euros), currency="EUR", description=description))
        paid.partner = self.write(Operation(broker=broker, type=TransactionType.FX_CONVERSION, date=day, amount=dollars, currency="USD", description=description, partner=paid))
        return dollars

    def _commission(self, trade: Operation) -> None:
        """What the broker's profile charges for the trade, on a row linked to it; nothing for a broker without a profile."""
        fee = self.fees.get((trade.broker, trade.currency, "buy" if trade.quantity > 0 else "sell"))
        if fee is None:
            return
        cost = calculate_fee(notional=abs(trade.amount), fixed=_ZERO, rate=Decimal(fee.rate), floor=Decimal(fee.variable_floor.amount), cap=Decimal(fee.variable_cap.amount.amount))
        self.write(Operation(broker=trade.broker, type=TransactionType.FEE, date=trade.date, amount=-cost.quantize(_CENT), currency=trade.currency, asset=trade.asset, description="Order commission", tags="fees", parent=trade))

    def buy(self, broker: str, day: date, asset: str, budget: str | Decimal, currency: str, description: str, tags: str) -> Operation:
        """As many units as ``budget`` buys at the close of the day; the commission comes on top."""
        close = self.price(asset, day)
        units = (Decimal(budget) / close).quantize(Decimal(_PIECE.get(asset, _THOUSANDTH)), rounding=ROUND_DOWN)
        if units == 0:
            raise ValueError(f"{budget} {currency} buy no {asset} at {close} on {day}")
        trade = self.write(Operation(broker=broker, type=TransactionType.BUY, date=day, amount=-(units * close).quantize(_CENT), currency=currency, asset=asset, quantity=units, description=description, tags=tags))
        self._commission(trade)
        return trade

    def sell(self, broker: str, day: date, asset: str, part: str, currency: str, description: str) -> Operation:
        """A ``part`` of the units held, at the close of the day."""
        units = (self.held(broker, asset, day) * Decimal(part)).quantize(Decimal(_PIECE.get(asset, _THOUSANDTH)), rounding=ROUND_DOWN)
        trade = self.write(Operation(broker=broker, type=TransactionType.SELL, date=day, amount=(units * self.price(asset, day)).quantize(_CENT), currency=currency, asset=asset, quantity=-units, description=description, tags="rebalance"))
        self._commission(trade)
        return trade

    def held(self, broker: str, asset: str, day: date) -> Decimal:
        return sum((one.quantity for one in self.operations if one.broker == broker and one.asset == asset and one.date <= day), _ZERO)

    def income(self, broker: str, day: date, asset: str, kind: TransactionType, gross: Decimal, currency: str, description: str) -> Operation:
        return self.write(Operation(broker=broker, type=kind, date=day, amount=gross.quantize(_CENT), currency=currency, asset=asset, description=description, tags="long-term"))

    def loan_interest(self, day: date, *, last: bool) -> None:
        """A quarter's interest on the loan and its tax. ``last``: the mock has the loan paid back by then, «Demo» still holds it."""
        lent = -next(one.amount for one in self.operations if one.asset == LOAN)
        description = "Quarterly interest"
        if last:
            description = "Repayment is late: interest for the extra quarter"
        interest = self.income(LOANS, day, LOAN, TransactionType.INTEREST, lent * Decimal("0.02"), "EUR", description=description)
        self.withheld(interest, "0.26", description="Tax withheld on the interest")

    def withheld(self, income: Operation, rate: str, description: str) -> None:
        """The tax taken from an income received gross, linked to it."""
        tax = -(income.amount * Decimal(rate)).quantize(_CENT)
        self.write(Operation(broker=income.broker, type=TransactionType.TAX, date=income.date, amount=tax, currency=income.currency, asset=income.asset, description=description, tags="fees", parent=income))


def demo_operations(today: date, price: Price, rate: Rate) -> list[Operation]:
    """The year counted back from ``today``, in order of date.

    ``price(asset, day)`` is the close of ``day`` in the asset's currency, ``rate(day)`` the dollars for one euro: asked
    only on weekdays. The amounts are the only thing to tune: about 30 000 €, a tenth of it in cash.
    """
    ledger = _Ledger(price, rate)
    starts = cycle_starts(today)
    for cycle, start in enumerate(starts):
        first = _next_weekday(start)
        second = _next_weekday(first)
        if cycle == 0:
            ledger.deposit(SAVINGS, start, "12000", description="First transfer from my bank")
            ledger.exchange(SAVINGS, first, "4000", description="Dollars for the US shares")
            ledger.buy(SAVINGS, first, WORLD, "4700", "EUR", description="First step into the world index", tags="core,long-term")
            ledger.buy(SAVINGS, first, CHIPS, "2000", "EUR", description="Betting a little on semiconductors", tags="core")
            ledger.buy(SAVINGS, second, APPLE, "1500", "USD", description="A company I know well", tags="core,long-term")
            ledger.buy(SAVINGS, second, MICROSOFT, "1550", "USD", description="Software for the long run", tags="core,long-term")
            ledger.buy(SAVINGS, second, TESLA, "950", "USD", description="Small position, to be reviewed", tags="review")
            ledger.deposit(COINS, start, "1300", description="Money I can afford to lose")
            dollars = ledger.exchange(COINS, first, "1300", description="Dollars for crypto")
            ledger.buy(COINS, first, BITCOIN, dollars * Decimal("0.76"), "USD", description="First bitcoin purchase", tags="speculative")
            ledger.buy(COINS, first, ETHEREUM, dollars * Decimal("0.22"), "USD", description="Some ether too", tags="speculative")
            continue
        ledger.deposit(SAVINGS, start, "900", description="Monthly savings")
        ledger.buy(SAVINGS, first, WORLD, "640", "EUR", description="Monthly purchase", tags="core,long-term")
        if cycle % 3 == 0:
            ledger.buy(SAVINGS, first, CHIPS, "700", "EUR", description="Quarterly top-up of semiconductors", tags="core")
        if cycle == 1:
            ledger.deposit(LOANS, start, "2700", description="Transfer for a property loan")
            ledger.buy(LOANS, first, LOAN, "2650", "EUR", description="Share of a renovation loan", tags="speculative")
        elif cycle % 3 == 1:
            ledger.loan_interest(second, last=cycle == CYCLES - 1)
        if cycle == 5:
            ledger.sell(SAVINGS, second, CHIPS, "0.25", "EUR", description="Trimmed: it weighed too much")
        if cycle == 6:
            ledger.deposit(COINS, start, "900", description="Second and last transfer for crypto")
            ledger.buy(COINS, first, BITCOIN, ledger.exchange(COINS, first, "900", description="Dollars for crypto") * Decimal("0.98"), "USD", description="Topped up bitcoin", tags="speculative")
        if cycle == 8:
            sold = ledger.sell(SAVINGS, first, TESLA, "1", "USD", description="Closed: too volatile for me")
            ledger.buy(SAVINGS, second, WORLD_USD, sold.amount * Decimal("0.97"), "USD", description="The money from the sale into the world index", tags="core,rebalance")

    # The mock's own dividends of Apple (``populate_asset_events``), but the one of three days ago: not paid yet
    for days_ago, per_share in ((270, "0.25"), (180, "0.24"), (90, "0.24")):
        day = _weekday(today - timedelta(days=days_ago))
        dividend = ledger.income(SAVINGS, day, APPLE, TransactionType.DIVIDEND, ledger.held(SAVINGS, APPLE, day) * Decimal(per_share), "USD", description="Quarterly dividend")
        ledger.withheld(dividend, "0.15", description="US tax withheld on the dividend")
    return sorted(ledger.operations, key=lambda one: one.date)


def fund_closes(index: Iterable[tuple[date, Decimal]], rates: dict[date, Decimal]) -> dict[str, list[tuple[date, Decimal]]]:
    """The closes of the three funds, on the days of the index, up to ``ETF_LAST_CLOSES``.

    Day by day they move with the index, the semiconductors more and with a life of their own; the fund in euros feels the
    exchange rate too. Over the months they climb at a steady pace instead: the index is noise, and a year of it can lose a
    fifth. ``_PULL`` is how fast a fund forgets the index's past moves and returns to its pace.
    """
    days = list(index)
    rate = float(min(rates.items())[1])
    level = dict.fromkeys(ETF_LAST_CLOSES, 0.0)  # logarithm of the price
    drift = dict.fromkeys(ETF_LAST_CLOSES, 0.0)  # of which: the index's moves not forgotten yet
    path: dict[str, list[float]] = {name: [] for name in ETF_LAST_CLOSES}
    before = float(days[0][1])
    for day, close in days:
        noise = random.Random(f"demo year|{day.isoformat()}")
        market = _SWING * math.log(float(close) / before)
        exchange = math.log(float(rates.get(day, rate)) / rate)
        before, rate = float(close), float(rates.get(day, rate))
        moves = {
            WORLD_USD: market + noise.uniform(-0.0004, 0.0004),
            WORLD: market - exchange + noise.uniform(-0.0004, 0.0004),
            CHIPS: 1.2 * market + noise.uniform(-0.022, 0.022),
        }
        for name, move in moves.items():
            level[name] += _YEARLY_PACE[name] / 260 + move - _PULL * drift[name]
            drift[name] += move - _PULL * drift[name]
            path[name].append(level[name])
    return {name: [(day, (last * Decimal(str(math.exp(one - path[name][-1])))).quantize(Decimal("0.0001"))) for (day, _), one in zip(days, path[name], strict=True)] for name, last in ETF_LAST_CLOSES.items()}


def _price_the_funds(session: Session, assets: dict[str, Asset]) -> None:
    index = session.exec(select(PriceHistory.date, PriceHistory.close).where(PriceHistory.asset_id == assets[INDEX].id).order_by(PriceHistory.date)).all()  # type: ignore[arg-type]
    rates = dict(session.exec(select(FxRate.date, FxRate.rate).where(FxRate.base == "EUR", FxRate.quote == "USD")).all())
    for name, closes in fund_closes(index, rates).items():
        volume = random.Random(f"demo year volume|{name}")
        for day, close in closes:
            session.add(
                PriceHistory(
                    asset_id=assets[name].id,
                    date=day,
                    open=close * Decimal("0.998"),
                    high=close * Decimal("1.01"),
                    low=close * Decimal("0.99"),
                    close=close,
                    volume=Decimal(volume.randint(100_000, 900_000)),
                    currency=assets[name].currency,
                    source_plugin_key="justetf",
                )
            )
        print(f"  ✅ {name}: {len(closes)} price points, up to {closes[-1][1]}")
    session.flush()


def _create_user_and_brokers(session: Session, today: date) -> dict[str, Broker]:
    from backend.test_scripts.test_db.populate_mock_data import _default_avatar_ids, _grandfather_onboarding_for_test_users, _set_avatar  # noqa: PLC0415 — it imports this module

    user = User(username=DEMO_USER["username"], email=DEMO_USER["email"], hashed_password=hash_password(DEMO_USER["password"]), is_active=True, is_superuser=False, session_version=first_session_version())
    brokers = {data["name"]: Broker(**{**data, "operating_profile": operating_profile_text(data["operating_profile"]) if "operating_profile" in data else None}) for data in DEMO_BROKERS}
    session.add(user)
    for broker in brokers.values():
        session.add(broker)
        session.flush()  # the ids in the order of the list
        session.add(BrokerUserAccess(user_id=user.id, broker_id=broker.id, role=UserRole.OWNER, share_percentage=Decimal("1")))
        print(f"  ✅ {user.username} → {broker.name} (OWNER, 100%)")
    opened = datetime.combine(today - timedelta(days=430), time(9), UTC)  # when it wrote its brokers down, before the first operation
    for icon in SAMPLE_ICONS:
        if icon.broker in brokers:
            brokers[icon.broker].icon_url = icon.upload(user.id, opened)
    _set_avatar(session, user, DEMO_AVATAR, _default_avatar_ids())  # the populate's own avatar step ran before this user was there
    session.commit()

    _grandfather_onboarding_for_test_users(session, [user])
    return brokers


def populate_demo_year(session: Session, today: date) -> None:
    """Write «Demo», its brokers, the prices of the three funds and the year of operations counted back from ``today``.

    The last step of the populate: it reads the prices and rates of the others and moves none of their rows.
    """
    from backend.test_scripts.test_db.populate_mock_data import date_legacy_profile_rows  # noqa: PLC0415 — it imports this module

    print("\n🧭 A year of operations for the user «Demo»...")
    print("-" * 60)
    assets = {asset.display_name: asset for asset in session.exec(select(Asset)).all()}
    brokers = _create_user_and_brokers(session, today)
    _price_the_funds(session, assets)

    closes = {(asset_id, day): close for asset_id, day, close in session.exec(select(PriceHistory.asset_id, PriceHistory.date, PriceHistory.close)).all()}
    rates = dict(session.exec(select(FxRate.date, FxRate.rate).where(FxRate.base == "EUR", FxRate.quote == "USD")).all())
    operations = demo_operations(today, lambda asset, day: closes[assets[asset].id, day], lambda day: rates[day])

    rows: dict[int, Transaction] = {}
    for operation in operations:
        row = Transaction(
            broker_id=brokers[operation.broker].id,
            asset_id=assets[operation.asset].id if operation.asset else None,
            type=operation.type,
            date=operation.date,
            quantity=operation.quantity,
            amount=operation.amount,
            currency=operation.currency,
            description=operation.description,
            tags=operation.tags,
        )
        session.add(row)
        session.flush()  # the ids in order of date
        rows[id(operation)] = row
    for operation in operations:
        row = rows[id(operation)]
        if operation.partner is not None:
            row.related_transaction_id = rows[id(operation.partner)].id
        if operation.parent is not None:
            parent = rows[id(operation.parent)]
            issue = charge_link_issue(row, parent, parent.id)
            if issue is not None:
                raise RuntimeError(f"{operation.description!r} → #{parent.id}: {issue[0]} ({issue[1]})")
            row.parent_transaction_id = parent.id
    session.commit()
    date_legacy_profile_rows(session)  # again: the three funds have a first price now
    print(f"  ✅ {len(operations)} operations, {operations[0].date} → {operations[-1].date}")
