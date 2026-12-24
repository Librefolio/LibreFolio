"""The significant digits a stored decimal keeps, and the rounding of a value to them.

The database keeps a decimal as a REAL, a double, which gives back exactly every decimal of at most
``REAL_SIGNIFICANT_DIGITS`` significant digits (C-97, decision D1). This module is the one home of that number, of the
rounding of a computed or an imported value to it, and of how the digits of a value are counted: the columns
(``db/real_decimal.py``) and their input limits (``db/precision.py``) read it, and so do the calculations.

It imports only the standard library, so a calculation that rounds loads no database layer: a Tool worker, which
computes without a database, reads it through ``fx_rates`` (lot PN-AVVIO of release 1.5).
"""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Context, Decimal

#: The significant digits a double keeps for every decimal: what a REAL gives back exactly.
REAL_SIGNIFICANT_DIGITS = 15

_REAL_HALF_EVEN = Context(prec=REAL_SIGNIFICANT_DIGITS, rounding=ROUND_HALF_EVEN)


def round_to_significant(value: Decimal) -> tuple[Decimal, bool]:
    """``(value rounded, whether it changed)``: ``value`` ``ROUND_HALF_EVEN`` to ``REAL_SIGNIFICANT_DIGITS`` significant
    digits, whether it is very large or has many decimal places (DF-8, the developer's decision of 15/12/2026).

    A value of 15 significant digits or fewer, trailing zeros not counted, comes back as it is, its form included, with
    ``False``: ``0.02600996`` → ``(0.02600996, False)``, ``1.50000000000000000`` → itself. One of more is rounded at
    its 15th digit: ``1.000000000000000001`` → ``(1.00000000000000, True)``. The one home of that rounding: a computed
    value (``db/precision.round_computed_value``) and an imported one (the import's notice says which rows) both use it.
    A value that is not finite comes back as it is, ``False``.
    """
    counts = digit_counts(value)
    if counts is None or counts[1] <= REAL_SIGNIFICANT_DIGITS:
        return value, False
    return _REAL_HALF_EVEN.plus(value), True


def digit_counts(value: Decimal) -> tuple[int, int, int] | None:
    """``(decimal places, significant digits, integer digits)`` of ``value``, trailing zeros not counted; None when it is
    not finite. Read from its digits, never through a context, so nothing rounds, overflows or underflows:
    ``1E+1000000`` has 1 000 001 integer digits, ``1E-2000000`` 2 000 000 decimal places (W-B58).
    """
    if not value.is_finite():
        return None
    _sign, digits, exponent = value.as_tuple()
    kept = len(digits)
    while kept > 1 and digits[kept - 1] == 0:
        kept -= 1
    exponent += len(digits) - kept
    if digits[:kept] == (0,):
        return 0, 1, 0
    return max(0, -exponent), kept, max(0, kept + exponent)
