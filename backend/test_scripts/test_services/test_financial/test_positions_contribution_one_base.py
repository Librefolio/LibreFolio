"""PB-1 — one base for a position's return in the period: the Performance row, the «Globale» row and the daily chart.

The rule (developer, 31/12/2026): **base = the size of the value at the start + everything that entered the position in the
period**. Sales are never taken off. The period's percentage, its parts and the annualized return all stand on it.

What enters: a purchase at the cost the result uses; units an internal transfer brings in, at their value on arrival when
the period splits their result between the two brokers, else at the cost moved; what the sales that open a short bring in,
as a size; a reward at its value on receipt. An entry whose cost nobody knows leaves the base unknown: no percentage,
never a figure that hides the missing part. A move between two brokers of an asset's «Globale» row is not new money.

The row and the last point of the daily chart (``get_positions_series``) read the same base, so they agree: each case checks
both. What was bought up to the end of the start day is already in the start value and is never counted again.

Every book is a private SQLite file under ``tmp_path``. Invented amounts, all in EUR. The period is 1 January to 31 December
2024, 365 days, so the annualized return of a position held throughout is its period return.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

import backend.app.services.financial_math.portfolio.engine as portfolio_engine_module
from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import Asset, AssetType, Broker, BrokerUserAccess, PriceHistory, Transaction, TransactionType, User, UserRole
from backend.app.schemas.common import OpenDateRangeModel
from backend.app.schemas.portfolio.positions_series import PositionKey, PositionsSeriesQuery
from backend.app.services.portfolio import report as report_module
from backend.app.services.portfolio import wac as wac_module
from backend.app.services.portfolio.portfolio_service import PortfolioService

D = Decimal
EUR = "EUR"
FROM = date(2024, 1, 1)
TO = date(2024, 12, 31)
EARLIER = date(2023, 12, 1)

BUY, SELL, ADJUSTMENT, TRANSFER, REWARD, DIVIDEND = (
    TransactionType.BUY,
    TransactionType.SELL,
    TransactionType.ADJUSTMENT,
    TransactionType.TRANSFER,
    TransactionType.REWARD,
    TransactionType.DIVIDEND,
)


@dataclass(frozen=True)
class Move:
    """One transaction of the asset. ``unit_cost`` is its cost basis per unit; ``to`` and ``arrives`` make it an internal transfer."""

    broker: str
    kind: TransactionType
    on: date
    quantity: str
    amount: str = "0"
    unit_cost: str | None = None
    to: str | None = None
    arrives: date | None = None


@dataclass(frozen=True)
class Expected:
    """A row computed by hand: its result, its base (None: unknown or none) and the days it annualizes over."""

    pnl: str | None
    base: str | None
    #: The days it is annualized over; None: no annualized return
    days: int | None


@dataclass(frozen=True)
class Case:
    title: str
    moves: tuple[Move, ...]
    closes: dict[date, str]
    #: By broker label; ``None`` is the «Globale» row
    rows: dict[str | None, Expected]


CASES: dict[str, Case] = {
    # ── The developer's three examples ──
    "bought-after-ten-days": Case(
        "100 €, altri 900 € dopo 10 giorni, −200 €",
        (Move("A", BUY, EARLIER, "1", "-100"), Move("A", BUY, date(2024, 1, 11), "9", "-900")),
        {FROM: "100", TO: "80"},
        {"A": Expected("-200", "1000", 365)},
    ),
    "bought-on-the-eve": Case(
        "1.000 €, −200 €, poi altri 9.000 € il penultimo giorno",
        (Move("A", BUY, EARLIER, "10", "-1000"), Move("A", BUY, date(2024, 12, 30), "112.5", "-9000")),
        {FROM: "100", date(2024, 12, 30): "80", TO: "80"},
        {"A": Expected("-200", "10000", 365)},
    ),
    "bought-five-days-before-the-end": Case(
        "100 €, altri 900 € a 5 giorni dalla fine, −200 €",
        (Move("A", BUY, EARLIER, "1", "-100"), Move("A", BUY, date(2024, 12, 26), "9", "-900")),
        {FROM: "100", TO: "80"},
        {"A": Expected("-200", "1000", 365)},
    ),
    # ── Held, opened, closed, reopened ──
    "never-traded": Case(
        "Comprata prima per 500 €, vale 1.000 € all'inizio e 1.100 € alla fine, nessun movimento",
        (Move("A", BUY, EARLIER, "10", "-500"),),
        {FROM: "100", TO: "110"},
        {"A": Expected("100", "1000", 365)},
    ),
    "bought-on-the-start-day": Case(
        "1.000 € comprati il primo giorno del periodo, che è già il valore iniziale; +100 €",
        (Move("A", BUY, FROM, "10", "-1000"),),
        {FROM: "100", TO: "110"},
        {"A": Expected("100", "1000", 365)},
    ),
    "opened-in-the-period": Case(
        "Aperta il 4 luglio con 1.000 €, +100 €",
        (Move("A", BUY, date(2024, 7, 4), "10", "-1000"),),
        {date(2024, 7, 4): "100", TO: "110"},
        {"A": Expected("100", "1000", 180)},
    ),
    "closed-in-the-period": Case(
        "Costo 1.000 €, vale 1.100 € all'inizio, venduta tutta dopo 90 giorni a 1.250 €",
        (Move("A", BUY, EARLIER, "10", "-1000"), Move("A", SELL, date(2024, 3, 31), "-10", "1250")),
        {FROM: "110", TO: "125"},
        {"A": Expected("150", "1100", 90)},
    ),
    "partly-sold": Case(
        "1.000 € all'inizio, metà venduta a 600 €, il resto ne vale 650: la vendita non si toglie",
        (Move("A", BUY, EARLIER, "10", "-1000"), Move("A", SELL, date(2024, 6, 3), "-5", "600")),
        {FROM: "100", TO: "130"},
        {"A": Expected("250", "1000", 365)},
    ),
    "bought-sold-bought-again": Case(
        "Compra 1.000 €, vende a 1.100 €, ricompra a 1.100 €, vale 1.155 €: lo stesso denaro conta due volte",
        (Move("A", BUY, date(2024, 1, 11), "10", "-1000"), Move("A", SELL, date(2024, 4, 1), "-10", "1100"), Move("A", BUY, date(2024, 7, 4), "10", "-1100")),
        {date(2024, 1, 11): "100", TO: "115.5"},
        {"A": Expected("155", "2100", 180)},
    ),
    # ── Short ──
    "short-opened-in-the-period": Case(
        "Vende allo scoperto per 1.000 € il 4 luglio, ricomprare costerebbe 1.250 €",
        (Move("A", SELL, date(2024, 7, 4), "-10", "1000"),),
        {date(2024, 7, 4): "100", TO: "125"},
        {"A": Expected("-250", "1000", 180)},
    ),
    "short-extended": Case(
        "Scoperto che vale 1.000 € all'inizio, esteso con altri 500 €, −300 €",
        (Move("A", SELL, EARLIER, "-10", "1000"), Move("A", SELL, date(2024, 7, 4), "-5", "500")),
        {FROM: "100", TO: "120"},
        {"A": Expected("-300", "1500", 365)},
    ),
    "short-bought-back": Case(
        "Scoperto aperto a gennaio con 1.000 €, ricomprato a 900 € dopo 90 giorni: ricomprare non aggiunge",
        (Move("A", SELL, date(2024, 1, 11), "-10", "1000"), Move("A", BUY, date(2024, 4, 10), "10", "-900")),
        {date(2024, 1, 11): "100", TO: "90"},
        {"A": Expected("100", "1000", 90)},
    ),
    # ── Internal transfers and «Globale» ──
    "moved-between-brokers": Case(
        "1.100 € all'inizio da A, spostati a B quando valgono 1.200 €, alla fine 1.300 €",
        (Move("A", BUY, EARLIER, "10", "-1000"), Move("A", TRANSFER, date(2024, 3, 1), "-10", unit_cost="100", to="B", arrives=date(2024, 3, 3))),
        {FROM: "110", date(2024, 3, 3): "120", TO: "130"},
        {"A": Expected("100", "1100", 60), "B": Expected("100", "1200", 303), None: Expected("200", "1100", 303)},
    ),
    "in-transit-at-the-start": Case(
        "Partiti da A prima del periodo, arrivati a B dopo l'inizio: entrano al costo, 1.000 €",
        (Move("A", BUY, EARLIER, "10", "-1000"), Move("A", TRANSFER, date(2023, 12, 30), "-10", unit_cost="100", to="B", arrives=date(2024, 1, 3))),
        {FROM: "110", date(2024, 1, 3): "110", TO: "130"},
        {"B": Expected("300", "1000", 363), None: Expected("300", "1000", 363)},
    ),
    "in-transit-at-the-end": Case(
        "1.100 € all'inizio da A, partiti il 1° marzo e arrivati a B dopo la fine: il risultato non copre l'uscita, contano i giorni del periodo",
        (Move("A", BUY, EARLIER, "10", "-1000"), Move("A", TRANSFER, date(2024, 3, 1), "-10", unit_cost="100", to="B", arrives=date(2025, 1, 10))),
        {FROM: "110", TO: "130"},
        {"A": Expected("-100", "1100", 365), None: Expected("-100", "1100", 365)},
    ),
    "short-bought-back-with-units-from-outside": Case(
        "Scoperto aperto a 800 €, 1.000 € all'inizio, chiuso con quote arrivate da fuori a costo 800 € quando valgono 1.200 €: il risultato non lo sa, contano i giorni del periodo",
        (Move("A", SELL, EARLIER, "-10", "800"), Move("A", TRANSFER, date(2024, 3, 1), "10", "0", unit_cost="80")),
        {FROM: "100", date(2024, 3, 1): "120", TO: "150"},
        {"A": Expected("200", "1000", 365), None: Expected("200", "1000", 365)},
    ),
    "short-bought-back-with-units-in-transit-at-the-start": Case(
        "Lo stesso, con quote partite da B prima del periodo: anche queste arrivano al costo",
        (Move("A", SELL, EARLIER, "-10", "800"), Move("B", BUY, EARLIER, "10", "-800"), Move("B", TRANSFER, date(2023, 12, 30), "-10", unit_cost="80", to="A", arrives=date(2024, 3, 1))),
        {FROM: "100", date(2024, 3, 1): "120", TO: "150"},
        {"A": Expected("200", "1000", 365), None: Expected("200", "1000", 365)},
    ),
    "short-bought-back-by-an-internal-transfer": Case(
        "Lo stesso scoperto, chiuso con quote di B partite nel periodo: arrivano al loro valore, il risultato di A le conta e restano i suoi 60 giorni",
        (Move("A", SELL, EARLIER, "-10", "800"), Move("B", BUY, EARLIER, "10", "-800"), Move("B", TRANSFER, date(2024, 3, 1), "-10", unit_cost="80", to="A", arrives=date(2024, 3, 1))),
        {FROM: "100", date(2024, 3, 1): "120", TO: "150"},
        {"A": Expected("-200", "1000", 60), "B": Expected("200", "1000", 60)},
    ),
    "short-bought-back-with-units-received-at-a-cost": Case(
        "Lo stesso, con quote registrate come ricevute: portano un costo dichiarato, non il loro valore",
        (Move("A", SELL, EARLIER, "-10", "800"), Move("A", ADJUSTMENT, date(2024, 3, 1), "10", "0", unit_cost="80")),
        {FROM: "100", date(2024, 3, 1): "120", TO: "150"},
        {"A": Expected("200", "1000", 365), None: Expected("200", "1000", 365)},
    ),
    "short-bought-back-with-a-reward": Case(
        "Lo stesso, con un premio: entra al suo valore di 1.200 €, che è anche un provento, e il risultato è completo",
        (Move("A", SELL, EARLIER, "-10", "800"), Move("A", REWARD, date(2024, 3, 1), "10", unit_cost="120")),
        {FROM: "100", date(2024, 3, 1): "120", TO: "150"},
        {"A": Expected("1000", "1000", 60)},
    ),
    "opened-in-the-period-and-in-transit-at-the-end": Case(
        "Aperta il 4 luglio con 1.000 €, metà venduta a 600 €, metà partita e non ancora arrivata alla fine: nessuna annua",
        (
            Move("A", BUY, date(2024, 7, 4), "10", "-1000"),
            Move("A", SELL, date(2024, 9, 2), "-5", "600"),
            Move("A", TRANSFER, date(2024, 10, 1), "-5", unit_cost="100", to="B", arrives=date(2025, 1, 10)),
        ),
        {FROM: "100", date(2024, 7, 4): "100", TO: "130"},
        {"A": Expected("100", "1000", None), None: Expected("100", "1000", None)},
    ),
    "two-brokers": Case(
        "A: 1.000 € all'inizio, +100 €; B: aperta il 4 luglio con 500 €, +50 €",
        (Move("A", BUY, EARLIER, "10", "-1000"), Move("B", BUY, date(2024, 7, 4), "5", "-500")),
        {FROM: "100", date(2024, 7, 4): "100", TO: "110"},
        {"A": Expected("100", "1000", 365), "B": Expected("50", "500", 180), None: Expected("150", "1500", 365)},
    ),
    # ── Units that came without a purchase ──
    "reward-with-a-value": Case(
        "1.000 € all'inizio, un premio di 100 € a luglio, alla fine 1.210 €: il premio è un provento e poi capitale",
        (Move("A", BUY, EARLIER, "10", "-1000"), Move("A", REWARD, date(2024, 7, 4), "1", unit_cost="100")),
        {FROM: "100", date(2024, 7, 4): "100", TO: "110"},
        {"A": Expected("210", "1100", 365)},
    ),
    "units-for-free": Case(
        "1.000 € all'inizio, una quota ricevuta a costo zero, alla fine 1.210 €: tutto guadagno, niente capitale",
        (Move("A", BUY, EARLIER, "10", "-1000"), Move("A", ADJUSTMENT, date(2024, 7, 4), "1", unit_cost="0")),
        {FROM: "100", TO: "110"},
        {"A": Expected("210", "1000", 365)},
    ),
    "units-of-unknown-cost": Case(
        "1.000 € all'inizio, una quota di costo sconosciuto, un dividendo di 10 €",
        (Move("A", BUY, EARLIER, "10", "-1000"), Move("A", ADJUSTMENT, date(2024, 7, 4), "1"), Move("A", DIVIDEND, date(2024, 9, 2), "0", "10")),
        {FROM: "100", TO: "110"},
        {"A": Expected("10", None, 365)},
    ),
}


def _clear_portfolio_caches() -> None:
    report_module._portfolio_l2_cache.clear()
    wac_module._wac_cache.clear()
    portfolio_engine_module._portfolio_blob_cache.clear()


@pytest.fixture(autouse=True)
def no_cached_portfolio(request):
    """No report, WAC or engine blob crosses into or out of a test: each private file numbers its rows from 1."""
    _clear_portfolio_caches()
    request.addfinalizer(_clear_portfolio_caches)


@asynccontextmanager
async def private_book(directory: Path) -> AsyncIterator[AsyncSession]:
    """A session on an empty private database."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{directory / 'one_base.sqlite'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as session:
            yield session
    finally:
        await engine.dispose()


async def seed(session: AsyncSession, case: Case) -> tuple[User, dict[str, Broker], Asset]:
    """One user owning the case's brokers whole, each with cash enough, and the asset with its moves and closes."""
    tag = uuid4().hex[:12]
    labels = sorted({move.broker for move in case.moves} | {move.to for move in case.moves if move.to})
    user = User(username=f"base_{tag}", email=f"base_{tag}@test.com", hashed_password="fakehash", is_active=True)
    asset = Asset(display_name=f"Base {tag}", currency=EUR, asset_type=AssetType.STOCK)
    brokers = {label: Broker(name=f"Base {label} {tag}") for label in labels}
    session.add_all([user, asset, *brokers.values()])
    await session.flush()
    session.add_all([BrokerUserAccess(broker_id=broker.id, user_id=user.id, role=UserRole.OWNER, share_percentage=D("1")) for broker in brokers.values()])
    session.add_all([Transaction(broker_id=broker.id, type=TransactionType.DEPOSIT, date=EARLIER, quantity=D("0"), amount=D("20000"), currency=EUR) for broker in brokers.values()])
    pairs = []
    for move in case.moves:
        cost = {} if move.unit_cost is None else {"cost_basis_override": D(move.unit_cost), "cost_basis_currency": EUR}
        if move.to is None:
            session.add(Transaction(broker_id=brokers[move.broker].id, asset_id=asset.id, type=move.kind, date=move.on, quantity=D(move.quantity), amount=D(move.amount), currency=EUR, **cost))
            continue
        departure = Transaction(broker_id=brokers[move.broker].id, asset_id=asset.id, type=move.kind, date=move.on, quantity=D(move.quantity), amount=D("0"))
        arrival = Transaction(broker_id=brokers[move.to].id, asset_id=asset.id, type=move.kind, date=move.arrives, quantity=-D(move.quantity), amount=D("0"), **cost)
        session.add_all([departure, arrival])
        pairs.append((departure, arrival))
    session.add_all([PriceHistory(asset_id=asset.id, date=day, open=D(price), high=D(price), low=D(price), close=D(price), volume=D("1"), currency=EUR, source_plugin_key="pb1_test") for day, price in case.closes.items()])
    await session.flush()
    for departure, arrival in pairs:
        departure.related_transaction_id, arrival.related_transaction_id = arrival.id, departure.id
    await session.commit()
    return user, brokers, asset


async def read_case(session: AsyncSession, case: Case):
    """The Performance row and the chart's last point of every row the case expects, by broker label (None: «Globale»)."""
    user, brokers, asset = await seed(session, case)
    service = PortfolioService(session)
    rows = {}
    for grouping in ("broker", "asset"):
        table = await service.get_positions_contribution(user_id=user.id, date_from=FROM, date_to=TO, target_currency_override=EUR, group_by=grouping)
        by_broker = {row.broker_id: row for row in table.positions}
        for label in case.rows:
            if (label is None) == (grouping == "asset"):
                rows[label] = by_broker[None if label is None else brokers[label].id]
    labels = list(case.rows)
    query = PositionsSeriesQuery(
        date_range=OpenDateRangeModel(start=FROM, end=TO),
        target_currency=EUR,
        positions=[PositionKey(broker_id=None if label is None else brokers[label].id, asset_id=asset.id) for label in labels],
    )
    series = (await service.get_positions_series(user_id=user.id, query=query)).series
    return {label: (rows[label], series[index].points[-1]) for index, label in enumerate(labels)}


def fraction(amount: Decimal | None, base: str | None) -> Decimal | None:
    return None if amount is None or base is None else (amount / D(base)).quantize(D("0.0001"))


def annualized(ratio: Decimal | None, days: int | None) -> Decimal | None:
    return None if ratio is None or days is None else D(str((1 + float(ratio)) ** (365 / days) - 1))


@pytest.mark.asyncio
@pytest.mark.parametrize("name", CASES)
async def test_the_row_its_parts_the_year_and_the_chart_stand_on_one_base(tmp_path, name):
    case = CASES[name]
    async with private_book(tmp_path) as session:
        read = await read_case(session, case)

    problems = []
    for label, expected in case.rows.items():
        row, point = read[label]
        assert row.period_pnl == (None if expected.pnl is None else D(expected.pnl)), f"precondition, {label}: the result is the case's"
        percent = fraction(row.period_pnl, expected.base)
        shown = {
            "period_pnl_percent": row.period_pnl_percent,
            "period_unrealized_delta_percent": row.period_unrealized_delta_percent,
            "period_realized_gain_loss_percent": row.period_realized_gain_loss_percent,
            "period_income_percent": row.period_income_percent,
            "period_fees_taxes_percent": row.period_fees_taxes_percent,
            "chart": None if point.pnl_percent is None else point.pnl_percent.quantize(D("0.0001")),
        }
        wanted = {
            "period_pnl_percent": percent,
            "period_unrealized_delta_percent": fraction(row.period_unrealized_delta, expected.base),
            "period_realized_gain_loss_percent": fraction(row.period_realized_gain_loss, expected.base),
            "period_income_percent": fraction(row.period_income, expected.base),
            "period_fees_taxes_percent": fraction(row.period_fees_taxes, expected.base),
            "chart": percent,
        }
        problems += [f"{label} {field}: {shown[field]}, expected {wanted[field]}" for field in wanted if shown[field] != wanted[field]]
        year = annualized(percent, expected.days)
        if (row.annualized_return is None) != (year is None) or (year is not None and abs(row.annualized_return - year) > D("0.00001")):
            problems.append(f"{label} annualized_return: {row.annualized_return}, expected {year} over {expected.days} days")
    assert not problems, f"{case.title}\n" + "\n".join(problems)
