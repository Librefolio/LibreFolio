"""The rows a portfolio calculation asks again and again, read once for one request (EX-P7d, release 1.5)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Collection, Hashable, Iterable
from datetime import date as date_type
from typing import Any

from sqlalchemy import select

from backend.app.db.models import BrokerUserAccess, Transaction
from backend.app.services.assets.profile.store import rows_fingerprint
from backend.app.services.financial_math.yield_on_cost import compute_yield_on_cost_dependency_identity


class PortfolioReads:
    """What one request has read already: a user's rights, the brokers' movements, the prints the caches are keyed on.

    The report, the engine it runs and each section ask for the same rows; so do the many questions of an AI export. Each
    read is kept under everything it depends on (user, brokers, last day, currency, assets, voices), so one object serves
    questions that differ in any of them.

    Reads only, never a result: a result depends on the period too (its data-quality issues are the period's). No price
    rows: they are many, and only a run that is built needs them (``PortfolioCalculationEngine._load_price_rows``).

    One object per request, never kept between two: a movement written, or a right taken away, counts from the next one.
    It has no lock, as it reads on its request's one session, which never runs two statements at once.
    """

    def __init__(self, db) -> None:
        self._db = db
        self._rights: dict[int, tuple[BrokerUserAccess, ...]] = {}
        self._movements: dict[int, tuple[Transaction, ...]] = {}
        self._prints: dict[Hashable, Any] = {}

    async def rights(self, user_id: int, broker_ids: Collection[int] | None = None) -> list[BrokerUserAccess]:
        """The user's rights by broker, on ``broker_ids`` only when given (an empty selection is every broker)."""
        if user_id not in self._rights:
            statement = select(BrokerUserAccess).where(BrokerUserAccess.user_id == user_id).order_by(BrokerUserAccess.broker_id)
            self._rights[user_id] = tuple((await self._db.execute(statement)).scalars().all())
        return [right for right in self._rights[user_id] if not broker_ids or right.broker_id in broker_ids]

    async def movements(self, broker_ids: Collection[int]) -> list[Transaction]:
        """Every movement of the brokers, by date then id, whatever its date: who needs a period cuts it."""
        missing = sorted(set(broker_ids) - self._movements.keys())
        if missing:
            statement = select(Transaction).where(Transaction.broker_id.in_(missing)).order_by(Transaction.date, Transaction.id)
            read: dict[int, list[Transaction]] = {broker_id: [] for broker_id in missing}
            for row in (await self._db.execute(statement)).scalars():
                read[row.broker_id].append(row)
            self._movements.update({broker_id: tuple(rows) for broker_id, rows in read.items()})
        return sorted((row for broker_id in set(broker_ids) for row in self._movements[broker_id]), key=lambda row: (row.date, row.id))

    async def price_print(self, asset_ids: Collection[int], date_to: date_type) -> str:
        """``engine.compute_price_fingerprint`` of the assets up to a day."""
        from backend.app.services.financial_math.portfolio import engine  # noqa: PLC0415 — the engine imports this module

        assets = frozenset(asset_ids)
        return await self._once(("prices", assets, date_to), lambda: engine.compute_price_fingerprint(self._db, set(assets), date_to))

    async def fx_print(self, broker_ids: Collection[int], target_currency: str, date_to: date_type) -> str:
        """``engine.compute_portfolio_fx_cache_identity`` of the brokers in a currency, up to a day."""
        from backend.app.services.financial_math.portfolio import engine  # noqa: PLC0415 — the engine imports this module

        brokers = frozenset(broker_ids)
        return await self._once(("rates", brokers, target_currency, date_to), lambda: engine.compute_portfolio_fx_cache_identity(self._db, set(brokers), target_currency, date_to))

    async def profile_print(self, asset_ids: Collection[int], voices: tuple[str, ...]) -> tuple:
        """``rows_fingerprint`` of the assets' profile, for the given voices."""
        assets = frozenset(asset_ids)
        return await self._once(("profile", assets, voices), lambda: rows_fingerprint(self._db, assets, voices))

    async def yield_on_cost_print(self, user_id: int, transactions: Iterable[Transaction], as_of_date: date_type) -> str:
        """``compute_yield_on_cost_dependency_identity`` of the transactions' assets, on every broker of the user up to a day."""
        assets = {transaction.asset_id: transaction for transaction in transactions if transaction.asset_id is not None}
        return await self._once(("yield on cost", user_id, frozenset(assets), as_of_date), lambda: compute_yield_on_cost_dependency_identity(self._db, user_id=user_id, scope_transactions=list(assets.values()), as_of_date=as_of_date))

    async def _once(self, key: Hashable, read: Callable[[], Awaitable[Any]]) -> Any:
        if key not in self._prints:
            self._prints[key] = await read()
        return self._prints[key]
