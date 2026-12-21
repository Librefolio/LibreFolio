"""The rows of a lots analysis built from one replay: lot summaries, Gantt segments, the timeline events, the
data-quality report.

A mixin of :class:`~backend.app.services.portfolio.lots_analysis_service.LotsAnalysisService` (lane K8 of 1.5 cut it out
of that module, bodies unchanged).
"""

from __future__ import annotations

from datetime import date as date_type
from decimal import Decimal
from types import MappingProxyType
from typing import Mapping, Sequence

from backend.app.schemas.portfolio.data_quality import DataQualityIssue, DataQualityReport, IssueCode, IssueDomain, IssueSeverity
from backend.app.schemas.portfolio.lots import GanttSegmentSchema, LotSummarySchema, LotTimelineEventKind, LotTimelineEventSchema
from backend.app.services.financial_math.fifo.models import (
    EconomicAllocationGroup,
    FifoDataQualityIssue,
    FifoEngineResult,
    FifoEvent,
    FifoLot,
    FragmentInterval,
    LotClosure,
    LotStateChange,
    LotStateKey,
    fails_the_replay,
)
from backend.app.services.financial_math.lots.conversions import FxRateResolver, convert_closure
from backend.app.services.financial_math.lots.cost_basis import LotCostBasis
from backend.app.services.financial_math.lots.economic_events import NOTHING_WITHHELD, WithheldEconomics
from backend.app.services.financial_math.lots.histories import (
    fragment_active_on_date,
    known_buyback_cost,
    known_cumulative_proceeds,
    known_realized_pnl,
)
from backend.app.services.financial_math.lots.prices import opening_reference_price
from backend.app.services.financial_math.lots.scope_boundary import BoundaryDirection, BoundaryLeg
from backend.app.services.financial_math.lots.summary import lot_state_unit_cost, lot_summary_figures
from backend.app.services.financial_math.price_marks import AssetPriceSeries

_WARNING_ISSUE_CODES = {
    IssueCode.REFERENCE_PRICE_FALLBACK,
    IssueCode.REFERENCE_PRICE_UNAVAILABLE,
    IssueCode.CURRENT_PRICE_ASSUMED_AT_COST,
    IssueCode.ASSET_INCOME_NO_ELIGIBLE_LOTS,
    IssueCode.ASSET_COST_NO_ELIGIBLE_LOTS,
    IssueCode.ASSET_COST_LINKED_PARENT_AFTER_RANGE,
    IssueCode.ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS,
}

# Issues that only inform: a consequence of a view the user chose (STK-3), not a data error
_INFO_ISSUE_CODES = {IssueCode.REWARD_NOT_MERGED_NO_OPEN_LOT}

_ORPHAN_ISSUE_CODES = {
    IssueCode.ASSET_INCOME_NO_ELIGIBLE_LOTS,
    IssueCode.ASSET_COST_NO_ELIGIBLE_LOTS,
    IssueCode.ASSET_COST_LINKED_PARENT_AFTER_RANGE,
    IssueCode.ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS,
}

_NO_BOUNDARY_LEGS: Mapping[int, BoundaryLeg] = MappingProxyType({})

_NO_FRAGMENT_BROKERS: Mapping[str, int | None] = MappingProxyType({})

_NO_TRANSFER_BROKERS: Mapping[int, tuple[int | None, int | None]] = MappingProxyType({})

_NO_LOT_STATES: Mapping[LotStateKey, LotStateChange] = MappingProxyType({})

_NO_COST_BASES: Mapping[int, LotCostBasis] = MappingProxyType({})


def _lot_opening_kinds(engine_result: FifoEngineResult) -> dict[int, LotTimelineEventKind]:
    """The kind of the event that opened each lot (STK-2c): its opening transaction's first classified event.

    The same source as the timeline's opening row: a BUY, a REWARD, an ADJUSTMENT_IN (a SELL for a short lot); a
    REWARD_MERGE that found no lot held the day before opened a lot of its own, a REWARD. A transaction that opened no lot
    is never asked for.
    """
    kinds: dict[int, LotTimelineEventKind] = {}
    for event in engine_result.classified_events:
        if event.transaction_id in kinds:
            continue
        kind = "REWARD" if event.kind == "REWARD_MERGE" else event.kind
        if kind in LotTimelineEventKind.__members__:
            kinds[event.transaction_id] = LotTimelineEventKind(kind)
    return kinds


def _message_key_for_issue(code: IssueCode) -> str:
    mapping = {
        IssueCode.REFERENCE_PRICE_FALLBACK: "dataQuality.referencePriceFallback",
        IssueCode.REFERENCE_PRICE_UNAVAILABLE: "dataQuality.referencePriceUnavailable",
        IssueCode.SHORT_TRANSFER_NOT_SUPPORTED: "dataQuality.shortTransferNotSupported",
        IssueCode.SHORT_ADJUSTMENT_NOT_SUPPORTED: "dataQuality.shortAdjustmentNotSupported",
        IssueCode.FIFO_SOURCE_QUANTITY_MISSING: "dataQuality.fifoSourceQuantityMissing",
        IssueCode.TRANSFER_PAIR_MISSING: "dataQuality.transferPairMissing",
        IssueCode.CURRENT_PRICE_ASSUMED_AT_COST: "dataQuality.currentPriceAssumedAtCost",
        IssueCode.ASSET_INCOME_NO_ELIGIBLE_LOTS: "dataQuality.assetIncomeNoEligibleLots",
        IssueCode.ASSET_COST_NO_ELIGIBLE_LOTS: "dataQuality.assetCostNoEligibleLots",
        IssueCode.ASSET_COST_LINKED_PARENT_AFTER_RANGE: "dataQuality.assetCostLinkedParentAfterRange",
        IssueCode.ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS: "dataQuality.assetCostLinkedIncomeNoEligibleLots",
        IssueCode.REWARD_NOT_MERGED_NO_OPEN_LOT: "dataQuality.rewardNotMergedNoOpenLot",
    }
    return mapping[code]


def _boundary_direction(legs: Mapping[int, BoundaryLeg], transaction_id: int) -> BoundaryDirection | None:
    """J-48: the direction of a TRANSFER leg read at the scope's edge, for its rows' label; None for any other row."""
    leg = legs.get(transaction_id)
    return leg.direction if leg is not None else None


def _transfer_brokers(events: Sequence[FifoEvent]) -> dict[int, tuple[int | None, int | None]]:
    """The brokers of each TRANSFER pair the replay classified: ``pair id`` → (source, destination) (J-68)."""
    return {event.pair_id: (event.source_broker_id, event.destination_broker_id) for event in events if event.kind == "TRANSFER_DEPART" and event.pair_id is not None}


def _lot_state_fields(changes: Mapping[LotStateKey, LotStateChange], key: LotStateKey, lot: FifoLot, fx_resolver: FxRateResolver) -> dict[str, Decimal | None]:
    """The lot's state before and after the row's transaction (L4), from the replay's record: its open units and their unit
    cost, converted at the rate of the lot's opening date (decision 26, the rate of every other cost of the lot). All
    None when the replay recorded nothing under ``key``."""
    change = changes.get(key)
    if change is None:
        return {"lot_quantity_before": None, "lot_quantity_after": None, "lot_unit_cost_before": None, "lot_unit_cost_after": None}
    return {
        "lot_quantity_before": change.before.quantity if change.before is not None else None,
        "lot_quantity_after": change.after.quantity,
        "lot_unit_cost_before": fx_resolver.convert(lot_state_unit_cost(change.before), lot.currency, lot.opening_date),
        "lot_unit_cost_after": fx_resolver.convert(lot_state_unit_cost(change.after), lot.currency, lot.opening_date),
    }


def _whole_split_changes(result: FifoEngineResult) -> Mapping[LotStateKey, LotStateChange]:
    """The replay's record, with every row of one split reading the state of the whole split.

    A split of the asset is one event stored as one ADJUSTMENT row per broker: the replay records each row on its own, so
    a lot held at two brokers would read a mixed state between them (units split at one broker, not yet at the other),
    and a lot the second row finds already split (in transit) would read nothing. Each of those rows reads instead the
    lot's state before the event's first row and after its last, in the replay's order.
    """
    rows_by_split: dict[int, list[int]] = {}
    for event in result.classified_events:
        if event.kind == "SPLIT" and event.asset_event_id is not None:
            rows_by_split.setdefault(event.asset_event_id, []).append(event.transaction_id)
    changes = dict(result.lot_state_changes)
    for transaction_ids in rows_by_split.values():
        lot_ids = {lot_id for (event_id, lot_id, leg) in result.lot_state_changes if leg is None and event_id in transaction_ids}
        for lot_id in lot_ids:
            recorded = [result.lot_state_changes[(transaction_id, lot_id, None)] for transaction_id in transaction_ids if (transaction_id, lot_id, None) in result.lot_state_changes]
            whole = LotStateChange(before=recorded[0].before, after=recorded[-1].after)
            for transaction_id in transaction_ids:
                changes[(transaction_id, lot_id, None)] = whole
    return changes


def _parse_transfer_pair_id(fragment_id: str) -> int:
    marker = "/transfer:"
    if marker not in fragment_id:
        raise ValueError(f"Fragment id does not contain transfer pair marker: {fragment_id}")
    suffix = fragment_id.split(marker, maxsplit=1)[1]
    raw_pair_id = suffix.split("/", maxsplit=1)[0]
    return int(raw_pair_id)


class LotsAnalysisRowsMixin:
    """The rows of an analysis, from one matching method's replay: summaries, segments, events, data quality."""

    def _build_lot_summaries(  # noqa: C901 — flat per-lot field packing, valuation-variant if/elif
        self,
        *,
        engine_result: FifoEngineResult,
        lots_by_id: dict[int, FifoLot],
        selected_ids: Sequence[int],
        fx_resolver: FxRateResolver,
        market_prices: dict[date_type, Decimal | None],
        price_series: AssetPriceSeries,
        closures_by_lot: dict[int, list[LotClosure]],
        income_by_lot: dict[int, Decimal],
        fees_by_lot: dict[int, Decimal],
        taxes_by_lot: dict[int, Decimal],
        estimated_mode: bool,
        quote_base_quantity: int,
        analysis_end: date_type,
        withheld: WithheldEconomics = NOTHING_WITHHELD,
        cost_bases: Mapping[int, LotCostBasis] = _NO_COST_BASES,
    ) -> list[LotSummarySchema]:
        latest_market_price = market_prices.get(max(market_prices)) if market_prices else None
        out: list[LotSummarySchema] = []
        opening_kinds = _lot_opening_kinds(engine_result)
        for lot_id in selected_ids:
            lot = lots_by_id[lot_id]
            cost_basis = cost_bases.get(lot_id, LotCostBasis.KNOWN)
            # EX-L1: the engine's 0 of a lot whose cost is not known means «not known»: no cost, no unit cost, no result
            cost_unknown = cost_basis is LotCostBasis.UNKNOWN
            current_custody = [
                {
                    "broker_id": fragment.broker_id,
                    "custody_type": fragment.custody_type,
                    "quantity": fragment.quantity,
                }
                for fragment in engine_result.active_fragments(lot_id=lot_id)
            ]
            known_proceeds = known_cumulative_proceeds(lot, closures_by_lot.get(lot_id, []), fx_resolver)
            # A short lot's closing purchases (0 for a long lot): its P&L is what it sold minus what it bought back.
            known_buybacks = known_buyback_cost(lot, closures_by_lot.get(lot_id, []), fx_resolver)
            converted_original_cost = None if cost_unknown else fx_resolver.convert(lot.original_cost, lot.currency, lot.opening_date)
            opening_unit_price = None if cost_unknown else fx_resolver.convert(lot.opening_unit_price, lot.currency, lot.opening_date)
            raw_reference_price, raw_reference_currency, reference_date, reference_price_source = opening_reference_price(lot, price_series, quote_base_quantity)
            reference_unit_price = fx_resolver.convert(raw_reference_price, raw_reference_currency, reference_date)
            lot_realized_pnl = None if cost_unknown else known_realized_pnl(lot, closures_by_lot.get(lot_id, []), fx_resolver)
            # A lot reached by an economic pool without a rate has that income, fee or tax unknown.
            asset_income = None if lot_id in withheld.income_from else income_by_lot.get(lot_id, Decimal("0"))
            allocated_fees = None if lot_id in withheld.fees_from else fees_by_lot.get(lot_id, Decimal("0"))
            allocated_taxes = None if lot_id in withheld.taxes_from else taxes_by_lot.get(lot_id, Decimal("0"))
            closing_date = None
            if lot.open_quantity == Decimal("0"):
                lot_closures = closures_by_lot.get(lot_id, [])
                if lot_closures:
                    closing_date = max(closure.close_date for closure in lot_closures)
            # Every figure reads converted amounts only (financial_math.lots.summary): a missing rate leaves it
            # unknown, never computed from the native cost, proceeds, realized P&L, income or costs.
            figures = lot_summary_figures(
                lot=lot,
                original_cost=converted_original_cost,
                opening_unit_price=opening_unit_price,
                known_proceeds=known_proceeds,
                known_buybacks=known_buybacks,
                realized_pnl=lot_realized_pnl,
                latest_market_price=latest_market_price,
                reference_unit_price=reference_unit_price,
                income=asset_income,
                fees=allocated_fees,
                taxes=allocated_taxes,
                estimated_mode=estimated_mode,
                quote_base_quantity=quote_base_quantity,
                closing_date=closing_date,
                analysis_end=analysis_end,
                cost_basis=cost_basis,
            )
            out.append(
                LotSummarySchema(
                    lot_id=lot.lot_id,
                    opening_transaction_id=lot.opening_transaction_id,
                    opening_kind=opening_kinds.get(lot.opening_transaction_id),
                    asset_id=lot.asset_id,
                    direction=lot.direction,
                    opening_broker_id=lot.opening_broker_id,
                    opening_date=lot.opening_date,
                    closing_date=closing_date,
                    opening_unit_price=opening_unit_price,
                    original_quantity=lot.original_quantity,
                    original_cost=converted_original_cost,
                    currency=lot.currency,
                    open_quantity=lot.open_quantity,
                    realized_quantity=lot.realized_quantity,
                    realized_pnl=lot_realized_pnl,
                    cumulative_proceeds=known_proceeds,
                    reference_unit_price=reference_unit_price,
                    # T-B6: a reference that could not be converted has no source, as in the return history.
                    reference_price_source=reference_price_source if reference_unit_price is not None else None,
                    states=sorted(engine_result.get_lot_states(lot_id)),
                    current_custody=current_custody,
                    open_value=figures.open_value,
                    total_value=figures.total_value,
                    pnl=figures.pnl,
                    relative_return=figures.relative_return,
                    asset_income=asset_income,
                    market_pnl=figures.market_pnl,
                    total_pnl=figures.total_pnl,
                    cash_yield=figures.cash_yield,
                    total_return=figures.total_return,
                    annualized_return=figures.annualized_return,
                    value_source=figures.value_source,
                    allocated_fees=allocated_fees,
                    allocated_taxes=allocated_taxes,
                    net_total_pnl=figures.net_total_pnl,
                    net_total_return=figures.net_total_return,
                    total_unit_value=figures.total_unit_value,
                    net_metrics_status="UNAVAILABLE" if withheld.reaches(lot_id) else "AVAILABLE",
                    cost_basis=cost_basis,
                )
            )
        return out

    def _build_gantt_segments(
        self,
        fragments: Sequence[FragmentInterval],
        selected_ids: Sequence[int],
        lots_by_id: dict[int, FifoLot],
        fx_resolver: FxRateResolver,
    ) -> list[GanttSegmentSchema]:
        out: list[GanttSegmentSchema] = []
        selected = set(selected_ids)
        for fragment in fragments:
            if fragment.lot_id not in selected:
                continue
            lot = lots_by_id[fragment.lot_id]
            converted_unit_price = fx_resolver.convert(fragment.unit_price, lot.currency, fragment.start_date)
            out.append(
                GanttSegmentSchema(
                    fragment_id=fragment.fragment_id,
                    lot_id=fragment.lot_id,
                    direction=fragment.direction,
                    custody_type=fragment.custody_type,
                    broker_id=fragment.broker_id,
                    source_broker_id=fragment.source_broker_id,
                    destination_broker_id=fragment.destination_broker_id,
                    quantity=fragment.quantity,
                    unit_price=converted_unit_price,
                    start_date=fragment.start_date,
                    end_date=fragment.end_date,
                )
            )
        return out

    def _build_lot_event_rows(
        self,
        *,
        engine_result: FifoEngineResult,
        selected_ids: Sequence[int],
        fx_resolver: FxRateResolver,
        lots_by_id: dict[int, FifoLot],
        boundary_legs: Mapping[int, BoundaryLeg] = _NO_BOUNDARY_LEGS,
    ) -> list[LotTimelineEventSchema]:
        selected = set(selected_ids)
        rows: list[LotTimelineEventSchema] = []
        rows.extend(self._build_opening_and_split_rows(engine_result, selected, fx_resolver, lots_by_id, boundary_legs))
        lot_states = engine_result.lot_state_changes
        rows.extend(self._build_transfer_rows(engine_result.fragment_intervals, selected, lots_by_id, fx_resolver, transfer_brokers=_transfer_brokers(engine_result.classified_events), lot_states=lot_states))
        fragment_brokers = {fragment.fragment_id: fragment.broker_id for fragment in engine_result.fragment_intervals}
        rows.extend(self._build_closure_rows(engine_result.closures, selected, lots_by_id, fx_resolver, boundary_legs, fragment_brokers=fragment_brokers, lot_states=lot_states))
        # A departure reads before the arrival of a move that takes one day (J-68): both rows carry the pair id as their
        # transaction id, so the name of the kind would put the arrival first.
        return sorted(rows, key=lambda row: (row.date, row.lot_id, row.transaction_id, row.kind != LotTimelineEventKind.TRANSFER_DEPART, row.kind))

    def _build_opening_and_split_rows(
        self,
        engine_result: FifoEngineResult,
        selected: set[int],
        fx_resolver: FxRateResolver,
        lots_by_id: dict[int, FifoLot],
        boundary_legs: Mapping[int, BoundaryLeg] = _NO_BOUNDARY_LEGS,
    ) -> list[LotTimelineEventSchema]:
        rows: list[LotTimelineEventSchema] = []
        split_states = _whole_split_changes(engine_result)
        for event in engine_result.classified_events:
            # A REWARD_MERGE that found no lot held the day before opened a lot of its own (STK-3): its opening row
            if event.kind in {"BUY", "REWARD", "ADJUSTMENT_IN"} or (event.kind == "REWARD_MERGE" and event.transaction_id in lots_by_id):
                lot_id = event.transaction_id
                if lot_id not in selected:
                    continue
                # The opening price is in the lot's currency: a BUY's own, the cost basis's for a priced ADJUSTMENT.
                lot = lots_by_id[lot_id]
                converted_unit_price = fx_resolver.convert(event.unit_price, lot.currency, event.date)
                # V11: the value the lot opened at, the summary's original cost, in the same currency as the price.
                opening_value = fx_resolver.convert(lot.original_cost, lot.currency, lot.opening_date)
                rows.append(
                    LotTimelineEventSchema(
                        lot_id=lot_id,
                        date=event.date,
                        kind=LotTimelineEventKind.REWARD if event.kind == "REWARD_MERGE" else LotTimelineEventKind(event.kind),
                        transaction_id=event.transaction_id,
                        related_transaction_id=event.pair_id,
                        broker_id=event.broker_id,
                        source_broker_id=event.source_broker_id,
                        destination_broker_id=event.destination_broker_id,
                        fragment_id=None,
                        quantity=event.quantity or Decimal("0"),
                        unit_price=converted_unit_price,
                        open_unit_price=None,
                        close_unit_price=None,
                        realized_pnl=None,
                        proceeds=None,
                        ratio=event.ratio,
                        opening_value=opening_value,
                        scope_boundary=_boundary_direction(boundary_legs, event.transaction_id),
                        **_lot_state_fields(engine_result.lot_state_changes, (event.transaction_id, lot_id, None), lot, fx_resolver),
                    )
                )
            elif event.kind == "SPLIT":
                impacted_lot_ids = self._impacted_lot_ids_for_split(event, engine_result.fragment_intervals)
                for lot_id in sorted(impacted_lot_ids & selected):
                    rows.append(
                        LotTimelineEventSchema(
                            lot_id=lot_id,
                            date=event.date,
                            kind=LotTimelineEventKind.SPLIT,
                            transaction_id=event.transaction_id,
                            related_transaction_id=None,
                            broker_id=event.broker_id,
                            source_broker_id=None,
                            destination_broker_id=None,
                            fragment_id=None,
                            quantity=lots_by_id[lot_id].open_quantity,
                            unit_price=None,
                            open_unit_price=None,
                            close_unit_price=None,
                            realized_pnl=None,
                            proceeds=None,
                            ratio=event.ratio,
                            **_lot_state_fields(split_states, (event.transaction_id, lot_id, None), lots_by_id[lot_id], fx_resolver),
                        )
                    )
        # STK-3: in the MERGED view each lot a reward joined gets a row, like a split's: quantity × ratio, cost unchanged
        for merge in engine_result.reward_merges:
            if merge.lot_id not in selected:
                continue
            rows.append(
                LotTimelineEventSchema(
                    lot_id=merge.lot_id,
                    date=merge.date,
                    kind=LotTimelineEventKind.REWARD_MERGE,
                    transaction_id=merge.transaction_id,
                    related_transaction_id=None,
                    broker_id=merge.broker_id,
                    source_broker_id=None,
                    destination_broker_id=None,
                    fragment_id=None,
                    quantity=merge.added_quantity,
                    unit_price=None,
                    open_unit_price=None,
                    close_unit_price=None,
                    realized_pnl=None,
                    proceeds=None,
                    ratio=merge.ratio,
                    **_lot_state_fields(engine_result.lot_state_changes, (merge.transaction_id, merge.lot_id, None), lots_by_id[merge.lot_id], fx_resolver),
                )
            )
        return rows

    def _build_transfer_rows(
        self,
        fragments: Sequence[FragmentInterval],
        selected: set[int],
        lots_by_id: dict[int, FifoLot],
        fx_resolver: FxRateResolver,
        *,
        transfer_brokers: Mapping[int, tuple[int | None, int | None]] = _NO_TRANSFER_BROKERS,
        lot_states: Mapping[LotStateKey, LotStateChange] = _NO_LOT_STATES,
    ) -> list[LotTimelineEventSchema]:
        """The TRANSFER rows of the history, off the fragments of the replay.

        A move that takes days leaves an IN_TRANSIT fragment, which names its source and destination: one departure row
        and one arrival row. A move that leaves and arrives on one day leaves only its destination piece, which names
        neither; the pair's brokers come from ``transfer_brokers`` (the engine's classified events, ``pair id`` →
        (source, destination), J-68) and give it the same two rows, on that day. A piece whose pair is not in
        ``transfer_brokers`` (a leg read at the scope's edge, whose partner sits outside it) keeps its one arrival row and
        invents no origin.
        """
        rows: list[LotTimelineEventSchema] = []
        fragment_ids = {fragment.fragment_id for fragment in fragments}
        earliest_by_fragment: dict[str, FragmentInterval] = {}
        for fragment in fragments:
            previous = earliest_by_fragment.get(fragment.fragment_id)
            if previous is None or fragment.start_date < previous.start_date:
                earliest_by_fragment[fragment.fragment_id] = fragment
        for fragment_id, fragment in earliest_by_fragment.items():
            if fragment.lot_id not in selected or "/transfer:" not in fragment_id:
                continue
            lot = lots_by_id[fragment.lot_id]
            converted_unit_price = fx_resolver.convert(fragment.unit_price, lot.currency, fragment.start_date)
            if fragment.custody_type == "IN_TRANSIT":
                transfer_pair_id = _parse_transfer_pair_id(fragment_id)
                rows.append(
                    LotTimelineEventSchema(
                        lot_id=fragment.lot_id,
                        date=fragment.start_date,
                        kind=LotTimelineEventKind.TRANSFER_DEPART,
                        transaction_id=transfer_pair_id,
                        related_transaction_id=transfer_pair_id,
                        broker_id=None,
                        source_broker_id=fragment.source_broker_id,
                        destination_broker_id=fragment.destination_broker_id,
                        fragment_id=fragment.fragment_id,
                        quantity=fragment.quantity,
                        unit_price=converted_unit_price,
                        open_unit_price=None,
                        close_unit_price=None,
                        realized_pnl=None,
                        proceeds=None,
                        ratio=None,
                        **_lot_state_fields(lot_states, (transfer_pair_id, fragment.lot_id, "TRANSFER_DEPART"), lot, fx_resolver),
                    )
                )
                # Still in transit at the end of the replay (J-47): no arrival yet.
                if fragment.end_date is None:
                    continue
                rows.append(
                    LotTimelineEventSchema(
                        lot_id=fragment.lot_id,
                        date=fragment.end_date,
                        kind=LotTimelineEventKind.TRANSFER_ARRIVE,
                        transaction_id=transfer_pair_id,
                        related_transaction_id=transfer_pair_id,
                        broker_id=None,
                        source_broker_id=fragment.source_broker_id,
                        destination_broker_id=fragment.destination_broker_id,
                        fragment_id=fragment.fragment_id,
                        quantity=fragment.quantity,
                        unit_price=converted_unit_price,
                        open_unit_price=None,
                        close_unit_price=None,
                        realized_pnl=None,
                        proceeds=None,
                        ratio=None,
                        **_lot_state_fields(lot_states, (transfer_pair_id, fragment.lot_id, "TRANSFER_ARRIVE"), lot, fx_resolver),
                    )
                )
            elif "/to:" in fragment_id and f"lot:{fragment.lot_id}/transfer:{_parse_transfer_pair_id(fragment_id)}/transit" not in fragment_ids:
                transfer_pair_id = _parse_transfer_pair_id(fragment_id)
                source_broker_id, destination_broker_id = transfer_brokers.get(transfer_pair_id, (fragment.source_broker_id, fragment.destination_broker_id))
                if transfer_pair_id in transfer_brokers:
                    rows.append(
                        LotTimelineEventSchema(
                            lot_id=fragment.lot_id,
                            date=fragment.start_date,
                            kind=LotTimelineEventKind.TRANSFER_DEPART,
                            transaction_id=transfer_pair_id,
                            related_transaction_id=transfer_pair_id,
                            broker_id=None,
                            source_broker_id=source_broker_id,
                            destination_broker_id=destination_broker_id,
                            fragment_id=fragment.fragment_id,
                            quantity=fragment.quantity,
                            unit_price=converted_unit_price,
                            open_unit_price=None,
                            close_unit_price=None,
                            realized_pnl=None,
                            proceeds=None,
                            ratio=None,
                            **_lot_state_fields(lot_states, (transfer_pair_id, fragment.lot_id, "TRANSFER_DEPART"), lot, fx_resolver),
                        )
                    )
                rows.append(
                    LotTimelineEventSchema(
                        lot_id=fragment.lot_id,
                        date=fragment.start_date,
                        kind=LotTimelineEventKind.TRANSFER_ARRIVE,
                        transaction_id=transfer_pair_id,
                        related_transaction_id=transfer_pair_id,
                        broker_id=fragment.broker_id,
                        source_broker_id=source_broker_id,
                        destination_broker_id=destination_broker_id,
                        fragment_id=fragment.fragment_id,
                        quantity=fragment.quantity,
                        unit_price=converted_unit_price,
                        open_unit_price=None,
                        close_unit_price=None,
                        realized_pnl=None,
                        proceeds=None,
                        ratio=None,
                        **_lot_state_fields(lot_states, (transfer_pair_id, fragment.lot_id, "TRANSFER_ARRIVE"), lot, fx_resolver),
                    )
                )
        return rows

    def _build_closure_rows(
        self,
        closures: Sequence[LotClosure],
        selected: set[int],
        lots_by_id: dict[int, FifoLot],
        fx_resolver: FxRateResolver,
        boundary_legs: Mapping[int, BoundaryLeg] = _NO_BOUNDARY_LEGS,
        *,
        fragment_brokers: Mapping[str, int | None] = _NO_FRAGMENT_BROKERS,
        lot_states: Mapping[LotStateKey, LotStateChange] = _NO_LOT_STATES,
    ) -> list[LotTimelineEventSchema]:
        rows: list[LotTimelineEventSchema] = []
        for closure in closures:
            if closure.lot_id not in selected:
                continue
            lot = lots_by_id[closure.lot_id]
            converted = convert_closure(closure, lot, fx_resolver)
            # §29: the broker the units leave, the closed fragment's; the opening broker only for a fragment without one
            # (in transit) or unknown. A lot moved to B and sold there reads «SELL B», not the broker it was bought at.
            closing_broker_id = fragment_brokers.get(closure.fragment_id)
            rows.append(
                LotTimelineEventSchema(
                    lot_id=closure.lot_id,
                    date=closure.close_date,
                    kind=LotTimelineEventKind(closure.close_reason),
                    transaction_id=closure.transaction_id,
                    related_transaction_id=None,
                    broker_id=closing_broker_id if closing_broker_id is not None else lot.opening_broker_id,
                    source_broker_id=None,
                    destination_broker_id=None,
                    fragment_id=closure.fragment_id,
                    quantity=closure.quantity,
                    unit_price=converted.close_unit_price,
                    open_unit_price=converted.open_unit_price,
                    close_unit_price=converted.close_unit_price,
                    realized_pnl=converted.realized_pnl,
                    proceeds=converted.proceeds,
                    ratio=None,
                    scope_boundary=_boundary_direction(boundary_legs, closure.transaction_id),
                    **_lot_state_fields(lot_states, (closure.transaction_id, closure.lot_id, None), lot, fx_resolver),
                )
            )
        return rows

    def _build_data_quality_report(
        self,
        issues: Sequence[FifoDataQualityIssue],
        groups: Sequence[EconomicAllocationGroup] = (),
        withheld: WithheldEconomics = NOTHING_WITHHELD,
        *,
        dates_by_id: Mapping[int, date_type] | None = None,
    ) -> DataQualityReport:
        """The engine's issues as data-quality issues.

        An issue that fails the replay also names the date of the row to fix (``transaction_date``, from
        ``dates_by_id``) and says it fails the analysis (``fails_analysis``), so a reader needs no list of codes (J-12).
        """
        mapped = []
        for issue in issues:
            code = IssueCode(issue.code)
            params = self._orphan_issue_params(issue, groups, withheld) if code in _ORPHAN_ISSUE_CODES else issue.params
            if fails_the_replay(issue.code):
                row_date = (dates_by_id or {}).get(issue.transaction_id) if issue.transaction_id is not None else None
                params = {**params, "transaction_date": row_date.isoformat() if row_date is not None else None, "fails_analysis": True}
            mapped.append(
                DataQualityIssue(
                    domain=IssueDomain.PORTFOLIO,
                    code=code,
                    severity=IssueSeverity.INFO if code in _INFO_ISSUE_CODES else IssueSeverity.WARNING if code in _WARNING_ISSUE_CODES else IssueSeverity.ERROR,
                    message_i18n_key=_message_key_for_issue(code),
                    message_params={
                        "transaction_id": issue.transaction_id,
                        "lot_id": issue.lot_id,
                        "broker_id": issue.broker_id,
                        "related_transaction_id": issue.related_transaction_id,
                        **params,
                    },
                )
            )
        return DataQualityReport(issues=mapped)

    @staticmethod
    def _orphan_issue_params(issue: FifoDataQualityIssue, groups: Sequence[EconomicAllocationGroup], withheld: WithheldEconomics) -> Mapping[str, object]:
        """The params of an orphan issue, whose amount is never the native placeholder in the target currency.

        An orphan pool with an event without a rate has no target amount: the engine filled it with the native
        placeholder. Its issue then states the pool in its own currency, the one its amount is known in; the
        message keys keep their names. The issue's transaction is the pool's first source.
        """
        for index in withheld.amount_degraded:
            group = groups[index]
            if not group.operation_allocations and issue.transaction_id in group.source_transaction_ids:
                return {**issue.params, "target_amount": group.native_pool_total, "target_currency": group.native_currency}
        return issue.params

    def _impacted_lot_ids_for_split(self, event: FifoEvent, fragments: Sequence[FragmentInterval]) -> set[int]:
        impacted: set[int] = set()
        for fragment in fragments:
            if not fragment_active_on_date(fragment, event.date):
                continue
            if fragment.custody_type == "BROKER" and fragment.broker_id == event.broker_id:
                impacted.add(fragment.lot_id)
            elif fragment.custody_type == "IN_TRANSIT" and (fragment.source_broker_id == event.broker_id or fragment.destination_broker_id == event.broker_id):
                impacted.add(fragment.lot_id)
        return impacted
