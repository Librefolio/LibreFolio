"""
Database numeric precision for LibreFolio.

Provides functions to work with database numeric precision, the input limits and the cut of a provider's or a computed
value. All numeric columns in the database are declared NUMERIC(precision, scale); quantities, amounts, cost bases, event
values, prices and exchange rates use ``RealDecimal`` (``db/real_decimal.py``), which reads back the decimal written, at
most 15 significant digits.

DF-8 (the developer's decision, 15/12/2026): a value keeps as many decimal places as it has. The scale of a
``RealDecimal`` column is its SQL declaration only, and no limit: the limits are the 15 significant digits a REAL gives
back (``REAL_SIGNIFICANT_DIGITS``, decision D1) and the digits before the decimal point (``max_integer_digits``).
A value over the 15 digits is refused when someone typed it (decision D2); a broker file's is rounded half-even to its
15th digit when the file is parsed, with a ``values_rounded`` warning (``services/brim/parsing.py``); a provider's is
truncated down to its 15th digit (``truncate_to_db_precision``), a computed one rounded half-even to it
(``round_computed_value``, ``round_to_significant``).

Usage:
    from backend.app.db.precision import get_model_column_precision, truncate_to_db_precision

    # The digits before the decimal point a close may have
    max_integer_digits(PriceHistory, "close")
    # Returns: 12

    # A provider's value as the column keeps it: 15 significant digits
    value = Decimal("175.12345678901234")
    truncated = truncate_to_db_precision(value, PriceHistory, "close")
    # Returns: Decimal("175.123456789012")
"""

from decimal import ROUND_DOWN, ROUND_HALF_EVEN, Context, Decimal
from typing import Optional, Tuple, Type

from sqlalchemy import Numeric
from sqlalchemy.types import TypeDecorator
from sqlmodel import SQLModel

from backend.app.db.models import FxRate, PriceHistory
from backend.app.db.real_decimal import REAL_SIGNIFICANT_DIGITS, RealDecimal
from backend.app.schemas.common import MAX_DECIMAL_EXPONENT

#: The codes of ``decimal_limit_issue``: the same values as ``TXValidationCode`` (schemas/transactions/batch.py). The
#: decimal places have no code since DF-8: they are not limited.
SIGNIFICANT_DIGITS_EXCEEDED = "significantDigitsExceeded"
INTEGER_DIGITS_EXCEEDED = "integerDigitsExceeded"

#: The digits before the decimal point of a quantity and of a transaction amount (night decision N63, 17/10/2026): 15,
#: as many as a REAL gives back, not the 12 their declarations leave (``RealDecimal(22, 10)``, ``RealDecimal(18, 6)``). A
#: thousand billion VND or IDR is a real amount, and release 1.2, which never enforced the declarations on SQLite, may
#: hold such data already. Every other column keeps the digits it declares (``max_integer_digits``).
_INTEGER_DIGITS_BY_COLUMN = {("transactions", "quantity"): REAL_SIGNIFICANT_DIGITS, ("transactions", "amount"): REAL_SIGNIFICANT_DIGITS}

#: The lowest power of ten a value's leading digit may have (DF-8): the API's own bound (``MAX_DECIMAL_EXPONENT``, ±100,
#: R13-SEC7-3). With no decimal places limit, only this keeps out of a column a value the app could not hand back through
#: its API (a ``Currency`` refuses it, so a conversion or a valuation of it would fail); a double keeps far smaller ones.
#: From 1E-101 down a value is refused like one that is not finite.
_SMALLEST_EXPONENT = -MAX_DECIMAL_EXPONENT

_WIDE_CONTEXT = Context(prec=60)
_REAL_DOWN = Context(prec=REAL_SIGNIFICANT_DIGITS, rounding=ROUND_DOWN)
_REAL_HALF_EVEN = Context(prec=REAL_SIGNIFICANT_DIGITS, rounding=ROUND_HALF_EVEN)


def get_model_column_precision(model: Type[SQLModel], column_name: str) -> Tuple[int, int]:
    """
    Get (precision, scale) for a numeric column from SQLModel.

    Reads the column type definition from the model to get the actual
    precision and scale values, avoiding hardcoded constants.

    Args:
        model: SQLModel class (e.g., PriceHistory, FxRate)
        column_name: Column name (e.g., "close", "rate")

    Returns:
        Tuple of (precision, scale)
        - precision: Total number of digits
        - scale: Number of decimal digits
        Example: (18, 6) means 18 total digits, 6 after decimal point

    Raises:
        ValueError: If column not found or not a Numeric type

    Example:
        >>> get_model_column_precision(PriceHistory, "close")
        (24, 12)
        >>> get_model_column_precision(FxRate, "rate")
        (24, 10)
    """
    # Get the table columns from SQLModel
    # Valid SQLModel/SQLAlchemy models always have __table__ after definition
    try:
        table = model.__table__
    except AttributeError:
        raise ValueError(f"Model {model.__name__} is not a valid SQLModel/SQLAlchemy model (no __table__)") from None

    if column_name not in table.columns:
        raise ValueError(f"Column '{column_name}' not found in {model.__name__}")

    column = table.columns[column_name]
    column_type = column.type
    # A RealDecimal (C-97) declares its precision and scale on the Numeric it decorates.
    if isinstance(column_type, TypeDecorator):
        column_type = column_type.impl_instance

    # Check if it's a Numeric type
    if not isinstance(column_type, Numeric):
        raise ValueError(f"Column '{column_name}' in {model.__name__} is not Numeric type " f"(found: {type(column_type).__name__})")

    precision = column_type.precision
    scale = column_type.scale

    if precision is None or scale is None:
        raise ValueError(f"Column '{column_name}' in {model.__name__} has undefined precision/scale")

    return precision, scale


def truncate_to_db_precision(value: Decimal, model: Type[SQLModel], column_name: str) -> Decimal:
    """
    Truncate a provider's decimal to what the column reads back.

    Prevents false update detection when re-syncing identical values: what is stored is what is read back, so the
    comparison sees the value the database holds.

    Args:
        value: Decimal value to truncate
        model: SQLModel class (e.g., PriceHistory, FxRate)
        column_name: Column name (e.g., "close", "rate")

    Returns:
        Truncated Decimal matching DB precision

    Example:
        >>> truncate_to_db_precision(Decimal("175.12345678901234"), PriceHistory, "close")
        Decimal("175.123456789012")  # 15 significant digits

        >>> truncate_to_db_precision(Decimal("0.000000000000012345"), PriceHistory, "close")
        Decimal("1.2345E-14")  # every decimal place it has (DF-8)

    Note:
        On a ``RealDecimal`` column the value keeps at most ``REAL_SIGNIFICANT_DIGITS`` significant digits, ``ROUND_DOWN``,
        and every decimal place within them (DF-8): the column reads back no more, so what is written is what is read
        back (C-97). On a plain ``Numeric`` column, the scale it declares, ``ROUND_DOWN``.
    """
    if isinstance(model.__table__.columns[column_name].type, RealDecimal):
        return _REAL_DOWN.plus(value)
    _precision, scale = get_model_column_precision(model, column_name)
    return value.quantize(Decimal(10) ** -scale, rounding=ROUND_DOWN, context=_WIDE_CONTEXT)


def round_computed_value(value: Decimal, model: Type[SQLModel], column_name: str) -> Decimal:
    """A value that was COMPUTED (a quotient, a product), rounded to what the column keeps: C-97, decision D6.

    On a ``RealDecimal`` column, ``ROUND_HALF_EVEN`` to ``REAL_SIGNIFICANT_DIGITS`` significant digits, every decimal
    place within them kept (DF-8): the result passes ``decimal_limit_issue``'s significant digits; never its digits
    before the decimal point (W-B58), which no rounding can bring back. On a plain ``Numeric`` column, ``ROUND_HALF_EVEN``
    to the scale it declares. For the values a plugin derives, such as a per-unit cost from a total and a quantity
    (1000 / 3 → 333.333333333333). Never for a value the user typed: over the limit it is refused, never rounded
    (decision D2).

    A value that already fits comes back as it is, its form included: ``100.00 / 100`` stays ``1.00``, not
    ``1.000000000000`` (the import shows it as computed, and the parse output stays what it was).
    """
    if isinstance(model.__table__.columns[column_name].type, RealDecimal):
        return round_to_significant(value)[0]
    _precision, scale = get_model_column_precision(model, column_name)
    exponent = value.as_tuple().exponent
    if not isinstance(exponent, int) or -exponent > scale:
        return value.quantize(Decimal(1).scaleb(-scale), rounding=ROUND_HALF_EVEN, context=_WIDE_CONTEXT)
    return value


def round_to_significant(value: Decimal) -> Tuple[Decimal, bool]:
    """``(value rounded, whether it changed)``: ``value`` ``ROUND_HALF_EVEN`` to ``REAL_SIGNIFICANT_DIGITS`` significant
    digits, whether it is very large or has many decimal places (DF-8, the developer's decision of 15/12/2026).

    A value of 15 significant digits or fewer, trailing zeros not counted, comes back as it is, its form included, with
    ``False``: ``0.02600996`` → ``(0.02600996, False)``, ``1.50000000000000000`` → itself. One of more is rounded at
    its 15th digit: ``1.000000000000000001`` → ``(1.00000000000000, True)``. The one home of that rounding: a computed
    value (``round_computed_value``) and an imported one (the import's notice says which rows) both use it. A value
    that is not finite comes back as it is, ``False``.
    """
    counts = _digit_counts(value)
    if counts is None or counts[1] <= REAL_SIGNIFICANT_DIGITS:
        return value, False
    return _REAL_HALF_EVEN.plus(value), True


def _digit_counts(value: Decimal) -> Optional[Tuple[int, int, int]]:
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


def max_integer_digits(model: Type[SQLModel], column_name: str) -> int:
    """The digits before the decimal point a value of the column may have (W-B58): 15 for a quantity and a transaction
    amount (decision N63), otherwise what the column declares, precision − scale (12 for a price, a per-unit cost basis
    and an event value, 24 for a volume).
    """
    precision, scale = get_model_column_precision(model, column_name)
    return _INTEGER_DIGITS_BY_COLUMN.get((model.__tablename__, column_name), precision - scale)


def integer_digits_issue(value: Decimal, model: Type[SQLModel], column_name: str) -> Optional[Tuple[str, int]]:
    """``(INTEGER_DIGITS_EXCEEDED, max_integer_digits)`` when ``value`` is not finite or has more digits before the
    decimal point than the column takes, otherwise None: the size limit alone (W-B58). For a value whose decimals are
    not refused (a volume, a count) and for a provider's value before it is truncated (``storable_value``).
    """
    maximum = max_integer_digits(model, column_name)
    counts = _digit_counts(value)
    if counts is None or counts[2] > maximum:
        return INTEGER_DIGITS_EXCEEDED, maximum
    return None


def _below_the_smallest(value: Decimal) -> bool:
    """Whether ``value``, not zero, is closer to zero than the API carries (``1E-101`` and below, ``_SMALLEST_EXPONENT``,
    DF-8)."""
    return value.is_finite() and value != 0 and value.adjusted() < _SMALLEST_EXPONENT


def decimal_limit_issue(value: Decimal, model: Type[SQLModel], column_name: str) -> Optional[Tuple[str, int]]:
    """What keeps ``value`` out of the column, or None: the input limit of C-97 (issue #43), never a rounding.

    The decimal places are not limited (DF-8, the developer's decision of 15/12/2026): ``0.02600996`` and
    ``0.000000000000000001`` pass. ``(SIGNIFICANT_DIGITS_EXCEEDED, 15)`` when it has more significant digits, trailing
    zeros not counted, than a REAL gives back (``REAL_SIGNIFICANT_DIGITS``, decision D1); otherwise
    ``(INTEGER_DIGITS_EXCEEDED, max_integer_digits)`` when it has more digits before the decimal point than the column
    takes (15 for a quantity and an amount, decision N63; the declared ones elsewhere), or is not finite (W-B58:
    ``1E+60``, one digit and no decimals, passed, and past 1.8e308 a double is infinite), or is closer to zero than the
    API carries (below ``1E-100``, its exponent bound: a value typed is refused there first, a provider's here). A
    value over two limits names the first. The digits are counted without a context (``_digit_counts``), so
    ``1E+1000000`` and ``1E-2000000`` are refused, never an overflow or a zero.
    """
    maximum = max_integer_digits(model, column_name)
    counts = _digit_counts(value)
    if counts is None or _below_the_smallest(value):
        return INTEGER_DIGITS_EXCEEDED, maximum
    _places, significant, integer = counts
    if significant > REAL_SIGNIFICANT_DIGITS:
        return SIGNIFICANT_DIGITS_EXCEEDED, REAL_SIGNIFICANT_DIGITS
    if integer > maximum:
        return INTEGER_DIGITS_EXCEEDED, maximum
    return None


def storable_value(value: Decimal, model: Type[SQLModel], column_name: str) -> Optional[Decimal]:
    """A provider's value as the column keeps it (``truncate_to_db_precision``), or None when no truncation makes it fit:
    not finite, more digits before the decimal point than the column takes (W-B58), or closer to zero than the API
    carries (below ``1E-100``, DF-8). Never raises; the caller skips a None and says so.
    """
    if integer_digits_issue(value, model, column_name) is not None or _below_the_smallest(value):
        return None
    return truncate_to_db_precision(value, model, column_name)


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def truncate_priceHistory(value: Decimal, column_name: str = "close") -> Decimal:
    """Truncate value with the precision used in DB price_history.<column_name>."""
    return truncate_to_db_precision(value, PriceHistory, column_name)


def storable_price(value: Decimal, column_name: str = "close") -> Optional[Decimal]:
    """A provider's price as ``price_history.<column_name>`` keeps it (``truncate_priceHistory``), or None when it cannot:
    not finite, more integer digits than the column declares, or closer to zero than the API carries (``storable_value``).
    A close is never 0, and returns divide by it: since DF-8 the truncation keeps every decimal place, so a close above
    zero stays above zero (``1E-13`` is kept), and the guard below holds that. W-B58.
    """
    stored = storable_value(value, PriceHistory, column_name)
    if stored is None or (column_name == "close" and stored == 0 and value != 0):
        return None
    return stored


def truncate_fx_rate(value: Decimal) -> Decimal:
    """Truncate value to what fx_rates.rate reads back: ``REAL_SIGNIFICANT_DIGITS`` significant digits, ``ROUND_DOWN``,
    every decimal place within them (DF-8, 15/12/2026; before, 10 decimal places and no cut to the 15 digits).

    ``1.0850123456789`` stays itself; ``0.000000000012345`` (a rate of a coin worth little) keeps its digits, where the 10
    decimal places made it 0; ``123456789.1234567891`` becomes ``123456789.123456``. The limits of X-R38/X-R50 stay
    ``storable_fx_rate``'s: 14 digits before the point, the double below ``1E+14``.
    """
    return _REAL_DOWN.plus(value)


def storable_fx_rate(value: Decimal) -> Optional[Decimal]:
    """An exchange rate as ``fx_rates.rate`` keeps it (``truncate_fx_rate``), or None when it cannot (X-R38, the FX side
    of W-B58): not finite, more digits before the decimal point than the column declares (``max_integer_digits``: 14),
    0, or closer to zero than the API carries (DF-8: below ``1E-100``; a rate is never 0, its inverse and the conversions
    divide by it). Never raises; a negative rate is the caller's business (``upsert_rates_bulk`` refuses it).

    The double SQLite keeps must stay below ``1E+14`` too (X-R50): a rate within about 0.008 of it, with more digits than
    a double holds (``99999999999999.995``), has 14 digits before the point but is written as ``1E+14``, which every
    read skips as unusable (``usable_fx_rate_bounds``); it is refused here, never answered «inserted».
    """
    if integer_digits_issue(value, FxRate, "rate") is not None or _below_the_smallest(value):
        return None
    stored = truncate_fx_rate(value)
    if stored == 0 or float(stored) >= float(usable_fx_rate_bounds()[1]):
        return None
    return stored


def fx_rate_limits_text() -> str:
    """``fx_rates.rate``'s limits in words, read from the model, for a refusal or a warning (X-R38). The bound below
    ``1E+14`` is said too (X-R51): a rate of 14 digits within about 0.008 of it is refused (X-R50), and «at most 14
    digits» alone did not say why."""
    first_refused = usable_fx_rate_bounds()[1]
    return f"an exchange rate keeps at most {max_integer_digits(FxRate, 'rate')} digits before the decimal point and {REAL_SIGNIFICANT_DIGITS} significant digits, stays below {first_refused:f} (as the database stores it), and must be above 0"


def usable_fx_rate_bounds() -> Tuple[Decimal, Decimal]:
    """``(smallest, first refused)``, ``1E-100`` and ``1E+14``: a stored rate ``storable_fx_rate`` keeps is at least the
    first and below the second (X-R38; the smallest was ``1E-10``, the 10 decimal places, before DF-8). For the SQL of
    the reads, which skip a legacy rate outside them (an infinite one, 0, ``1e19``) as a missing rate.
    """
    return Decimal(1).scaleb(_SMALLEST_EXPONENT), Decimal(1).scaleb(max_integer_digits(FxRate, "rate"))
