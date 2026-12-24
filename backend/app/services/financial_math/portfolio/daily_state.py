"""The daily portfolio state vector: positions, cash, valuation, capital and P&L for every day of the range, without I/O."""

from __future__ import annotations

import bisect
from collections import defaultdict
from collections.abc import Mapping
from datetime import date as date_type
from datetime import timedelta
from decimal import Decimal

from backend.app.db.models import Transaction, TransactionType
from backend.app.services.financial_math.average_cost import (
    AverageCost,
    CostEffect,
    CostStep,
    ShortCovered,
)
from backend.app.services.financial_math.income import CASH_INCOME_TYPES, transaction_type_code
from backend.app.services.financial_math.native_cash import NativeCash
from backend.app.services.financial_math.portfolio.allocation_parts import AssetClassification
from backend.app.services.financial_math.portfolio.cash_pools import _is_linked_cash_arrival, _result_pools
from backend.app.services.financial_math.portfolio.daily_state_transfers import DailyStateTransfersMixin
from backend.app.services.financial_math.portfolio.daily_state_valuation import DailyStateValuationMixin
from backend.app.services.financial_math.portfolio.marks import AssetMarks
from backend.app.services.financial_math.portfolio.models import (
    AcquisitionFundingContribution,
    BrokerDailyContribution,
    ClassifiedTransaction,
    DailyPortfolioState,
    DailyPositionState,
    DailyStates,
    EngineEndState,
    InTransitInterval,
    MarketValueTransfer,
    PnlCandleContribution,
    PortfolioCalculationResult,
    PositionFrame,
    RealizedSale,
    SplitHistory,
    SplitRecord,
    StateSegment,
    UnrealizedSplit,
    ValuationResult,
    ValuationSource,
)
from backend.app.services.financial_math.portfolio.position_money import PositionMoney
from backend.app.services.financial_math.portfolio.purchase_gain import DayPurchases, _part
from backend.app.services.financial_math.price_marks import AssetPriceSeries
from backend.app.services.financial_math.returns import unrealized_gain
from backend.app.services.platform.data_quality_thresholds import QUANTITY_DUST_THRESHOLD


def _is_held(qty: Decimal) -> bool:
    """A position is held above the dust threshold (MF-A6): a residual of ``QUANTITY_DUST_THRESHOLD`` units or fewer
    has no value, cost, slice, frame or snapshot of its own — as the Performance rows and the position series count it —
    and its cost leaves the open cost basis, so it ends in the period's other effects."""
    return qty > QUANTITY_DUST_THRESHOLD


def _is_open(qty: Decimal) -> bool:
    """Whether a position is open, owned or sold short: beyond the dust, either way."""
    return abs(qty) > QUANTITY_DUST_THRESHOLD


def _exact(values: tuple) -> tuple:
    """``values`` with every Decimal as its digits and exponent: equal only when the Decimals are the same."""
    return tuple(value.as_tuple() if isinstance(value, Decimal) else value for value in values)


# =============================================================================
# DAILY STATE BUILDER — Pure function, no I/O
# =============================================================================


class DailyStateBuilder(DailyStateValuationMixin, DailyStateTransfersMixin):
    """Builds a dense DailyPortfolioState[] vector for every calendar day.

    Pure function — no I/O, no DB, no async. All data is pre-loaded.

    The cost of every position comes from ``average_costs`` (financial_math.average_cost,
    computed by the engine before the replay): each (asset_id, broker_id) pool is the
    historical cost in target_currency, every acquisition converted at its own date. The
    builder replays each position's cost steps in the order of its transactions and never
    converts a cost itself.
    """

    def __init__(
        self,
        *,
        classified_txs: list[ClassifiedTransaction],
        in_transit_intervals: list[InTransitInterval],
        external_cash_flows: list[tuple[date_type, int, Decimal, str]],
        price_map: dict[int, list[tuple[date_type, Decimal, str]]],
        quote_base_map: dict[int, int | None],
        fx_rate_map: dict[tuple[str, str, date_type], Decimal],
        asset_classifications: Mapping[int, AssetClassification | None],
        asset_types: dict[int, str],
        asset_currencies: dict[int, str],
        average_costs: Mapping[tuple[int, int], AverageCost],
        native_cash: NativeCash,
        target_currency: str,
        date_from: date_type,
        date_to: date_type,
        period_start: date_type | None = None,
        split_linked_tx_ids: set[int] | None = None,
        split_history: dict[int, SplitHistory] | None = None,
        mark_series: dict[int, AssetPriceSeries] | None = None,
        first_movements: Mapping[int, date_type] | None = None,
        compute_candles: bool = False,
        compute_acquisition_funding: bool = False,
        compute_position_frames: bool = False,
    ) -> None:
        self.classified_txs = classified_txs
        self.in_transit_intervals = in_transit_intervals
        self.external_cash_flows = external_cash_flows
        self.price_map = price_map
        self.quote_base_map = quote_base_map
        self.fx_rate_map = fx_rate_map
        self.asset_classifications = asset_classifications
        self.asset_types = asset_types
        self.asset_currencies = asset_currencies
        # Average cost of every position, keyed (asset_id, broker_id): see build_cost_positions().
        self.average_costs = average_costs
        # Every broker's cash in its own currencies (financial_math.native_cash): revalues
        # foreign cash on each rate-change day, see _revalue_foreign_cash().
        self.native_cash = native_cash
        self.target_currency = target_currency
        self.date_from = date_from
        self.date_to = date_to
        # Transaction ids for ADJUSTMENT rows linked to an AssetEvent of type SPLIT.
        # A split redistributes existing cost over a new quantity: it never adds or
        # removes economic cost, nor capital. Populated by PortfolioCalculationEngine.calculate().
        self.split_linked_tx_ids: set[int] = split_linked_tx_ids or set()
        # Replay state: next cost step of each position, and the conversions movements
        # needed but could not get (pair "FROM/TO" -> dates). Reset by build().
        self._cost_cursor: dict[tuple[int, int], int] = {}
        self._missing_fx: dict[str, set[date_type]] = defaultdict(set)
        # period_start: the day whose end the position_states_start snapshot is taken at (MF-A: the start of the
        # caller's period, while the states run from date_from). None → date_from.
        self.period_start = period_start if period_start is not None else date_from
        # The first day replayed: date_from, or an earlier movement's date (set by build()).
        self._replay_from = date_from
        # L10: the first day each asset moves (the engine's, outside legs of transfers included). An asset's quotes and
        # the days its price turns stale make a day dirty only from that day on: the P&L of a day, its candle included,
        # never depends on an asset not yet held. Without it (a direct builder) every quote counts, as before.
        self.first_movements: Mapping[int, date_type] = first_movements or {}
        self.split_history: dict[int, SplitHistory] = {}
        for asset_id, history in (split_history or {}).items():
            unique_by_event_id: dict[int, SplitRecord] = {}
            for split in history:
                if split.asset_id != asset_id:
                    raise ValueError("split history key must match SplitRecord.asset_id")
                if not split.ratio.is_finite() or split.ratio <= 0:
                    raise ValueError("split ratio must be positive and finite")
                unique_by_event_id[split.event_id] = split
            self.split_history[asset_id] = tuple(sorted(unique_by_event_id.values(), key=lambda split: (split.date, split.event_id)))
        # Per-asset unified price-resolver series: the single valuation brain. Each held asset gets
        # one AssetPriceSeries fed with both asset-system quotes and observed trades (in the asset's
        # native currency); _market_value_for converts each mark to the reporting currency at the
        # valuation date. Populated by PortfolioCalculationEngine.calculate().
        self.mark_series: dict[int, AssetPriceSeries] = mark_series or {}
        # G1b — synthetic P&L candles (plan §4.3). False by default: the daily OHLC composition
        # below is opt-in extra Decimal/FX work per plan §4.1 ("expensive OHLC work stays off
        # ordinary reports"), never run unless a caller explicitly requests candles.
        self.compute_candles = compute_candles
        # Batch 2 — new-vs-reinvested BUY funding split (plan §5.2). False by default:
        # this is a pure bookkeeping side-capture of values the BUY branch already
        # computes for the 3-pool update, so the extra cost is negligible either way,
        # but stays opt-in for consistency with compute_candles's "extra output stays
        # off ordinary reports unless requested" convention.
        self.compute_acquisition_funding = compute_acquisition_funding
        # #48 (J): each held position's values as frames, from date_from on (PositionFrame). Off by default.
        self.compute_position_frames = compute_position_frames

    def build(self) -> PortfolioCalculationResult:  # noqa: C901 — TODO(P2-refactor): monolithic daily-replay engine; extract the day's stages
        """Build daily states for [date_from, date_to] + position snapshots + period accumulators.

        One replay, with the same rules every day, from the earliest movement (or date_from) to date_to: a movement
        dated before date_from is replayed like any other — cash, quantities, cost pools, capital and the K/R/W pools —
        and only the states from date_from on are emitted. A day nothing changes on carries the previous state.
        """
        zero = Decimal("0")

        # Replay state. Conversions the cost computation could not make are movement failures too.
        self._cost_cursor = {}
        self._missing_fx = defaultdict(set)
        for average_cost in self.average_costs.values():
            for missing in average_cost.missing:
                self._missing_fx[missing.pair].update(missing.dates)
        realized_sales: list[RealizedSale] = []
        market_value_transfers: list[MarketValueTransfer] = []
        position_money = PositionMoney(ctxn.tx for ctxn in self.classified_txs)
        in_transit_assets: dict[date_type, dict[int, Decimal | None]] = {}

        # ── 1. Cash ledger: sum amount deltas per day ──
        cash_deltas: dict[date_type, Decimal] = defaultdict(lambda: zero)
        cash_deltas_by_broker: dict[tuple[date_type, int], Decimal] = defaultdict(lambda: zero)
        for ctxn in self.classified_txs:
            tx = ctxn.tx
            if tx.amount and tx.amount != 0 and tx.currency:
                converted = self._convert_movement(tx.amount, tx.currency, tx.date)
                if converted is not None:
                    delta = converted * ctxn.share
                    cash_deltas[tx.date] += delta
                    cash_deltas_by_broker[(tx.date, tx.broker_id)] += delta

        # ── 2. Position transactions by date (replayed against their average-cost steps) ──
        position_txs_by_date: dict[date_type, list[ClassifiedTransaction]] = defaultdict(list)
        for ctxn in self.classified_txs:
            tx = ctxn.tx
            if tx.quantity and tx.quantity != 0 and tx.asset_id is not None:
                position_txs_by_date[tx.date].append(ctxn)

        # ── 2b. All transactions by date (for 3-pool event processing) ──
        all_txs_by_date: dict[date_type, list[ClassifiedTransaction]] = defaultdict(list)
        for ctxn in self.classified_txs:
            all_txs_by_date[ctxn.tx.date].append(ctxn)

        # ── 3. External cash flow index ──
        ecf_by_date: dict[date_type, Decimal] = defaultdict(lambda: zero)
        ecf_by_date_by_broker: dict[tuple[date_type, int], Decimal] = defaultdict(lambda: zero)
        for dt, bid, amount, ccy in self.external_cash_flows:
            converted = self._convert_movement(amount, ccy, dt)
            if converted is not None:
                ecf_by_date[dt] += converted
                ecf_by_date_by_broker[(dt, bid)] += converted

        # ── 3b. Lot 41 — internal flows between brokers (per-broker capital only) ──
        # An internal pair across two brokers moves X of capital from the sender to the
        # receiver on the arrival day, the same Decimal on both sides, so the broker
        # lines do not jump when the value changes hands. Never into ecf_by_date: the
        # scope capital (cumulative_ecf) and every aggregate stay as they are.
        internal_flow_dates: set[date_type] = set()
        for flow_date, sender_bid, receiver_bid, flow_value in self._internal_transfer_flows():
            ecf_by_date_by_broker[(flow_date, sender_bid)] -= flow_value
            ecf_by_date_by_broker[(flow_date, receiver_bid)] += flow_value
            internal_flow_dates.add(flow_date)

        # ── 4. Accumulators ──
        # The states computed from date_from on, one per dirty day: each holds until the next one (P4)
        computed: list[DailyPortfolioState] = []
        cumulative_cash = zero
        cumulative_ecf = zero
        # G1a — additive per-broker contribution accumulators. Mirrors of the scope
        # aggregates above, incremented at every one of the same mutation sites with
        # the same Decimal amounts, so sum(...values()) == the aggregate holds by
        # construction rather than by a post-hoc reconciliation/residual line.
        cumulative_cash_by_broker: dict[int, Decimal] = defaultdict(lambda: zero)
        cumulative_ecf_by_broker: dict[int, Decimal] = defaultdict(lambda: zero)
        cumulative_qty: dict[tuple[int, int], Decimal] = defaultdict(lambda: zero)
        # Pool of every position after its last replayed movement (historical cost in target_currency)
        cost_pool: dict[tuple[int, int], CostStep] = {}
        # 3-pool: per-broker K and R, global W
        K: dict[int, Decimal] = defaultdict(lambda: zero)  # capital pool per broker
        owed: dict[tuple[int, int], Decimal] = defaultdict(lambda: zero)  # what K holds of a position's open short: its sales' cash
        R: dict[int, Decimal] = defaultdict(lambda: zero)  # returns pool per broker
        W: Decimal = zero  # withdrawn returns (global, exits system)
        # J2: the K/R split of each linked cash departure, by its transaction id, until its arrival takes it up.
        transfer_splits: dict[int, tuple[Decimal, Decimal]] = {}
        # Position state snapshots
        position_states_start: list[DailyPositionState] = []
        position_states_end: list[DailyPositionState] = []
        # Universe of broker ids in this scope — used to fan out the date-only
        # cash/ECF aggregates above into their per-broker components below.
        all_broker_ids: set[int] = {ctxn.tx.broker_id for ctxn in self.classified_txs}

        # ── 5. The days: from the earliest movement (or date_from) to date_to; states emitted from date_from ──
        movement_days = set(all_txs_by_date) | set(ecf_by_date) | internal_flow_dates
        self._replay_from = min([self.date_from, *movement_days])
        frame_fx_days = set(self.native_cash.rate_change_days(self._replay_from, self.date_to))
        # A movement of cash with no rate changes no state, but its day is one of its position's (``position_days``)
        dirty_days = self._collect_dirty_days(movement_days, frame_fx_days)
        ordered_dirty_days = sorted(dirty_days)

        # #48: each position's closed frames, and the frame still open on the last computed day (start, values)
        closed_frames: dict[tuple[int, int], list[PositionFrame]] = defaultdict(list)
        open_frames: dict[tuple[int, int], tuple[date_type, tuple]] = {}

        previous_state: DailyPortfolioState | None = None
        current = self._replay_from
        while current <= self.date_to:
            # A quiet day (no movement, flow, quote, rate change, in-transit boundary, stale turn or split) carries the
            # previous state: it is never visited. The loop jumps to the next dirty day, and from date_from on the
            # carried days live in the segment of the state they carry (P4: DailyStates builds one when it is read).
            if current not in dirty_days and previous_state is not None:
                position = bisect.bisect_right(ordered_dirty_days, current)
                current = ordered_dirty_days[position] if position < len(ordered_dirty_days) else self.date_to + timedelta(days=1)
                continue

            # 4a. Update cash
            cumulative_cash += cash_deltas.get(current, zero)
            for bid in all_broker_ids:
                cumulative_cash_by_broker[bid] += cash_deltas_by_broker.get((current, bid), zero)
            # Exchange result on foreign cash: after the day's cash, before its pool rules
            if current in frame_fx_days:
                for exchange_result in self._revalue_foreign_cash(current, cumulative_cash_by_broker, K, R):
                    cumulative_cash += exchange_result

            # Batch 2 — per-day BUY funding split accumulator (see
            # AcquisitionFundingContribution), reset every day like external_cash_flow.
            day_acq_from_k = zero
            day_acq_from_r = zero
            day_purchases = DayPurchases()

            # 4b. Unified per-transaction loop: cost pool + 3-pool
            # Single pass: for each tx, in additions-first order:
            #   1. Replay the position's next average-cost step (BUY adds, SELL removes cost)
            #   2. Update 3-pool (K, R) with the historical cost a reduction gave up
            # Period flows by type and position come from the native cash, sales from realized_sales.
            ecf_today = ecf_by_date.get(current, zero)
            cumulative_ecf += ecf_today
            for bid in all_broker_ids:
                cumulative_ecf_by_broker[bid] += ecf_by_date_by_broker.get((current, bid), zero)

            day_all_txs = all_txs_by_date.get(current, [])
            # Sort: cash income (DIVIDEND, INTEREST) first, then additions (qty > 0), then reductions (qty < 0), then the
            # other non-position txs. STK1-1 (P-21, the developer, 24/11/2026): an income reinvested the same day reaches R
            # before the BUY that spends it, so the BUY draws on the income, not on the capital (a broker's DRIP).
            day_additions = [c for c in day_all_txs if c.tx.quantity and c.tx.quantity > 0 and c.tx.asset_id]
            day_reductions = [c for c in day_all_txs if c.tx.quantity and c.tx.quantity < 0 and c.tx.asset_id]
            day_non_position = [c for c in day_all_txs if not (c.tx.quantity and c.tx.quantity != 0 and c.tx.asset_id)]
            day_cash_income = [c for c in day_non_position if transaction_type_code(c.tx) in CASH_INCOME_TYPES]
            day_non_position = [c for c in day_non_position if transaction_type_code(c.tx) not in CASH_INCOME_TYPES]
            # J2: a linked cash arrival takes up its departure's K/R split, so it comes after a departure of the same day.
            day_ids = {c.tx.id for c in day_non_position}
            same_day_arrivals = [c for c in day_non_position if _is_linked_cash_arrival(c) and c.paired_tx is not None and c.paired_tx.id in day_ids]
            if same_day_arrivals:
                day_non_position = [c for c in day_non_position if c not in same_day_arrivals] + same_day_arrivals

            for ctxn in day_cash_income + day_additions + day_reductions + day_non_position:
                tx = ctxn.tx
                bid = tx.broker_id
                key = (tx.asset_id, tx.broker_id) if tx.asset_id else None
                tx_qty = (tx.quantity * ctxn.share) if tx.quantity else zero

                # ── Convert amount to target currency ──
                amount_target: Decimal | None = None
                if tx.amount and tx.amount != 0 and tx.currency:
                    amount_target = self._convert_movement(abs(tx.amount), tx.currency, tx.date)
                    if amount_target is not None:
                        amount_target = amount_target * ctxn.share

                # ── Position tx: replay its average-cost step ──
                if tx.quantity and tx.quantity != 0 and tx.asset_id and key:
                    held_before = cumulative_qty[key]
                    cumulative_qty[key] += tx_qty
                    previous = cost_pool.get(key)
                    step = self._next_cost_step(key, tx, tx_qty)
                    if step is not None:
                        cost_pool[key] = step
                    if tx.id in self.split_linked_tx_ids:
                        day_purchases.split(key, held_before, cumulative_qty[key])
                        continue  # split never touches cash/K/R/realized accounting
                    # Units transferred are capital at the day's value, in and out: a transfer that opens a short gains nothing that day
                    short_opened = step.short_opened if step is not None and tx.type != TransactionType.TRANSFER else None
                    day_purchases.move(tx, key, tx_qty, held_before, amount_target, short_opened)
                    # Lot 41 (D2/D5): a TRANSFER leg with no internal partner is in-kind
                    # capital at market value. Not in ecf_today: the daily
                    # external_cash_flow stays cash-only, as for the in-kind ADJUSTMENT.
                    transfer_capital = self._transfer_leg_capital(ctxn, tx_qty, step)
                    position_money.move(ctxn, key, amount_target, transfer_capital, step, in_kind_capital=self._is_capital_adjustment(tx))
                    if transfer_capital is not None:
                        cumulative_ecf += transfer_capital
                        cumulative_ecf_by_broker[bid] += transfer_capital
                        # B5: the leg, with the cost it moved, for the period breakdown's row of its own
                        market_value_transfers.append(
                            MarketValueTransfer(
                                transaction_id=tx.id,
                                broker_id=bid,
                                asset_id=tx.asset_id,
                                date=tx.date,
                                capital=transfer_capital,
                                cost=step.moved_cost_report if step is not None else zero,
                            )
                        )
                    if tx.quantity > 0:
                        covered = step.short_covered if step is not None else None
                        if covered is not None:
                            realized_sales.append(self._realized_buy_back(ctxn, covered))
                        # In-kind ADJUSTMENT-in (priced, no cash): capital contribution.
                        # Add the cost it brings into the pool to the capital baseline so total
                        # P&L excludes it (opening equity, not profit). See _is_capital_adjustment.
                        if step is not None and step.effect == CostEffect.ADD and self._is_capital_adjustment(tx):
                            cumulative_ecf += step.moved_cost_report
                            cumulative_ecf_by_broker[bid] += step.moved_cost_report
                        if covered is not None:
                            # The cash the short sale put in K leaves it, and what is left of it once the units are paid is a
                            # result: the pools follow the cash, so a short no cash came from (a transfer's, an adjustment's)
                            # is paid as a purchase is, returns first
                            released = _part(owed[key], covered.quantity, -previous.quantity)
                            owed[key] -= released
                            if amount_target is not None:
                                # Only the units left are a purchase, for the pool rule below
                                paid_back = _part(amount_target, covered.quantity, tx_qty)
                                amount_target -= paid_back
                                K[bid] -= released
                                _result_pools(bid, released - paid_back, K, R)
                            elif released and covered.complete:
                                # Brought in kind: no cash moves, so what the units cost stays in K
                                K[bid] -= released - covered.cost_report
                                _result_pools(bid, released - covered.cost_report, K, R)
                    else:
                        # Reduction: the historical cost the pool gave up, in target currency
                        sell_cb_target = -step.cost_report_change if step is not None else zero
                        opened = step.short_opened if step is not None else None
                        # Of the units going out, those held: the ones sold beyond them open a short, which realizes nothing
                        held_qty = tx_qty if opened is None else tx_qty + opened.quantity
                        leaves_held = opened is None or held_qty != zero
                        if tx.type == TransactionType.SELL and leaves_held:
                            realized_sales.append(self._realized_sale(ctxn, tx_qty, held_qty, sell_cb_target, previous))

                        # ADJUSTMENT-out (N78-1, the developer's decision of 21/10/2026): it has no value, whatever cost
                        # basis the row holds. No capital leaves, so no flow for the returns either; its units leave at 0,
                        # and the historical cost the pool gives up is realized as a loss, as the lots close them.
                        if tx.type == TransactionType.ADJUSTMENT and step is not None and leaves_held:
                            realized_sales.append(self._realized_disposal(ctxn, held_qty, sell_cb_target, previous, zero))

                        # 3-pool per-broker: SELL → K[bid] += cost_basis, R[bid] += gain. What units sold short brought in
                        # is no gain: it is owed until they are bought back, so it waits in K
                        if amount_target is not None:
                            short_cash = zero if opened is None else _part(amount_target, opened.quantity, -tx_qty)
                            if short_cash:
                                owed[key] += short_cash
                            K[bid] += sell_cb_target + short_cash
                            _result_pools(bid, amount_target - sell_cb_target - short_cash, K, R)

                        continue  # skip the generic 3-pool rules below

                # ── 3-pool per-broker for the other movements ──
                position = position_money.cash(tx, amount_target)
                if amount_target is None:
                    continue
                day_purchases.charge(tx, amount_target, position)
                W, buy_from_k, buy_from_r = self._apply_pool_rule(ctxn, amount_target, K, R, W, transfer_splits)
                if self.compute_acquisition_funding:
                    day_acq_from_r += buy_from_r
                    day_acq_from_k += buy_from_k

            # 4c. Market value per asset (after all txs for the day are processed)
            market_value = zero
            market_value_by_broker: dict[int, Decimal] = defaultdict(lambda: zero)
            by_type: dict[str, Decimal] = defaultdict(lambda: zero)
            by_sector: dict[str, Decimal] = defaultdict(lambda: zero)
            by_geo: dict[str, Decimal] = defaultdict(lambda: zero)
            by_asset: dict[int, Decimal] = {}
            short_by_asset: dict[int, Decimal] = {}
            frames_today = self.compute_position_frames and current >= self.date_from
            held_today: set[tuple[int, int]] = set()
            missing: set[int] = set()
            stale: set[int] = set()
            stale_fx: dict[str, date_type] = {}
            missing_fx: set[str] = set()
            implied: set[int] = set()
            implied_last_quotes: dict[int, date_type | None] = {}
            # G1b — synthetic P&L candles (plan §4.3): sum every held asset's resolved daily OHLC
            # contribution (flat open=high=low=close=market_value when no intraday range is known,
            # never a guess). A MISSING valuation makes the whole day's candle unavailable, mirroring
            # nav_complete — a resolved contribution cannot be composed from an unresolved one.
            candle_open_sum = zero
            candle_high_sum = zero
            candle_low_sum = zero
            candle_close_sum = zero
            # Open cost basis: historical cost of the held quantity, already in target currency
            open_cost_basis = zero
            unrealized_parts: dict[str, list[Decimal]] = {}

            for (asset_id, position_broker_id), qty in cumulative_qty.items():
                if not _is_open(qty):
                    continue
                valuation = self._value_held_position(asset_id, position_broker_id, qty, current, cost_pool, compute_ohlc=self.compute_candles)
                if valuation.market_value is not None:
                    market_value += valuation.market_value
                    market_value_by_broker[position_broker_id] += valuation.market_value
                    by_asset[asset_id] = by_asset.get(asset_id, zero) + valuation.market_value
                    # «Owned or sold short» is decided here, once, for each position: a short belongs to no type, sector or country
                    if qty > 0:
                        self._distribute_allocation(asset_id, current, valuation.market_value, by_type, by_sector, by_geo)
                    else:
                        short_by_asset[asset_id] = short_by_asset.get(asset_id, zero) + valuation.market_value
                    if self.compute_candles:
                        has_ohlc = valuation.market_value_open is not None and valuation.market_value_high is not None and valuation.market_value_low is not None
                        candle_open_sum += valuation.market_value_open if has_ohlc else valuation.market_value
                        candle_high_sum += (valuation.market_value_high if qty > 0 else valuation.market_value_low) if has_ohlc else valuation.market_value
                        candle_low_sum += (valuation.market_value_low if qty > 0 else valuation.market_value_high) if has_ohlc else valuation.market_value
                        candle_close_sum += valuation.market_value
                if valuation.source == ValuationSource.MISSING:
                    missing.add(asset_id)
                if valuation.stale:
                    stale.add(asset_id)
                if valuation.market_value is not None and (stale_pair := self._stale_fx_pair(valuation.effective_currency, current)) is not None:
                    stale_fx[stale_pair[0]] = stale_pair[1]
                if valuation.missing_fx_pair:
                    missing_fx.add(valuation.missing_fx_pair)
                if valuation.source == ValuationSource.LAST_TRADE_PRICE:
                    implied.add(asset_id)
                    series = self.mark_series.get(asset_id)
                    implied_last_quotes[asset_id] = series.last_market_date(current) if series is not None else None
                position_cost = cost_pool.get((asset_id, position_broker_id))
                position_cost_report = position_cost.cost_report_for(qty) if position_cost is not None else zero
                open_cost_basis += position_cost_report
                if frames_today:
                    key = (asset_id, position_broker_id)
                    held_today.add(key)
                    self._extend_frame(key, current, qty, valuation, position_cost, position_cost_report, open_frames, closed_frames)
                self._add_unrealized_part(unrealized_parts, asset_id, qty, valuation.market_value, position_cost_report, position_cost, current, at_cost=valuation.source == ValuationSource.ESTIMATED_AT_COST)

            if frames_today:
                # A position no longer held ends its frame the day before: no frame where it is not held
                for key in [key for key in open_frames if key not in held_today]:
                    start, values = open_frames.pop(key)
                    closed_frames[key].append(self._frame(key, start, current - timedelta(days=1), values))

            # 4d. In-transit values. `it_by_broker` is attributed to each interval's
            # departure-broker (cash+asset market value only — additive NAV
            # component, not the cost-basis breakdown), per plan §3.2: value stays
            # with the departure broker for the whole transit window.
            it_by_broker: dict[int, Decimal] = defaultdict(lambda: zero)
            it_by_asset: dict[int, Decimal | None] = {}
            it_cash, it_asset_mv, it_asset_cb = self._compute_in_transit(current, missing_fx, it_by_broker, it_by_asset)
            if it_by_asset:
                in_transit_assets[current] = it_by_asset

            # 4f. Compose
            broker_nav = market_value + cumulative_cash
            in_transit_mv = it_cash + it_asset_mv
            nav = broker_nav + in_transit_mv
            in_transit_bv = it_cash + it_asset_cb
            book = open_cost_basis + cumulative_cash + in_transit_bv
            ug = nav - book

            # 4f2. G1a — additive per-broker NAV/capital/P&L contribution. Built from
            # exactly the same Decimal components summed above (market value, cash,
            # in-transit, external capital flow), plus the step-3b internal flows, which
            # cancel out across brokers every day (lot 41), so
            #   sum(nav_contribution) == nav
            #   sum(capital_contribution) == capital_baseline
            #   sum(pnl_contribution) == total_pnl
            # hold by construction — never a residual/plug line.
            broker_contributions: dict[int, BrokerDailyContribution] = {}
            for bid in all_broker_ids:
                broker_in_transit_contribution = it_by_broker.get(bid, zero)
                broker_nav_contribution = market_value_by_broker.get(bid, zero) + cumulative_cash_by_broker.get(bid, zero) + broker_in_transit_contribution
                broker_capital_contribution = cumulative_ecf_by_broker.get(bid, zero)
                broker_contributions[bid] = BrokerDailyContribution(
                    broker_id=bid,
                    nav_contribution=broker_nav_contribution,
                    capital_contribution=broker_capital_contribution,
                    pnl_contribution=broker_nav_contribution - broker_capital_contribution,
                    in_transit_contribution=broker_in_transit_contribution,
                )

            # 4g. Clamp pools per-broker (rounding safety)
            for bid in list(K.keys()):
                K[bid] = max(K[bid], zero)
            for bid in list(R.keys()):
                R[bid] = max(R[bid], zero)

            # Derive final display values (aggregated across brokers)
            capital_cash_pool_total = sum(K.values())
            returns_cash_pool_total = sum(R.values())
            book_asset_like = open_cost_basis + it_asset_cb
            cash_like = cumulative_cash + it_cash
            pool_sum = capital_cash_pool_total + returns_cash_pool_total
            if pool_sum > zero and abs(pool_sum - cash_like) > Decimal("0.01"):
                scale = cash_like / pool_sum
                cash_from_contributed = max(capital_cash_pool_total * scale, zero)
                cash_from_generated = max(cash_like - cash_from_contributed, zero)
            else:
                cash_from_contributed = min(capital_cash_pool_total, cash_like)
                cash_from_generated = max(cash_like - cash_from_contributed, zero)

            # capital_baseline includes in-kind ADJUSTMENT capital routed into
            # cumulative_ecf inside the per-transaction loop above, so re-read it here.
            capital_baseline = cumulative_ecf
            total_pnl = nav - capital_baseline

            # 4f3. G1b — synthetic P&L candle (plan §4.3). offset absorbs every non-
            # per-asset-OHLC contribution (cash, capital baseline, realized/income,
            # in-transit, flat fallback) so close = total_pnl exactly, by construction.
            # Unavailable (None) when candles weren't requested or a held asset's
            # valuation is MISSING that day (mirrors nav_complete: a resolved
            # contribution cannot be composed from an unresolved one).
            pnl_candle: PnlCandleContribution | None = None
            if self.compute_candles and len(missing) == 0:
                candle_offset = total_pnl - candle_close_sum
                pnl_candle = PnlCandleContribution(
                    open=candle_offset + candle_open_sum,
                    high=candle_offset + candle_high_sum,
                    low=candle_offset + candle_low_sum,
                    close=total_pnl,
                )

            # Batch 2 — new-vs-reinvested BUY funding split (see
            # AcquisitionFundingContribution). None when not requested or no BUY
            # happened today (a genuine gap, not a zero-valued contribution).
            acquisition_funding: AcquisitionFundingContribution | None = None
            if self.compute_acquisition_funding and (day_acq_from_k != zero or day_acq_from_r != zero):
                acquisition_funding = AcquisitionFundingContribution(
                    from_new_capital=day_acq_from_k,
                    from_reinvested=day_acq_from_r,
                )

            # 4b2. Position state snapshot at the end of the period's start day
            if current == self.period_start:
                for (aid, bid), qty in cumulative_qty.items():
                    if not _is_held(qty):
                        continue
                    ps = self._build_position_state(aid, bid, qty, current, cost_pool)
                    position_states_start.append(ps)

            # 4h. Allocation: cash as Liquidity (type + sector, not geography)
            by_type["Liquidity"] = by_type.get("Liquidity", zero) + cumulative_cash + it_cash
            by_sector["Liquidity"] = by_sector.get("Liquidity", zero) + cumulative_cash + it_cash

            def bought_value(position: tuple[int, int], units: Decimal, day: date_type = current) -> Decimal | None:
                return self._priced_value(position, units, day, cost_pool)

            position_money.close_day(current, day_purchases.gains_by_position(bought_value), cumulative_qty)

            previous_state = DailyPortfolioState(
                date=current,
                cash_value=cumulative_cash,
                market_value=market_value,
                broker_nav_value=broker_nav,
                in_transit_cash_value=it_cash,
                in_transit_asset_market_value=it_asset_mv,
                in_transit_market_value=in_transit_mv,
                nav_value=nav,
                open_cost_basis=open_cost_basis,
                in_transit_asset_cost_basis=it_asset_cb,
                in_transit_book_value=in_transit_bv,
                book_value=book,
                unrealized_gain_loss=ug,
                external_cash_flow=ecf_today,
                cumulative_external_cash_flow=cumulative_ecf,
                book_asset_like=book_asset_like,
                cash_from_contributed_capital=cash_from_contributed,
                cash_from_generated_returns=cash_from_generated,
                total_pnl=total_pnl,
                by_type=dict(by_type),
                by_sector=dict(by_sector),
                by_geography=dict(by_geo),
                by_asset=by_asset,
                short_by_asset=short_by_asset,
                missing_price_asset_ids=missing,
                missing_fx_pairs=missing_fx,
                stale_price_asset_ids=stale,
                stale_fx_pairs=stale_fx,
                transaction_implied_asset_ids=implied,
                transaction_implied_last_quote_dates=implied_last_quotes,
                nav_complete=len(missing) == 0,
                broker_contributions=broker_contributions,
                pnl_candle=pnl_candle,
                acquisition_funding=acquisition_funding,
                purchase_gain=day_purchases.gain(bought_value),
                unrealized_by_currency={currency: UnrealizedSplit(asset=part[0], fx=part[1], unsplit=part[2]) for currency, part in unrealized_parts.items()},
            )
            if current >= self.date_from:
                computed.append(previous_state)
            current += timedelta(days=1)

        # End-of-frame position snapshot (t1)
        for (aid, bid), qty in cumulative_qty.items():
            if not _is_held(qty):
                continue
            ps = self._build_position_state(aid, bid, qty, self.date_to, cost_pool)
            position_states_end.append(ps)

        position_frames: tuple[PositionFrame, ...] | None = None
        if self.compute_position_frames:
            for key, (start, values) in open_frames.items():
                closed_frames[key].append(self._frame(key, start, self.date_to, values))
            # Grouped in the order the replay met the positions (the market value's summing order), each by start
            position_frames = tuple(frame for key in cumulative_qty for frame in closed_frames.get(key, ()))

        return PortfolioCalculationResult(
            daily_states=self._segments(computed),
            position_frames=position_frames,
            position_days=position_money.days,
            in_transit_assets=in_transit_assets,
            position_states_start=position_states_start,
            position_states_start_date=self.period_start,
            position_states_end=position_states_end,
            internal_asset_transfers=self._internal_asset_transfers(),
            native_cash=self.native_cash,
            marks=AssetMarks(
                mark_series=self.mark_series,
                split_history=self.split_history,
                quote_base_map=self.quote_base_map,
                fx_rate_map=self.fx_rate_map,
                target_currency=self.target_currency,
                first_day=self.date_from,
                last_day=self.date_to,
            ),
            end_state=EngineEndState(
                cumulative_cash=cumulative_cash,
                cumulative_ecf=cumulative_ecf,
                cumulative_qty=dict(cumulative_qty),
                wac_pool_qty={key: step.quantity for key, step in cost_pool.items()},
                wac_pool_cost={key: step.cost_report for key, step in cost_pool.items()},
                capital_pool=dict(K),
                returns_pool=dict(R),
                withdrawn_pool=W,
                cumulative_cash_by_broker=dict(cumulative_cash_by_broker),
                cumulative_ecf_by_broker=dict(cumulative_ecf_by_broker),
            ),
            scope_broker_ids=list({ctxn.tx.broker_id for ctxn in self.classified_txs}),
            target_currency=self.target_currency,
            date_from=self.date_from,
            date_to=self.date_to,
            average_costs=dict(self.average_costs),
            realized_sales=realized_sales,
            market_value_transfers=market_value_transfers,
            missing_fx={pair: set(dates) for pair, dates in self._missing_fx.items()},
            asset_types=dict(self.asset_types),
            asset_classifications=dict(self.asset_classifications),
        )

    # ── Helper methods ──

    @staticmethod
    def _extend_frame(
        key: tuple[int, int],
        day: date_type,
        qty: Decimal,
        valuation: ValuationResult,
        position_cost: CostStep | None,
        cost_basis: Decimal,
        open_frames: dict[tuple[int, int], tuple[date_type, tuple]],
        closed_frames: dict[tuple[int, int], list[PositionFrame]],
    ) -> None:
        """Carry the position's open frame through ``day``, or close it the day before and open one when a value changed.

        The values are those of ``_build_position_state`` for the day (the same valuation and cost the day's totals sum).
        Values are compared with their exponent, so a frame holds exactly the Decimals of each of its days.
        """
        cost_complete = position_cost.report_complete if position_cost is not None else True
        unrealized = unrealized_gain(valuation.market_value, cost_basis if cost_complete else None)
        values = (qty, valuation.market_value, cost_basis, cost_complete, valuation.source, unrealized)
        opened = open_frames.get(key)
        if opened is not None:
            if _exact(opened[1]) == _exact(values):
                return
            closed_frames[key].append(DailyStateBuilder._frame(key, opened[0], day - timedelta(days=1), opened[1]))
        open_frames[key] = (day, values)

    @staticmethod
    def _frame(key: tuple[int, int], start: date_type, end: date_type, values: tuple) -> PositionFrame:
        asset_id, broker_id = key
        quantity, market_value, cost_basis, cost_complete, source, unrealized = values
        return PositionFrame(
            broker_id=broker_id,
            asset_id=asset_id,
            start=start,
            end=end,
            quantity=quantity,
            market_value=market_value,
            cost_basis=cost_basis,
            cost_complete=cost_complete,
            valuation_source=source,
            unrealized_pnl=unrealized,
        )

    def _segments(self, computed: list[DailyPortfolioState]) -> DailyStates:
        """The computed states from date_from on as segments: each holds up to the day before the next, the last one to
        date_to. date_from is always computed (``_collect_dirty_days``), so the segments cover ``[date_from, date_to]``."""
        if not computed:
            return DailyStates()
        ends = [state.date - timedelta(days=1) for state in computed[1:]] + [self.date_to]
        return DailyStates(StateSegment(start=state.date, end=end, state=state) for state, end in zip(computed, ends, strict=True))

    def _build_position_state(
        self,
        asset_id: int,
        broker_id: int,
        qty: Decimal,
        dt: date_type,
        cost_pool: dict[tuple[int, int], CostStep],
    ) -> DailyPositionState:
        """Build a DailyPositionState for one position at a given date."""
        zero = Decimal("0")
        asset_currency = self.asset_currencies.get(asset_id, self.target_currency)
        position_cost = cost_pool.get((asset_id, broker_id))
        if position_cost is None:
            cost_basis = zero
            cost_complete = True
            wac_val: Decimal | None = zero
            wac_asset: Decimal | None = zero
        else:
            cost_basis = position_cost.cost_report_for(qty)
            cost_complete = position_cost.report_complete
            wac_val = position_cost.unit_cost_report if cost_complete else None
            wac_asset = position_cost.unit_cost_asset if position_cost.asset_complete else None

        valuation = self._value_held_position(asset_id, broker_id, qty, dt, cost_pool)
        unrealized = unrealized_gain(valuation.market_value, cost_basis if cost_complete else None)

        return DailyPositionState(
            date=dt,
            broker_id=broker_id,
            asset_id=asset_id,
            quantity=qty,
            valuation_effective_unit_price=valuation.effective_unit_price,
            valuation_effective_currency=valuation.effective_currency,
            valuation_reference_date=valuation.reference_date,
            valuation_reference_unit_price=valuation.reference_unit_price,
            valuation_reference_currency=valuation.reference_currency,
            valuation_source=valuation.source,
            valuation_split_adjusted=valuation.split_adjusted,
            valuation_stale=valuation.stale,
            missing_fx_pair=valuation.missing_fx_pair,
            market_value=valuation.market_value,
            wac=wac_val,
            wac_currency=self.target_currency,
            cost_basis=cost_basis,
            unrealized_pnl=unrealized,
            asset_currency=asset_currency,
            wac_asset=wac_asset,
            cost_complete=cost_complete,
        )

    def _next_cost_step(self, key: tuple[int, int], tx: Transaction, tx_qty: Decimal) -> CostStep | None:
        """The average-cost step of ``tx``: the next one of its position, in replay order.

        build_cost_positions() feeds compute_average_costs the same transactions, in the same
        order, that the replay visits; a mismatch is a bug, never data, so it raises.
        """
        if tx_qty == 0:
            return None  # an owner's 0% share moves nothing
        average_cost = self.average_costs.get(key)
        index = self._cost_cursor.get(key, 0)
        if average_cost is None or index >= len(average_cost.steps):
            raise RuntimeError(f"no average-cost step for transaction {tx.id} of position {key}")
        step = average_cost.steps[index]
        if step.movement.movement_id != tx.id or step.movement.date != tx.date:
            raise RuntimeError(f"average-cost steps out of replay order at transaction {tx.id} of position {key}")
        self._cost_cursor[key] = index + 1
        return step

    def _realized_sale(self, ctxn: ClassifiedTransaction, tx_qty: Decimal, held_qty: Decimal, cost: Decimal, previous: CostStep | None) -> RealizedSale:
        """The units held a SELL gave up (``held_qty`` of its ``tx_qty``): their part of its proceeds, converted at its date,
        and the historical cost they took from the pool."""
        tx = ctxn.tx
        proceeds: Decimal | None = Decimal("0")
        if tx.amount:
            converted = self._convert_movement(abs(tx.amount), tx.currency or self.target_currency, tx.date)
            proceeds = _part(converted * ctxn.share, held_qty, tx_qty) if converted is not None else None
        return self._realized_disposal(ctxn, held_qty, cost, previous, proceeds)

    @staticmethod
    def _realized_buy_back(ctxn: ClassifiedTransaction, covered: ShortCovered) -> RealizedSale:
        """What buying back a short realized: the basis its sale had brought in, against what the units cost now."""
        tx = ctxn.tx
        return RealizedSale(
            transaction_id=tx.id,
            asset_id=tx.asset_id,
            broker_id=tx.broker_id,
            date=tx.date,
            quantity=covered.quantity,
            proceeds=covered.proceeds_report,
            cost=covered.cost_report if covered.cost_report is not None else Decimal("0"),
            cost_complete=covered.complete,
            buy_back=True,
        )

    def _realized_disposal(self, ctxn: ClassifiedTransaction, tx_qty: Decimal, cost: Decimal, previous: CostStep | None, proceeds: Decimal | None) -> RealizedSale:
        """A disposal the engine replays: its proceeds (None when they could not be converted) against the historical cost it took from the pool."""
        tx = ctxn.tx
        return RealizedSale(
            transaction_id=tx.id,
            asset_id=tx.asset_id,
            broker_id=tx.broker_id,
            date=tx.date,
            quantity=abs(tx_qty),
            proceeds=proceeds,
            cost=cost,
            cost_complete=previous.report_complete if previous is not None else True,
        )

    def _add_unrealized_part(
        self,
        parts: dict[str, list[Decimal]],
        asset_id: int,
        qty: Decimal,
        market_value: Decimal | None,
        cost_report: Decimal,
        position_cost: CostStep | None,
        day: date_type,
        *,
        at_cost: bool = False,
    ) -> None:
        """Add one position's MV − C_T to its asset currency's [asset, fx, unsplit] parts (see UnrealizedSplit).

        A position valued at its book cost (``at_cost``) has no unrealized result, neither from a price nor
        from a rate: it adds nothing, though its currency keeps its entry.
        """
        zero = Decimal("0")
        asset_currency = self.asset_currencies.get(asset_id, self.target_currency)
        part = parts.setdefault(asset_currency, [zero, zero, zero])
        if at_cost:
            return
        value = market_value if market_value is not None else zero
        if asset_currency == self.target_currency:
            part[0] += unrealized_gain(value, cost_report)
            return
        rate = self.fx_rate_map.get((asset_currency, self.target_currency, day))
        if position_cost is None:
            cost_asset: Decimal | None = zero
            complete = True
        else:
            cost_asset = position_cost.cost_asset_for(qty)
            complete = position_cost.report_complete and position_cost.asset_complete
        if market_value is None or rate is None or cost_asset is None or not complete:
            part[2] += unrealized_gain(value, cost_report)
            return
        cost_at_today_rate = cost_asset * rate
        part[0] += unrealized_gain(market_value, cost_at_today_rate)
        part[1] += cost_at_today_rate - cost_report
