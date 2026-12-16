"""
The homes of the calculations the second duplicates hunt brought back, K3b lane (D0-bis, 16/12/2026).

Under test:

* ``trade_amount.quantity_for_amount``: the quantity an amount buys at a unit price per ``quote_base_quantity`` units,
  ``amount / unit price × base``, division first, unrounded (K3-4). ``_brim_io.model_bond_maturity`` derives a bond's
  nominal with it when no position is known, bit for bit the old ``ctv / price * par``.
* The calendar days of a year in the simulation workers: ``returns.DAYS_PER_YEAR``, never a written 365 (H-8).
* ``datetime_utils.from_iso_text``: ``fromisoformat`` that also reads a «Z» after a date alone, the one reader of a
  trailing «Z» (K9-2); ``ensure_utc`` reads through it.
* ``weights.share_of`` on the planner's exact numbers, and the planner's one declared exception to it,
  ``evaluation.limits.zero_reference_share``: at a zero reference a zero value weighs 0 (SLIP-0 §5.2.2, DEC-5).

PURE: plain values; no lane DB, no server, no network. Invented figures.
"""

from __future__ import annotations

import inspect
from datetime import UTC, date, datetime
from decimal import Decimal, localcontext

import pytest

from backend.app.services.brim_providers import _brim_io
from backend.app.services.financial_math import returns, trade_amount
from backend.app.services.financial_math.fx_rates import at_unit_rate
from backend.app.services.financial_math.series_steps import daily_mean
from backend.app.services.financial_math.valuation import price_per_unit
from backend.app.services.financial_math.weights import share_of
from backend.app.services.pac_allocator.evaluation.limits import zero_reference_share
from backend.app.services.pac_allocator.numeric import ExactDivisionByZeroError, ExactRatio
from backend.app.services.risk.quant import models, quantlib_worker
from backend.app.utils.datetime_utils import ensure_utc, from_iso_text


@pytest.mark.parametrize(
    "amount, price, base, expected",
    [
        (Decimal("1000"), Decimal("50"), None, Decimal("20")),
        (Decimal("10040"), Decimal("100.40"), 100, Decimal("10000")),
        (Decimal("30"), Decimal("3"), 3, Decimal("30")),
    ],
)
def test_quantity_for_amount_divides_then_scales(amount, price, base, expected):
    assert trade_amount.quantity_for_amount(amount, price, base) == expected


def test_quantity_for_amount_divides_first_in_the_callers_context():
    """``1 / 3 × 3`` at 28 digits is not 1: the division comes first, as ``unit_price_on_quote_axis``."""
    with localcontext() as context:
        context.prec = 28
        assert trade_amount.quantity_for_amount(Decimal(1), Decimal(3), 3) == Decimal(1) / Decimal(3) * 3


def test_quantity_for_amount_refuses_a_zero_price():
    with pytest.raises(ZeroDivisionError):
        trade_amount.quantity_for_amount(Decimal(1), Decimal(0), None)


@pytest.mark.parametrize(
    "ctv, price",
    [(Decimal("30105.00"), Decimal("100.40")), (Decimal("9900.00"), Decimal("99.00")), (Decimal("1234.56"), Decimal("97.3"))],
)
def test_a_derived_bond_nominal_is_the_old_formula_bit_for_bit(ctv, price):
    model = _brim_io.model_bond_maturity(ctv=ctv, price=price, held_qty=None)
    assert model.source == "derived"
    assert model.nominal == (ctv / price * Decimal(100)).quantize(Decimal("0.001"))


def test_the_bond_maturity_reads_the_home_quantity():
    assert "quantity_for_amount(" in inspect.getsource(_brim_io.model_bond_maturity)


def test_the_simulation_workers_count_the_year_in_the_home_constant():
    assert models.DEFAULT_STEPS_PER_YEAR == float(returns.DAYS_PER_YEAR)
    source = inspect.getsource(quantlib_worker)
    assert "365" not in source
    assert source.count("DAYS_PER_YEAR") >= 2


@pytest.mark.parametrize("text", ["2026-03-04Z", "2026-03-04T10:20:30Z", "2026-03-04T10:20:30.123456Z", "2026-03-04 10:20:30Z"])
def test_ensure_utc_reads_a_trailing_z(text):
    parsed = ensure_utc(text)
    assert parsed.date() == datetime(2026, 3, 4, tzinfo=UTC).date()
    assert parsed.utcoffset().total_seconds() == 0


def test_from_iso_text_is_fromisoformat_plus_a_z_after_a_date():
    # As the old ``.replace("Z", "+00:00")``: a date alone keeps no offset (``fromisoformat`` drops it), so it is naive.
    assert from_iso_text("2026-03-04Z") == datetime(2026, 3, 4)
    assert from_iso_text("2026-03-04T10:00:00Z") == datetime(2026, 3, 4, 10, tzinfo=UTC)
    assert from_iso_text("2026-03-04T10:00:00+02:00") == datetime.fromisoformat("2026-03-04T10:00:00+02:00")
    with pytest.raises(ValueError):
        from_iso_text("04/03/2026")


def test_share_of_keeps_the_planner_exact():
    assert share_of(ExactRatio(1, 3), ExactRatio(2)) == ExactRatio(1, 6)
    assert share_of(ExactRatio(1), ExactRatio(0)) is None
    assert share_of(ExactRatio(1), ExactRatio(-2)) is None


def test_zero_reference_share_is_the_declared_exception():
    assert zero_reference_share(ExactRatio(3), ExactRatio(12)) == ExactRatio(1, 4)
    # SLIP-0 §5.2.2: a weight field cannot be empty; at R = 0 a zero value has the weight 0.
    assert zero_reference_share(ExactRatio(0), ExactRatio(0)) == ExactRatio(0)
    with pytest.raises(ExactDivisionByZeroError):
        zero_reference_share(ExactRatio(5), ExactRatio(0))
    with pytest.raises(ExactDivisionByZeroError):
        zero_reference_share(ExactRatio(5), ExactRatio(-10))


def test_price_per_unit_keeps_the_callers_number_type():
    assert price_per_unit(ExactRatio(9870, 100), ExactRatio(100)) == ExactRatio(987, 1000)
    assert price_per_unit(Decimal("98.70"), Decimal("100")) == Decimal("0.987")
    # The planner's solver facts divide two floats: the same bits as the division written in place.
    assert price_per_unit(98.7, 100.0).hex() == (98.7 / 100.0).hex()


def test_at_unit_rate_multiplies_or_says_missing():
    assert at_unit_rate(Decimal("10.5"), Decimal("1.1")) == Decimal("11.55")
    assert at_unit_rate(None, Decimal("1.1")) is None
    assert at_unit_rate(Decimal("10.5"), None) is None


def test_daily_mean_counts_each_step_once_per_day():
    steps = [
        {"date": date(2026, 1, 1), "through": date(2026, 1, 3), "nav": Decimal("100")},
        {"date": date(2026, 1, 4), "through": date(2026, 1, 4), "nav": Decimal("140")},
    ]
    assert daily_mean(steps, lambda point: point["nav"]) == (Decimal("110"), 4)
    assert daily_mean([], lambda point: point["nav"]) is None


def test_float_price_return_on_floats_is_the_division_in_place():
    for start, end in ((1.0, 1.1), (1.37, 0.98), (2.5e-3, 7.1e-3)):
        assert returns.float_price_return(start, end).hex() == (end / start - 1.0).hex()
    with pytest.raises(ValueError):
        returns.float_price_return(0.0, 1.0)
