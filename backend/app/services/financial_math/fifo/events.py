"""The events of a lot replay: the transactions of an asset classified into dated events (transfer pairs
resolved, splits and merged rewards placed) and the order they replay in within a day (``_EVENT_PHASES``).

A mixin of :class:`~backend.app.services.financial_math.fifo.engine.FifoLotEngine` (lane K8 of 1.5 cut it out of that
module, bodies unchanged): it reads the engine's inputs and caches (``transactions``, ``_tx_by_id``, the split maps,
``replay_until``, ``reward_allocation``) and reports through ``_issue``.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from backend.app.services.financial_math.fifo.models import (
    FifoEvent,
    FifoInputTransaction,
    RewardAllocation,
)
from backend.app.services.financial_math.splits import is_valid_split_ratio
from backend.app.services.financial_math.trade_amount import unit_price_on_quote_axis

# The phase of each event kind within one day (``FifoLotEngine._event_sort_key``): transfers at the start of the day,
# then splits, then a reward merged into the lots (MERGED view, STK-3: first of the day's movements, on the lots held the
# day before), then the inflows (BUY, REWARD, ADJUSTMENT_IN), and last the outflows (SELL, ADJUSTMENT_OUT). A departure
# its broker cannot serve at the start of its day waits for the day's inflows instead (LIFO-1, ``FifoLotEngine.run``).
_EVENT_PHASES: dict[str, int] = {"TRANSFER_DEPART": 0, "TRANSFER_ARRIVE": 1, "SPLIT": 2, "REWARD_MERGE": 3, "BUY": 4, "REWARD": 4, "ADJUSTMENT_IN": 4, "SELL": 5, "ADJUSTMENT_OUT": 5}


class FifoEventsMixin:
    """Classify the transactions into replay events, and order them."""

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
        ADJUSTMENT-in) and last the outflows (SELL, ADJUSTMENT-out); by id inside each phase. The order classified, which
        the result keeps: a departure that waits for the day's inflows (LIFO-1) is applied later, but stays listed here.

        Inflows before outflows (project 69, D4 and D4b, both methods): a transaction carries a day, not a time, and the
        balance check reads the quantity at the end of the day. A sale recorded before the purchase of its day closes
        that purchase instead of failing a broker without shorting; on a broker with shorting it no longer opens a short
        of a few hours: the purchase opens a long lot and the sale closes it, with the same realized gain.
        """
        phase = _EVENT_PHASES[event.kind]
        return event.date, phase, event.transaction_id, event.pair_id or event.transaction_id


def _unit_price(amount: Decimal, quantity: Decimal) -> Decimal:
    """A trade's unit price on the quote's axis, base 1, from the one home (``unit_price_on_quote_axis``); a zero
    quantity raises ``ValueError``, the error the FIFO replay reports."""
    if quantity == Decimal("0"):
        raise ValueError("Unit price requires non-zero quantity")
    return unit_price_on_quote_axis(abs(quantity), abs(amount), None)
