"""
Financial valuation helpers.

Pure math helpers shared across portfolio, broker, and other valuation paths.
"""

from __future__ import annotations

from decimal import Decimal


def normalize_quote_base_quantity(quote_base_quantity: int | None) -> int:
    """Return a safe positive quote base quantity."""
    if quote_base_quantity is None or quote_base_quantity <= 0:
        return 1
    return quote_base_quantity


def price_per_unit[N](quote_price: N, quote_base_quantity: N) -> N:
    """The price of one unit of an asset quoted for ``quote_base_quantity`` units: ``quote_price / quote_base_quantity``,
    unrounded, in the caller's number type (the planner's ``ExactRatio``, the float of its solver facts).

    The base must be positive: a caller that admits a missing or non-positive one normalizes it first
    (:func:`normalize_quote_base_quantity`); the planner refuses it when it normalizes a request.
    """
    return quote_price / quote_base_quantity


def compute_holding_value(
    qty: Decimal,
    raw_price: Decimal,
    quote_base_quantity: int | None,
) -> Decimal:
    """Compute market value from raw market quote and quote base quantity."""
    base = Decimal(normalize_quote_base_quantity(quote_base_quantity))
    return (qty / base) * raw_price
