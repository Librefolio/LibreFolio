"""The money each position's movements put into it and took out of it, day by day: what makes the value of a slice of assets a
return (``perimeter_returns``). A slice has no cash of its own, so a purchase is money that comes in from outside."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date as date_type
from decimal import Decimal

from backend.app.db.models import Transaction, TransactionType
from backend.app.services.financial_math.average_cost import CostEffect, CostStep
from backend.app.services.financial_math.income import CASH_INCOME_TYPES, transaction_type_code
from backend.app.services.financial_math.portfolio.models import ClassifiedTransaction, PositionDay
from backend.app.services.platform.data_quality_thresholds import QUANTITY_DUST_THRESHOLD

_ZERO = Decimal("0")
_CHARGE_TYPES = frozenset({TransactionType.FEE, TransactionType.TAX})
_TRADE_TYPES = frozenset({TransactionType.BUY, TransactionType.SELL})


class PositionMoney:
    """Fed by the replay with each movement of a day, then closed with the day (:meth:`close_day`).

    A purchase puts its amount in, a sale takes its proceeds out, and so does a cash income: it left the asset, so it is
    the slice's gain. A fee or a tax goes in without leaving a value, on the asset it names or on that of the movement it
    is linked to. Units that arrive with a cost, or cross the scope's edge, count at what the capital counts them. A
    reward, a split, units that leave without a value and a transfer inside the scope move no money.
    """

    def __init__(self, transactions: Iterable[Transaction]) -> None:
        self.days: list[PositionDay] = []
        self._position_of = {tx.id: (tx.asset_id, tx.broker_id) for tx in transactions if tx.asset_id is not None}
        # The positions the open day moved; None once a movement of theirs has no rate
        self._today: dict[tuple[int, int], Decimal | None] = {}

    def move(self, ctxn: ClassifiedTransaction, position: tuple[int, int], amount: Decimal | None, transfer_capital: Decimal | None, step: CostStep | None, *, in_kind_capital: bool) -> None:
        """A movement of units. ``amount`` is the size of its cash; ``transfer_capital`` and, for an ``in_kind_capital`` row,
        the cost ``step`` adds are what the replay adds to the capital for it."""
        tx = ctxn.tx
        money: Decimal | None = _ZERO
        if tx.type in _TRADE_TYPES:
            money = self._signed(tx, amount)
        elif tx.type == TransactionType.TRANSFER and ctxn.classification != "linked_internal":
            money = transfer_capital
        elif in_kind_capital and step is not None and step.effect in (CostEffect.ADD, CostEffect.ADD_MISSING_FX):
            money = step.cost_report_change if step.effect == CostEffect.ADD else None
        self._add(position, money)

    def cash(self, tx: Transaction, amount: Decimal | None) -> tuple[int, int] | None:
        """A movement of cash alone: the position it belongs to, None when it is of none."""
        is_charge = tx.type in _CHARGE_TYPES
        if not is_charge and transaction_type_code(tx) not in CASH_INCOME_TYPES:
            return None
        position = (tx.asset_id, tx.broker_id) if tx.asset_id is not None else self._position_of.get(tx.parent_transaction_id) if is_charge else None
        if position is not None:
            self._add(position, self._signed(tx, amount))
        return position

    def close_day(self, day: date_type, gains: Mapping[tuple[int, int], Decimal], quantities: Mapping[tuple[int, int], Decimal]) -> None:
        """Store the day of every position it moved, with its part of the day's purchase gain."""
        for position, money in self._today.items():
            asset_id, broker_id = position
            short = quantities.get(position, _ZERO) < -QUANTITY_DUST_THRESHOLD
            self.days.append(PositionDay(date=day, asset_id=asset_id, broker_id=broker_id, money=money, purchase_gain=gains.get(position, _ZERO), short=short))
        self._today = {}

    @staticmethod
    def _signed(tx: Transaction, amount: Decimal | None) -> Decimal | None:
        """The money put in: what the account paid; None when the amount has no rate."""
        if amount is None:
            return None if tx.amount else _ZERO
        return amount if tx.amount < 0 else -amount

    def _add(self, position: tuple[int, int], money: Decimal | None) -> None:
        before = self._today.get(position, _ZERO)
        self._today[position] = None if before is None or money is None else before + money
