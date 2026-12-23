"""The cash a flow moves, by pool: deposits, withdrawals and cash transfers split over the pools they draw on, and the
cash linked to a trade moved with it.

Lane K8 of 1.5 cut it out of ``daily_state.py``, bodies unchanged.
"""

from __future__ import annotations

from decimal import Decimal

from backend.app.db.models import TransactionType
from backend.app.services.financial_math.portfolio.models import (
    ClassifiedTransaction,
)


def _deposit_pools(bid: int, amount: Decimal, K: dict[int, Decimal], R: dict[int, Decimal], withdrawn: Decimal) -> Decimal:
    """The pools of cash coming into the scope (a DEPOSIT): it first restores withdrawn returns into R, the rest is
    capital in K. Returns the withdrawn pool after it."""
    restore = min(amount, withdrawn)
    R[bid] += restore
    K[bid] += amount - restore
    return withdrawn - restore


def _result_pools(bid: int, result: Decimal, K: dict[int, Decimal], R: dict[int, Decimal]) -> None:
    """The pools of a result realized (a sale's, a buy-back's): a gain is a return in R, a loss eats the returns and then the capital."""
    R[bid] += result
    if R[bid] < 0:
        K[bid] += R[bid]
        R[bid] = Decimal("0")


def _withdrawal_pools(bid: int, amount: Decimal, K: dict[int, Decimal], R: dict[int, Decimal], withdrawn: Decimal) -> Decimal:
    """The pools of cash leaving the scope (a WITHDRAWAL): capital first, then returns, which go to the withdrawn pool.
    Returns the withdrawn pool after it."""
    zero = Decimal("0")
    from_k = min(amount, max(K[bid], zero))
    K[bid] -= from_k
    from_r = min(amount - from_k, max(R[bid], zero))
    R[bid] -= from_r
    return withdrawn + from_r


def _cash_transfer_pools(ctxn: ClassifiedTransaction, amount: Decimal, K: dict[int, Decimal], R: dict[int, Decimal], withdrawn: Decimal, transfer_splits: dict[int, tuple[Decimal, Decimal]] | None) -> Decimal:
    """The pools of one CASH_TRANSFER or FX_CONVERSION leg; returns the withdrawn pool after it.

    A linked-internal leg moves its split between the two brokers (:func:`_move_linked_cash`, J2). A leg whose partner is
    outside the scope, or an orphan, is an external flow of the capital baseline (the classifier counts it so): its pools
    move as a deposit into the scope or a withdrawal out of it (B3, MF-J3).
    """
    if ctxn.classification == "linked_internal":
        _move_linked_cash(ctxn, amount, K, R, transfer_splits)
        return withdrawn
    if ctxn.tx.amount > 0:
        return _deposit_pools(ctxn.tx.broker_id, amount, K, R, withdrawn)
    if ctxn.tx.amount < 0:
        return _withdrawal_pools(ctxn.tx.broker_id, amount, K, R, withdrawn)
    return withdrawn


def _move_linked_cash(ctxn: ClassifiedTransaction, amount: Decimal, K: dict[int, Decimal], R: dict[int, Decimal], transfer_splits: dict[int, tuple[Decimal, Decimal]] | None) -> None:
    """The pools of one leg of a linked-internal cash transfer or currency conversion (J2, D-MF4).

    The departure leaves R first, then K, and records its ``(from R, amount)`` by its id; the arrival brings back what
    the departure took from each pool. The two legs' amounts can differ — a conversion's spread, the rate move while the
    cash travels, two brokers owned at different shares — and the engine's P&L already counts that gap (no leg is an
    external flow): it is booked as a result, a gain to R, a loss out of R first and then of K, as a FEE.
    An arrival whose departure is unknown arrives in K.
    """
    zero = Decimal("0")
    tx = ctxn.tx
    bid = tx.broker_id
    if tx.amount < 0:
        from_r = min(amount, max(R[bid], zero))
        R[bid] -= from_r
        K[bid] -= amount - from_r
        if transfer_splits is not None and tx.id is not None:
            transfer_splits[tx.id] = (from_r, amount)
    elif tx.amount > 0:
        departure = transfer_splits.pop(ctxn.paired_tx.id, None) if transfer_splits is not None and ctxn.paired_tx is not None else None
        if departure is None or departure[1] == zero:
            K[bid] += amount
            return
        from_r, sent = departure
        K[bid] += sent - from_r
        R[bid] += from_r + (amount - sent)
        if R[bid] < zero:
            K[bid] += R[bid]
            R[bid] = zero


def _is_linked_cash_arrival(ctxn: ClassifiedTransaction) -> bool:
    """The incoming leg of a linked-internal CASH_TRANSFER or FX_CONVERSION."""
    tx = ctxn.tx
    return ctxn.classification == "linked_internal" and tx.type in (TransactionType.CASH_TRANSFER, TransactionType.FX_CONVERSION) and tx.amount is not None and tx.amount > 0
