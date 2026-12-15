"""FIFO lot engine: replays the transactions of an asset into lots, fragments, transfers and closures, and allocates income and costs to lots."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_DOWN, Decimal
from typing import Callable, Literal, Sequence

from backend.app.services.financial_math.fifo.eligibility import eligible_income_quantity
from backend.app.services.financial_math.fifo.models import (
    AllocationContext,
    AllocationRule,
    CustodyType,
    Direction,
    EconomicAllocationGroup,
    EconomicEvent,
    EconomicLotAllocation,
    EconomicType,
    FifoDataQualityIssue,
    FifoEngineResult,
    FifoEvent,
    FifoInputTransaction,
    FifoLot,
    FragmentInterval,
    IssueCode,
    LotClosure,
    LotEconomicAccumulators,
    LotMatchingMethod,
    ReferencePriceLookup,
    ReferencePriceResolution,
    RewardAllocation,
    RewardMerge,
    SplitQuantitySnapshot,
    TargetOperationAllocation,
    TransactionLike,
    _require_date,
    _require_decimal,
    _require_id,
)
from backend.app.services.financial_math.income import IN_KIND_INCOME_TYPES, INCOME_TYPES
from backend.app.services.financial_math.splits import is_valid_split_ratio
from backend.app.utils.datetime_utils import day_before

# Tolerance for the split cost invariant (q*p0 = const). Division by a ratio that
# doesn't divide evenly (e.g. a 3:1 split) produces a non-terminating decimal that
# Decimal's default 28-digit context truncates, so unit_price*ratio recombined with
# quantity/ratio can differ from the original cost by a sub-cent amount (~1E-25 for
# typical magnitudes) purely from truncation — not a real bug. A strict `!=` check
# would crash the engine on ordinary, common split ratios. Genuine logic errors
# produce discrepancies many orders of magnitude larger than this tolerance.
_COST_INVARIANT_TOLERANCE = Decimal("0.01")

# The phase of each event kind within one day (``FifoLotEngine._event_sort_key``): transfers at the start of the day,
# then splits, then a reward merged into the lots (MERGED view, STK-3: first of the day's movements, on the lots held the
# day before), then the inflows (BUY, REWARD, ADJUSTMENT_IN), and last the outflows (SELL, ADJUSTMENT_OUT).
_EVENT_PHASES: dict[str, int] = {"TRANSFER_DEPART": 0, "TRANSFER_ARRIVE": 1, "SPLIT": 2, "REWARD_MERGE": 3, "BUY": 4, "REWARD": 4, "ADJUSTMENT_IN": 4, "SELL": 5, "ADJUSTMENT_OUT": 5}
# The significant digits a quantity keeps in the database (``REAL_SIGNIFICANT_DIGITS``): the shares of a merged reward are
# cut at the 15th significant digit of the largest quantity they make, the rest goes to one lot, so every lot keeps a
# quantity a transaction can hold and a sale of it can name. A quantity has no limit on its decimal places since DF-8
# (15/12/2026): before, the shares were cut to the 10 decimal places of the column.
_QUANTITY_SIGNIFICANT_DIGITS = 15


def _share_quantum(largest: Decimal) -> Decimal:
    """The unit the shares are cut to: the 15th significant digit of ``largest``, the largest quantity they make
    (``1E-12`` for 201, ``1E-14`` for 1); 1 for a quantity of 0."""
    if largest == 0:
        return Decimal(1)
    return Decimal(1).scaleb(abs(largest).adjusted() - (_QUANTITY_SIGNIFICANT_DIGITS - 1))


# The income types the economic stage allocates to the lots held the day before (D-1): cash income, and a REWARD's value
# at receipt (income in kind, financial_math.income). A REWARD is never the parent of a linked charge.
_INCOME_ECONOMIC_TYPES = INCOME_TYPES


@dataclass(slots=True)
class _PendingTransferPiece:
    pair_id: int
    lot_id: int
    destination_broker_id: int
    arrival_date: date
    quantity: Decimal
    transit_fragment_id: str | None
    unit_price: Decimal


@dataclass(slots=True)
class _EconomicStageResult:
    """Internal carrier for the post-replay economic allocation outputs."""

    groups: list[EconomicAllocationGroup] = field(default_factory=list)
    accumulators: dict[int, LotEconomicAccumulators] = field(default_factory=dict)
    orphan_income: Decimal = Decimal("0")
    orphan_fees: Decimal = Decimal("0")
    orphan_taxes: Decimal = Decimal("0")


@dataclass(frozen=True, slots=True)
class _IncomeParent:
    """Project 66 (M2, M2b): the income a charge is linked to, as step 0 needs it — from the engine's income event, or
    from the facts the service read when the engine has no event for it (an income of amount 0, M2b)."""

    transaction_id: int
    broker_id: int
    date: date


class FifoLotEngine:
    """Pure event-sourced lot engine for one asset across many brokers, replayed in FIFO or in LIFO.

    ``matching_method`` (default FIFO) is the order in which every outflow of a broker — a sale, an outgoing adjustment,
    a transfer departure, a buy covering a short — takes that broker's open lots (``_broker_fragments``): FIFO the
    oldest lot first, LIFO the most recent, by opening date then lot id. The lots themselves are the same in both.

    Split scope judgement call: only fragments touched by broker with explicit split-linked
    transaction are transformed. Broker-custodied fragments match on `broker_id`; in-transit
    fragments are included only when their source or destination broker matches split broker.

    Transfer judgement call: source/destination direction follows quantity sign, but transit
    window follows chronological `[min(date_a, date_b), max(date_a, date_b))`. To preserve
    half-open intervals for same-day split handling, transfer depart/arrive state transitions
    run at start of day before split events and ordinary transactions.
    """

    def __init__(
        self,
        transactions: Sequence[TransactionLike | FifoInputTransaction],
        broker_shorting: dict[int, bool],
        *,
        split_ratios_by_tx_id: dict[int, Decimal] | None = None,
        split_event_ids_by_tx_id: dict[int, int] | None = None,
        reference_price_lookup: ReferencePriceLookup | None = None,
        economic_events: Sequence[EconomicEvent] = (),
        target_currency: str = "",
        replay_until: date | None = None,
        matching_method: LotMatchingMethod = LotMatchingMethod.FIFO,
        reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT,
    ) -> None:
        normalized = [tx if isinstance(tx, FifoInputTransaction) else FifoInputTransaction.from_transaction(tx) for tx in transactions]
        if not normalized:
            raise ValueError("FifoLotEngine requires at least one transaction")
        asset_ids = {tx.asset_id for tx in normalized}
        if len(asset_ids) != 1:
            raise ValueError(f"FifoLotEngine requires single asset input, got {sorted(asset_ids)}")
        self.asset_id = normalized[0].asset_id
        self.transactions = normalized
        self.broker_shorting = broker_shorting
        self.split_ratios_by_tx_id = split_ratios_by_tx_id or {}
        self.split_event_ids_by_tx_id = split_event_ids_by_tx_id or {}
        self.reference_price_lookup = reference_price_lookup
        self.economic_events = tuple(economic_events)
        self.target_currency = target_currency
        # J-47: the replay stops at this day. An event after it is neither applied nor reported: the arrival of a
        # transfer still in transit then, whose units stay in transit.
        self.replay_until = replay_until
        self.matching_method = LotMatchingMethod(matching_method)
        # STK-3: OWN_LOT gives a REWARD a lot of its own; MERGED spreads its units over the lots the broker held the day before
        self.reward_allocation = RewardAllocation(reward_allocation)
        self._reward_merges: list[RewardMerge] = []
        self._tx_by_id = {tx.id: tx for tx in normalized}
        # Project 66 (M2): the income events by id, the parents a linked charge can follow onto the lots that earned them.
        self._income_by_id = {event.transaction_id: event for event in self.economic_events if event.economic_type in ("DIVIDEND", "INTEREST")}  # a REWARD is never a parent
        self._issues: list[FifoDataQualityIssue] = []
        self._lots: dict[int, FifoLot] = {}
        self._intervals: list[FragmentInterval] = []
        self._active_fragments: dict[str, FragmentInterval] = {}
        self._closures: list[LotClosure] = []
        self._pending_transfers: dict[int, list[_PendingTransferPiece]] = {}
        self._transfer_arrival_dates: dict[int, date] = {}
        self._applied_split_fragments: dict[tuple[int, str], Decimal] = {}
        self._split_quantities_by_transaction_id: dict[int, SplitQuantitySnapshot] = {}
        self._classified_events_cache: list[FifoEvent] | None = None

    def run(self) -> FifoEngineResult:
        events = self.classify_events()
        # One handler per event kind (EventKind); every kind the classification makes has one
        handlers = {
            "BUY": self._apply_buy,
            "SELL": self._apply_sell,
            "REWARD": self._apply_reward,
            "REWARD_MERGE": self._apply_reward_merge,
            "ADJUSTMENT_IN": self._apply_adjustment_in,
            "ADJUSTMENT_OUT": self._apply_adjustment_out,
            "TRANSFER_DEPART": self._apply_transfer_depart,
            "TRANSFER_ARRIVE": self._apply_transfer_arrive,
            "SPLIT": self._apply_split,
        }
        for event in events:
            handlers[event.kind](event)
        economic = self._allocate_economics()
        return FifoEngineResult(
            asset_id=self.asset_id,
            classified_events=events,
            lots=sorted(self._lots.values(), key=lambda lot: (lot.opening_date, lot.lot_id)),
            fragment_intervals=sorted(self._intervals, key=lambda fragment: (fragment.start_date, fragment.fragment_id, fragment.quantity)),
            closures=sorted(self._closures, key=lambda closure: (closure.close_date, closure.transaction_id, closure.lot_id)),
            issues=self._issues,
            split_quantities_by_transaction_id=dict(self._split_quantities_by_transaction_id),
            economic_allocation_groups=economic.groups,
            economic_accumulators_by_lot=economic.accumulators,
            asset_orphan_income=economic.orphan_income,
            asset_orphan_fees=economic.orphan_fees,
            asset_orphan_taxes=economic.orphan_taxes,
            reward_allocation=self.reward_allocation,
            reward_merges=list(self._reward_merges),
        )

    def classify_events(self) -> list[FifoEvent]:  # noqa: C901 — tx-type if/elif dispatch mapping to events
        if self._classified_events_cache is not None:
            return self._classified_events_cache
        events: list[FifoEvent] = []
        processed_transfer_pairs: set[int] = set()
        for tx in self.transactions:
            if tx.id in self.split_ratios_by_tx_id:
                # MF-D4: a SPLIT whose stored ratio is unusable counts as missing — its row stays split-linked (never an
                # ADJUSTMENT), and the lots are not rescaled; the portfolio report names the asset.
                if not is_valid_split_ratio(self.split_ratios_by_tx_id[tx.id]):
                    continue
                events.append(
                    FifoEvent(
                        kind="SPLIT",
                        date=tx.date,
                        transaction_id=tx.id,
                        broker_id=tx.broker_id,
                        quantity=tx.quantity,
                        ratio=self.split_ratios_by_tx_id[tx.id],
                        asset_event_id=self.split_event_ids_by_tx_id.get(tx.id),
                        raw_transaction_ids=(tx.id,),
                    )
                )
                continue
            if tx.type == "TRANSFER":
                pair_id = tx.id if tx.related_transaction_id is None else min(tx.id, tx.related_transaction_id)
                if pair_id in processed_transfer_pairs:
                    continue
                pair = self._resolve_transfer_pair(tx)
                if pair is None:
                    processed_transfer_pairs.add(pair_id)
                    continue
                out_leg, in_leg = pair
                start = min(out_leg.date, in_leg.date)
                end = max(out_leg.date, in_leg.date)
                processed_transfer_pairs.add(min(out_leg.id, in_leg.id))
                depart_transaction_id = min(out_leg.id, in_leg.id) if start == end else (out_leg.id if out_leg.date == start else in_leg.id)
                arrive_transaction_id = max(out_leg.id, in_leg.id) if start == end else (out_leg.id if out_leg.date == end else in_leg.id)
                transfer_pair_id = min(out_leg.id, in_leg.id)
                quantity = abs(out_leg.quantity)
                self._transfer_arrival_dates[transfer_pair_id] = end
                events.append(
                    FifoEvent(
                        kind="TRANSFER_DEPART",
                        date=start,
                        transaction_id=depart_transaction_id,
                        pair_id=transfer_pair_id,
                        source_broker_id=out_leg.broker_id,
                        destination_broker_id=in_leg.broker_id,
                        quantity=quantity,
                        transit_start=start,
                        transit_end=end,
                        raw_transaction_ids=(out_leg.id, in_leg.id),
                    )
                )
                events.append(
                    FifoEvent(
                        kind="TRANSFER_ARRIVE",
                        date=end,
                        transaction_id=arrive_transaction_id,
                        pair_id=transfer_pair_id,
                        source_broker_id=out_leg.broker_id,
                        destination_broker_id=in_leg.broker_id,
                        quantity=quantity,
                        transit_start=start,
                        transit_end=end,
                        raw_transaction_ids=(out_leg.id, in_leg.id),
                    )
                )
                continue
            if tx.type == "BUY":
                events.append(FifoEvent(kind="BUY", date=tx.date, transaction_id=tx.id, broker_id=tx.broker_id, quantity=abs(tx.quantity), unit_price=_unit_price(tx.amount, tx.quantity), raw_transaction_ids=(tx.id,)))
            elif tx.type == "SELL":
                events.append(FifoEvent(kind="SELL", date=tx.date, transaction_id=tx.id, broker_id=tx.broker_id, quantity=abs(tx.quantity), unit_price=_unit_price(tx.amount, tx.quantity), raw_transaction_ids=(tx.id,)))
            elif tx.type == "REWARD" and tx.quantity > Decimal("0"):
                # Income in kind (project 79): a lot opened as a BUY at the value of the units on receipt, the row's
                # per-unit cost_basis_override; without one its cost is unknown and the lot opens at 0
                # (MISSING_COST_BASIS, reported by the average cost).
                reward_unit_price = tx.cost_basis_override if tx.cost_basis_override is not None else Decimal("0")
                # STK-3: in the MERGED view the units join the lots held the day before instead, at no cost
                reward_kind = "REWARD_MERGE" if self.reward_allocation is RewardAllocation.MERGED else "REWARD"
                # A merged reward costs nothing: its units come at no cost (and a lot of its own, with no lot to join, opens at 0)
                events.append(FifoEvent(kind=reward_kind, date=tx.date, transaction_id=tx.id, broker_id=tx.broker_id, quantity=tx.quantity, unit_price=reward_unit_price if reward_kind == "REWARD" else Decimal("0"), raw_transaction_ids=(tx.id,)))
            elif tx.type == "ADJUSTMENT" and tx.quantity > Decimal("0"):
                # A positive ADJUSTMENT that carries a per-unit cost_basis_override opens a lot
                # with a real cost basis (e.g. broker-snapshot imports with a known WAC). Without
                # the override the adjustment remains a zero-cost quantity correction (unchanged).
                adjustment_unit_price = tx.cost_basis_override if tx.cost_basis_override is not None else Decimal("0")
                events.append(FifoEvent(kind="ADJUSTMENT_IN", date=tx.date, transaction_id=tx.id, broker_id=tx.broker_id, quantity=tx.quantity, unit_price=adjustment_unit_price, raw_transaction_ids=(tx.id,)))
            elif tx.type == "ADJUSTMENT" and tx.quantity < Decimal("0"):
                # A negative ADJUSTMENT has no value (N78-1): its units leave at 0 and the lots realize their cost as a
                # loss. Only a scope-boundary reading (J-10) carries a value: the market price of its day, or each
                # fragment's own FIFO cost (hands_over_at_own_cost); a row read from the database never does
                # (FifoInputTransaction.from_transaction).
                handover_unit_price = tx.cost_basis_override if tx.cost_basis_override is not None else Decimal("0")
                events.append(FifoEvent(kind="ADJUSTMENT_OUT", date=tx.date, transaction_id=tx.id, broker_id=tx.broker_id, quantity=abs(tx.quantity), unit_price=handover_unit_price, raw_transaction_ids=(tx.id,)))
        ordered = sorted(events, key=self._event_sort_key)
        self._classified_events_cache = ordered if self.replay_until is None else [event for event in ordered if event.date <= self.replay_until]
        return self._classified_events_cache

    def _resolve_transfer_pair(self, tx: FifoInputTransaction) -> tuple[FifoInputTransaction, FifoInputTransaction] | None:
        if tx.related_transaction_id is None:
            self._issue(
                code="TRANSFER_PAIR_MISSING",
                transaction_id=tx.id,
                broker_id=tx.broker_id,
                message="Transfer transaction is missing related_transaction_id.",
            )
            return None
        pair = self._tx_by_id.get(tx.related_transaction_id)
        if pair is None or pair.type != "TRANSFER" or pair.related_transaction_id != tx.id or pair.asset_id != tx.asset_id:
            self._issue(
                code="TRANSFER_PAIR_MISSING",
                transaction_id=tx.id,
                broker_id=tx.broker_id,
                related_transaction_id=tx.related_transaction_id,
                message="Transfer pair missing or not bidirectional.",
            )
            return None
        txs = (tx, pair)
        negative = [candidate for candidate in txs if candidate.quantity < Decimal("0")]
        positive = [candidate for candidate in txs if candidate.quantity > Decimal("0")]
        if len(negative) != 1 or len(positive) != 1 or abs(negative[0].quantity) != abs(positive[0].quantity):
            self._issue(
                code="TRANSFER_PAIR_MISSING",
                transaction_id=tx.id,
                broker_id=tx.broker_id,
                related_transaction_id=tx.related_transaction_id,
                message="Transfer pair must have one negative leg, one positive leg, same absolute quantity.",
            )
            return None
        return negative[0], positive[0]

    @staticmethod
    def _event_sort_key(event: FifoEvent) -> tuple[date, int, int, int]:
        """The replay order: by day; within a day transfer departures, arrivals, splits, then the inflows (BUY, REWARD,
        ADJUSTMENT-in) and last the outflows (SELL, ADJUSTMENT-out); by id inside each phase.

        Inflows before outflows (project 69, D4 and D4b, both methods): a transaction carries a day, not a time, and the
        balance check reads the quantity at the end of the day. A sale recorded before the purchase of its day closes
        that purchase instead of failing a broker without shorting; on a broker with shorting it no longer opens a short
        of a few hours: the purchase opens a long lot and the sale closes it, with the same realized gain.
        """
        phase = _EVENT_PHASES[event.kind]
        return event.date, phase, event.transaction_id, event.pair_id or event.transaction_id

    def _apply_buy(self, event: FifoEvent) -> None:
        closed = self._consume_broker_fragments(
            broker_id=_require_id(event.broker_id),
            direction="SHORT",
            quantity=_require_decimal(event.quantity),
            event_date=event.date,
            transaction_id=event.transaction_id,
            close_reason="BUY",
            close_unit_price=_require_decimal(event.unit_price),
            close_currency=self._tx_by_id[event.transaction_id].currency,
        )
        remainder = _require_decimal(event.quantity) - closed
        if remainder > Decimal("0"):
            self._open_lot(
                transaction_id=event.transaction_id,
                broker_id=_require_id(event.broker_id),
                opened_at=event.date,
                direction="LONG",
                quantity=remainder,
                unit_price=_require_decimal(event.unit_price),
                currency=self._tx_by_id[event.transaction_id].currency,
                reference_resolution=None,
            )

    def _apply_reward(self, event: FifoEvent) -> None:
        """A REWARD (project 79) is a BUY at the value of its units on receipt, with no cash: it closes a short of its
        broker first, then opens a LONG lot at that value, in the cost basis's currency. No reference price: the value
        on receipt is the lot's cost, as a purchase's price is."""
        tx = self._tx_by_id[event.transaction_id]
        price_currency = tx.cost_basis_currency or tx.currency
        broker_id = _require_id(event.broker_id)
        closed = self._consume_broker_fragments(
            broker_id=broker_id,
            direction="SHORT",
            quantity=_require_decimal(event.quantity),
            event_date=event.date,
            transaction_id=event.transaction_id,
            close_reason="BUY",
            close_unit_price=_require_decimal(event.unit_price),
            close_currency=price_currency,
        )
        remainder = _require_decimal(event.quantity) - closed
        if remainder > Decimal("0"):
            self._open_lot(
                transaction_id=event.transaction_id,
                broker_id=broker_id,
                opened_at=event.date,
                direction="LONG",
                quantity=remainder,
                unit_price=_require_decimal(event.unit_price),
                currency=price_currency,
                reference_resolution=None,
            )

    def _apply_reward_merge(self, event: FifoEvent) -> None:
        """A REWARD in the MERGED view (STK-3): its units join the LONG lots its broker held in custody at the close of the
        day before, pro rata to their open quantity there, at no cost and with no date of their own — a partial split of
        those lots: their cost stays, their unit cost falls. Units in transit take no part (they are not at the broker).

        Each lot's share is cut to the database's quantity precision; the rest goes to the lot with the most units (the
        oldest on a tie), so the shares add up to the reward exactly. With no such lot the reward opens a lot of its own at
        cost 0, and an informational issue says so (``REWARD_NOT_MERGED_NO_OPEN_LOT``).
        """
        broker_id = _require_id(event.broker_id)
        quantity = _require_decimal(event.quantity)
        cutoff = day_before(event.date)
        held = {fragment.lot_id for fragment in self._intervals if fragment.direction == "LONG" and fragment.custody_type == "BROKER" and fragment.broker_id == broker_id and fragment.start_date <= cutoff and (fragment.end_date is None or cutoff < fragment.end_date)} if cutoff is not None else set()
        fragments = [fragment for fragment in self._active_fragments.values() if fragment.direction == "LONG" and fragment.custody_type == "BROKER" and fragment.broker_id == broker_id and fragment.lot_id in held]
        lot_quantities: dict[int, Decimal] = defaultdict(Decimal)
        for fragment in fragments:
            lot_quantities[fragment.lot_id] += fragment.quantity
        total = sum(lot_quantities.values(), Decimal("0"))
        if total <= Decimal("0"):
            # As an OWN_LOT reward, at no cost (the event's price is 0): it covers a short of its broker first
            self._apply_reward(event)
            self._issue(
                code="REWARD_NOT_MERGED_NO_OPEN_LOT",
                transaction_id=event.transaction_id,
                lot_id=event.transaction_id,
                broker_id=broker_id,
                message="No lot held at the broker the day before: the reward keeps a lot of its own, at no cost.",
            )
            return
        # Largest open quantity first, then the oldest: the first one takes the rest of the rounding
        order = sorted(lot_quantities, key=lambda lot_id: (-lot_quantities[lot_id], self._lots[lot_id].opening_date, lot_id))
        quantum = _share_quantum(lot_quantities[order[0]] + quantity)
        shares = {lot_id: (quantity * lot_quantities[lot_id] / total).quantize(quantum, rounding=ROUND_DOWN) for lot_id in order}
        shares[order[0]] += quantity - sum(shares.values(), Decimal("0"))
        for lot_id in order:
            share = shares[lot_id]
            if share <= Decimal("0"):
                continue
            self._merge_into_lot(lot_id, [fragment for fragment in fragments if fragment.lot_id == lot_id], share, event)

    def _merge_into_lot(self, lot_id: int, fragments: list[FragmentInterval], share: Decimal, event: FifoEvent) -> None:
        """Add ``share`` units at no cost to the lot's ``fragments`` at the broker, each part cut at the 15th significant digit
        of the largest fragment once grown (``_share_quantum``) and that fragment taking the rest. The merge row's ``ratio``
        is the whole lot's growth (its open units anywhere, in transit included), the factor its unit cost falls by."""
        lot = self._lots[lot_id]
        lot_quantity = sum((fragment.quantity for fragment in fragments), Decimal("0"))
        open_before = lot.open_quantity
        ordered = sorted(fragments, key=lambda fragment: (-fragment.quantity, fragment.fragment_id))
        quantum = _share_quantum(ordered[0].quantity + share)
        additions = {fragment.fragment_id: (share * fragment.quantity / lot_quantity).quantize(quantum, rounding=ROUND_DOWN) for fragment in ordered}
        additions[ordered[0].fragment_id] += share - sum(additions.values(), Decimal("0"))
        for fragment in ordered:
            added = additions[fragment.fragment_id]
            new_quantity = fragment.quantity + added
            self._transition_fragment(fragment, event.date, new_quantity=new_quantity, new_unit_price=fragment.quantity * fragment.unit_price / new_quantity)
        lot.open_quantity = sum((fragment.quantity for fragment in self._active_fragments.values() if fragment.lot_id == lot_id), Decimal("0"))
        lot.original_quantity += share
        lot.opening_unit_price = lot.original_cost / lot.original_quantity if lot.original_quantity else Decimal("0")
        if lot.reference_unit_price is not None and open_before > Decimal("0") and lot.open_quantity > Decimal("0"):
            lot.reference_unit_price *= open_before / lot.open_quantity
        self._reward_merges.append(
            RewardMerge(
                transaction_id=event.transaction_id,
                date=event.date,
                broker_id=_require_id(event.broker_id),
                lot_id=lot_id,
                added_quantity=share,
                ratio=(open_before + share) / open_before if open_before > Decimal("0") else (lot_quantity + share) / lot_quantity,
            )
        )

    def _apply_sell(self, event: FifoEvent) -> None:
        broker_id = _require_id(event.broker_id)
        closed = self._consume_broker_fragments(
            broker_id=broker_id,
            direction="LONG",
            quantity=_require_decimal(event.quantity),
            event_date=event.date,
            transaction_id=event.transaction_id,
            close_reason="SELL",
            close_unit_price=_require_decimal(event.unit_price),
            close_currency=self._tx_by_id[event.transaction_id].currency,
        )
        remainder = _require_decimal(event.quantity) - closed
        if remainder <= Decimal("0"):
            return
        if self.broker_shorting.get(broker_id, False):
            self._open_lot(
                transaction_id=event.transaction_id,
                broker_id=broker_id,
                opened_at=event.date,
                direction="SHORT",
                quantity=remainder,
                unit_price=_require_decimal(event.unit_price),
                currency=self._tx_by_id[event.transaction_id].currency,
                reference_resolution=None,
            )
            return
        self._issue(
            code="FIFO_SOURCE_QUANTITY_MISSING",
            transaction_id=event.transaction_id,
            broker_id=broker_id,
            message="SELL exceeds available LONG quantity and broker does not allow shorting.",
            params={"missing_quantity": remainder},
        )

    def _apply_adjustment_in(self, event: FifoEvent) -> None:
        broker_id = _require_id(event.broker_id)
        tx = self._tx_by_id[event.transaction_id]
        # The row's price is its cost basis, in that cost's currency (J-9), or 0 in its own currency.
        price_currency = (tx.cost_basis_currency or tx.currency) if tx.cost_basis_override is not None else tx.currency
        closed = self._consume_broker_fragments(
            broker_id=broker_id,
            direction="SHORT",
            quantity=_require_decimal(event.quantity),
            event_date=event.date,
            transaction_id=event.transaction_id,
            close_reason="BUY",
            close_unit_price=_require_decimal(event.unit_price),
            close_currency=price_currency,
        )
        remainder = _require_decimal(event.quantity) - closed
        if remainder <= Decimal("0"):
            return
        resolution = self._resolve_reference_price(self.asset_id, event.date)
        self._open_lot(
            transaction_id=event.transaction_id,
            broker_id=broker_id,
            opened_at=event.date,
            direction="LONG",
            quantity=remainder,
            unit_price=_require_decimal(event.unit_price),
            # A lot priced by its cost_basis_override is in the currency of that cost, not in the row's
            # (an ADJUSTMENT moves no cash, so its own currency is often empty).
            currency=price_currency,
            reference_resolution=resolution,
        )
        if resolution.source == "fallback":
            self._issue(
                code="REFERENCE_PRICE_FALLBACK",
                transaction_id=event.transaction_id,
                lot_id=event.transaction_id,
                broker_id=broker_id,
                message="Reference price fallback used for ADJUSTMENT+ relative return.",
                params={"reference_price": resolution.price},
            )
        elif resolution.source == "unavailable":
            self._issue(
                code="REFERENCE_PRICE_UNAVAILABLE",
                transaction_id=event.transaction_id,
                lot_id=event.transaction_id,
                broker_id=broker_id,
                message="Reference price unavailable for ADJUSTMENT+ relative return.",
            )

    def _apply_adjustment_out(self, event: FifoEvent) -> None:
        broker_id = _require_id(event.broker_id)
        tx = self._tx_by_id[event.transaction_id]
        closed = self._consume_broker_fragments(
            broker_id=broker_id,
            direction="LONG",
            quantity=_require_decimal(event.quantity),
            event_date=event.date,
            transaction_id=event.transaction_id,
            close_reason="ADJUSTMENT_OUT",
            close_unit_price=_require_decimal(event.unit_price),
            close_unit_price_of=_own_fifo_cost if tx.hands_over_at_own_cost else None,
            close_currency_of=lambda fragment: self._handover_currency(tx, fragment),
        )
        remainder = _require_decimal(event.quantity) - closed
        if remainder <= Decimal("0"):
            return
        if self.signed_quantity_for_broker(broker_id) < Decimal("0") or any(fragment.direction == "SHORT" for fragment in self._broker_fragments(broker_id, "SHORT")):
            self._issue(
                code="SHORT_ADJUSTMENT_NOT_SUPPORTED",
                transaction_id=event.transaction_id,
                broker_id=broker_id,
                message="ADJUSTMENT- cannot consume or open SHORT position in phase 1.",
                params={"missing_quantity": remainder},
            )
            return
        self._issue(
            code="FIFO_SOURCE_QUANTITY_MISSING",
            transaction_id=event.transaction_id,
            broker_id=broker_id,
            message="ADJUSTMENT- exceeds available LONG quantity.",
            params={"missing_quantity": remainder},
        )

    def _handover_currency(self, tx: FifoInputTransaction, fragment: FragmentInterval) -> str | None:
        """The currency in which an ADJUSTMENT-out hands ``fragment`` over.

        A row read from the database carries no cost basis on an exit (N78-1): its units leave at 0 — or, a
        scope-boundary reading with ``hands_over_at_own_cost``, at their own FIFO cost — in the lot's currency. Only a
        scope-boundary reading at the market price of its day (J-10) carries one, in ``cost_basis_currency`` or the
        lot's. Another currency than the lot's leaves the native realized P&L
        unknown; the lots analysis converts each leg at its own date (decision 26).
        """
        lot_currency = self._lots[fragment.lot_id].currency
        if tx.cost_basis_override is None:
            return lot_currency
        return tx.cost_basis_currency or lot_currency

    def _apply_transfer_depart(self, event: FifoEvent) -> None:
        pair_id = _require_id(event.pair_id)
        # An issue names the giving leg, the row to fix (J-12): the departure event carries the lower id of a same-day
        # pair, or the leg dated first, which can be the receiving one.
        giving_leg_id = event.raw_transaction_ids[0] if event.raw_transaction_ids else event.transaction_id
        source_broker_id = _require_id(event.source_broker_id)
        destination_broker_id = _require_id(event.destination_broker_id)
        quantity = _require_decimal(event.quantity)
        if self.signed_quantity_for_broker(source_broker_id) < Decimal("0") or any(fragment.direction == "SHORT" for fragment in self._broker_fragments(source_broker_id, "SHORT")):
            self._issue(
                code="SHORT_TRANSFER_NOT_SUPPORTED",
                transaction_id=giving_leg_id,
                broker_id=source_broker_id,
                related_transaction_id=pair_id,
                message="Transfer of SHORT position is not supported in phase 1.",
            )
            return
        pieces = self._extract_transfer_pieces(
            source_broker_id=source_broker_id,
            destination_broker_id=destination_broker_id,
            quantity=quantity,
            transfer_date=_require_date(event.transit_start),
            pair_id=pair_id,
        )
        transferred = sum((piece.quantity for piece in pieces), Decimal("0"))
        remainder = quantity - transferred
        if remainder > Decimal("0"):
            self._issue(
                code="FIFO_SOURCE_QUANTITY_MISSING",
                transaction_id=giving_leg_id,
                broker_id=source_broker_id,
                related_transaction_id=pair_id,
                message="TRANSFER exceeds available LONG quantity on source broker.",
                params={"missing_quantity": remainder},
            )
        if pieces:
            self._pending_transfers[pair_id] = pieces

    def _apply_transfer_arrive(self, event: FifoEvent) -> None:
        pair_id = _require_id(event.pair_id)
        pieces = self._pending_transfers.pop(pair_id, [])
        if not pieces:
            return
        for piece in pieces:
            unit_price = piece.unit_price
            quantity = piece.quantity
            if piece.transit_fragment_id is not None:
                transit_fragment = self._active_fragments.get(piece.transit_fragment_id)
                if transit_fragment is None:
                    continue
                quantity = transit_fragment.quantity
                unit_price = transit_fragment.unit_price
                self._close_fragment(transit_fragment, piece.arrival_date)
            destination_fragment_id = f"lot:{piece.lot_id}/transfer:{piece.pair_id}/to:{piece.destination_broker_id}"
            self._open_fragment(
                fragment_id=destination_fragment_id,
                lot_id=piece.lot_id,
                direction=self._lots[piece.lot_id].direction,
                custody_type="BROKER",
                quantity=quantity,
                unit_price=unit_price,
                start_date=piece.arrival_date,
                broker_id=piece.destination_broker_id,
            )

    def _apply_split(self, event: FifoEvent) -> None:
        ratio = _require_decimal(event.ratio)
        broker_id = _require_id(event.broker_id)
        impacted = self._snapshot_split_scope(event, broker_id)
        if event.asset_event_id is not None:
            impacted = [fragment for fragment in impacted if (event.asset_event_id, fragment.fragment_id) not in self._applied_split_fragments]
        lot_open_qty_before = {fragment.lot_id: sum(current.quantity for current in self._active_fragments.values() if current.lot_id == fragment.lot_id) for fragment in impacted}
        for fragment in sorted(impacted, key=lambda item: (self._lots[item.lot_id].opening_date, item.fragment_id)):
            new_quantity = fragment.quantity * ratio
            new_unit_price = fragment.unit_price / ratio
            old_cost = fragment.quantity * fragment.unit_price
            self._transition_fragment(fragment, event.date, new_quantity=new_quantity, new_unit_price=new_unit_price)
            if event.asset_event_id is not None:
                self._applied_split_fragments[(event.asset_event_id, fragment.fragment_id)] = fragment.quantity
            if abs(new_quantity * new_unit_price - old_cost) > _COST_INVARIANT_TOLERANCE:
                raise AssertionError("Split cost invariant violated")
        impacted_lot_ids = {fragment.lot_id for fragment in impacted}
        for lot_id in impacted_lot_ids:
            lot = self._lots[lot_id]
            lot.open_quantity = sum(fragment.quantity for fragment in self._active_fragments.values() if fragment.lot_id == lot_id)
            if lot.realized_quantity == Decimal("0"):
                lot.original_quantity = lot.open_quantity
            else:
                lot.original_quantity += lot.open_quantity - lot_open_qty_before[lot_id]
            lot.opening_unit_price = lot.original_cost / lot.original_quantity if lot.original_quantity else Decimal("0")
            if lot.reference_unit_price is not None and lot_open_qty_before[lot_id] > Decimal("0") and lot.open_quantity > Decimal("0"):
                lot.reference_unit_price *= lot_open_qty_before[lot_id] / lot.open_quantity
            if abs(lot.original_quantity * lot.opening_unit_price - lot.original_cost) > _COST_INVARIANT_TOLERANCE:
                raise AssertionError("Lot cost invariant violated")

    def _snapshot_split_scope(self, event: FifoEvent, broker_id: int) -> list[FragmentInterval]:
        scoped = [fragment for fragment in self._active_fragments.values() if self._fragment_matches_split_scope(fragment, broker_id)]

        def signed_pre_split_quantity(fragment: FragmentInterval) -> Decimal:
            quantity = fragment.quantity
            if event.asset_event_id is not None:
                quantity = self._applied_split_fragments.get((event.asset_event_id, fragment.fragment_id), quantity)
            return quantity if fragment.direction == "LONG" else -quantity

        self._split_quantities_by_transaction_id[event.transaction_id] = SplitQuantitySnapshot(
            scoped_quantity=sum((signed_pre_split_quantity(fragment) for fragment in scoped), Decimal("0")),
            broker_custody_quantity=sum(
                (signed_pre_split_quantity(fragment) for fragment in scoped if fragment.custody_type == "BROKER"),
                Decimal("0"),
            ),
        )
        return scoped

    def _fragment_matches_split_scope(self, fragment: FragmentInterval, broker_id: int) -> bool:
        if fragment.custody_type == "BROKER":
            return fragment.broker_id == broker_id
        return fragment.source_broker_id == broker_id or fragment.destination_broker_id == broker_id

    def _extract_transfer_pieces(
        self,
        *,
        source_broker_id: int,
        destination_broker_id: int,
        quantity: Decimal,
        transfer_date: date,
        pair_id: int,
    ) -> list[_PendingTransferPiece]:
        pieces: list[_PendingTransferPiece] = []
        remaining = quantity
        for fragment in self._broker_fragments(source_broker_id, "LONG"):
            if remaining <= Decimal("0"):
                break
            matched = min(remaining, fragment.quantity)
            lot = self._lots[fragment.lot_id]
            source_remainder = fragment.quantity - matched
            unit_price = fragment.unit_price
            self._transition_fragment(fragment, transfer_date, new_quantity=source_remainder, new_unit_price=unit_price)
            transit_fragment_id: str | None = None
            arrival_date = self._pending_arrival_date(pair_id)
            if transfer_date < arrival_date:
                transit_fragment_id = f"lot:{lot.lot_id}/transfer:{pair_id}/transit"
                self._open_fragment(
                    fragment_id=transit_fragment_id,
                    lot_id=lot.lot_id,
                    direction=lot.direction,
                    custody_type="IN_TRANSIT",
                    quantity=matched,
                    unit_price=unit_price,
                    start_date=transfer_date,
                    source_broker_id=source_broker_id,
                    destination_broker_id=destination_broker_id,
                )
            pieces.append(
                _PendingTransferPiece(
                    pair_id=pair_id,
                    lot_id=lot.lot_id,
                    destination_broker_id=destination_broker_id,
                    arrival_date=arrival_date,
                    quantity=matched,
                    transit_fragment_id=transit_fragment_id,
                    unit_price=unit_price,
                )
            )
            remaining -= matched
        return pieces

    def _pending_arrival_date(self, pair_id: int) -> date:
        if pair_id not in self._transfer_arrival_dates:
            raise KeyError(f"Transfer pair {pair_id} arrival date not found")
        return self._transfer_arrival_dates[pair_id]

    def _consume_broker_fragments(
        self,
        *,
        broker_id: int,
        direction: Direction,
        quantity: Decimal,
        event_date: date,
        transaction_id: int,
        close_reason: Literal["SELL", "BUY", "ADJUSTMENT_OUT"],
        close_unit_price: Decimal,
        close_unit_price_of: Callable[[FragmentInterval], Decimal] | None = None,
        close_currency: str | None = None,
        close_currency_of: Callable[[FragmentInterval], str | None] | None = None,
    ) -> Decimal:
        """Close up to ``quantity`` of the broker's open fragments, in the order of the replay's method; the quantity closed.

        Each fragment closes at ``close_unit_price``, or at the price ``close_unit_price_of`` gives it, in
        ``close_currency`` or in the one ``close_currency_of`` gives it.
        """
        consumed = Decimal("0")
        remaining = quantity
        for fragment in self._broker_fragments(broker_id, direction):
            if remaining <= Decimal("0"):
                break
            matched = min(remaining, fragment.quantity)
            self._close_position_piece(
                fragment=fragment,
                matched_quantity=matched,
                event_date=event_date,
                transaction_id=transaction_id,
                close_reason=close_reason,
                close_unit_price=close_unit_price if close_unit_price_of is None else close_unit_price_of(fragment),
                close_currency=close_currency if close_currency_of is None else close_currency_of(fragment),
            )
            consumed += matched
            remaining -= matched
        return consumed

    def _close_position_piece(
        self,
        *,
        fragment: FragmentInterval,
        matched_quantity: Decimal,
        event_date: date,
        transaction_id: int,
        close_reason: Literal["SELL", "BUY", "ADJUSTMENT_OUT"],
        close_unit_price: Decimal,
        close_currency: str | None,
    ) -> None:
        lot = self._lots[fragment.lot_id]
        # None counts as the report currency, as the lots analysis reads it.
        same_currency = (close_currency or self.target_currency) == (lot.currency or self.target_currency)
        realized_pnl: Decimal | None
        if lot.direction == "LONG":
            realized_pnl = matched_quantity * (close_unit_price - fragment.unit_price) if same_currency else None
            # A sale's cash, or the value an ADJUSTMENT-out hands over (0 for a row read from the database, N78-1).
            proceeds = matched_quantity * close_unit_price if close_reason in ("SELL", "ADJUSTMENT_OUT") else Decimal("0")
        else:
            realized_pnl = matched_quantity * (fragment.unit_price - close_unit_price) if same_currency else None
            proceeds = Decimal("0")
        lot.realized_quantity += matched_quantity
        lot.open_quantity -= matched_quantity
        lot.realized_pnl = None if lot.realized_pnl is None or realized_pnl is None else lot.realized_pnl + realized_pnl
        if lot.direction == "LONG":
            lot.cumulative_proceeds = None if lot.cumulative_proceeds is None or not same_currency else lot.cumulative_proceeds + proceeds
        self._closures.append(
            LotClosure(
                lot_id=lot.lot_id,
                transaction_id=transaction_id,
                quantity=matched_quantity,
                close_date=event_date,
                close_reason=close_reason,
                fragment_id=fragment.fragment_id,
                open_unit_price=fragment.unit_price,
                close_unit_price=close_unit_price,
                realized_pnl=realized_pnl,
                proceeds=proceeds,
                close_currency=close_currency,
            )
        )
        remainder = fragment.quantity - matched_quantity
        self._transition_fragment(fragment, event_date, new_quantity=remainder, new_unit_price=fragment.unit_price)

    def _open_lot(
        self,
        *,
        transaction_id: int,
        broker_id: int,
        opened_at: date,
        direction: Direction,
        quantity: Decimal,
        unit_price: Decimal,
        currency: str | None,
        reference_resolution: ReferencePriceResolution | None,
    ) -> None:
        lot = FifoLot(
            lot_id=transaction_id,
            asset_id=self.asset_id,
            direction=direction,
            opening_transaction_id=transaction_id,
            opening_broker_id=broker_id,
            opening_date=opened_at,
            original_quantity=quantity,
            opening_unit_price=unit_price,
            original_cost=quantity * unit_price,
            currency=currency,
            open_quantity=quantity,
            cumulative_proceeds=quantity * unit_price if direction == "SHORT" else Decimal("0"),
            reference_unit_price=reference_resolution.price if reference_resolution else None,
            reference_price_source=reference_resolution.source if reference_resolution else None,
        )
        self._lots[transaction_id] = lot
        fragment_id = f"lot:{transaction_id}/origin:{broker_id}"
        self._open_fragment(
            fragment_id=fragment_id,
            lot_id=transaction_id,
            direction=direction,
            custody_type="BROKER",
            quantity=quantity,
            unit_price=unit_price,
            start_date=opened_at,
            broker_id=broker_id,
        )

    def _resolve_reference_price(self, asset_id: int, opened_at: date) -> ReferencePriceResolution:
        if self.reference_price_lookup is None:
            return ReferencePriceResolution(price=None, source="unavailable")
        result = self.reference_price_lookup(asset_id, opened_at)
        if result is None:
            return ReferencePriceResolution(price=None, source="unavailable")
        return result

    def _open_fragment(
        self,
        *,
        fragment_id: str,
        lot_id: int,
        direction: Direction,
        custody_type: CustodyType,
        quantity: Decimal,
        unit_price: Decimal,
        start_date: date,
        broker_id: int | None = None,
        source_broker_id: int | None = None,
        destination_broker_id: int | None = None,
    ) -> FragmentInterval:
        fragment = FragmentInterval(
            fragment_id=fragment_id,
            lot_id=lot_id,
            direction=direction,
            custody_type=custody_type,
            quantity=quantity,
            unit_price=unit_price,
            start_date=start_date,
            broker_id=broker_id,
            source_broker_id=source_broker_id,
            destination_broker_id=destination_broker_id,
        )
        self._intervals.append(fragment)
        self._active_fragments[fragment_id] = fragment
        return fragment

    def _close_fragment(self, fragment: FragmentInterval, event_date: date) -> None:
        fragment.end_date = event_date
        self._active_fragments.pop(fragment.fragment_id, None)

    def _transition_fragment(self, fragment: FragmentInterval, event_date: date, *, new_quantity: Decimal, new_unit_price: Decimal) -> None:
        self._close_fragment(fragment, event_date)
        if new_quantity <= Decimal("0"):
            return
        self._open_fragment(
            fragment_id=fragment.fragment_id,
            lot_id=fragment.lot_id,
            direction=fragment.direction,
            custody_type=fragment.custody_type,
            quantity=new_quantity,
            unit_price=new_unit_price,
            start_date=event_date,
            broker_id=fragment.broker_id,
            source_broker_id=fragment.source_broker_id,
            destination_broker_id=fragment.destination_broker_id,
        )

    def _broker_fragments(self, broker_id: int, direction: Direction) -> list[FragmentInterval]:
        """The broker's open fragments of ``direction``, in the order an outflow takes them: the one queue of the replay.

        FIFO: the oldest lot first, by opening date then lot id. LIFO: the most recent first, both descending. A lot that
        arrived by transfer keeps its purchase date here (D10). Within one lot, its fragments stay in the order they
        started, in both methods.
        """
        fragments = [fragment for fragment in self._active_fragments.values() if fragment.custody_type == "BROKER" and fragment.broker_id == broker_id and fragment.direction == direction]
        in_lot_order = sorted(fragments, key=lambda fragment: (fragment.start_date, fragment.fragment_id))
        if self.matching_method is LotMatchingMethod.LIFO:
            return sorted(in_lot_order, key=lambda fragment: (self._lots[fragment.lot_id].opening_date, fragment.lot_id), reverse=True)
        return sorted(in_lot_order, key=lambda fragment: (self._lots[fragment.lot_id].opening_date, fragment.lot_id))

    def signed_quantity_for_broker(self, broker_id: int) -> Decimal:
        total = Decimal("0")
        for fragment in self._active_fragments.values():
            if fragment.custody_type != "BROKER" or fragment.broker_id != broker_id:
                continue
            sign = Decimal("1") if fragment.direction == "LONG" else Decimal("-1")
            total += sign * fragment.quantity
        return total

    def _issue(
        self,
        *,
        code: IssueCode,
        transaction_id: int | None,
        lot_id: int | None = None,
        broker_id: int | None = None,
        related_transaction_id: int | None = None,
        message: str,
        params: dict[str, str | int | Decimal | None] | None = None,
    ) -> None:
        self._issues.append(
            FifoDataQualityIssue(
                code=code,
                transaction_id=transaction_id,
                lot_id=lot_id,
                broker_id=broker_id,
                related_transaction_id=related_transaction_id,
                message=message,
                params=params or {},
            )
        )

    # ------------------------------------------------------------------
    # Economic allocation stage (post-replay): income now, FEE/TAX later.
    # Quantities, fragments and closures are never mutated here.
    # ------------------------------------------------------------------

    def _allocate_economics(self) -> _EconomicStageResult:
        stage = _EconomicStageResult()
        if not self.economic_events:
            return stage
        fragments_by_lot: dict[int, list[FragmentInterval]] = defaultdict(list)
        for fragment in self._intervals:
            fragments_by_lot[fragment.lot_id].append(fragment)
        mutable_accumulators: dict[int, dict[str, Decimal]] = {}

        income_events = [event for event in self.economic_events if event.economic_type in _INCOME_ECONOMIC_TYPES]
        stage.orphan_income += self._allocate_income_pools(income_events, fragments_by_lot, stage.groups, mutable_accumulators)

        fee_events = [event for event in self.economic_events if event.economic_type == "FEE"]
        stage.orphan_fees += self._allocate_cost_pools(fee_events, "FEE", "allocated_fees", fragments_by_lot, stage.groups, mutable_accumulators)

        tax_events = [event for event in self.economic_events if event.economic_type == "TAX"]
        stage.orphan_taxes += self._allocate_cost_pools(tax_events, "TAX", "allocated_taxes", fragments_by_lot, stage.groups, mutable_accumulators)

        stage.accumulators = {lot_id: LotEconomicAccumulators(lot_id=lot_id, **values) for lot_id, values in mutable_accumulators.items()}
        return stage

    def _allocate_income_pools(
        self,
        income_events: Sequence[EconomicEvent],
        fragments_by_lot: dict[int, list[FragmentInterval]],
        groups: list[EconomicAllocationGroup],
        accumulators: dict[int, dict[str, Decimal]],
    ) -> Decimal:
        """Allocate DIVIDEND/INTEREST/REWARD income to lots eligible as of D-1 within the paying broker.

        A REWARD's income is its value on receipt (income in kind), allocated as the dividend of the DIVIDEND + BUY pair
        it stands for: to the lots held the day before; only when there are none (Q-D: an airdrop, a learning reward),
        to the lot it opens itself (``REWARD_OWN_LOT``), never as orphan income.

        Pool key = (broker, date, economic_type, native_currency, target_currency). Eligibility
        (open LONG quantity on ``date - 1``) is shared across the income types since it is a
        function of holdings, but the two remain distinct audit groups by economic_type. A pool sums the
        signed amounts, as the Dashboard does: a negative correction lowers the income. It is
        allocated entirely (running-remainder conserves the total) or, when no lot is eligible,
        recorded entirely as orphan income (returned to the caller for the asset-level total).
        """
        orphan_total = Decimal("0")
        pools: dict[tuple[int, date, str, str | None, str], list[EconomicEvent]] = defaultdict(list)
        for event in income_events:
            pools[(event.broker_id, event.date, event.economic_type, event.native_currency, event.target_currency)].append(event)
        for key in sorted(pools, key=lambda item: (item[1], item[0], str(item[2]), str(item[3] or ""))):
            broker_id, event_date, economic_type, native_currency, target_currency = key
            pool_events = pools[key]
            # MF-SEC8-2b: an event on date.min has no day before, so no lot was held then: orphan, never an OverflowError.
            cutoff = day_before(event_date)
            eligible: list[tuple[int, Decimal]] = []
            for lot_id, lot in self._lots.items():
                if lot.direction != "LONG" or cutoff is None:
                    continue
                quantity = eligible_income_quantity(fragments_by_lot.get(lot_id, ()), broker_id, cutoff)
                if quantity > Decimal("0"):
                    eligible.append((lot_id, quantity))
            eligible.sort(key=lambda item: item[0])
            native_pool = sum((event.native_amount for event in pool_events), Decimal("0"))
            target_pool = sum((event.target_amount for event in pool_events), Decimal("0"))
            source_ids = tuple(sorted(event.transaction_id for event in pool_events))
            # Project 79, Q-D: a reward with no lot held the day before (an airdrop, a learning reward) earns its income on
            # the lot it opens itself, never as orphan income: a normal case, not a data error.
            if not eligible and economic_type in IN_KIND_INCOME_TYPES and (own_lot_group := self._own_lot_group(key, pool_events, source_ids, accumulators)) is not None:
                groups.append(own_lot_group)
                continue
            if not eligible:
                orphan_total += target_pool
                self._issues.append(
                    FifoDataQualityIssue(
                        code="ASSET_INCOME_NO_ELIGIBLE_LOTS",
                        transaction_id=source_ids[0] if source_ids else None,
                        broker_id=broker_id,
                        params={
                            "economic_type": economic_type,
                            "as_of_date": event_date.isoformat(),
                            "target_amount": target_pool,
                            "target_currency": target_currency,
                        },
                    )
                )
                groups.append(
                    EconomicAllocationGroup(
                        economic_type=economic_type,
                        asset_id=self.asset_id,
                        broker_id=broker_id,
                        date=event_date,
                        native_currency=native_currency,
                        target_currency=target_currency,
                        rule="ASSET_INCOME_HOLDINGS",
                        source_transaction_ids=source_ids,
                        native_pool_total=native_pool,
                        target_pool_total=target_pool,
                        operation_allocations=(),
                        native_orphan=native_pool,
                        target_orphan=target_pool,
                    )
                )
                continue
            total_quantity = sum((quantity for _lot_id, quantity in eligible), Decimal("0"))
            lot_allocations: list[EconomicLotAllocation] = []
            remaining_target = target_pool
            remaining_native = native_pool
            for index, (lot_id, quantity) in enumerate(eligible):
                if index == len(eligible) - 1:
                    allocated_target = remaining_target
                    allocated_native = remaining_native
                else:
                    allocated_target = target_pool * quantity / total_quantity
                    allocated_native = native_pool * quantity / total_quantity
                    remaining_target -= allocated_target
                    remaining_native -= allocated_native
                accumulator = accumulators.setdefault(lot_id, _new_economic_accumulator())
                accumulator["gross_income"] += allocated_target
                lot_allocations.append(
                    EconomicLotAllocation(
                        lot_id=lot_id,
                        weight=quantity / total_quantity,
                        native_amount=allocated_native,
                        target_amount=allocated_target,
                    )
                )
            groups.append(
                EconomicAllocationGroup(
                    economic_type=economic_type,
                    asset_id=self.asset_id,
                    broker_id=broker_id,
                    date=event_date,
                    native_currency=native_currency,
                    target_currency=target_currency,
                    rule="ASSET_INCOME_HOLDINGS",
                    source_transaction_ids=source_ids,
                    native_pool_total=native_pool,
                    target_pool_total=target_pool,
                    operation_allocations=(
                        TargetOperationAllocation(
                            context="HOLDING",
                            operation_transaction_id=None,
                            weight=Decimal("1"),
                            lot_allocations=tuple(lot_allocations),
                        ),
                    ),
                )
            )
        return orphan_total

    def _own_lot_group(
        self,
        key: tuple[int, date, str, str | None, str],
        pool_events: Sequence[EconomicEvent],
        source_ids: tuple[int, ...],
        accumulators: dict[int, dict[str, Decimal]],
    ) -> EconomicAllocationGroup | None:
        """The pool of rewards ``key`` names, each on the LONG lot it opened itself (Q-D, rule ``REWARD_OWN_LOT``); None
        when one of them opened none (its units all covered a short), and the whole pool then follows the orphan rule.
        Fills ``accumulators`` only when it returns a group."""
        lots = [self._lots.get(event.transaction_id) for event in pool_events]
        if any(lot is None or lot.direction != "LONG" for lot in lots):
            return None
        broker_id, event_date, economic_type, native_currency, target_currency = key
        native_pool = sum((event.native_amount for event in pool_events), Decimal("0"))
        target_pool = sum((event.target_amount for event in pool_events), Decimal("0"))
        operations: list[TargetOperationAllocation] = []
        for event in sorted(pool_events, key=lambda item: item.transaction_id):
            accumulator = accumulators.setdefault(event.transaction_id, _new_economic_accumulator())
            accumulator["gross_income"] += event.target_amount
            weight = event.target_amount / target_pool if target_pool != Decimal("0") else Decimal("1") / len(pool_events)
            operations.append(
                TargetOperationAllocation(
                    context="OPENING",
                    operation_transaction_id=event.transaction_id,
                    weight=weight,
                    lot_allocations=(EconomicLotAllocation(lot_id=event.transaction_id, weight=Decimal("1"), native_amount=event.native_amount, target_amount=event.target_amount),),
                )
            )
        return EconomicAllocationGroup(
            economic_type=economic_type,  # type: ignore[arg-type]  # a pool key's type is an EconomicType
            asset_id=self.asset_id,
            broker_id=broker_id,
            date=event_date,
            native_currency=native_currency,
            target_currency=target_currency,
            rule="REWARD_OWN_LOT",
            source_transaction_ids=source_ids,
            native_pool_total=native_pool,
            target_pool_total=target_pool,
            operation_allocations=tuple(operations),
        )

    # ------------------------------------------------------------------
    # FEE/TAX allocation (asset-linked costs).
    # Step 0 (project 66, M1): a charge the user linked to a BUY/SELL the engine replayed goes, alone, to the lots
    #         that trade opened and closed (rule LINKED_TRADE, its own audit group dated on the charge). M2: a charge
    #         linked to a DIVIDEND/INTEREST the engine allocated — or, M2b, one of amount 0 the engine knows only by its
    #         facts — goes, alone, to the lots that earned it (rule LINKED_INCOME, the income's D-1 eligibility); when no
    #         lot earned it, the charge stays orphan with it, in
    #         its own empty LINKED_INCOME group, with an ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS issue. A charge
    #         whose parent of its own broker lies after ``replay_until`` waits (M1b): orphan, in its own empty group
    #         (LINKED_TRADE or LINKED_INCOME, by the parent's kind), with an ASSET_COST_LINKED_PARENT_AFTER_RANGE issue.
    #         Any other charge — unlinked, or linked to a parent the engine neither replays nor knows the facts of —
    #         follows the ladder, unchanged.
    # Deterministic matching order of the ladder
    # (§4.3): FEE  = same-day trades -> previous-day trades -> holdings fallback -> orphan;
    #         TAX  = same-day income -> same-day trades -> previous-day income ->
    #                previous-day trades -> holdings fallback -> orphan.
    # Native and target totals are conserved by running-remainder at every split.
    # ------------------------------------------------------------------

    def _allocate_cost_pools(
        self,
        cost_events: Sequence[EconomicEvent],
        economic_type: EconomicType,
        accumulator_field: str,
        fragments_by_lot: dict[int, list[FragmentInterval]],
        groups: list[EconomicAllocationGroup],
        accumulators: dict[int, dict[str, Decimal]],
    ) -> Decimal:
        """Allocate FEE or TAX: the linked charges first (step 0), then the pools of the rest; returns the orphaned
        target total (the charges waiting for their parent, and the unallocatable pools)."""
        pooled, orphan_total = self._allocate_linked_charges(cost_events, economic_type, accumulator_field, fragments_by_lot, groups, accumulators)
        pools: dict[tuple[int, date, str | None, str], list[EconomicEvent]] = defaultdict(list)
        for event in pooled:
            pools[(event.broker_id, event.date, event.native_currency, event.target_currency)].append(event)
        for key in sorted(pools, key=lambda item: (item[1], item[0], str(item[2] or ""))):
            broker_id, event_date, native_currency, target_currency = key
            pool_events = pools[key]
            native_pool = sum((abs(event.native_amount) for event in pool_events), Decimal("0"))
            target_pool = sum((abs(event.target_amount) for event in pool_events), Decimal("0"))
            source_ids = tuple(sorted(event.transaction_id for event in pool_events))
            operations, rule = self._match_cost_operations(
                economic_type=economic_type,
                broker_id=broker_id,
                event_date=event_date,
                native_pool=native_pool,
                target_pool=target_pool,
                fragments_by_lot=fragments_by_lot,
            )
            if operations is None:
                orphan_total += target_pool
                self._issues.append(
                    FifoDataQualityIssue(
                        code="ASSET_COST_NO_ELIGIBLE_LOTS",
                        transaction_id=source_ids[0] if source_ids else None,
                        broker_id=broker_id,
                        params={
                            "economic_type": economic_type,
                            "as_of_date": event_date.isoformat(),
                            "target_amount": target_pool,
                            "target_currency": target_currency,
                        },
                    )
                )
                groups.append(
                    EconomicAllocationGroup(
                        economic_type=economic_type,
                        asset_id=self.asset_id,
                        broker_id=broker_id,
                        date=event_date,
                        native_currency=native_currency,
                        target_currency=target_currency,
                        rule=rule,
                        source_transaction_ids=source_ids,
                        native_pool_total=native_pool,
                        target_pool_total=target_pool,
                        operation_allocations=(),
                        native_orphan=native_pool,
                        target_orphan=target_pool,
                    )
                )
                continue
            for operation in operations:
                for allocation in operation.lot_allocations:
                    accumulator = accumulators.setdefault(allocation.lot_id, _new_economic_accumulator())
                    accumulator[accumulator_field] += allocation.target_amount
            groups.append(
                EconomicAllocationGroup(
                    economic_type=economic_type,
                    asset_id=self.asset_id,
                    broker_id=broker_id,
                    date=event_date,
                    native_currency=native_currency,
                    target_currency=target_currency,
                    rule=rule,
                    source_transaction_ids=source_ids,
                    native_pool_total=native_pool,
                    target_pool_total=target_pool,
                    operation_allocations=tuple(operations),
                )
            )
        return orphan_total

    def _allocate_linked_charges(
        self,
        cost_events: Sequence[EconomicEvent],
        economic_type: EconomicType,
        accumulator_field: str,
        fragments_by_lot: dict[int, list[FragmentInterval]],
        groups: list[EconomicAllocationGroup],
        accumulators: dict[int, dict[str, Decimal]],
    ) -> tuple[list[EconomicEvent], Decimal]:
        """Step 0 (project 66, M1, M1b, M2 and M2b): each charge linked to a trade the engine replayed goes alone to that
        trade's lots (``LINKED_TRADE``); each charge linked to an income — the engine's event, or the facts of one of
        amount 0 (M2b) — goes alone to the lots that earned it (``LINKED_INCOME``), or stays orphan with it; each charge whose parent lies after
        ``replay_until`` waits, orphan. Every one gets its own group, in one list sorted by charge date, then id.
        Returns the other events, for the pools, and the target total of the orphan linked charges (waiting, or linked
        to an orphan income)."""
        pooled: list[EconomicEvent] = []
        # (event, rule, operations, waiting parent date, income parent): operations None with an income parent is
        # a charge orphan with its income (D12).
        linked: list[tuple[EconomicEvent, AllocationRule, list[TargetOperationAllocation] | None, date | None, _IncomeParent | None]] = []
        for event in cost_events:
            waiting = self._waiting_parent(event)
            if waiting is not None:
                parent_date, rule = waiting
                linked.append((event, rule, [], parent_date, None))
                continue
            operations = self._linked_trade_operations(event)
            if operations is not None:
                linked.append((event, "LINKED_TRADE", operations, None, None))
                continue
            income = self._linked_income_parent(event)
            if income is None:
                pooled.append(event)
                continue
            native = abs(event.native_amount)
            target = abs(event.target_amount)
            income_operations = self._holding_operations(income.broker_id, day_before(income.date), native, target, fragments_by_lot, "INCOME", operation_transaction_id=income.transaction_id)
            linked.append((event, "LINKED_INCOME", income_operations, None, income))
        orphan_total = Decimal("0")
        for event, rule, operations, parent_date, income in sorted(linked, key=lambda item: (item[0].date, item[0].transaction_id)):
            if parent_date is not None:
                orphan_total += self._wait_for_parent(event, economic_type, parent_date, rule, groups)
                continue
            if operations is None and income is not None:
                orphan_total += self._orphan_with_income(event, economic_type, income, groups)
                continue
            for operation in operations or ():
                for allocation in operation.lot_allocations:
                    accumulator = accumulators.setdefault(allocation.lot_id, _new_economic_accumulator())
                    accumulator[accumulator_field] += allocation.target_amount
            groups.append(
                EconomicAllocationGroup(
                    economic_type=economic_type,
                    asset_id=self.asset_id,
                    broker_id=event.broker_id,
                    date=event.date,
                    native_currency=event.native_currency,
                    target_currency=event.target_currency,
                    rule=rule,
                    source_transaction_ids=(event.transaction_id,),
                    native_pool_total=abs(event.native_amount),
                    target_pool_total=abs(event.target_amount),
                    operation_allocations=tuple(operations or ()),
                )
            )
        return pooled, orphan_total

    def _waiting_parent(self, event: EconomicEvent) -> tuple[date, AllocationRule] | None:
        """Project 66 (M1b, M2): the date of the parent ``event`` waits for and the rule of its group, or ``None`` when
        it does not wait.

        A charge waits when the engine has an end (``replay_until``) and its parent — read from the engine's own
        transactions, else from its income events, else from the facts the service read (``event.parent``) — is a
        BUY/SELL (``LINKED_TRADE``) or a DIVIDEND/INTEREST (``LINKED_INCOME``) of the charge's broker dated after that
        end. A parent at another broker can only be one edited after the link, and keeps the ladder, never named."""
        if self.replay_until is None or event.parent_transaction_id is None:
            return None
        replayed = self._tx_by_id.get(event.parent_transaction_id)
        income = self._income_by_id.get(event.parent_transaction_id)
        if replayed is not None:
            parent_date, parent_type, parent_broker = replayed.date, replayed.type, replayed.broker_id
        elif income is not None:
            parent_date, parent_type, parent_broker = income.date, income.economic_type, income.broker_id
        elif event.parent is not None:
            parent_date, parent_type, parent_broker = event.parent.date, event.parent.type, event.parent.broker_id
        else:
            return None
        if parent_date <= self.replay_until or parent_broker != event.broker_id:
            return None
        if parent_type in ("BUY", "SELL"):
            return parent_date, "LINKED_TRADE"
        if parent_type in ("DIVIDEND", "INTEREST"):
            return parent_date, "LINKED_INCOME"
        return None

    def _wait_for_parent(self, event: EconomicEvent, economic_type: EconomicType, parent_date: date, rule: AllocationRule, groups: list[EconomicAllocationGroup]) -> Decimal:
        """Project 66 (M1b): leave ``event`` orphan until the analysis reaches its parent: its own empty group (``rule``
        follows the parent's kind), all of it orphan, and one ``ASSET_COST_LINKED_PARENT_AFTER_RANGE`` issue. Returns
        its target amount."""
        target = abs(event.target_amount)
        self._issues.append(
            FifoDataQualityIssue(
                code="ASSET_COST_LINKED_PARENT_AFTER_RANGE",
                transaction_id=event.transaction_id,
                broker_id=event.broker_id,
                params={
                    "economic_type": economic_type,
                    "as_of_date": event.date.isoformat(),
                    "target_amount": target,
                    "target_currency": event.target_currency,
                    "parent_transaction_id": event.parent_transaction_id,
                    "parent_date": parent_date.isoformat(),
                },
            )
        )
        groups.append(self._orphan_linked_group(event, economic_type, rule))
        return target

    def _orphan_with_income(self, event: EconomicEvent, economic_type: EconomicType, income: _IncomeParent, groups: list[EconomicAllocationGroup]) -> Decimal:
        """Project 66 (M2, D12): ``event`` is linked to an income no lot earned, so it stays orphan with it: its own
        empty ``LINKED_INCOME`` group, all of it orphan, and one ``ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS`` issue
        dated on the charge. Returns its target amount."""
        target = abs(event.target_amount)
        self._issues.append(
            FifoDataQualityIssue(
                code="ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS",
                transaction_id=event.transaction_id,
                broker_id=event.broker_id,
                params={
                    "economic_type": economic_type,
                    "as_of_date": event.date.isoformat(),
                    "target_amount": target,
                    "target_currency": event.target_currency,
                    "parent_transaction_id": income.transaction_id,
                    "parent_date": income.date.isoformat(),
                },
            )
        )
        groups.append(self._orphan_linked_group(event, economic_type, "LINKED_INCOME"))
        return target

    def _orphan_linked_group(self, event: EconomicEvent, economic_type: EconomicType, rule: AllocationRule) -> EconomicAllocationGroup:
        """The empty group of one orphan linked charge, dated on the charge: all of it orphan."""
        native = abs(event.native_amount)
        target = abs(event.target_amount)
        return EconomicAllocationGroup(
            economic_type=economic_type,
            asset_id=self.asset_id,
            broker_id=event.broker_id,
            date=event.date,
            native_currency=event.native_currency,
            target_currency=event.target_currency,
            rule=rule,
            source_transaction_ids=(event.transaction_id,),
            native_pool_total=native,
            target_pool_total=target,
            operation_allocations=(),
            native_orphan=native,
            target_orphan=target,
        )

    def _linked_trade_operations(self, event: EconomicEvent) -> list[TargetOperationAllocation] | None:
        """Step 0 (project 66, M1): the lots of the trade ``event`` is linked to, or ``None`` when it is not linked to
        a trade the engine replayed.

        The charge goes alone on ``_split_trade_cost`` of its parent: the lots that trade opened (by original quantity)
        and closed (by closed quantity, in the run's matching order), whatever the charge's date (rule 4: the date is
        never judged). ``None`` — the charge then tries its income parent (M2), else joins its day's pool, as before
        the link — when:

        - it has no parent;
        - the engine does not see the parent: not among its transactions, or after ``replay_until`` (a BUY/SELL of the
          charge's broker after the end never reaches here: it waits, ``_waiting_parent``, M1b);
        - the parent is not a BUY/SELL of the charge's broker (an income parent is ``_linked_income_parent``, M2;
          another broker can only be a parent edited after the link);
        - the parent opened and closed nothing (``_split_trade_cost`` is empty): this branch never makes an empty
          group (the only empty ``LINKED_TRADE`` group is a waiting charge's, M1b).
        """
        if event.parent_transaction_id is None:
            return None
        parent = self._tx_by_id.get(event.parent_transaction_id)
        # Not seen by the engine (out of the period or the scope, and not waiting): back to the ladder.
        if parent is None or (self.replay_until is not None and parent.date > self.replay_until):
            return None
        # Not a trade of the charge's broker: the ladder.
        if parent.type not in ("BUY", "SELL") or parent.broker_id != event.broker_id:
            return None
        native = abs(event.native_amount)
        target = abs(event.target_amount)
        return self._split_trade_cost(parent, native, target, target) or None

    def _linked_income_parent(self, event: EconomicEvent) -> _IncomeParent | None:
        """Step 0 (project 66, M2, M2b): the income ``event`` is linked to, or ``None`` for the ladder.

        The parent is one of the engine's DIVIDEND/INTEREST events; else, when the engine has no event for it, the
        facts the service read (``event.parent``) of a DIVIDEND/INTEREST — an income of amount 0, which the service's
        income loader leaves out (M2b). The engine's event wins over the facts. Either must be of the charge's broker
        and not after ``replay_until`` (one after the end never reaches here: it waits, ``_waiting_parent``). The
        charge then goes on the lots open the day before that income, by quantity: the eligibility of the income itself
        (``_allocate_income_pools``) and of the TAX on it (``SAME_DAY_INCOME``); the amount of the income plays no
        part. Another broker's income, or a parent with no event and no facts, keeps the ladder, never named."""
        if event.parent_transaction_id is None:
            return None
        income = self._income_by_id.get(event.parent_transaction_id)
        if income is not None:
            parent = _IncomeParent(income.transaction_id, income.broker_id, income.date)
        elif event.parent is not None and event.parent.type in ("DIVIDEND", "INTEREST"):
            parent = _IncomeParent(event.parent_transaction_id, event.parent.broker_id, event.parent.date)
        else:
            return None
        if parent.broker_id != event.broker_id:
            return None
        if self.replay_until is not None and parent.date > self.replay_until:
            return None
        return parent

    def _match_cost_operations(  # noqa: C901 — ordered matching-level fallback chain, early returns per level
        self,
        *,
        economic_type: EconomicType,
        broker_id: int,
        event_date: date,
        native_pool: Decimal,
        target_pool: Decimal,
        fragments_by_lot: dict[int, list[FragmentInterval]],
    ) -> tuple[list[TargetOperationAllocation] | None, AllocationRule]:
        """Resolve a pool to target operations following the matching order (§4.3).

        Returns ``(operations, rule)``; ``operations is None`` means the pool is orphan and
        ``rule`` records the level that failed (e.g. ``SAME_DAY_INCOME`` when a taxed income pool
        was itself orphan -> the whole TAX pool is orphan, no mixed allocated/orphan).
        """
        # MF-SEC8-2b: None on date.min (no day before): every D-1 rule finds nothing, the same-day ones still apply.
        previous_day = day_before(event_date)
        if economic_type == "TAX":
            if self._income_on(broker_id, event_date):
                # TAX follows the income it taxes: same D-1 holding weights (§4.2). If that income
                # was orphan (no eligible lot) the whole TAX pool is orphan -> stop here.
                ops = self._holding_operations(broker_id, previous_day, native_pool, target_pool, fragments_by_lot, "INCOME")
                return ops, "SAME_DAY_INCOME"
            same_day_trades = self._trades_on(broker_id, event_date)
            if same_day_trades:
                ops = self._trade_operations(same_day_trades, native_pool, target_pool)
                if ops is not None:
                    return ops, self._trade_rule(same_day_trades)
            if previous_day is not None and self._income_on(broker_id, previous_day):
                ops = self._holding_operations(broker_id, day_before(previous_day), native_pool, target_pool, fragments_by_lot, "INCOME")
                return ops, "PREVIOUS_DAY_INCOME"
            previous_day_trades = self._trades_on(broker_id, previous_day) if previous_day is not None else []
            if previous_day_trades:
                ops = self._trade_operations(previous_day_trades, native_pool, target_pool)
                if ops is not None:
                    return ops, "PREVIOUS_DAY_TRADES"
            ops = self._holding_operations(broker_id, previous_day, native_pool, target_pool, fragments_by_lot, "HOLDING")
            return ops, "OPEN_LOTS_FALLBACK"

        # FEE
        same_day_trades = self._trades_on(broker_id, event_date)
        if same_day_trades:
            ops = self._trade_operations(same_day_trades, native_pool, target_pool)
            if ops is not None:
                return ops, self._trade_rule(same_day_trades)
        previous_day_trades = self._trades_on(broker_id, previous_day) if previous_day is not None else []
        if previous_day_trades:
            ops = self._trade_operations(previous_day_trades, native_pool, target_pool)
            if ops is not None:
                return ops, "PREVIOUS_DAY_TRADES"
        ops = self._holding_operations(broker_id, previous_day, native_pool, target_pool, fragments_by_lot, "HOLDING")
        return ops, "OPEN_LOTS_FALLBACK"

    def _income_on(self, broker_id: int, on_date: date) -> bool:
        return any(event.economic_type in ("DIVIDEND", "INTEREST") and event.broker_id == broker_id and event.date == on_date for event in self.economic_events)

    def _trades_on(self, broker_id: int, on_date: date) -> list[FifoInputTransaction]:
        """BUY/SELL of the broker on ``on_date`` (ADJUSTMENT/TRANSFER excluded), sorted by id."""
        return sorted(
            (tx for tx in self.transactions if tx.broker_id == broker_id and tx.date == on_date and tx.type in ("BUY", "SELL")),
            key=lambda tx: tx.id,
        )

    @staticmethod
    def _trade_rule(trades: Sequence[FifoInputTransaction]) -> AllocationRule:
        kinds = {tx.type for tx in trades}
        return "SAME_DAY_MIXED_TRADES" if "BUY" in kinds and "SELL" in kinds else "SAME_DAY_TRADES"

    @staticmethod
    def _trade_target_value(tx: FifoInputTransaction) -> Decimal:
        """Target-currency controvalue used as the pooling weight (§3.5).

        Falls back to the native amount when the service did not resolve a target (single-currency
        pools -> weights are ratios, so native and target give identical shares).
        """
        return abs(tx.target_amount) if tx.target_amount is not None else abs(tx.amount)

    def _trade_operations(
        self,
        trades: Sequence[FifoInputTransaction],
        native_pool: Decimal,
        target_pool: Decimal,
    ) -> list[TargetOperationAllocation] | None:
        """Distribute a cost pool over trades by target controvalue, then split each trade's quota
        into its OPENING and CLOSURE lots (crossing-safe). ``None`` when total trade value is zero."""
        values = [(tx, self._trade_target_value(tx)) for tx in trades]
        total_value = sum((value for _tx, value in values), Decimal("0"))
        if total_value <= Decimal("0"):
            return None
        operations: list[TargetOperationAllocation] = []
        remaining_native = native_pool
        remaining_target = target_pool
        for index, (tx, value) in enumerate(values):
            if index == len(values) - 1:
                trade_native = remaining_native
                trade_target = remaining_target
            else:
                trade_target = target_pool * value / total_value
                trade_native = native_pool * value / total_value
                remaining_target -= trade_target
                remaining_native -= trade_native
            operations.extend(self._split_trade_cost(tx, trade_native, trade_target, target_pool))
        return operations

    def _split_trade_cost(
        self,
        tx: FifoInputTransaction,
        native_share: Decimal,
        target_share: Decimal,
        pool_target: Decimal,
    ) -> list[TargetOperationAllocation]:
        """Split one trade's cost quota between the lots it opened (OPENING) and closed (CLOSURE).

        ``q = q_close + q_open`` (§5): ``Cost_close = share * q_close / q`` to closed lots by closed
        quantity; ``Cost_open`` (remainder) to opened lots by original quantity. Pure BUY -> OPENING
        only; pure SELL -> CLOSURE only; a crossing trade splits across both.
        """
        closed_by_lot: dict[int, Decimal] = defaultdict(Decimal)
        for closure in self._closures:
            if closure.transaction_id == tx.id:
                closed_by_lot[closure.lot_id] += closure.quantity
        opened_by_lot: dict[int, Decimal] = defaultdict(Decimal)
        for lot in self._lots.values():
            if lot.opening_transaction_id == tx.id:
                opened_by_lot[lot.lot_id] += lot.original_quantity
        q_close = sum(closed_by_lot.values(), Decimal("0"))
        q_open = sum(opened_by_lot.values(), Decimal("0"))
        total_q = q_close + q_open
        operations: list[TargetOperationAllocation] = []
        if total_q <= Decimal("0"):
            return operations
        open_target = target_share * q_open / total_q
        open_native = native_share * q_open / total_q
        close_target = target_share - open_target
        close_native = native_share - open_native
        if q_open > Decimal("0"):
            operations.append(self._lot_operation("OPENING", tx.id, sorted(opened_by_lot.items()), open_native, open_target, pool_target))
        if q_close > Decimal("0"):
            operations.append(self._lot_operation("CLOSURE", tx.id, sorted(closed_by_lot.items()), close_native, close_target, pool_target))
        return operations

    def _holding_operations(
        self,
        broker_id: int,
        cutoff: date | None,
        native_pool: Decimal,
        target_pool: Decimal,
        fragments_by_lot: dict[int, list[FragmentInterval]],
        context: AllocationContext,
        *,
        operation_transaction_id: int | None = None,
    ) -> list[TargetOperationAllocation] | None:
        """Distribute the whole pool over LONG lots open at ``cutoff`` (D-1 holdings). ``None`` when
        no lot is eligible (orphan), or without a cutoff (an event on ``date.min``: no day before).
        Reused for the FEE/TAX holdings fallback, for TAX-on-income (same D-1 eligibility as the
        income, ``context=INCOME``) and for a charge linked to an income (M2), whose operation names that income
        (``operation_transaction_id``)."""
        if cutoff is None:
            return None
        eligible: list[tuple[int, Decimal]] = []
        for lot_id, lot in self._lots.items():
            if lot.direction != "LONG":
                continue
            quantity = eligible_income_quantity(fragments_by_lot.get(lot_id, ()), broker_id, cutoff)
            if quantity > Decimal("0"):
                eligible.append((lot_id, quantity))
        if not eligible:
            return None
        eligible.sort(key=lambda item: item[0])
        return [self._lot_operation(context, operation_transaction_id, eligible, native_pool, target_pool, target_pool)]

    def _lot_operation(
        self,
        context: AllocationContext,
        operation_transaction_id: int | None,
        lot_weights: Sequence[tuple[int, Decimal]],
        native_share: Decimal,
        target_share: Decimal,
        pool_target: Decimal,
    ) -> TargetOperationAllocation:
        """Build one audit operation, distributing ``*_share`` over lots by weight (running-remainder)."""
        total_weight = sum((weight for _lot_id, weight in lot_weights), Decimal("0"))
        lot_allocations: list[EconomicLotAllocation] = []
        remaining_native = native_share
        remaining_target = target_share
        for index, (lot_id, weight) in enumerate(lot_weights):
            if index == len(lot_weights) - 1 or total_weight <= Decimal("0"):
                allocated_target = remaining_target
                allocated_native = remaining_native
            else:
                allocated_target = target_share * weight / total_weight
                allocated_native = native_share * weight / total_weight
                remaining_target -= allocated_target
                remaining_native -= allocated_native
            lot_allocations.append(
                EconomicLotAllocation(
                    lot_id=lot_id,
                    weight=(weight / total_weight) if total_weight > Decimal("0") else Decimal("0"),
                    native_amount=allocated_native,
                    target_amount=allocated_target,
                )
            )
        operation_weight = (target_share / pool_target) if pool_target and pool_target != Decimal("0") else Decimal("1")
        return TargetOperationAllocation(
            context=context,
            operation_transaction_id=operation_transaction_id,
            weight=operation_weight,
            lot_allocations=tuple(lot_allocations),
        )


# ----------------------------------------------------------------------------
# Public helpers
# ----------------------------------------------------------------------------


def run_fifo_lot_engine(
    transactions: Sequence[TransactionLike | FifoInputTransaction],
    broker_shorting: dict[int, bool],
    *,
    split_ratios_by_tx_id: dict[int, Decimal] | None = None,
    split_event_ids_by_tx_id: dict[int, int] | None = None,
    reference_price_lookup: ReferencePriceLookup | None = None,
    economic_events: Sequence[EconomicEvent] = (),
    target_currency: str = "",
    replay_until: date | None = None,
    matching_method: LotMatchingMethod = LotMatchingMethod.FIFO,
    reward_allocation: RewardAllocation = RewardAllocation.OWN_LOT,
) -> FifoEngineResult:
    """Replay ``transactions`` of one asset into lots, matching outflows in ``matching_method`` order (default FIFO), a
    REWARD in a lot of its own or merged into the lots held the day before (``reward_allocation``, STK-3)."""
    return FifoLotEngine(
        transactions=transactions,
        broker_shorting=broker_shorting,
        split_ratios_by_tx_id=split_ratios_by_tx_id,
        split_event_ids_by_tx_id=split_event_ids_by_tx_id,
        reference_price_lookup=reference_price_lookup,
        economic_events=economic_events,
        target_currency=target_currency,
        replay_until=replay_until,
        matching_method=matching_method,
        reward_allocation=reward_allocation,
    ).run()


# ----------------------------------------------------------------------------
# Internal helpers
# ----------------------------------------------------------------------------


def _unit_price(amount: Decimal, quantity: Decimal) -> Decimal:
    if quantity == Decimal("0"):
        raise ValueError("Unit price requires non-zero quantity")
    return abs(amount) / abs(quantity)


def _own_fifo_cost(fragment: FragmentInterval) -> Decimal:
    """A fragment's own FIFO unit cost: the price an ADJUSTMENT-out ``hands_over_at_own_cost`` closes it at."""
    return fragment.unit_price


def _new_economic_accumulator() -> dict[str, Decimal]:
    return {
        "original_cost": Decimal("0"),
        "sale_proceeds": Decimal("0"),
        "gross_income": Decimal("0"),
        "allocated_fees": Decimal("0"),
        "allocated_taxes": Decimal("0"),
        "open_value": Decimal("0"),
    }
