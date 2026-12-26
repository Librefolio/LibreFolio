"""The internal transfers of :class:`~backend.app.services.financial_math.portfolio.daily_state.DailyStateBuilder`: the
transfers between two brokers of the scope, their value and the capital of each leg.

Lane K8 of 1.5 cut it out of ``daily_state.py``, bodies unchanged.
"""

from __future__ import annotations

from datetime import date as date_type
from decimal import Decimal

import structlog

from backend.app.db.models import Transaction, TransactionType
from backend.app.services.financial_math.average_cost import (
    CostStep,
)
from backend.app.services.financial_math.portfolio.allocation_parts import allocation_parts
from backend.app.services.financial_math.portfolio.classifier import _CASH_LINKED_TYPES, _LINKED_TYPES
from backend.app.services.financial_math.portfolio.models import (
    ClassifiedTransaction,
    InternalAssetTransfer,
    ValuationSource,
)

logger = structlog.get_logger(__name__)


class DailyStateTransfersMixin:
    """Internal transfers between the brokers of the scope: pairs, flows, value and the capital of their legs."""

    def _is_capital_adjustment(self, tx: Transaction) -> bool:
        """True when a transaction is a priced in-kind ADJUSTMENT-in (a capital event).

        An opening / transfer / succession ADJUSTMENT that carries a per-unit
        ``cost_basis_override`` injects real book value WITHOUT any cash counterpart.
        Economically this is a capital contribution in kind (opening equity), NOT
        profit — so it must move the capital baseline (``cumulative_ecf``), leaving
        total P&L = NAV − capital to reflect only genuine market / realized / income
        effects. Without this the injected book value leaks into the "Other /
        reconciliation residual". An ADJUSTMENT-out has no value (N78-1): it is never
        a capital event, whatever cost basis the row holds.

        SPLIT-linked adjustments are excluded: a split redistributes existing cost
        over a new quantity, it neither adds nor removes economic capital.
        """
        return tx.type == TransactionType.ADJUSTMENT and tx.cost_basis_override is not None and tx.quantity is not None and tx.quantity > 0 and (tx.id is None or tx.id not in self.split_linked_tx_ids)

    def _internal_pairs(self) -> list[tuple[ClassifiedTransaction, ClassifiedTransaction, date_type, bool]]:
        """The linked internal pairs between two brokers: ``(sender, receiver, arrival_date, is_cash)``, once each.

        One for each linked-internal CASH_TRANSFER / FX_CONVERSION / TRANSFER pair whose two legs sit on different
        brokers. The sender is the leg going out (negative amount for cash, negative quantity for securities), the
        receiver the leg coming in; the arrival date is the later leg's date. Pairs without exactly one of each,
        same-broker pairs and ADJUSTMENT pairs are left out.
        """
        zero = Decimal("0")
        ctxn_by_id = {ctxn.tx.id: ctxn for ctxn in self.classified_txs if ctxn.tx.id is not None}
        seen_pairs: set[tuple[int, int]] = set()
        pairs: list[tuple[ClassifiedTransaction, ClassifiedTransaction, date_type, bool]] = []
        for ctxn in self.classified_txs:
            tx = ctxn.tx
            if ctxn.classification != "linked_internal" or ctxn.paired_tx is None or tx.id is None or tx.type not in _LINKED_TYPES:
                continue
            partner = ctxn_by_id.get(ctxn.paired_tx.id)
            if partner is None or partner.classification != "linked_internal" or partner.tx.type != tx.type:
                continue
            pair_key = (min(tx.id, partner.tx.id), max(tx.id, partner.tx.id))
            if pair_key in seen_pairs:
                continue
            seen_pairs.add(pair_key)
            if tx.broker_id is None or partner.tx.broker_id is None or tx.broker_id == partner.tx.broker_id:
                continue  # a same-broker pair never leaves the broker's line
            is_cash = tx.type in _CASH_LINKED_TYPES
            legs = (ctxn, partner)
            directions = [(leg.tx.amount if is_cash else leg.tx.quantity) or zero for leg in legs]
            senders = [leg for leg, direction in zip(legs, directions, strict=True) if direction < 0]
            receivers = [leg for leg, direction in zip(legs, directions, strict=True) if direction > 0]
            if len(senders) != 1 or len(receivers) != 1:
                logger.debug("Internal pair without one sender and one receiver: no broker flow", pair=pair_key)
                continue
            sender, receiver = senders[0], receivers[0]
            pairs.append((sender, receiver, max(sender.tx.date, receiver.tx.date), is_cash))
        return pairs

    def _internal_transfer_flows(self) -> list[tuple[date_type, int, int, Decimal]]:
        """Lot 41 — the capital flows of the internal pairs between two brokers (step 3b).

        One ``(arrival_date, sender_broker_id, receiver_broker_id, value)`` for each pair of :meth:`_internal_pairs`.

        ``value`` is what the arrival brings into the receiver's NAV, valued on the arrival
        date as the NAV values it — the received amount converted at that date, or the market
        value of the received quantity — at the sender's share, like the value in transit. A
        security with no price at all moves at the book cost the arrival adds to the receiver's
        pool, as the NAV values such a holding at its cost (J-17). A value that cannot be computed
        (a missing FX rate, an unknown cost) gives no flow, which is what the arrival adds to the NAV.

        Pure: it records no missing data, so a build with this method returning ``[]`` differs
        only in the per-broker capital.
        """
        zero = Decimal("0")
        flows: list[tuple[date_type, int, int, Decimal]] = []
        for sender, receiver, arrival, is_cash in self._internal_pairs():
            flow_value = self._internal_pair_value(sender, receiver, arrival, is_cash=is_cash)
            if flow_value is None:
                continue
            if flow_value != zero:
                flows.append((arrival, sender.tx.broker_id, receiver.tx.broker_id, flow_value))
        return flows

    def _internal_asset_transfers(self) -> list[InternalAssetTransfer]:
        """MF-A, P22 — the securities the internal pairs move between two brokers, with their value on arrival.

        The value is :meth:`_internal_pair_value`'s, the one the brokers' capital moves at; the cost moved is what the
        sender's average-cost pool gave up for the units, the basis of those it did not hold included (None when that cost
        is incomplete). Pure, like the flows.
        """
        transfers: list[InternalAssetTransfer] = []
        for sender, receiver, arrival, is_cash in self._internal_pairs():
            if is_cash or receiver.tx.asset_id is None:
                continue
            sender_step = self._movement_cost_step(sender.tx)
            cost_moved = -sender_step.moved_cost_report if sender_step is not None and sender_step.report_complete else None
            shorted = sender_step.short_opened if sender_step is not None else None
            receiver_step = self._movement_cost_step(receiver.tx)
            covered = receiver_step.short_covered if receiver_step is not None else None
            transfers.append(
                InternalAssetTransfer(
                    departure=sender.tx.date,
                    arrival=arrival,
                    asset_id=receiver.tx.asset_id,
                    sender_broker_id=sender.tx.broker_id,
                    receiver_broker_id=receiver.tx.broker_id,
                    value_at_arrival=self._internal_pair_value(sender, receiver, arrival, is_cash=False),
                    cost_moved=cost_moved,
                    shorted_share=shorted.quantity / abs(sender_step.movement.quantity) if shorted is not None else Decimal("0"),
                    shorted_cost=(shorted.proceeds_report or Decimal("0")) if shorted is not None else Decimal("0"),
                    covering_share=covered.quantity / abs(receiver_step.movement.quantity) if covered is not None else Decimal("0"),
                )
            )
        return transfers

    def _internal_pair_value(self, sender: ClassifiedTransaction, receiver: ClassifiedTransaction, arrival: date_type, *, is_cash: bool) -> Decimal | None:
        """What one internal pair's arrival brings into the receiver's NAV, at the sender's share; None when unknown.

        Cash: the received amount converted at the arrival date. Securities: the market value of the received
        quantity that day; with no price at all, the book cost the arrival adds to the receiver's pool, as the NAV
        values such a holding at its cost (J-17): an unknown cost adds nothing (the pool counts it at zero).
        """
        received = receiver.tx
        if is_cash:
            value = self._convert(abs(received.amount), received.currency, arrival) if received.currency else None
            return value * sender.share if value is not None else None
        if received.asset_id is None:
            return None
        valuation = self._market_value_for(received.asset_id, abs(received.quantity), arrival)
        if valuation.market_value is not None:
            return valuation.market_value * sender.share
        if valuation.source != ValuationSource.MISSING:
            return None
        received_cost = self._movement_cost_step(received)
        if received_cost is None or receiver.share == 0:
            return None
        # The step is at the receiver's share, the flow at the sender's, like the value in transit. A receiver pool
        # of incomplete cost (a MISSING holding) still takes the leg's known cost: the capital follows the pool's book
        # cost, so the gap stays with the broker whose cost is unknown.
        if receiver.share == sender.share:
            return received_cost.moved_cost_report
        return received_cost.moved_cost_report / receiver.share * sender.share

    def _movement_cost_step(self, tx: Transaction) -> CostStep | None:
        """The average-cost step of one position movement (``tx``), found by its id; None when it has none."""
        if tx.asset_id is None or tx.id is None:
            return None
        average_cost = self.average_costs.get((tx.asset_id, tx.broker_id))
        if average_cost is None:
            return None
        return next((step for step in average_cost.steps if step.movement.movement_id == tx.id), None)

    def _transfer_leg_capital(self, ctxn: ClassifiedTransaction, tx_qty: Decimal, step: CostStep | None = None) -> Decimal | None:
        """Lot 41 (D2/D5) — in-kind capital of a TRANSFER leg that forms no internal pair.

        A TRANSFER whose other leg is outside the scope (linked_external_*), missing, or never
        linked (an orphan) moves securities across the scope boundary without cash: capital,
        not profit. It counts at market value on its own date, for ``tx_qty`` (already at the
        broker's share): positive for securities received, negative for securities sent. A
        security with no price at all counts at the cost the leg moves in its pool (``step``),
        as the holding itself is valued at its book cost (J-17), so the transfer stays neutral.
        With the pool's cost incomplete the holding is MISSING, and the leg still moves its known
        cost (an unknown one counts as zero), as an incoming in-kind ADJUSTMENT moves the cost it
        adds: the capital follows the pool's book cost, so nothing is left behind once the units are
        gone. (An outgoing ADJUSTMENT has no value instead, N78-1: no capital moves.)
        None for any other row, for an internal-pair leg (step 3b handles it), for a
        split-linked row, or when the security cannot be valued that day.
        """
        tx = ctxn.tx
        if tx.type != TransactionType.TRANSFER or tx.asset_id is None or tx_qty == 0:
            return None
        if ctxn.classification == "linked_internal" or (tx.id is not None and tx.id in self.split_linked_tx_ids):
            return None
        valuation = self._market_value_for(tx.asset_id, abs(tx_qty), tx.date)
        if valuation.market_value is not None:
            return valuation.market_value if tx_qty > 0 else -valuation.market_value
        if valuation.source == ValuationSource.MISSING and step is not None:
            return step.moved_cost_report
        return None

    def _distribute_allocation(
        self,
        asset_id: int,
        day: date_type,
        mv: Decimal,
        by_type: dict[str, Decimal],
        by_sector: dict[str, Decimal],
        by_geo: dict[str, Decimal],
    ) -> None:
        """Distribute market value into allocation buckets, with the countries and sectors the asset's profile has on
        ``day`` (plan 68, D2). No profile, a voice absent or emptied on purpose: the whole value is unknown in that
        dimension; the country «Other» (a source's «rest of the world») is unknown too. The split is
        :func:`allocation_parts`'s."""
        parts = allocation_parts(self.asset_types.get(asset_id, "Unknown"), self.asset_classifications.get(asset_id), day, mv)
        by_type[parts.type_key] = by_type.get(parts.type_key, Decimal("0")) + mv
        for bucket, pairs in ((by_sector, parts.sector), (by_geo, parts.geography)):
            for key, amount in pairs:
                bucket[key] = bucket.get(key, Decimal("0")) + amount
