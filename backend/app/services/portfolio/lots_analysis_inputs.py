"""The inputs of a lots analysis: the rows of every asset asked, one read per kind (``LotsAnalysisService.read_lots_rows``
and its loaders), then the inputs of one asset, once for every matching method (``_build_inputs``).

A mixin of :class:`~backend.app.services.portfolio.lots_analysis_service.LotsAnalysisService` (lane K8 of 1.5 cut it out
of that module; EX-P7d split the reads from the inputs): it reads ``self.db`` and nothing else of the service.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date as date_type
from decimal import Decimal
from typing import Iterable, Mapping, NamedTuple, Sequence

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Asset, Broker, BrokerUserAccess, PriceHistory, Transaction, TransactionType
from backend.app.schemas.portfolio.data_quality import DataQualityReport
from backend.app.schemas.portfolio.lots import LotAnalysisStatus, LotAnalysisType, LotsAnalysisMetadata, LotsAnalysisMethodsResponse, LotsMethodAnalysis
from backend.app.services.accounts.settings_service import get_effective_base_currency
from backend.app.services.financial_math.average_cost import AverageCost, CostPosition, compute_average_costs, cost_movement_from_transaction
from backend.app.services.financial_math.fifo.models import (
    EconomicEvent,
    FifoInputTransaction,
    LinkedParent,
    LotMatchingMethod,
    ReferencePriceLookup,
    ReferencePriceResolution,
    RewardAllocation,
)
from backend.app.services.financial_math.income import income_value, is_in_kind_income
from backend.app.services.financial_math.lots.average_cost_lines import ALL_BROKERS
from backend.app.services.financial_math.lots.conversions import FxRateResolver, unconvertible_ids
from backend.app.services.financial_math.lots.economic_events import build_cost_economic_events, build_engine_transactions, build_income_economic_events
from backend.app.services.financial_math.lots.scope_boundary import ScopeBoundaryReading, TransferPartner, partner_ids_to_load, read_transfers_at_scope_boundary
from backend.app.services.financial_math.native_cash import broker_shares
from backend.app.services.financial_math.price_marks import AssetPriceSeries, MarkSource, build_asset_price_series
from backend.app.services.financial_math.splits import load_split_links
from backend.app.services.financial_math.valuation import normalize_quote_base_quantity
from backend.app.utils.datetime_utils import latest_range_end
from backend.app.utils.sql_chunks import chunks


@dataclass(frozen=True, slots=True)
class LotsAnalysisInputs:
    """What ``LotsAnalysisService._build_inputs`` makes of the rows read once, for ``LotsCalculation`` to work on.

    Nothing here depends on the matching method. ``fx_resolver`` is the one part that keeps changing: it holds the
    rates of the income and cost rows; the derive step asks it the rates of every replay's lots, loads them at once,
    converts the market price through it and gives each method a read-only copy that records its own gaps.
    """

    asset_id: int
    asset: Asset
    date_from: date_type | None
    selected_lot_ids: list[int] | None
    normalized_analyses: list[LotAnalysisType]
    target_currency: str
    actual_to: date_type
    scope_broker_ids: list[int]
    computed_from: date_type
    #: The scope's rows, each transfer leg whose partner is outside the scope read at its edge (J-10).
    transactions: list[Transaction | FifoInputTransaction]
    boundary: ScopeBoundaryReading
    late_legs: list[FifoInputTransaction]
    split_ratios_by_tx_id: dict[int, Decimal]
    broker_shorting: dict[int, bool]
    prices: list[LotPriceRow]
    quote_base_quantity: int
    price_series: AssetPriceSeries
    reference_price_lookup: ReferencePriceLookup
    income_transactions: list[Transaction]
    cost_transactions: list[Transaction]
    fx_resolver: FxRateResolver
    needs_income_alloc: bool
    #: ``transactions`` with each trade's target controvalue when a cost row is weighted on the trades (FEE weights).
    engine_transactions: Sequence[Transaction | FifoInputTransaction]
    income_events_input: list[EconomicEvent]
    cost_events_input: list[EconomicEvent]
    unconvertible_event_ids: set[int]
    unconvertible_trade_ids: set[int]
    average_cost_lines: dict[int | str, AverageCost]
    #: STK-3: where the REWARD units go in every replay of this answer
    reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT
    #: 78 Q: the share each scope broker counts (``native_cash.broker_shares``) when the answer is at the owner's share;
    #: None reads every broker whole, as the lots page does
    ownership_shares: Mapping[int, Decimal] | None = None


class LotPriceRow(NamedTuple):
    """The columns of a ``price_history`` row the lots read: plain values, so many assets' prices stay light in memory."""

    date: date_type
    close: Decimal
    currency: str


@dataclass(frozen=True, slots=True)
class LotsRows:
    """What the lots of one or more assets read from the database: one read per kind of row, whatever the number of
    assets (EX-P7d of release 1.5). ``_build_inputs`` takes from it the rows of its asset."""

    target_currency: str
    actual_to: date_type
    scope_broker_ids: list[int]
    #: The assets that exist: a missing one is refused when its turn comes.
    assets: Mapping[int, Asset]
    #: The scope's rows that move units, by asset; no entry for an asset without any, and then none of the parts below.
    transactions: Mapping[int, list[Transaction]]
    split_ratios_by_tx_id: Mapping[int, Decimal]
    broker_shorting: dict[int, bool]
    prices: Mapping[int, list[LotPriceRow]]
    #: The pairing columns of the partners the scope's transfer legs name and the scope does not hold.
    partners: Mapping[int, TransferPartner]
    late_legs: list[FifoInputTransaction]
    income_transactions: Mapping[int, list[Transaction]]
    cost_transactions: Mapping[int, list[Transaction]]
    #: By asset, then by the parent's id: a parent of another asset is not among them.
    linked_parents: Mapping[int, dict[int, LinkedParent]]
    ownership_shares: Mapping[int, Decimal] | None


#: Ids in one ``IN``: SQLite refuses a statement with more than 32 766 values.
_IDS_PER_QUERY = 10_000


def _reads_economics(normalized_analyses: Sequence[LotAnalysisType]) -> bool:
    """Whether an analysis asked places income and costs on the lots."""
    return any(analysis in normalized_analyses for analysis in (LotAnalysisType.LOT_SUMMARY, LotAnalysisType.VALUE_HISTORY, LotAnalysisType.RETURN_HISTORY, LotAnalysisType.INCOME_EVENTS))


def _by_asset(rows: Iterable[Transaction]) -> dict[int, list[Transaction]]:
    """The rows of each asset, in the order given."""
    grouped: dict[int, list[Transaction]] = {}
    for row in rows:
        grouped.setdefault(row.asset_id, []).append(row)
    return grouped


def _rewards_at_no_cost(transactions: Sequence[Transaction | FifoInputTransaction]) -> list[Transaction | FifoInputTransaction]:
    """The rows with every REWARD at no cost: the MERGED view's average-cost lines (STK-3), where a reward's units join
    the lots at no cost. The other rows are handed on as they are."""
    return [replace(FifoInputTransaction.from_transaction(tx), cost_basis_override=Decimal("0")) if is_in_kind_income(tx) else tx for tx in transactions]


class LotsAnalysisLoadingMixin:
    """The reads of a lots analysis: ``read_lots_rows`` reads the rows of one or more assets, ``_build_inputs`` makes the
    inputs of one of them, reading only the rates it converts at and the average-cost lines."""

    db: AsyncSession

    async def read_lots_rows(
        self,
        *,
        user_id: int,
        asset_ids: Sequence[int],
        broker_ids: list[int] | None,
        date_to: date_type | None,
        target_currency: str | None,
        normalized_analyses: Sequence[LotAnalysisType],
        apply_ownership_share: bool = False,
    ) -> LotsRows:
        """The rows the lots of ``asset_ids`` need, one read per kind of row: ten assets ask as many reads as one."""
        target_currency = target_currency or await get_effective_base_currency(self.db, user_id)
        # R13-SEC7-1: the histories walk every day to actual_to, so it ends by latest_range_end()
        actual_to = min(date_to or date_type.today(), latest_range_end())
        assets = await self._load_assets(asset_ids)
        scope_broker_ids = await self._get_scope_broker_ids(user_id=user_id, broker_ids=broker_ids) if assets else []
        transactions = await self._load_transactions(asset_ids=list(assets), scope_broker_ids=scope_broker_ids, date_to=actual_to) if scope_broker_ids else {}
        if not transactions:
            return LotsRows(
                target_currency=target_currency,
                actual_to=actual_to,
                scope_broker_ids=scope_broker_ids,
                assets=assets,
                transactions={},
                split_ratios_by_tx_id={},
                broker_shorting={},
                prices={},
                partners={},
                late_legs=[],
                income_transactions={},
                cost_transactions={},
                linked_parents={},
                ownership_shares=None,
            )
        held = list(transactions)
        partner_ids = sorted({partner_id for rows in transactions.values() for partner_id in partner_ids_to_load(rows)})
        cost_transactions = await self._load_cost_transactions(asset_ids=held, scope_broker_ids=scope_broker_ids, date_to=actual_to)
        return LotsRows(
            target_currency=target_currency,
            actual_to=actual_to,
            scope_broker_ids=scope_broker_ids,
            assets=assets,
            transactions=transactions,
            split_ratios_by_tx_id=await self._load_split_ratios([tx for rows in transactions.values() for tx in rows]),
            broker_shorting=await self._load_broker_shorting(scope_broker_ids),
            # The window starts on the asset's first transaction in the scope, whatever its year (D-P4, L2)
            prices=await self._load_prices({asset_id: rows[0].date for asset_id, rows in transactions.items()}, date_to=actual_to),
            partners=await self._load_transfer_partners(partner_ids) if partner_ids else {},
            late_legs=await self._load_late_transfer_legs(partner_ids, scope_broker_ids=scope_broker_ids, date_to=actual_to) if partner_ids else [],
            income_transactions=await self._load_income_transactions(asset_ids=held, scope_broker_ids=scope_broker_ids, date_to=actual_to),
            cost_transactions=cost_transactions,
            # Project 66 (M1b): the facts of the linked parents, read past the end too, so a charge whose trade
            # lies after ``actual_to`` waits, orphan, instead of taking the ladder.
            linked_parents=await self._load_linked_parents(cost_transactions, scope_broker_ids=scope_broker_ids) if cost_transactions and _reads_economics(normalized_analyses) else {},
            ownership_shares=await self._get_ownership_shares(user_id, scope_broker_ids) if apply_ownership_share else None,
        )

    async def _build_inputs(  # noqa: C901 — one step per input of the analysis, each behind the analyses that read it
        self,
        rows: LotsRows,
        *,
        asset_id: int,
        date_from: date_type | None,
        selected_lot_ids: list[int] | None,
        normalized_analyses: list[LotAnalysisType],
        matching_methods: Sequence[LotMatchingMethod] = (LotMatchingMethod.FIFO,),
        reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT,
    ) -> LotsAnalysisInputs | LotsAnalysisMethodsResponse:
        """Step 1, «load once»: every input of the analysis of one asset that the replay's matching method does not change,
        from the rows ``read_lots_rows`` read.

        The transactions in the scope (read at its edge), the splits, the prices and the asset's price series, the
        income and cost rows with the rates they are converted at and the average-cost lines. A scope with no broker or no
        transaction answers at once with the empty response, one empty block per matching method asked.
        """
        target_currency = rows.target_currency
        actual_to = rows.actual_to
        asset = rows.assets.get(asset_id)
        if asset is None:
            raise ValueError(f"Asset {asset_id} not found")

        scope_broker_ids = rows.scope_broker_ids
        if not scope_broker_ids:
            return self._empty_response(
                asset_id=asset_id,
                target_currency=target_currency,
                requested_analyses=normalized_analyses,
                broker_ids=[],
                selected_lot_ids=selected_lot_ids,
                requested_date_from=date_from,
                requested_date_to=actual_to,
                computed_date_from=None,
                computed_date_to=actual_to,
                status="COMPLETE",
                matching_methods=matching_methods,
                reward_allocation=reward_allocation,
            )

        transactions = rows.transactions.get(asset_id)
        if not transactions:
            return self._empty_response(
                asset_id=asset_id,
                target_currency=target_currency,
                requested_analyses=normalized_analyses,
                broker_ids=scope_broker_ids,
                selected_lot_ids=selected_lot_ids,
                requested_date_from=date_from,
                requested_date_to=actual_to,
                computed_date_from=None,
                computed_date_to=actual_to,
                status="COMPLETE",
                matching_methods=matching_methods,
                reward_allocation=reward_allocation,
            )

        # The window starts on the scope's first transaction, whatever its year (D-P4, L2): the histories are steps and
        # the prices and rates are read on the days that change something, so a row of 1850 or of year 1 costs its changes.
        computed_from = transactions[0].date
        split_ratios_by_tx_id = {tx.id: rows.split_ratios_by_tx_id[tx.id] for tx in transactions if tx.id in rows.split_ratios_by_tx_id}
        prices = rows.prices.get(asset_id, [])
        quote_base_quantity = normalize_quote_base_quantity(asset.quote_base_quantity)
        # The unified price resolver is the SINGLE valuation brain for this asset: fed the
        # asset-system price rows AND every observed trade (BUY/SELL; an ADJUSTMENT is never a price)
        # in native currency, it resolves each day to a real quote (exact or carried/LOCF) or, when
        # none exists, to the same-day / last-observed trade mark. Built before the FIFO engine, it
        # gives a lot opened by an ADJUSTMENT its reference price (CP-7b), and after the engine it
        # values the open lots and draws the chart price line, so lots-analysis shares one price
        # model with the portfolio engine.
        price_series = build_asset_price_series(
            price_rows=[(row.date, row.close, row.currency) for row in prices],
            transactions=transactions,
            split_linked_tx_ids=set(split_ratios_by_tx_id),
            asset_currency=asset.currency,
            quote_base_quantity=quote_base_quantity,
        )
        # J-10 (N76): a TRANSFER leg whose partner pairs back from a broker outside the scope is read the way the scope
        # sees it, for every reader below: the engine, the histories, the conversions and the average-cost lines. The
        # series above is not touched: an ADJUSTMENT is never an observation, and a TRANSFER only as the estimate of an asset
        # with nothing else yet (W-B94, price_marks._transfer_cost_estimates), read from the scope's own rows.
        partners = {partner_id: rows.partners[partner_id] for partner_id in partner_ids_to_load(transactions) if partner_id in rows.partners}
        boundary = read_transfers_at_scope_boundary(transactions, partners=partners, scope_broker_ids=scope_broker_ids, price_series=price_series, quote_base_quantity=quote_base_quantity)
        transactions = boundary.transactions
        # J-47: a transfer still in transit on actual_to has its arriving leg dated later. That leg goes to the engine
        # only, which replays up to actual_to (``replay_until``): the units stay in transit, as the Dashboard keeps them.
        late_partner_ids = partner_ids_to_load(transactions)
        late_legs = [leg for leg in rows.late_legs if leg.asset_id == asset_id and leg.id in late_partner_ids]
        income_transactions = rows.income_transactions.get(asset_id, [])
        # Project 79: a REWARD is income in kind as well as the lot it opens. It is already among the scope's rows (it
        # moves quantity): its income event comes from there, not from a second query. In the MERGED view (STK-3) its units
        # join the lots at no cost, so it books no income.
        rewards = [tx for tx in transactions if isinstance(tx, Transaction) and is_in_kind_income(tx)] if reward_allocation is RewardAllocation.OWN_LOT else []
        if rewards:
            income_transactions = sorted([*income_transactions, *rewards], key=lambda tx: (tx.date, tx.id or 0))
        cost_transactions = rows.cost_transactions.get(asset_id, [])

        def reference_price_lookup(resolved_asset_id: int, opened_at: date_type) -> ReferencePriceResolution | None:
            if resolved_asset_id != asset_id:
                return None
            mark = price_series.resolve(opened_at)
            if mark.is_missing:
                return None
            # ``exact`` only for a market quote of that day; a carried quote or a trade mark is a fallback.
            return ReferencePriceResolution(price=mark.unit_price, source="exact" if mark.source is MarkSource.MARKET else "fallback")

        # Resolve economic FX and build events BEFORE the engine run: the engine is target-value
        # aware (Option B), so it needs each event's pre-converted target amount and each trade's
        # target controvalue (FEE weights, §3.5). Eligibility (D-1 open quantity, broker-scoped,
        # transfer-aware) and matching are computed inside the engine from the replayed fragments.
        # Valuation FX is resolved after the runs (``LotsCalculation.replays``, then the rates).
        fx_resolver = FxRateResolver(target_currency)
        needs_income_alloc = _reads_economics(normalized_analyses)
        income_events_input: list[EconomicEvent] = []
        cost_events_input: list[EconomicEvent] = []
        engine_transactions: Sequence[Transaction | FifoInputTransaction] = transactions
        unconvertible_event_ids: set[int] = set()
        unconvertible_trade_ids: set[int] = set()
        if needs_income_alloc and (income_transactions or cost_transactions):
            for tx in income_transactions:
                income = income_value(tx, default_currency=asset.currency)
                fx_resolver.need(income.currency if income is not None else tx.currency or asset.currency, tx.date)
            for tx in cost_transactions:
                fx_resolver.need(tx.currency or asset.currency, tx.date)
            if cost_transactions:
                for tx in transactions:
                    if tx.type in (TransactionType.BUY, TransactionType.SELL):
                        fx_resolver.need(tx.currency or asset.currency, tx.date)
            await fx_resolver.load(self.db)
            # An event or a trade weight without a rate still reaches the engine, which places it; every
            # figure of the pools it touches is withheld below (``withheld_economics``).
            unconvertible_event_ids = unconvertible_ids([*income_transactions, *cost_transactions], fx_resolver, asset.currency)
            if income_transactions:
                income_events_input = build_income_economic_events(
                    income_transactions=income_transactions,
                    fx_resolver=fx_resolver,
                    asset_currency=asset.currency,
                    target_currency=target_currency,
                )
            if cost_transactions:
                cost_events_input = build_cost_economic_events(
                    cost_transactions=cost_transactions,
                    fx_resolver=fx_resolver,
                    asset_currency=asset.currency,
                    target_currency=target_currency,
                    parents=rows.linked_parents.get(asset_id, {}),
                )
                engine_transactions = build_engine_transactions(transactions, fx_resolver, asset.currency, target_currency)
                unconvertible_trade_ids = unconvertible_ids([tx for tx in transactions if tx.type in (TransactionType.BUY, TransactionType.SELL)], fx_resolver, asset.currency)

        # The average-cost lines come from the transactions, not from the replay (J-12): both are replay-free analyses,
        # so a FAILED replay still shows them and asking ``normalized_analyses`` is asking what the replay will show.
        average_cost_lines: dict[int | str, AverageCost] = {}
        if LotAnalysisType.BROKER_WAC_HISTORY in normalized_analyses or LotAnalysisType.CUMULATIVE_WAC_HISTORY in normalized_analyses:
            average_cost_lines = await self._compute_average_cost_lines(
                # STK-3: in the MERGED view a reward's units come at no cost, as the lots they join count them
                transactions=_rewards_at_no_cost(transactions) if reward_allocation is RewardAllocation.MERGED else transactions,
                split_ratios_by_tx_id=split_ratios_by_tx_id,
                asset_currency=asset.currency,
                target_currency=target_currency,
            )

        return LotsAnalysisInputs(
            asset_id=asset_id,
            asset=asset,
            date_from=date_from,
            selected_lot_ids=selected_lot_ids,
            normalized_analyses=normalized_analyses,
            target_currency=target_currency,
            actual_to=actual_to,
            scope_broker_ids=scope_broker_ids,
            computed_from=computed_from,
            transactions=transactions,
            boundary=boundary,
            late_legs=late_legs,
            split_ratios_by_tx_id=split_ratios_by_tx_id,
            broker_shorting=rows.broker_shorting,
            prices=prices,
            quote_base_quantity=quote_base_quantity,
            price_series=price_series,
            reference_price_lookup=reference_price_lookup,
            income_transactions=income_transactions,
            cost_transactions=cost_transactions,
            fx_resolver=fx_resolver,
            needs_income_alloc=needs_income_alloc,
            engine_transactions=engine_transactions,
            income_events_input=income_events_input,
            cost_events_input=cost_events_input,
            unconvertible_event_ids=unconvertible_event_ids,
            unconvertible_trade_ids=unconvertible_trade_ids,
            average_cost_lines=average_cost_lines,
            reward_allocation=reward_allocation,
            ownership_shares=rows.ownership_shares,
        )

    async def _load_assets(self, asset_ids: Sequence[int]) -> dict[int, Asset]:
        rows = (await self.db.execute(select(Asset).where(Asset.id.in_(asset_ids)))).scalars().all()
        return {asset.id: asset for asset in rows}

    async def _get_scope_broker_ids(self, user_id: int, broker_ids: list[int] | None) -> list[int]:
        stmt = select(BrokerUserAccess.broker_id).where(BrokerUserAccess.user_id == user_id)
        if broker_ids:
            stmt = stmt.where(BrokerUserAccess.broker_id.in_(broker_ids))
        rows = (await self.db.execute(stmt)).scalars().all()
        return sorted(set(rows))

    async def _get_ownership_shares(self, user_id: int, scope_broker_ids: Sequence[int]) -> dict[int, Decimal]:
        """The share ``user_id`` counts of each scope broker: an owner's own, any other role the whole broker (78 Q)."""
        stmt = select(BrokerUserAccess).where(BrokerUserAccess.user_id == user_id, BrokerUserAccess.broker_id.in_(list(scope_broker_ids)))
        return broker_shares((await self.db.execute(stmt)).scalars().all(), apply_ownership_share=True)

    async def _load_transactions(self, asset_ids: Sequence[int], scope_broker_ids: Sequence[int], date_to: date_type) -> dict[int, list[Transaction]]:
        stmt = select(Transaction).where(Transaction.asset_id.in_(asset_ids)).where(Transaction.broker_id.in_(scope_broker_ids)).where(Transaction.date <= date_to).where(Transaction.quantity.is_not(None)).where(Transaction.quantity != 0).order_by(Transaction.date, Transaction.id)
        return _by_asset((await self.db.execute(stmt)).scalars().all())

    async def _load_transfer_partners(self, partner_ids: Sequence[int]) -> dict[int, TransferPartner]:
        """The partners the scope's transfer legs name, for ``read_transfers_at_scope_boundary`` (J-10, N76).

        Only the pairing columns are loaded, never an amount or a cost: nothing of a broker outside the scope reaches the
        figures.
        """
        partners: dict[int, TransferPartner] = {}
        for ids in chunks(partner_ids, _IDS_PER_QUERY):
            stmt = select(Transaction.id, Transaction.broker_id, Transaction.asset_id, Transaction.type, Transaction.quantity, Transaction.related_transaction_id).where(Transaction.id.in_(ids))
            for row in (await self.db.execute(stmt)).all():
                partners[row.id] = TransferPartner(id=row.id, broker_id=row.broker_id, asset_id=row.asset_id, type=str(getattr(row.type, "value", row.type)), quantity=row.quantity, related_transaction_id=row.related_transaction_id)
        return partners

    async def _load_late_transfer_legs(self, partner_ids: Sequence[int], *, scope_broker_ids: Sequence[int], date_to: date_type) -> list[FifoInputTransaction]:
        """The partners of the scope's TRANSFER legs that sit in the scope but are dated after ``date_to`` (J-47), by id.

        A transfer still in transit on ``date_to`` has its arriving leg dated later, so ``_load_transactions`` cut it
        and the engine could not pair the departure. The engine alone gets these legs, as detached copies, and replays
        up to ``date_to``: the arrival is not applied. No other reader of the analysis sees them, so no history, WAC
        line or rate reaches past ``date_to``. A partner outside the scope is read at its edge instead (J-10).
        """
        legs: list[FifoInputTransaction] = []
        for ids in chunks(partner_ids, _IDS_PER_QUERY):
            stmt = (
                select(Transaction)
                .where(Transaction.id.in_(ids))
                .where(Transaction.broker_id.in_(scope_broker_ids))
                .where(Transaction.type == TransactionType.TRANSFER)
                .where(Transaction.date > date_to)
                .where(Transaction.quantity.is_not(None))
                .where(Transaction.quantity != 0)
                .order_by(Transaction.id)
            )
            legs.extend(FifoInputTransaction.from_transaction(row) for row in (await self.db.execute(stmt)).scalars().all())
        return legs

    async def _load_income_transactions(self, asset_ids: Sequence[int], scope_broker_ids: Sequence[int], date_to: date_type) -> dict[int, list[Transaction]]:
        """Load asset-linked DIVIDEND/INTEREST cash transactions for pro-rata lot allocation.

        These are cash-only events (no quantity) so they never enter the FIFO engine load;
        they are attributed to open LONG lots as of ``transaction.date - 1`` (D-1 semantics), scoped
        to the paying broker and transfer-aware, by the engine economic stage (see
        ``FifoLotEngine._allocate_income_pools`` and ``build_income_economic_events``).
        Income without ``asset_id`` is intentionally excluded here — it is handled broker-level
        by the Portfolio Engine ("Altri effetti del periodo").
        """
        stmt = (
            select(Transaction)
            .where(Transaction.asset_id.in_(asset_ids))
            .where(Transaction.broker_id.in_(scope_broker_ids))
            .where(Transaction.date <= date_to)
            .where(Transaction.type.in_([TransactionType.DIVIDEND, TransactionType.INTEREST]))
            .where(Transaction.amount != 0)
            .order_by(Transaction.date, Transaction.id)
        )
        return _by_asset((await self.db.execute(stmt)).scalars().all())

    async def _load_cost_transactions(self, asset_ids: Sequence[int], scope_broker_ids: Sequence[int], date_to: date_type) -> dict[int, list[Transaction]]:
        """Load asset-linked FEE/TAX cash transactions for deterministic cost allocation.

        Like income these are cash-only events (no quantity) and never enter the FIFO quantitative
        load; they are pooled and matched to trades/income/holdings by the engine economic stage
        (see ``FifoLotEngine._allocate_cost_pools`` and ``build_cost_economic_events``). FEE/TAX
        without ``asset_id`` are intentionally excluded — those are broker-level costs handled by the
        Portfolio Engine, not attributable to a specific lot.
        """
        stmt = (
            select(Transaction)
            .where(Transaction.asset_id.in_(asset_ids))
            .where(Transaction.broker_id.in_(scope_broker_ids))
            .where(Transaction.date <= date_to)
            .where(Transaction.type.in_([TransactionType.FEE, TransactionType.TAX]))
            .where(Transaction.amount != 0)
            .order_by(Transaction.date, Transaction.id)
        )
        return _by_asset((await self.db.execute(stmt)).scalars().all())

    async def _load_linked_parents(self, cost_transactions: Mapping[int, Sequence[Transaction]], *, scope_broker_ids: Sequence[int]) -> dict[int, dict[int, LinkedParent]]:
        """Project 66 (M1b, M2b): the facts (date, type, broker) of the parents each asset's charges are linked to, with no
        date and no amount filter: the engine needs them for a parent after the end of the analysis (M1b) and for an income
        of amount 0, which ``_load_income_transactions`` leaves out (M2b). Kept to the charge's own asset and the scope; a
        parent outside them has no facts, so its charge takes the ladder."""
        parent_ids = {tx.parent_transaction_id for rows in cost_transactions.values() for tx in rows if tx.parent_transaction_id is not None}
        parents: dict[int, dict[int, LinkedParent]] = {}
        for ids in chunks(sorted(parent_ids), _IDS_PER_QUERY):
            stmt = select(Transaction.id, Transaction.asset_id, Transaction.date, Transaction.type, Transaction.broker_id).where(Transaction.id.in_(ids)).where(Transaction.broker_id.in_(scope_broker_ids))
            for row in (await self.db.execute(stmt)).all():
                parents.setdefault(row.asset_id, {})[row.id] = LinkedParent(date=row.date, type=str(getattr(row.type, "value", row.type)), broker_id=row.broker_id)
        return parents

    async def _load_split_ratios(self, transactions: Sequence[Transaction]) -> dict[int, Decimal]:
        return {link.transaction_id: link.ratio for link in await load_split_links(self.db, transactions)}

    async def _load_broker_shorting(self, scope_broker_ids: Sequence[int]) -> dict[int, bool]:
        stmt = select(Broker.id, Broker.allow_asset_shorting).where(Broker.id.in_(scope_broker_ids))
        rows = (await self.db.execute(stmt)).all()
        return dict(rows)

    async def _load_prices(self, first_days: Mapping[int, date_type], *, date_to: date_type) -> dict[int, list[LotPriceRow]]:
        """The closes of each asset from its first day (``first_days``) to ``date_to``, with the last one before that day."""
        conditions = []
        for asset_id, first_day in first_days.items():
            previous = select(func.max(PriceHistory.date)).where(PriceHistory.asset_id == asset_id, PriceHistory.date < first_day, PriceHistory.close.is_not(None)).scalar_subquery()
            conditions.append(and_(PriceHistory.asset_id == asset_id, PriceHistory.date >= func.coalesce(previous, first_day)))
        prices: dict[int, list[LotPriceRow]] = {}
        for chunk in chunks(conditions):
            stmt = select(PriceHistory.asset_id, PriceHistory.date, PriceHistory.close, PriceHistory.currency).where(or_(*chunk)).where(PriceHistory.date <= date_to).where(PriceHistory.close.is_not(None)).order_by(PriceHistory.asset_id, PriceHistory.date)
            for row in (await self.db.execute(stmt)).all():
                prices.setdefault(row.asset_id, []).append(LotPriceRow(date=row.date, close=row.close, currency=row.currency))
        return prices

    def _empty_response(
        self,
        *,
        asset_id: int,
        target_currency: str,
        requested_analyses: list[LotAnalysisType],
        broker_ids: list[int],
        selected_lot_ids: list[int] | None,
        requested_date_from: date_type | None,
        requested_date_to: date_type | None,
        computed_date_from: date_type | None,
        computed_date_to: date_type | None,
        status: LotAnalysisStatus,
        matching_methods: Sequence[LotMatchingMethod] = (LotMatchingMethod.FIFO,),
        reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT,
    ) -> LotsAnalysisMethodsResponse:
        return LotsAnalysisMethodsResponse(
            asset_id=asset_id,
            target_currency=target_currency,
            calculation_metadata=LotsAnalysisMetadata(
                broker_ids=broker_ids,
                selected_lot_ids=selected_lot_ids,
                requested_analyses=requested_analyses,
                matching_methods=list(matching_methods),
                reward_allocation=reward_allocation,
                requested_date_from=requested_date_from,
                requested_date_to=requested_date_to,
                computed_date_from=computed_date_from,
                computed_date_to=computed_date_to,
            ),
            methods={method: LotsMethodAnalysis(calculation_status=status, data_quality=DataQualityReport(issues=[])) for method in matching_methods},
        )

    async def _compute_average_cost_lines(
        self,
        *,
        transactions: Sequence[Transaction | FifoInputTransaction],
        split_ratios_by_tx_id: dict[int, Decimal],
        asset_currency: str,
        target_currency: str,
    ) -> dict[int | str, AverageCost]:
        """Average cost per broker and for all the brokers together, in target currency.

        One financial_math.average_cost call: each acquisition converted at its own date,
        missing conversions reported instead of falling back to the unconverted cost.
        ``transactions`` arrive ordered by (date, id), the replay order of the pools.
        """
        movements_by_broker: dict[int, list] = defaultdict(list)
        all_movements: list = []
        for tx in transactions:
            movement = cost_movement_from_transaction(tx, asset_currency=asset_currency, split_linked=tx.id in split_ratios_by_tx_id)
            if movement is None:
                continue
            movements_by_broker[tx.broker_id].append(movement)
            all_movements.append(movement)
        positions = [CostPosition(key=broker_id, asset_currency=asset_currency, movements=tuple(movements)) for broker_id, movements in movements_by_broker.items()]
        positions.append(CostPosition(key=ALL_BROKERS, asset_currency=asset_currency, movements=tuple(all_movements)))
        return await compute_average_costs(self.db, positions, report_currency=target_currency, asset_leg=False)
