"""
The amount of a trade and its unit price: one the user types, the other follows (#47, the transaction form).

A BUY or a SELL stores a quantity and an amount; the unit price is only a way of typing the amount. The two directions
use the one convention of the whole app, the market quote's: ``value = quantity / quote_base_quantity × price``
(``valuation.compute_holding_value``), so a bond quoted on base 100 is entered the way its quote is read.

The result is exact when it fits the 15 significant digits a column keeps, and otherwise rounded half-even at its 15th
significant digit (DF-8, 15/12/2026: the decimal places are not limited, so ``3 × 0.333333333333`` is ``0.999999999999``,
no longer ``1.000000``): a calculated value is never a surprise at save time, the form shows exactly what will be stored.
The rounding is ``significant_digits.round_to_significant``'s, its one home; this module does no I/O.
"""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal, localcontext

from backend.app.services.financial_math.significant_digits import round_to_significant
from backend.app.services.financial_math.valuation import compute_holding_value, normalize_quote_base_quantity

#: Working precision of the multiplication and the division: the product of two values of 15 significant digits has at
#: most 30, so it is exact; a quotient is cut here, far past the 15 digits it is rounded to.
_WORKING_PRECISION = 80


def amount_from_unit_price(quantity: Decimal, unit_price: Decimal, quote_base_quantity: int | None) -> Decimal:
    """The amount of ``quantity`` units bought at ``unit_price`` (per ``quote_base_quantity`` units): exact, or rounded
    half-even at its 15th significant digit when it has more (``round_to_significant``)."""
    with localcontext() as context:
        context.prec = _WORKING_PRECISION
        context.rounding = ROUND_HALF_EVEN
        return round_to_significant(compute_holding_value(quantity, unit_price, quote_base_quantity))[0]


def unit_price_on_quote_axis(quantity: Decimal, amount: Decimal, quote_base_quantity: int | None) -> Decimal:
    """The unit price per ``quote_base_quantity`` units that ``amount`` paid for ``quantity`` units: ``amount / quantity ×
    base``, unrounded, in the caller's decimal context — the one home of a trade's price on the quote's axis.

    The division comes first, then the base: the order the trade marks of ``price_marks`` always used, which at the
    default 28 digits decides the last digit for a base other than a power of ten. Signs follow the inputs; a zero
    quantity raises (``ZeroDivisionError``, or ``InvalidOperation`` for 0 / 0).
    """
    return amount / quantity * Decimal(normalize_quote_base_quantity(quote_base_quantity))


def quantity_for_amount(amount: Decimal, unit_price: Decimal, quote_base_quantity: int | None) -> Decimal:
    """The quantity ``amount`` buys at ``unit_price`` per ``quote_base_quantity`` units: ``amount / unit_price × base``,
    unrounded, in the caller's decimal context — the inverse of :func:`amount_from_unit_price` (a bond's nominal from
    the cash of its redemption and its price per 100, K3-4).

    The division comes first, then the base, as :func:`unit_price_on_quote_axis`. A zero unit price raises
    (``ZeroDivisionError``, or ``InvalidOperation`` for 0 / 0).
    """
    return amount / unit_price * Decimal(normalize_quote_base_quantity(quote_base_quantity))


def unit_price_from_amount(quantity: Decimal, amount: Decimal, quote_base_quantity: int | None) -> Decimal:
    """The unit price (per ``quote_base_quantity`` units) that ``amount`` paid for ``quantity`` units: exact, or rounded
    half-even at its 15th significant digit when it has more (``round_to_significant``).

    Raises ``ZeroDivisionError`` for a zero quantity: no price is behind an amount paid for nothing.
    """
    if quantity == 0:
        raise ZeroDivisionError("no unit price is behind an amount paid for a zero quantity")
    with localcontext() as context:
        context.prec = _WORKING_PRECISION
        context.rounding = ROUND_HALF_EVEN
        return round_to_significant(unit_price_on_quote_axis(quantity, amount, quote_base_quantity))[0]
