"""Portfolio calculation engine: loads the data of a scope, runs the classifier and the daily-state builder, and caches the result."""

from __future__ import annotations

import asyncio
import contextvars
import hashlib
import json
import threading
from collections import defaultdict
from collections.abc import Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import date as date_type
from decimal import Decimal
from typing import Optional

import structlog
from sqlalchemy import and_, func, or_, select

from backend.app.db.models import Asset, BrokerUserAccess, FxConversionRoute, FxRate, PriceHistory, Transaction, TransactionType
from backend.app.schemas.common import DateRangeModel
from backend.app.services.accounts.settings_service import get_effective_base_currency
from backend.app.services.assets.profile.store import read_steps, rows_fingerprint
from backend.app.services.financial_math.average_cost import (
    compute_average_costs,
)
from backend.app.services.financial_math.fx_rates import AskedDayRates
from backend.app.services.financial_math.native_cash import broker_shares as counted_broker_shares
from backend.app.services.financial_math.native_cash import cash_movement_from_transaction, compute_native_cash, in_kind_income_movement
from backend.app.services.financial_math.portfolio.allocation_parts import GEOGRAPHY_VOICE, SECTOR_VOICE, AssetClassification, ClassificationStep
from backend.app.services.financial_math.portfolio.classifier import ScopeAwareTransactionClassifier
from backend.app.services.financial_math.portfolio.daily_state import DailyStateBuilder
from backend.app.services.financial_math.portfolio.derived_views import build_cost_positions
from backend.app.services.financial_math.portfolio.models import ClassifiedTransaction, DailyStates, InTransitInterval, InvalidSplitEvent, PortfolioCalculationResult, SplitHistory, SplitRecord
from backend.app.services.financial_math.price_marks import AssetPriceSeries, build_asset_price_series
from backend.app.services.financial_math.splits import is_valid_split_ratio, load_split_links
from backend.app.services.fx.conversion import unit_rate_steps
from backend.app.utils.datetime_utils import day_before, latest_range_end
from backend.app.utils.runtime.cache import get_ttl_cache
from backend.app.utils.sql_chunks import chunks

logger = structlog.get_logger(__name__)


#: The profile voices the engine reads (plan 68, D2): an asset's countries and sectors.
CLASSIFICATION_VOICES = (GEOGRAPHY_VOICE, SECTOR_VOICE)

# Portfolio engine blob cache: stores PortfolioCalculationResult keyed by (user, brokers, currency, fingerprints).
# Few and not for long (EX-P4, release 1.5): one result weighs about 24 MB for ten assets over five years, and each period
# asked leaves its own; 30 of them for a day kept a small machine's memory full. A view that is gone costs about a second.
# A full cache tends to keep the old results and drop the one just stored, which then stays from its second build on.
_portfolio_blob_cache = get_ttl_cache("portfolio_blob", maxsize=10, ttl=2 * 3600)

# J-45 (R13-SEC7-1b): the daily replay is pure CPU and long on a wide range, so it runs here, off the event loop, and
# never in the default executor the asyncio.to_thread callers share. Two workers bound how many replays run at once;
# the GIL still serializes them, but the loop keeps answering other requests in between. Created on first use and shut
# down by the app's shutdown (MF-J45a), so a later start (a test app, a restart in the same process) makes a new one.
_ENGINE_EXECUTOR: ThreadPoolExecutor | None = None
_ENGINE_EXECUTOR_LOCK = threading.Lock()


def _engine_executor() -> ThreadPoolExecutor:
    """The engine's executor, created on first use (after a shutdown, a new one)."""
    global _ENGINE_EXECUTOR
    with _ENGINE_EXECUTOR_LOCK:
        if _ENGINE_EXECUTOR is None:
            _ENGINE_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="portfolio-engine")
        return _ENGINE_EXECUTOR


def shutdown_engine_executor() -> None:
    """The ``portfolio-engine`` shutdown step (MF-J45a): a replay still queued is cancelled, nothing new is accepted.

    A replay already running cannot be stopped (a thread cannot be cancelled): it ends in its thread, and its result is
    dropped with its request. Never waits; the shutdown budget (``shutdown_budget.py``) still bounds the process.
    """
    global _ENGINE_EXECUTOR
    with _ENGINE_EXECUTOR_LOCK:
        executor, _ENGINE_EXECUTOR = _ENGINE_EXECUTOR, None
    if executor is not None:
        executor.shutdown(wait=False, cancel_futures=True)


class _LeaderGone(Exception):
    """The build a request was waiting for was cancelled with its request: the waiting request builds for itself
    (MF-J45b). A build that fails hands its own error to every request waiting on it instead (MF-J45d)."""


#: MF-J45b: the builds in flight in this process, by blob key and range. An identical request waits for the one running
#: instead of rebuilding; each entry is settled, then removed, when its build ends however it ends (``calculate``).
_IN_FLIGHT: dict[tuple, asyncio.Future] = {}


# =============================================================================
# PORTFOLIO CALCULATION ENGINE — Async orchestrator
# =============================================================================


def compute_tx_fingerprint(transactions: list[Transaction]) -> str:
    """Compute a hash fingerprint over transaction IDs and updated_at timestamps.

    Any transaction insert, update, or delete changes this fingerprint,
    automatically invalidating cached portfolio results.
    """
    h = hashlib.md5(usedforsecurity=False)
    for tx in transactions:
        h.update(f"{tx.id}:{tx.updated_at.isoformat()}".encode())
    return h.hexdigest()


async def compute_portfolio_fx_cache_identity(
    db,
    scope_broker_ids: set[int],
    target_currency: str,
    date_to: date_type,
) -> str:
    """Fingerprint all FX data/config that can affect a portfolio scope.

    This is the shared identity contract for both portfolio cache layers.
    Dependencies are limited to cash and cost-basis currencies present in
    scoped transactions, held assets, and their price history, paired with the
    target currency.
    """
    if not scope_broker_ids:
        return "no_fx"

    tx_rows = (
        await db.execute(
            select(
                Transaction.currency,
                Transaction.cost_basis_currency,
                Transaction.asset_id,
                Transaction.quantity,
            ).where(Transaction.broker_id.in_(scope_broker_ids))
        )
    ).all()
    source_currencies = {currency for cash_currency, cost_basis_currency, _, _ in tx_rows for currency in (cash_currency, cost_basis_currency) if currency}
    held_asset_ids = {asset_id for _, _, asset_id, quantity in tx_rows if asset_id is not None and quantity and quantity != 0}

    if held_asset_ids:
        asset_currency_rows = (await db.execute(select(Asset.currency).where(Asset.id.in_(held_asset_ids)).distinct())).scalars()
        source_currencies.update(currency for currency in asset_currency_rows if currency)

        price_currency_rows = (await db.execute(select(PriceHistory.currency).where(PriceHistory.asset_id.in_(held_asset_ids)).where(PriceHistory.date <= date_to).distinct())).scalars()
        source_currencies.update(currency for currency in price_currency_rows if currency)

    normalized_target = target_currency.strip().upper()
    pairs = sorted({tuple(sorted((currency.strip().upper(), normalized_target))) for currency in source_currencies if currency.strip().upper() != normalized_target})
    if not pairs:
        return "no_fx"

    pair_conditions = [and_(FxRate.base == base, FxRate.quote == quote) for base, quote in pairs]
    rate_rows = (await db.execute(select(FxRate).where(or_(*pair_conditions)).where(FxRate.date <= date_to).order_by(FxRate.base, FxRate.quote, FxRate.date, FxRate.id))).scalars()

    route_conditions = [and_(FxConversionRoute.base == base, FxConversionRoute.quote == quote) for base, quote in pairs]
    route_rows = (await db.execute(select(FxConversionRoute).where(or_(*route_conditions)).order_by(FxConversionRoute.base, FxConversionRoute.quote, FxConversionRoute.priority, FxConversionRoute.id))).scalars()

    payload = {
        "pairs": pairs,
        "rates": [
            (
                rate.base,
                rate.quote,
                rate.date.isoformat(),
                str(rate.rate),
                rate.source,
                rate.fetched_at.isoformat(),
            )
            for rate in rate_rows
        ],
        "routes": [
            (
                route.base,
                route.quote,
                route.priority,
                route.parsed_steps,
                route.updated_at.isoformat(),
            )
            for route in route_rows
        ],
    }
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode()).hexdigest()


class PortfolioCalculationEngine:
    """Async orchestrator that loads data from DB and runs the calculation pipeline.

    Usage:
        engine = PortfolioCalculationEngine(db_session)
        result = await engine.calculate(user_id, broker_ids, date_from, date_to, currency)
        views = DerivedViewsBuilder(result.daily_states, result.target_currency)
    """

    def __init__(self, db) -> None:
        """Initialize with an async DB session."""
        self.db = db

    async def calculate(  # noqa: C901 — TODO(P2-refactor): long pipeline orchestrator; extract stage helpers
        self,
        user_id: int,
        broker_ids: list[int] | None = None,
        date_from: date_type | None = None,
        date_to: date_type | None = None,
        target_currency: str | None = None,
        include_candles: bool = False,
        include_acquisition_funding: bool = False,
        period_start: date_type | None = None,
        include_positions: bool = False,
        apply_ownership_share: bool = True,
    ) -> PortfolioCalculationResult:
        """Run the full portfolio calculation pipeline.

        The cost of every position comes from one compute_average_costs call for the whole
        scope (financial_math.average_cost) — historical cost in the target currency, each
        acquisition converted at its own date — that the daily replay then follows.

        ``include_candles`` (G1b, default False) additionally resolves each held asset's
        daily OHLC and composes the synthetic total-P&L candle (plan §4.3) — kept opt-in
        per plan §4.1 so ordinary report generation never pays for it.

        ``include_acquisition_funding`` (batch 2, default False) additionally surfaces
        the engine's existing per-BUY K/R-pool draw as a daily new-vs-reinvested output
        (see AcquisitionFundingContribution) — kept opt-in for consistency, though the
        extra cost is negligible (pure bookkeeping capture, no new data resolution).

        ``include_positions`` (#48, default False) adds ``position_frames``: each held position's values from
        ``date_from`` on, one frame per stretch in which none of them changes (``PositionFrame``). Part of the blob-cache
        key, like the two flags above.

        ``period_start`` (MF-A) names the day whose end ``position_states_start`` is taken at — the start of the
        caller's period while the states run from ``date_from`` (t=0 for the Dashboard). Without it the snapshot is
        ``date_from``'s. It is part of the blob-cache key, so a cached run never answers with another day's
        snapshot.

        ``apply_ownership_share`` (MF6-3, D4, default True) scales each broker by the share the user counts
        (``native_cash.effective_share``); False counts every broker whole, as an editor sees it (the broker page). Part
        of the blob-cache key; the shares used are in the result (``broker_shares``).
        """
        # ── 1. Resolve target currency ──
        if target_currency is None:
            target_currency = await get_effective_base_currency(self.db, user_id)

        # ── 2. Resolve scope ──
        all_access_stmt = select(BrokerUserAccess).where(BrokerUserAccess.user_id == user_id)
        all_access_result = await self.db.execute(all_access_stmt)
        all_accesses = list(all_access_result.scalars().all())

        # S = scope (filtered subset for portfolio aggregation)
        if broker_ids:
            accesses = [a for a in all_accesses if a.broker_id in set(broker_ids)]
        else:
            accesses = all_accesses

        if not accesses:
            return PortfolioCalculationResult(
                daily_states=DailyStates(),
                scope_broker_ids=[],
                target_currency=target_currency,
                date_from=date_from or date_type.today(),
                date_to=date_to or date_type.today(),
            )

        scope_broker_ids = {a.broker_id for a in accesses}
        # F2 — ownership scaling: an OWNER's share scales the broker's contribution
        # (0% is valid and contributes nothing). EDITOR/VIEWER rows always carry
        # share 0 by schema rule but must still see full data → scale 1 for them.
        # MF6-3: without the ownership share (the broker page) every broker counts whole.
        broker_shares = counted_broker_shares(accesses, apply_ownership_share=apply_ownership_share)

        # ── 3. Load ALL transactions for scope brokers ──
        tx_stmt = select(Transaction).where(Transaction.broker_id.in_(scope_broker_ids)).order_by(Transaction.date, Transaction.id)
        tx_result = await self.db.execute(tx_stmt)
        all_txs = list(tx_result.scalars().all())

        if not all_txs:
            return PortfolioCalculationResult(
                daily_states=DailyStates(),
                scope_broker_ids=list(scope_broker_ids),
                target_currency=target_currency,
                date_from=date_from or date_type.today(),
                date_to=date_to or date_type.today(),
                broker_shares=broker_shares,
            )

        # ── 3b. Load ADJUSTMENT rows linked to unique SPLIT AssetEvents ──
        # A split rescales the average-cost pool instead of adding or reducing it: it
        # redistributes existing cost over a new quantity, it never adds/removes cost.
        # MF-D4: a stored ratio the layer cannot use counts as missing — the linked rows stay the rescale, no ratio
        # restates the trade prices before it, and the event is reported — never an exception (the report answered 500).
        split_linked_tx_ids: set[int] = set()
        split_records_by_event_id: dict[int, SplitRecord] = {}
        invalid_split_events: dict[int, InvalidSplitEvent] = {}
        for link in await load_split_links(self.db, all_txs):
            split_linked_tx_ids.add(link.transaction_id)
            if not is_valid_split_ratio(link.ratio):
                invalid_split_events.setdefault(link.event_id, InvalidSplitEvent(event_id=link.event_id, asset_id=link.event_asset_id, date=link.event_date))
                continue
            split_records_by_event_id[link.event_id] = SplitRecord(event_id=link.event_id, asset_id=link.event_asset_id, date=link.event_date, ratio=link.ratio)

        split_history_lists: dict[int, list[SplitRecord]] = defaultdict(list)
        for split in split_records_by_event_id.values():
            split_history_lists[split.asset_id].append(split)
        split_history: dict[int, SplitHistory] = {asset_id: tuple(sorted(history, key=lambda record: (record.date, record.event_id))) for asset_id, history in split_history_lists.items()}

        # ── 4. Classify transactions ──
        classifier = ScopeAwareTransactionClassifier(scope_broker_ids, all_txs, broker_shares)
        needed_ids = classifier.get_needed_paired_ids()

        external_paired: dict[int, Transaction] = {}
        if needed_ids:
            ext_stmt = select(Transaction).where(Transaction.id.in_(needed_ids))
            ext_result = await self.db.execute(ext_stmt)
            external_paired = {tx.id: tx for tx in ext_result.scalars().all()}

        classification = classifier.classify(external_paired)
        # L10: the first day each asset moves, in the scope or on the outside leg of a transfer: its prices load from there
        first_movements: dict[int, date_type] = {}
        for tx in (*all_txs, *external_paired.values()):
            if tx.asset_id is not None and (tx.asset_id not in first_movements or tx.date < first_movements[tx.asset_id]):
                first_movements[tx.asset_id] = tx.date

        # ── 5. Determine date range ──
        # R13-SEC7-1: the replay walks every day of the range, so neither end runs free. It starts no earlier than the
        # first transaction (before it there is nothing to replay, and a period starting earlier already starts empty)
        # and ends no later than latest_range_end(), tomorrow. A range that ends before the first transaction has no day.
        # D-P4 (MF-PAV-L1): no date floor — a row dated before 1900, even in year 1, starts the states on its own day; the
        # cost follows the segments (the days something changes), not the calendar days.
        first_tx_date = min(tx.date for tx in all_txs)
        actual_from = max(date_from, first_tx_date) if date_from else first_tx_date
        actual_to = min(date_to or date_type.today(), latest_range_end())
        if actual_from > actual_to:
            return PortfolioCalculationResult(
                daily_states=DailyStates(),
                scope_broker_ids=list(scope_broker_ids),
                target_currency=target_currency,
                date_from=actual_to,
                date_to=actual_to,
                broker_shares=broker_shares,
            )

        # ── 5b. Blob cache check (range-aware) ──
        # The outside leg of a transfer too: its date and its cost basis (the basis of units sent without being held) are read
        # here, and an edit of it touches no row of the scope
        tx_fingerprint = compute_tx_fingerprint([*all_txs, *(external_paired[tx_id] for tx_id in sorted(external_paired))])
        held_asset_ids = {tx.asset_id for tx in all_txs if tx.asset_id and tx.quantity and tx.quantity != 0}
        price_fingerprint = await self._compute_price_fingerprint(held_asset_ids, actual_to)
        fx_fingerprint = await compute_portfolio_fx_cache_identity(
            self.db,
            scope_broker_ids,
            target_currency,
            actual_to,
        )
        # Split events influence valuation without necessarily changing scope
        # Transaction.updated_at values.
        split_fingerprint = (
            tuple(sorted(split_linked_tx_ids)),
            tuple(sorted((record.event_id, record.asset_id, record.date.isoformat(), str(record.ratio)) for record in split_records_by_event_id.values())),
        )
        # The held assets' countries and sectors (plan 68, D2): a read of an enricher, a hand edit or a «Dimentica» moves
        # the allocation without moving any other fingerprint
        classification_fingerprint = await rows_fingerprint(self.db, held_asset_ids, CLASSIFICATION_VOICES)
        # The held assets' types (lane 80, B1a-0): the result splits each day by type (by_type), and an edit of a type
        # moves no other fingerprint, so the run kept the old type for the cache's lifetime
        asset_type_fingerprint: tuple = ()
        if held_asset_ids:
            asset_type_rows = await self.db.execute(select(Asset.id, Asset.asset_type).where(Asset.id.in_(held_asset_ids)).order_by(Asset.id))
            asset_type_fingerprint = tuple((asset_id, getattr(asset_type, "value", asset_type)) for asset_id, asset_type in asset_type_rows.all())

        # Blob key: independent of date range (blob stores its own range).
        # The access fingerprint (role + share per broker) MUST be part of the
        # key: editing a share or a role changes every scaled number, and the
        # tx/price fingerprints don't move (F2 follow-up: users changed their
        # ownership % and kept seeing the old values for the cache's lifetime).
        access_fingerprint = tuple(sorted((a.broker_id, getattr(a.role, "value", a.role), str(a.share_percentage)) for a in accesses))
        blob_key = (
            user_id,
            tuple(sorted(scope_broker_ids)),
            access_fingerprint,
            target_currency,
            tx_fingerprint,
            price_fingerprint,
            fx_fingerprint,
            split_fingerprint,
            classification_fingerprint,
            asset_type_fingerprint,
            include_candles,
            include_acquisition_funding,
            # #48: the position frames are in the result only when asked
            include_positions,
            # The day of position_states_start: the named period start, else the requested start (the first replayed
            # day); a run from t=0 never answers for a later date_from with its own first day's snapshot.
            period_start or date_from,
            # MF6-3: the whole brokers (the broker page) or the user's shares
            apply_ownership_share,
        )

        cached_blob, blob_hit = _portfolio_blob_cache.get(blob_key)
        if blob_hit and cached_blob is not None:
            blob_from = cached_blob.date_from
            blob_to = cached_blob.date_to
            # Check if requested range exactly matches the blob's range.
            # NOTE: must be an EXACT match on blob_to, not a superset check
            # (blob_to >= actual_to). The blob's daily_states/position_states_end/
            # end_state are not trimmed to actual_to before being returned, so a
            # "wider" cached blob would leak days beyond the requested date_to
            # into every downstream consumer (get_history, get_summary, ...).
            if blob_from <= actual_from and blob_to == actual_to:
                logger.debug("Portfolio blob cache hit (exact match)", user_id=user_id)
                return cached_blob
            # A blob that ends earlier is not resumed (EngineEndState is kept for that): the range is recomputed.
            logger.debug("Portfolio blob cache miss (range mismatch)", user_id=user_id, blob_range=f"{blob_from}..{blob_to}", requested=f"{actual_from}..{actual_to}")

        # MF-J45b: one build per key and range at a time in this process. An identical request that arrives while one
        # runs waits for it and gets the same result (the object the cache holds, read-only like a cache hit), instead
        # of paying the reads and an executor worker again. If that build fails, every request waiting on it fails at once
        # with the same error (MF-J45d: the same data fails the same way, and retrying it one request after another made
        # the k-th wait k builds); if it is cancelled with its request, a waiting request builds for itself (the first one
        # to resume leads the others). None ever waits on a build nobody will finish.
        flight_key = (blob_key, actual_from, actual_to)
        loop = asyncio.get_running_loop()
        while (flight := _IN_FLIGHT.get(flight_key)) is not None and flight.get_loop() is loop:
            try:
                return await asyncio.shield(flight)
            except _LeaderGone:
                logger.debug("Portfolio build awaited was cancelled; building", user_id=user_id)
        flight = loop.create_future()
        _IN_FLIGHT[flight_key] = flight
        try:
            result = await self._compute_uncached(
                user_id=user_id,
                blob_key=blob_key,
                held_asset_ids=held_asset_ids,
                actual_from=actual_from,
                actual_to=actual_to,
                target_currency=target_currency,
                include_candles=include_candles,
                include_acquisition_funding=include_acquisition_funding,
                include_positions=include_positions,
                period_start=period_start,
                broker_shares=broker_shares,
                classification=classification,
                split_linked_tx_ids=split_linked_tx_ids,
                split_history=split_history,
                all_txs=all_txs,
                invalid_split_events=invalid_split_events,
                first_movements=first_movements,
            )
        except Exception as error:
            # MF-J45d: the waiting requests get the build's own error, at once
            flight.set_exception(error)
            flight.exception()  # retrieved: no «never retrieved» warning when nobody was waiting
            raise
        else:
            flight.set_result(result)
            return result
        finally:
            # Settled before the key goes: a waiting request never sees an orphaned build. Still pending here only when
            # the build was cancelled (a BaseException): the waiting requests build for themselves
            if not flight.done():
                flight.set_exception(_LeaderGone())
                flight.exception()  # retrieved: no «never retrieved» warning when nobody was waiting
            if _IN_FLIGHT.get(flight_key) is flight:
                del _IN_FLIGHT[flight_key]

    async def _load_asset_classifications(self, asset_ids: Iterable[int], date_from: date_type, date_to: date_type) -> dict[int, AssetClassification | None]:
        """Each asset's countries and sectors from its profile, as steps from ``date_from`` to ``date_to`` (plan 68, D2).

        The first value is carried back to ``date_from`` (plan I18: «for a date we do not have, the oldest we have»); a
        voice emptied on purpose is a step with no weights. An asset with no row of either voice maps to ``None``: its
        value is unknown in both dimensions.
        """
        ids = sorted(set(asset_ids))
        if not ids:
            return {}
        steps = await read_steps(self.db, ids, DateRangeModel(start=date_from, end=date_to), CLASSIFICATION_VOICES, carry_back=True)
        loaded: dict[int, AssetClassification | None] = dict.fromkeys(ids)
        for asset_id, voices in steps.items():
            loaded[asset_id] = {voice: [ClassificationStep(date=step.date, through=step.through, weights=None if step.value is None else {key: Decimal(weight).normalize() for key, weight in step.value.items()}) for step in voice_steps] for voice, voice_steps in voices.items()}
        return loaded

    async def _compute_uncached(  # noqa: C901 — steps 6–12 of calculate, moved unchanged (MF-J45b)
        self,
        *,
        user_id: int,
        blob_key: tuple,
        held_asset_ids: set[int],
        actual_from: date_type,
        actual_to: date_type,
        target_currency: str,
        include_candles: bool,
        include_acquisition_funding: bool,
        include_positions: bool,
        period_start: date_type | None,
        broker_shares: dict[int, Decimal],
        classification,
        split_linked_tx_ids: set[int],
        split_history: dict[int, SplitHistory],
        all_txs: list[Transaction],
        invalid_split_events: dict[int, InvalidSplitEvent],
        first_movements: Mapping[int, date_type],
    ) -> PortfolioCalculationResult:
        """Steps 6–12 of :meth:`calculate` on a cache miss: preload, replay, store in the blob cache (MF-J45b moved them here,
        unchanged, so ``calculate`` can let one build serve identical concurrent requests)."""
        # ── 6. Preload prices (bulk) ──
        price_map, ohlc_map = await self._load_price_rows({asset_id: first_movements[asset_id] for asset_id in held_asset_ids}, actual_to, include_candles=include_candles)

        # ── 7. Preload quote_base_quantity ──
        quote_base_map: dict[int, int | None] = {}
        assets_list: list = []
        if held_asset_ids:
            asset_stmt = select(Asset).where(Asset.id.in_(held_asset_ids))
            asset_result = await self.db.execute(asset_stmt)
            assets_list = list(asset_result.scalars().all())
            for a in assets_list:
                quote_base_map[a.id] = a.quote_base_quantity

        # ── 8. Build asset_currencies map ──
        asset_currencies: dict[int, str] = {}
        for a in assets_list:
            asset_currencies[a.id] = a.currency or target_currency

        # ── 9. Preload asset types, and countries and sectors from the profile, per day (plan 68, D2) ──
        asset_types: dict[int, str] = {a.id: a.asset_type.value if a.asset_type else "Unknown" for a in assets_list}
        asset_classifications = await self._load_asset_classifications([a.id for a in assets_list], actual_from, actual_to)

        # ── 10. Preload FX rates ──
        fx_rate_map = await self._preload_fx_rates(
            classification.classified,
            classification.in_transit_intervals,
            classification.external_cash_flows,
            price_map,
            asset_currencies,
            target_currency,
            actual_from,
            actual_to,
        )

        # ── 10a. Average cost of every position: historical cost in target currency (and in the
        # asset currency, for the unrealized split), each acquisition converted at its own date ──
        average_costs = await compute_average_costs(
            self.db,
            build_cost_positions(classification.classified, asset_currencies, target_currency, split_linked_tx_ids, date_to=actual_to),
            report_currency=target_currency,
        )

        # ── 10b. Unified price-resolver series per held asset — the single valuation brain ──
        # Each held asset gets one AssetPriceSeries fed with both asset-system quotes and observed
        # trades, in the asset's *native* currency — DailyStateBuilder converts each mark to the
        # reporting currency at the valuation date. It values MARKET_PRICE (real quote, exact/carried)
        # and LAST_TRADE_PRICE (trade-derived) from one source.
        mark_series: dict[int, AssetPriceSeries] | None = None
        if held_asset_ids:
            txs_by_asset: dict[int, list[Transaction]] = defaultdict(list)
            for tx in all_txs:
                if tx.asset_id:
                    txs_by_asset[tx.asset_id].append(tx)
            mark_series = {}
            for aid in held_asset_ids:
                series = build_asset_price_series(
                    price_rows=price_map.get(aid, []),
                    transactions=txs_by_asset.get(aid, []),
                    split_linked_tx_ids=split_linked_tx_ids,
                    asset_currency=asset_currencies.get(aid, target_currency),
                    quote_base_quantity=quote_base_map.get(aid) or 1,
                    ohlc_by_date=ohlc_map.get(aid),
                )
                if series.has_observations:
                    mark_series[aid] = series

        # ── 10c. Native cash of every broker: balances in their own currencies, valued at each
        # day's rate, and the period flows; each movement at its broker's share. Income in kind (REWARD) joins the
        # flows only: it moves no cash ──
        in_range = [ctxn for ctxn in classification.classified if ctxn.tx.date <= actual_to]
        native_cash = await compute_native_cash(
            self.db,
            [movement for movement in (cash_movement_from_transaction(ctxn.tx, share=ctxn.share) for ctxn in in_range) if movement is not None],
            report_currency=target_currency,
            rates_until=actual_to,
            in_kind_income=[movement for movement in (in_kind_income_movement(ctxn.tx, share=ctxn.share) for ctxn in in_range) if movement is not None],
        )

        # ── 11. Build daily states ──
        builder = DailyStateBuilder(
            classified_txs=classification.classified,
            in_transit_intervals=classification.in_transit_intervals,
            external_cash_flows=classification.external_cash_flows,
            price_map=price_map,
            quote_base_map=quote_base_map,
            fx_rate_map=fx_rate_map,
            asset_classifications=asset_classifications,
            asset_types=asset_types,
            asset_currencies=asset_currencies,
            average_costs=average_costs,
            native_cash=native_cash,
            target_currency=target_currency,
            date_from=actual_from,
            date_to=actual_to,
            split_linked_tx_ids=split_linked_tx_ids,
            split_history=split_history,
            mark_series=mark_series,
            first_movements=first_movements,
            compute_candles=include_candles,
            compute_acquisition_funding=include_acquisition_funding,
            compute_position_frames=include_positions,
            period_start=period_start,
        )
        # The builder reads only loaded column attributes of the transactions (no relationship, no deferred column) and no
        # session, and calculate() never commits or expires: nothing it touches loads lazily from the worker thread.
        # run_in_executor does not copy contextvars (to_thread does): the copied context keeps them, the secret mask included.
        result = await asyncio.get_running_loop().run_in_executor(_engine_executor(), contextvars.copy_context().run, builder.build)
        # J-43: the pairs between brokers owned at different shares, for the data-quality report (the cache key holds the shares).
        result.share_mismatches = classification.share_mismatches
        result.broker_shares = broker_shares
        result.invalid_split_events = sorted(invalid_split_events.values(), key=lambda event: event.event_id)

        # ── 12. Store in blob cache ──
        _portfolio_blob_cache.set(blob_key, result)
        logger.debug("Portfolio blob cache stored", user_id=user_id, n_states=len(result.daily_states), range=f"{actual_from}..{actual_to}")

        return result

    async def _load_price_rows(
        self,
        first_movements: Mapping[int, date_type],
        actual_to: date_type,
        *,
        include_candles: bool,
    ) -> tuple[dict[int, list[tuple[date_type, Decimal, str]]], dict[int, dict[date_type, tuple[Optional[Decimal], Optional[Decimal], Optional[Decimal]]]]]:
        """The stored prices of each asset the replay can read, up to ``actual_to``: ``(price_map, ohlc_map)``.

        L10 (lane K8 of 1.5): an asset's prices load from its anchor, the last price on or before the day before its first
        movement (``first_movements``), not from the first price ever stored. No day of the replay reads an older one: the
        replay values an asset from its first movement on, and its oldest reading is the day before a position's day
        (the summary's one-day change, ``AssetMarks.last_market_price_at``), which the anchor answers as the whole history
        did, with the same row and so the same age. The anchor is a row with a close: a row without one is no observation
        (``build_asset_price_series`` skips it), so an older close behind it is the one the replay carries. An asset with no
        close before that day loads from that day. For an asset that first moves after ``actual_to`` the anchor is the
        last close on or before ``actual_to``.

        One read per ``OR_TERMS_PER_QUERY`` assets, plain columns (OHLC only with the candles); ``ohlc_map`` (G1b) is
        keyed by date. The price fingerprint of the cache still reads every row (``_compute_price_fingerprint``). The
        price APIs (charts, exports, «MAX») never come here: they read ``assets/price_query.py``.
        """
        price_map: dict[int, list[tuple[date_type, Decimal, str]]] = {}
        ohlc_map: dict[int, dict[date_type, tuple[Optional[Decimal], Optional[Decimal], Optional[Decimal]]]] = {}
        conditions = []
        for asset_id, first in sorted(first_movements.items()):
            window = and_(PriceHistory.asset_id == asset_id, PriceHistory.date <= actual_to)
            cutoff = day_before(first)
            if cutoff is not None:
                cutoff = min(cutoff, actual_to)
                anchor = select(func.max(PriceHistory.date)).where(PriceHistory.asset_id == asset_id, PriceHistory.date <= cutoff, PriceHistory.close.is_not(None)).scalar_subquery()
                window = and_(window, PriceHistory.date >= func.coalesce(anchor, cutoff))
            conditions.append(window)
        columns = [PriceHistory.asset_id, PriceHistory.date, PriceHistory.close, PriceHistory.currency]
        if include_candles:
            columns += [PriceHistory.open, PriceHistory.high, PriceHistory.low]
        for chunk in chunks(conditions):
            stmt = select(*columns).where(or_(*chunk)).order_by(PriceHistory.asset_id, PriceHistory.date)
            for row in (await self.db.execute(stmt)).all():
                price_map.setdefault(row.asset_id, []).append((row.date, row.close, row.currency))
                if include_candles:
                    ohlc_map.setdefault(row.asset_id, {})[row.date] = (row.open, row.high, row.low)
        return price_map, ohlc_map

    async def _compute_price_fingerprint(
        self,
        held_asset_ids: set[int],
        date_to: date_type,
    ) -> str:
        """Compute a lightweight fingerprint of price data for cache invalidation.

        Uses COUNT + MAX(fetched_at) as a proxy — any price insert/update
        changes at least one of these, invalidating the cache key.
        """
        if not held_asset_ids:
            return "no_assets"
        stmt = (
            select(
                func.count(PriceHistory.id),
                func.max(PriceHistory.fetched_at),
            )
            .where(PriceHistory.asset_id.in_(held_asset_ids))
            .where(PriceHistory.date <= date_to)
        )
        row = (await self.db.execute(stmt)).one()
        count = row[0] or 0
        max_fetched = row[1].isoformat() if row[1] else "none"
        return f"{count}:{max_fetched}"

    async def _preload_fx_rates(  # noqa: C901 — sequential fx-need collection loops, no decision logic
        self,
        classified_txs: list[ClassifiedTransaction],
        in_transit_intervals: list[InTransitInterval],
        external_cash_flows: list[tuple[date_type, int, Decimal, str]],
        price_map: dict[int, list[tuple[date_type, Decimal, str]]],
        asset_currencies: dict[int, str],
        target_currency: str,
        date_from: date_type,
        date_to: date_type,
    ) -> Mapping[tuple[str, str, date_type], Decimal]:
        """Pre-load all FX rates needed for the calculation in one call, as steps (P3).

        Includes rates for:
        - Transaction amounts → target_currency (all tx dates)
        - External cash flows → target_currency
        - Price currencies → target_currency (every day in range)
        - Asset currencies (resolver marks, unrealized split) → target_currency (every day in range)
        - TRANSFER legs before the range → price/asset currencies at the leg date (lot 41: the
          internal broker flows and the in-kind transfer capital value securities on that date)
        - In-transit cash → target_currency (every day of the transit); in-transit cost → at arrival

        Each currency's needs are windows of days — the range, a transit, single days — and one ``unit_rate_steps`` call
        answers them all: on every asked day the rate ``convert_bulk`` gives for one unit, read on the days a stored rate
        changes instead of a request a day (P3, «formule veloci»). The map answers on the asked days only
        (``AskedDayRates``): an unasked day has no rate, as before.

        Cost conversions are not here: compute_average_costs makes its own, at each movement's date.
        """
        # The windows of days each currency needs a rate on
        windows: dict[str, list[tuple[date_type, date_type]]] = defaultdict(list)

        def need(ccy: str | None, first: date_type, last: date_type | None = None) -> None:
            if ccy and ccy != target_currency:
                windows[ccy].append((first, first if last is None else last))

        # From transaction amounts
        for ctxn in classified_txs:
            tx = ctxn.tx
            if tx.amount and tx.amount != 0 and tx.currency:
                need(tx.currency, tx.date)

        # From external cash flows
        for dt, _, _, ccy in external_cash_flows:
            need(ccy, dt)

        # From price currencies and asset currencies (resolver marks + unrealized split): every day in range
        range_ccys = {ccy for prices in price_map.values() for _, _, ccy in prices} | set(asset_currencies.values())
        if date_from <= date_to:
            for ccy in range_ccys:
                need(ccy, date_from, date_to)

        # From TRANSFER legs before the range: the range starts at date_from
        for ctxn in classified_txs:
            tx = ctxn.tx
            if tx.type != TransactionType.TRANSFER or tx.asset_id is None or not tx.quantity or tx.date >= date_from:
                continue
            leg_ccys = {ccy for _, _, ccy in price_map.get(tx.asset_id, [])}
            asset_ccy = asset_currencies.get(tx.asset_id)
            if asset_ccy:
                leg_ccys.add(asset_ccy)
            for ccy in leg_ccys:
                need(ccy, tx.date)

        # From in-transit intervals: cash every day of the transit, cost at the arrival date
        for interval in in_transit_intervals:
            dep = interval.departure_leg
            if interval.tx_type == "cash" and dep.currency:
                if interval.start_date <= interval.end_date:
                    need(dep.currency, interval.start_date, interval.end_date)
            need(interval.cost_basis_currency, interval.arrival_leg.date)

        if not windows:
            return {}

        pairs = {(ccy, target_currency): asked for ccy, asked in windows.items()}
        steps = await unit_rate_steps(self.db, pairs)
        return AskedDayRates(steps, pairs)
