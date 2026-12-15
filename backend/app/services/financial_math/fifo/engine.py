"""FIFO lot engine: replays the transactions of an asset into lots, fragments, transfers and closures, and allocates income and costs to lots."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_DOWN, Decimal
from typing import Callable, Literal, Sequence

from backend.app.services.financial_math.fifo.economics import FifoEconomicsMixin
from backend.app.services.financial_math.fifo.events import _EVENT_PHASES, FifoEventsMixin
from backend.app.services.financial_math.fifo.models import (
    CustodyType,
    Direction,
    EconomicEvent,
    FifoDataQualityIssue,
    FifoEngineResult,
    FifoEvent,
    FifoInputTransaction,
    FifoLot,
    FragmentInterval,
    IssueCode,
    LotClosure,
    LotMatchingMethod,
    LotState,
    LotStateChange,
    LotStateKey,
    ReferencePriceLookup,
    ReferencePriceResolution,
    RewardAllocation,
    RewardMerge,
    SplitQuantitySnapshot,
    TransactionLike,
    _require_date,
    _require_decimal,
    _require_id,
)
from backend.app.services.financial_math.income import CASH_INCOME_TYPES
from backend.app.utils.datetime_utils import day_before

# Tolerance for the split cost invariant (q*p0 = const). Division by a ratio that
# doesn't divide evenly (e.g. a 3:1 split) produces a non-terminating decimal that
# Decimal's default 28-digit context truncates, so unit_price*ratio recombined with
# quantity/ratio can differ from the original cost by a sub-cent amount (~1E-25 for
# typical magnitudes) purely from truncation — not a real bug. A strict `!=` check
# would crash the engine on ordinary, common split ratios. Genuine logic errors
# produce discrepancies many orders of magnitude larger than this tolerance.
_COST_INVARIANT_TOLERANCE = Decimal("0.01")

# LIFO-1: the phase of the day's inflows (BUY, REWARD, ADJUSTMENT-in), after which a postponed departure runs
_INFLOW_PHASE = _EVENT_PHASES["BUY"]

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


@dataclass(slots=True)
class _PendingTransferPiece:
    pair_id: int
    lot_id: int
    destination_broker_id: int
    arrival_date: date
    quantity: Decimal
    transit_fragment_id: str | None
    unit_price: Decimal


class FifoLotEngine(FifoEventsMixin, FifoEconomicsMixin):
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

    LIFO-1 (K8 of 1.5, road B of EX): a departure whose broker does not hold the units yet at the start of its day — a
    broker without shorting, on a day with no split at its source or destination — waits whole for the day's inflows, and
    runs after the last of them (phase 4), before the outflows (phase 5), with its arrival when that is the same day
    (``_apply_transfer_depart``). Only a day that would fail without it changes: the departure then takes the lots the
    method takes from everything the broker holds by then, and a remainder still missing is today's
    ``FIFO_SOURCE_QUANTITY_MISSING``, with its true quantity.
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
        # Project 66 (M2): the cash income events by id, the parents a linked charge can follow onto the lots that earned
        # them. A REWARD parent is read from the replayed transactions instead (``_linked_reward``): in the MERGED view, or
        # with an unknown value, it has no income event.
        self._income_by_id = {event.transaction_id: event for event in self.economic_events if event.economic_type in CASH_INCOME_TYPES}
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
        # LIFO-1: the departures waiting for the inflows of their day, by pair, in replay order, and the same-day
        # arrival of each one met while it waited
        self._postponed_departures: dict[int, FifoEvent] = {}
        self._postponed_arrivals: dict[int, FifoEvent] = {}
        self._split_days: set[tuple[date, int]] = {(tx.date, tx.broker_id) for tx in self.transactions if tx.id in self.split_ratios_by_tx_id}
        # L4: each lot's state before and after each event that touched it; while an event runs, the state each lot had
        # when the event first touched it (None: the event opened it)
        self._lot_state_changes: dict[LotStateKey, LotStateChange] = {}
        self._touched_lots: dict[int, LotState | None] | None = None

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
            # LIFO-1: a postponed departure runs once its day's inflows are done, before the first outflow or the next day
            if self._postponed_departures and (event.date > next(iter(self._postponed_departures.values())).date or _EVENT_PHASES[event.kind] > _INFLOW_PHASE):
                self._run_postponed_departures()
            self._apply_recorded(event, handlers[event.kind])
        self._run_postponed_departures()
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
            lot_state_changes=dict(self._lot_state_changes),
        )

    def _apply_recorded(self, event: FifoEvent, handler: Callable[[FifoEvent], None]) -> None:
        """Apply ``event`` and record the state of every lot it touched, before and after (``LotStateChange``).

        A lot's state before is taken when the event first touches it (``_touch_lot``), so the record follows the replay's
        own order: the day's phases, a departure that waited for the day's inflows. An event that changes nothing (a
        departure put off until the inflows) records nothing; its later run records under the same key.
        """
        self._touched_lots = {}
        handler(event)
        touched, self._touched_lots = self._touched_lots, None
        leg = event.kind if event.kind in ("TRANSFER_DEPART", "TRANSFER_ARRIVE") else None
        event_id = _require_id(event.pair_id) if leg is not None else event.transaction_id
        for lot_id, before in touched.items():
            key: LotStateKey = (event_id, lot_id, leg)
            earlier = self._lot_state_changes.get(key)
            self._lot_state_changes[key] = LotStateChange(before=earlier.before if earlier is not None else before, after=self._lot_state(lot_id))

    def _touch_lot(self, lot_id: int) -> None:
        """Keep the lot's state before the running event changes it, the first time the event touches it."""
        if self._touched_lots is not None and lot_id not in self._touched_lots:
            self._touched_lots[lot_id] = self._lot_state(lot_id) if lot_id in self._lots else None

    def _lot_state(self, lot_id: int) -> LotState:
        """The lot's open units and their cost, in its currency: its open fragments, in transit included, and the pieces of
        a same-day transfer between its departure and its arrival (they have no transit fragment)."""
        pieces = [(fragment.quantity, fragment.unit_price) for fragment in self._active_fragments.values() if fragment.lot_id == lot_id]
        pieces += [(piece.quantity, piece.unit_price) for transfer in self._pending_transfers.values() for piece in transfer if piece.lot_id == lot_id and piece.transit_fragment_id is None]
        return LotState(quantity=sum((quantity for quantity, _ in pieces), Decimal("0")), cost=sum((quantity * unit_price for quantity, unit_price in pieces), Decimal("0")))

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

    def _apply_transfer_depart(self, event: FifoEvent, *, may_wait: bool = True) -> None:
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
        if may_wait and self._waits_for_the_days_inflows(event, source_broker_id, destination_broker_id, quantity):
            self._postponed_departures[pair_id] = event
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

    def _waits_for_the_days_inflows(self, event: FifoEvent, source_broker_id: int, destination_broker_id: int, quantity: Decimal) -> bool:
        """Whether a departure waits, whole, for the inflows of its day (LIFO-1, road B of EX, 14/12/2026).

        Only when its broker holds fewer units than it sends at that point of the day — today's failure — on a broker
        without shorting, and on a day with no split of the asset at its source or destination broker: a split rescales
        the units that leave and those in transit, so its day keeps today's order and its failure. A departure its broker
        can serve runs at the start of the day as before, so no day that works today changes.
        """
        if self.broker_shorting.get(source_broker_id, False):
            return False
        if (event.date, source_broker_id) in self._split_days or (event.date, destination_broker_id) in self._split_days:
            return False
        held = sum((fragment.quantity for fragment in self._broker_fragments(source_broker_id, "LONG")), Decimal("0"))
        return held < quantity

    def _run_postponed_departures(self) -> None:
        """Run the departures that waited for their day's inflows, in replay order, each with its arrival of the same day.

        Each runs as a departure of the start of the day would (no second wait): what its broker still lacks is today's
        ``FIFO_SOURCE_QUANTITY_MISSING``. An arrival on a later day finds the pieces waiting in ``_pending_transfers``, as
        it always did.
        """
        while self._postponed_departures:
            pair_id, departure = next(iter(self._postponed_departures.items()))
            del self._postponed_departures[pair_id]
            self._apply_recorded(departure, lambda event: self._apply_transfer_depart(event, may_wait=False))
            arrival = self._postponed_arrivals.pop(pair_id, None)
            if arrival is not None:
                self._apply_recorded(arrival, self._apply_transfer_arrive)

    def _apply_transfer_arrive(self, event: FifoEvent) -> None:
        pair_id = _require_id(event.pair_id)
        if pair_id in self._postponed_departures:
            # LIFO-1: its departure waits for the day's inflows; the arrival runs right after it
            self._postponed_arrivals[pair_id] = event
            return
        for piece in self._pending_transfers.get(pair_id, []):
            self._touch_lot(piece.lot_id)  # before the pieces leave the pending list: a same-day piece counts there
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
        self._touch_lot(transaction_id)  # before the lot exists: the event opens it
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
        self._touch_lot(lot_id)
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
        self._touch_lot(fragment.lot_id)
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


def _own_fifo_cost(fragment: FragmentInterval) -> Decimal:
    """A fragment's own FIFO unit cost: the price an ADJUSTMENT-out ``hands_over_at_own_cost`` closes it at."""
    return fragment.unit_price
