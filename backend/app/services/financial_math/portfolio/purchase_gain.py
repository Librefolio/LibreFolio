"""What the new money of a day did by its end: what the day's purchases gained from the price paid, minus the day's costs
that no other movement explains. The TWRR of a day with new money reads it apart
(``returns.calculate_twrr_period_series``)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from backend.app.db.models import Transaction, TransactionType
from backend.app.services.financial_math.average_cost import ShortOpened

_ZERO = Decimal("0")
_ONE = Decimal("1")
_CHARGE_TYPES = frozenset({TransactionType.FEE, TransactionType.TAX})


@dataclass(slots=True)
class _Bought:
    """The units of one position bought on the day, what they cost, and those already sold again, with their proceeds."""

    units: Decimal = _ZERO
    cost: Decimal = _ZERO
    sold: Decimal = _ZERO
    proceeds: Decimal = _ZERO


def _part(amount: Decimal, units: Decimal, of: Decimal) -> Decimal:
    """The part of ``amount`` that ``units`` of ``of`` carry; the whole amount untouched, without a division's rounding."""
    return amount if units == of else amount * units / of


class DayPurchases:
    """The purchases of one day, fed with its movements in the order the replay reads them (additions first).

    Every quantity and amount is at the owner's share, the amounts in the report currency. A sale takes the units held
    before the day's purchases first, as FIFO does; the units bought and sold the same day count at the sale's price. A
    purchase that closes a short leaves nothing in the portfolio: those units, and their part of the charges, don't count.
    """

    def __init__(self) -> None:
        self._bought: dict[tuple[int, int], _Bought] = {}
        # The units the day's movements sold short, and what they brought in: a purchase the other way round
        self._shorted: dict[tuple[int, int], tuple[Decimal, Decimal]] = {}
        # The part of each purchase that opened units, and of each sale that sold them again; the fees and taxes linked to
        # some parent are matched to it at the end, whatever the order the day's rows were read in
        self._counted_part: dict[int, tuple[Decimal, Decimal]] = {}
        self._linked_charges: list[tuple[int, Decimal, tuple[int, int] | None]] = []
        self._free_charges = _ZERO
        # Of those, the ones that name their position
        self._own_charges: dict[tuple[int, int], Decimal] = {}
        # The legs of the day's conversions, by pair: both at the day's rate, their sum is what the conversion cost
        self._conversions: dict[tuple[int, int], list[Decimal]] = {}

    def move(self, tx: Transaction, key: tuple[int, int], quantity: Decimal, held_before: Decimal, amount: Decimal | None, short: ShortOpened | None = None) -> None:
        """A movement of the position ``key`` = (asset, broker): its signed quantity, the units held before it and the
        size of its amount (None when it has none, or no rate: that purchase is left out). ``short``: what it opened of a
        short, by a sale or an adjustment, at the base the average cost gives it (its proceeds, nothing). None for a transfer:
        its units are capital at the day's value."""
        if short is not None and short.proceeds_report is not None:
            units, proceeds = self._shorted.get(key, (_ZERO, _ZERO))
            self._shorted[key] = (units + short.quantity, proceeds + short.proceeds_report)
        if amount is None:
            return
        if tx.type == TransactionType.BUY and quantity > 0:
            opened = quantity - min(quantity, max(-held_before, _ZERO))
            if opened > 0:
                bought = self._bought.setdefault(key, _Bought())
                bought.units += opened
                bought.cost += _part(amount, opened, quantity)
                self._counted_part[tx.id] = (opened, quantity)
        elif tx.type == TransactionType.SELL and quantity < 0:
            counted = short.quantity if short is not None else _ZERO
            if (bought := self._bought.get(key)) is not None:
                left = bought.units - bought.sold
                taken = min(left, max(-quantity - max(held_before - left, _ZERO), _ZERO))
                if taken > 0:
                    bought.sold += taken
                    bought.proceeds += _part(amount, taken, -quantity)
                    counted += taken
            if counted > 0:
                self._counted_part[tx.id] = (counted, -quantity)

    def split(self, key: tuple[int, int], held_before: Decimal, held_after: Decimal) -> None:
        """A split of the position on the day: the units bought before it are rescaled with the position."""
        if held_before < 0 and key in self._shorted:
            units, proceeds = self._shorted[key]
            self._shorted[key] = (units * held_after / held_before, proceeds)
        bought = self._bought.get(key)
        if bought is not None and held_before > 0:
            bought.units = bought.units * held_after / held_before
            bought.sold = bought.sold * held_after / held_before

    def charge(self, tx: Transaction, amount: Decimal, position: tuple[int, int] | None = None) -> None:
        """A movement of cash alone, of ``position`` when it belongs to one. A fee or a tax follows the movement it is linked to, so it counts here with a purchase or
        a deposit of the day, or with the sale of what was bought that day, and stays out with any other; linked to nothing,
        it counts: spread over all the day's money, a cost is never magnified. So does what a conversion lost or gained
        against the day's rate, when its two legs are of the day."""
        cost = amount if tx.amount < 0 else -amount
        if tx.type in _CHARGE_TYPES and tx.parent_transaction_id is None:
            self._free_charges += cost
            if position is not None:
                self._own_charges[position] = self._own_charges.get(position, _ZERO) + cost
        elif tx.type in _CHARGE_TYPES:
            self._linked_charges.append((tx.parent_transaction_id, cost, position))
        elif tx.type == TransactionType.DEPOSIT:
            self._counted_part[tx.id] = (_ONE, _ONE)
        elif tx.type == TransactionType.FX_CONVERSION and tx.related_transaction_id is not None:
            pair = (min(tx.id, tx.related_transaction_id), max(tx.id, tx.related_transaction_id))
            self._conversions.setdefault(pair, []).append(-cost)

    def gain(self, value_of: Callable[[tuple[int, int], Decimal], Decimal | None]) -> Decimal:
        """The day's gain, given what some units of a position are worth at its end; without a price they count at cost."""
        total = sum((sum(legs) for legs in self._conversions.values() if len(legs) == 2), _ZERO) - self._free_charges
        for key, bought in self._bought.items():
            total += self._bought_gain(key, bought, value_of)
        for key, (units, proceeds) in self._shorted.items():
            value = value_of(key, -units)
            total += proceeds + (value if value is not None else -proceeds)
        for parent_id, amount, _position in self._linked_charges:
            if (part := self._counted_part.get(parent_id)) is not None:
                total -= _part(amount, *part)
        return total

    def gains_by_position(self, value_of: Callable[[tuple[int, int], Decimal], Decimal | None]) -> dict[tuple[int, int], Decimal]:
        """The part of :meth:`gain` that belongs to each position: its purchases and the costs counted with them. What is of
        no position stays out: a cost that names none, a cost linked to a deposit, what a conversion lost."""
        gains = {key: self._bought_gain(key, bought, value_of) for key, bought in self._bought.items()}
        for key, amount in self._own_charges.items():
            gains[key] = gains.get(key, _ZERO) - amount
        for parent_id, amount, position in self._linked_charges:
            if position is not None and (part := self._counted_part.get(parent_id)) is not None:
                gains[position] = gains.get(position, _ZERO) - _part(amount, *part)
        return gains

    @staticmethod
    def _bought_gain(key: tuple[int, int], bought: _Bought, value_of: Callable[[tuple[int, int], Decimal], Decimal | None]) -> Decimal:
        left = bought.units - bought.sold
        value = value_of(key, left) if left > 0 else _ZERO
        return bought.proceeds + (value if value is not None else _part(bought.cost, left, bought.units)) - bought.cost
