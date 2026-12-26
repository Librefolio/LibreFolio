"""
MF-C (workstream MF, developer's decision D-MF7): weights and concentration, one module.

Module under test: ``backend/app/services/financial_math/weights.py``, new. Five functions:

* ``share_of(part, total)``: ``part / total``, unrounded; None when the total is zero or negative;
* ``percent_of(part, total)``: the same share × 100, unrounded; None where ``share_of`` is None;
* ``slice_percents(amounts)``: the slices of an allocation as percentages of their **signed** sum,
  unrounded, in the mapping's order, when that sum is above zero: cash below zero is a slice below
  zero and the others then add up to more than 100 (the old ``derived_views._alloc`` rule). On a sum
  at or below zero every slice is None (MF-C2, below); an empty mapping is ``{}``;
* ``gross_weights(values)``: ``|value| / Σ |value|`` per key, in the mapping's order; ``{}`` on a
  zero total (short positions weigh by their size);
* ``concentration(weights_percent)``: the largest absolute weight and the Herfindahl index
  ``Σ w²`` over every weight given; ``(None, None)`` without weights.

Its callers, each of which wrote its own formula in place before MF-C: ``portfolio_service.get_summary``
(a holding's ``allocation_percent`` and ``nav_weight_percent``), ``financial_math/portfolio/derived_views``
(``_alloc`` in ``build_allocation_current`` and ``build_allocation_history``), ``risk/scope`` (the
current-composition weights, in ``risk/service`` before CP-9a), ``ai_export/components/technical_shared.compute_nav_weights``,
``ai_export/components/broker_financial._concentration_metrics`` and
``ai_export/components/broker_concentration_context.concentration_metrics``.

D-MF7 changes one thing: a holding's weight on a total at or below zero is None («—») — the NAV for
``nav_weight_percent`` (before: ``value / 1 × 100``) and the holdings' market total for
``allocation_percent`` (before: a division by that negative total, or by 1 on a zero total). Every
other number must stay byte-identical, so ``TestParityWithTheOldFormulas`` writes each old formula
inline, as it stood at HEAD, and compares ``str()`` — value *and* exponent — with the new function,
rounded where the caller rounds and unrounded too. ``TestDMF7Divergence`` pins the only difference,
next to the number HEAD gave.

MF-C2 (developer's decision, ondata 6; backlog ``BACKLOG_POST_1.2.md`` «MF-C2»): the allocation slices get
the same rule. Until then ``slice_percents`` divided by the signed sum, and by 1 when the sum was zero:
``{Stock: 500, Cash: −500}`` read 50000 % / −50000 %, and a negative sum flipped every slice's sign. Now a
sum at or below zero — an all-zero allocation included, e.g. ``{Liquidity: 0}`` of an emptied portfolio —
gives None for every slice (the chart shows «—»; the amounts stay with the caller). A positive sum is
unchanged, negative cash included. ``TestMFC2Divergence`` pins the difference next to the number the old
rule gave; the three sets that rule now covers left ``ALLOCATIONS`` (the parity table). RED until MF-C2:
the flipped and the new tests fail with ``AssertionError`` (a Decimal where None is expected).

Red by absence before MF-C: the module is imported while each test runs (``_weights()``), never at
module level, so the file collects on HEAD and every test fails on ``ModuleNotFoundError``.

Pure: no database, no server, no network.
"""

from __future__ import annotations

import importlib
from collections.abc import Iterable, Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from types import ModuleType

import pytest

from backend.app.services.pac_allocator.numeric import ExactRatio as R

WEIGHTS_MODULE = "backend.app.services.financial_math.weights"

CENT = Decimal("0.01")

#: Totals with no share: zero in every spelling, and below zero.
NON_POSITIVE_TOTALS = ("0", "0.00", "-0", "-0.01", "-70", "-1000.50")


def _weights() -> ModuleType:
    """``financial_math/weights.py``, imported when a test runs: until MF-C it does not exist."""
    return importlib.import_module(WEIGHTS_MODULE)


def _d(text: str) -> Decimal:
    return Decimal(text)


def _shown(mapping: Mapping[object, Decimal]) -> list[tuple[object, str]]:
    """Keys in order with each value's ``str()``: equal only if order, value and exponent all agree."""
    return [(key, str(value)) for key, value in mapping.items()]


# =============================================================================
# The old formulas, as they stood at HEAD (before MF-C)
# =============================================================================


def _old_alloc_percents(amounts: dict[str, Decimal]) -> dict[str, Decimal]:
    """``derived_views._alloc`` and ``build_allocation_history``, before rounding:
    ``total = sum(d.values()) or Decimal("1")``, then ``amt / total * 100``."""
    total = sum(amounts.values()) or Decimal("1")
    return {name: amt / total * 100 for name, amt in amounts.items()}


def _old_allocation_percent(value: Decimal, holding_values: Sequence[Decimal | None]) -> Decimal:
    """``portfolio_service.get_summary`` step 4, ``allocation_percent`` of a holding with a value."""
    total_market = sum(h for h in holding_values if h) or Decimal("1")
    return (value / total_market * 100).quantize(CENT)


def _old_nav_weight_percent(value: Decimal, engine_nav: Decimal) -> Decimal:
    """``portfolio_service.get_summary`` step 4, ``nav_weight_percent`` of a holding with a value."""
    nav_denominator = engine_nav if engine_nav > 0 else Decimal("1")
    return (value / nav_denominator * 100).quantize(CENT)


def _old_concentration(weights: Iterable[Decimal | None]) -> tuple[Decimal | None, Decimal | None]:
    """``broker_financial._concentration_metrics`` (and its copy in ``broker_concentration_context``)."""
    kept = [weight for weight in weights if weight is not None]
    if not kept:
        return None, None
    largest = max(abs(weight) for weight in kept)
    herfindahl = sum(weight * weight for weight in kept)
    return largest, herfindahl


def _gross_by_asset(positions: Sequence[tuple[int, Decimal | None]]) -> dict[int, Decimal]:
    """``technical_shared.compute_nav_weights``'s accumulation, unchanged by MF-C: |end value| per asset."""
    gross: dict[int, Decimal] = {}
    for asset_id, end_value in positions:
        if end_value is None:
            continue
        gross[asset_id] = gross.get(asset_id, Decimal(0)) + abs(end_value)
    return gross


def _old_nav_weights_tail(gross_by_asset: dict[int, Decimal]) -> dict[int, Decimal]:
    """``technical_shared.compute_nav_weights`` after the accumulation, before MF-C."""
    total = sum(gross_by_asset.values(), Decimal(0))
    if total <= 0:
        return {}
    return {asset_id: gross_value / total for asset_id, gross_value in sorted(gross_by_asset.items())}


def _old_risk_weights(asset_values: dict[int, Decimal], scope_value: Decimal) -> dict[int, float]:
    """``RiskService``'s current-composition weights, before MF-C."""
    if scope_value > 0:
        return {asset_id: float(value / scope_value) for asset_id, value in asset_values.items() if value >= 0}
    return {}


# =============================================================================
# share_of / percent_of
# =============================================================================


class TestShareOf:
    def test_part_over_total_unrounded(self):
        weights = _weights()
        assert weights.share_of(_d("1"), _d("4")) == _d("0.25")
        third = weights.share_of(_d("1"), _d("3"))
        assert str(third) == str(Decimal(1) / Decimal(3)), f"share_of must not round: {third}"

    @pytest.mark.parametrize("total", NON_POSITIVE_TOTALS)
    @pytest.mark.parametrize("part", ["630", "0", "-80"])
    def test_no_share_of_a_total_at_or_below_zero(self, part, total):
        assert _weights().share_of(_d(part), _d(total)) is None

    def test_a_zero_part_is_a_zero_share_not_none(self):
        share = _weights().share_of(_d("0"), _d("100"))
        assert share is not None and share == 0

    def test_the_part_keeps_its_sign_and_may_exceed_the_total(self):
        weights = _weights()
        assert weights.share_of(_d("-50"), _d("200")) == _d("-0.25")
        assert weights.share_of(_d("300"), _d("200")) == _d("1.5")


class TestPercentOf:
    def test_share_times_one_hundred_unrounded(self):
        weights = _weights()
        assert weights.percent_of(_d("1"), _d("4")) == _d("25")
        third = weights.percent_of(_d("1"), _d("3"))
        assert str(third) == str(Decimal(1) / Decimal(3) * Decimal(100)), f"percent_of must not round: {third}"

    def test_a_hand_computed_weight(self):
        """1130 of 2015, rounded to 0.01 by the caller: 56.0794… → 56.08."""
        assert _weights().percent_of(_d("1130"), _d("2015")).quantize(CENT) == _d("56.08")

    @pytest.mark.parametrize("total", NON_POSITIVE_TOTALS)
    def test_no_percent_of_a_total_at_or_below_zero(self, total):
        assert _weights().percent_of(_d("630"), _d(total)) is None

    def test_leverage_above_one_hundred_is_kept(self):
        """A total above zero has a share, however large: 1510 on a NAV of 510 is 296.08 %."""
        assert _weights().percent_of(_d("1510"), _d("510")).quantize(CENT) == _d("296.08")

    def test_a_negative_part_on_a_positive_total(self):
        assert _weights().percent_of(_d("-80"), _d("770")).quantize(CENT) == _d("-10.39")


# =============================================================================
# slice_percents
# =============================================================================


class TestSlicePercents:
    def test_slices_of_a_positive_sum_in_the_mapping_order(self):
        percents = _weights().slice_percents({"Stock": _d("600"), "ETF": _d("300"), "Cash": _d("100")})
        assert list(percents) == ["Stock", "ETF", "Cash"]
        assert percents == {"Stock": _d("60"), "ETF": _d("30"), "Cash": _d("10")}

    def test_cash_below_zero_is_a_slice_below_zero(self):
        """The others then add up to more than 100: the allocation is signed, never gross."""
        percents = _weights().slice_percents({"Stock": _d("1500"), "Cash": _d("-500")})
        assert percents == {"Stock": _d("150"), "Cash": _d("-50")}
        assert sum(percents.values()) == 100

    def test_a_negative_sum_has_no_slices(self):
        """MF-C2: a sum below zero (a NAV below zero) is no divisor — every slice is None, in the mapping's order.
        The old rule divided by −200, so every slice changed sign (−50 / 150)."""
        percents = _weights().slice_percents({"Stock": _d("100"), "Cash": _d("-300")})
        assert list(percents) == ["Stock", "Cash"]
        assert percents == {"Stock": None, "Cash": None}

    def test_an_empty_allocation_is_empty(self):
        assert _weights().slice_percents({}) == {}

    @pytest.mark.parametrize(
        "amounts",
        [{"Stock": _d("0"), "Cash": _d("0.00")}, {"Liquidity": _d("0")}, {"Liquidity": _d("-0")}],
        ids=["two-zeros", "emptied-portfolio-liquidity-zero", "negative-zero"],
    )
    def test_an_all_zero_allocation_has_no_slices(self, amounts):
        """MF-C2: a zero sum is no divisor either — ``{Liquidity: 0}`` is the type dimension of an emptied portfolio.
        The old rule gave zeros (0 / 1 × 100)."""
        percents = _weights().slice_percents(amounts)
        assert list(percents) == list(amounts)
        assert all(value is None for value in percents.values()), percents

    def test_a_net_zero_allocation_has_no_slices(self):
        """MF-C2: slices that cancel out (stocks bought on overdraft) have no shares. The old ``or 1`` read them as
        their amounts × 100: 50000 % / −50000 %."""
        percents = _weights().slice_percents({"Stock": _d("500"), "Cash": _d("-500")})
        assert percents == {"Stock": None, "Cash": None}

    def test_a_positive_sum_by_a_hair_still_divides(self):
        """The boundary is the sign of the sum, not its size: one cent above zero still divides by the signed sum."""
        percents = _weights().slice_percents({"Stock": _d("500.01"), "Cash": _d("-500")})
        assert percents == {"Stock": _d("500.01") / _d("0.01") * 100, "Cash": _d("-500") / _d("0.01") * 100}

    def test_a_base_of_its_own_replaces_the_sum(self):
        """4 500 in slices and 500 sold short, in none of them: the shares are of 4 000 and add up to more than 100, never
        44.4 / 33.3 / 22.2 of the slices alone."""
        percents = _weights().slice_percents({"ETF": _d("2000"), "Cash": _d("1500"), "Stock": _d("1000")}, _d("4000"))
        assert percents == {"ETF": _d("50"), "Cash": _d("37.5"), "Stock": _d("25")}

    @pytest.mark.parametrize("base", ["0", "-250"])
    def test_a_base_at_or_below_zero_gives_no_share(self, base):
        """More sold short than the slices hold: no share, whatever the slices add up to."""
        assert _weights().slice_percents({"Stock": _d("500")}, _d(base)) == {"Stock": None}

    def test_unrounded(self):
        percents = _weights().slice_percents({"A": _d("1"), "B": _d("2")})
        assert str(percents["A"]) == str(Decimal(1) / Decimal(3) * Decimal(100)), percents


# =============================================================================
# gross_weights
# =============================================================================


class TestGrossWeights:
    def test_shares_of_the_gross_total(self):
        assert _weights().gross_weights({1: _d("300"), 2: _d("100")}) == {1: _d("0.75"), 2: _d("0.25")}

    def test_a_short_position_weighs_by_its_size(self):
        assert _weights().gross_weights({1: _d("300"), 2: _d("-100")}) == {1: _d("0.75"), 2: _d("0.25")}

    @pytest.mark.parametrize("values", [{}, {1: Decimal("0"), 2: Decimal("0.00")}], ids=["empty", "all-zero"])
    def test_a_zero_total_has_no_weights(self, values):
        assert _weights().gross_weights(values) == {}

    def test_keys_and_order_are_kept_a_zero_value_weighs_zero(self):
        result = _weights().gross_weights({3: _d("0"), 1: _d("50"), 2: _d("-50")})
        assert list(result) == [3, 1, 2]
        assert result == {3: _d("0"), 1: _d("0.5"), 2: _d("0.5")}

    def test_unrounded(self):
        result = _weights().gross_weights({1: _d("1"), 2: _d("2")})
        assert str(result[1]) == str(Decimal(1) / Decimal(3)), result


# =============================================================================
# concentration
# =============================================================================


class TestConcentration:
    @pytest.mark.parametrize("wrap", [list, iter], ids=["list", "iterator"])
    def test_no_weights(self, wrap):
        assert _weights().concentration(wrap([])) == (None, None)

    def test_one_position_is_ten_thousand_points(self):
        assert _weights().concentration([_d("100")]) == (_d("100"), _d("10000"))

    def test_largest_is_absolute_and_the_index_squares_signed_weights(self):
        assert _weights().concentration([_d("60"), _d("-30"), _d("10")]) == (_d("60"), _d("4600"))
        assert _weights().concentration([_d("-70"), _d("20")]) == (_d("70"), _d("5300"))

    def test_every_weight_counts_never_a_top_n(self):
        """Fifteen weights of 5 and one of 25: Σ w² = 15 × 25 + 625 = 1000, which a top-10 would miss."""
        weights_percent = [_d("5")] * 15 + [_d("25")]
        assert _weights().concentration(weights_percent) == (_d("25"), _d("1000"))

    def test_a_single_pass_generator_is_enough(self):
        """The callers hand it a generator over their holdings: one pass must feed both numbers."""
        source = [_d("56.08"), None, _d("43.92")]
        largest, herfindahl = _weights().concentration(weight for weight in source if weight is not None)
        assert (largest, herfindahl) == (_d("56.08"), _d("56.08") ** 2 + _d("43.92") ** 2)


# =============================================================================
# Parity with the old formulas: byte-identical wherever D-MF7 does not apply
# =============================================================================

ALLOCATIONS = {
    "ordinary": {"Stock": Decimal("600"), "ETF": Decimal("300"), "Cash": Decimal("100")},
    "negative-cash": {"Stock": Decimal("1500"), "Bond": Decimal("250.75"), "Cash": Decimal("-500")},
    "empty": {},
    "exponents": {"A": Decimal("1E+3"), "B": Decimal("2000.000"), "C": Decimal("-0.001")},
    "half-cent-tie": {"A": Decimal("12.345"), "B": Decimal("87.655")},
    "long-digits": {"A": Decimal("12345678901234567890.123456789"), "B": Decimal("3.3"), "Cash": Decimal("-7.77")},
}

# (holding values, engine NAV), every total above zero: the old and new weights must agree.
HOLDING_SETS = {
    "ordinary": ([Decimal("1130"), Decimal("885")], Decimal("10015")),
    "with-a-valueless-holding": ([Decimal("1130"), None, Decimal("0"), Decimal("885")], Decimal("10015")),
    "long-digits": ([Decimal("1234.567890123"), Decimal("0.01"), Decimal("98765.4321")], Decimal("150000.5")),
    "leveraged": ([Decimal("1510")], Decimal("510")),
    "a-negative-holding": ([Decimal("50"), Decimal("-80"), Decimal("1000")], Decimal("1770")),
    "exponents": ([Decimal("1E+3"), Decimal("250.00")], Decimal("1E+4")),
}

NAV_WEIGHT_SETS = {
    "empty": [],
    "all-none": [None, None],
    "single": [Decimal("100.00")],
    "ordinary": [Decimal("56.08"), None, Decimal("43.92")],
    "negative-weight": [Decimal("-10.39"), Decimal("6.49")],
    "tie-of-two-spellings": [Decimal("5.0"), Decimal("-5.00")],
    "tie-reversed": [Decimal("-5.00"), Decimal("5.0")],
    "exponent": [Decimal("1E+1")],
    "head-huge-weights": [Decimal("63000.00"), Decimal("30000.00")],
}

GROSS_POSITIONS = {
    "long-and-short-on-two-brokers": [(3, Decimal("300")), (1, Decimal("-100")), (2, None), (3, Decimal("50.50")), (7, Decimal("0"))],
    "empty": [],
    "all-zero": [(1, Decimal("0")), (2, Decimal("0.00"))],
    "only-none": [(1, None)],
    "exponents": [(5, Decimal("1E+3")), (2, Decimal("2000.000")), (9, Decimal("-0.001"))],
    "thirds": [(1, Decimal("1")), (2, Decimal("2"))],
}

RISK_SCOPES = {
    "nav-with-cash": ({1: Decimal("600"), 2: Decimal("300"), 3: Decimal("0")}, Decimal("1000")),
    "slice": ({1: Decimal("600"), 2: Decimal("300")}, Decimal("900")),
    "leveraged": ({1: Decimal("1510")}, Decimal("510")),
    "a-negative-value-left-out": ({1: Decimal("500"), 2: Decimal("-100")}, Decimal("600")),
    "thirds": ({1: Decimal("1")}, Decimal("3")),
    "zero-scope": ({1: Decimal("10")}, Decimal("0")),
    "negative-scope": ({1: Decimal("10")}, Decimal("-5")),
}


class TestParityWithTheOldFormulas:
    @pytest.mark.parametrize("amounts", list(ALLOCATIONS.values()), ids=list(ALLOCATIONS))
    def test_allocation_slices_are_the_old_alloc(self, amounts):
        """``derived_views``: ``slice_percents(d)[name].quantize(0.01)`` is the old ``(amt / (sum or 1) * 100).quantize(0.01)``
        on every sum above zero, negative cash included — and so is every unrounded value (MF-C2 took the sums at or
        below zero out: ``TestMFC2Divergence``)."""
        new = _weights().slice_percents(amounts)
        old = _old_alloc_percents(amounts)
        assert _shown(new) == _shown(old), "unrounded slices differ"
        assert _shown({name: value.quantize(CENT) for name, value in new.items()}) == _shown({name: value.quantize(CENT) for name, value in old.items()})

    @pytest.mark.parametrize("values, engine_nav", list(HOLDING_SETS.values()), ids=list(HOLDING_SETS))
    def test_holding_weights_are_the_old_ones_on_totals_above_zero(self, values, engine_nav):
        """``portfolio_service``: ``percent_of`` rounded to 0.01 is the old weight wherever its total is above zero."""
        weights = _weights()
        total_market = sum((value for value in values if value), Decimal("0"))
        assert total_market > 0 and engine_nav > 0, "precondition: these sets keep both totals above zero"
        for value in values:
            if not value:
                continue
            allocation = weights.percent_of(value, total_market)
            nav_weight = weights.percent_of(value, engine_nav)
            assert allocation is not None and nav_weight is not None
            assert str(allocation.quantize(CENT)) == str(_old_allocation_percent(value, values)), f"allocation of {value}"
            assert str(nav_weight.quantize(CENT)) == str(_old_nav_weight_percent(value, engine_nav)), f"NAV weight of {value}"

    @pytest.mark.parametrize("nav_weights", list(NAV_WEIGHT_SETS.values()), ids=list(NAV_WEIGHT_SETS))
    def test_concentration_is_the_old_largest_and_herfindahl(self, nav_weights):
        """``broker_financial`` / ``broker_concentration_context``: the same pair, called as they call it."""
        new = _weights().concentration(weight for weight in nav_weights if weight is not None)
        old = _old_concentration(nav_weights)
        assert tuple(map(str, new)) == tuple(map(str, old)), f"new {new}, old {old}"

    @pytest.mark.parametrize("positions", list(GROSS_POSITIONS.values()), ids=list(GROSS_POSITIONS))
    def test_gross_weights_are_the_old_nav_weights(self, positions):
        """``technical_shared.compute_nav_weights``: ``gross_weights(dict(sorted(gross.items())))`` is the old tail, in order."""
        gross = _gross_by_asset(positions)
        new = _weights().gross_weights(dict(sorted(gross.items())))
        assert _shown(new) == _shown(_old_nav_weights_tail(gross))

    def test_gross_weights_take_the_absolute_value_themselves(self):
        """Signed values give the weights the old code computed on their absolute values."""
        signed = {1: Decimal("-100"), 2: Decimal("300"), 3: Decimal("-0.5")}
        new = _weights().gross_weights(signed)
        assert _shown(new) == _shown(_old_nav_weights_tail({key: abs(value) for key, value in signed.items()}))

    @pytest.mark.parametrize("asset_values, scope_value", list(RISK_SCOPES.values()), ids=list(RISK_SCOPES))
    def test_risk_weights_are_the_old_floats(self, asset_values, scope_value):
        """``risk/scope.load_scope_inputs``: ``float(share_of(value, scope))`` under the same guard is the old ``float(value / scope)``, to the bit."""
        weights = _weights()
        new = {asset_id: float(weights.share_of(value, scope_value)) for asset_id, value in asset_values.items() if value >= 0} if scope_value > 0 else {}
        old = _old_risk_weights(asset_values, scope_value)
        assert [(key, repr(value)) for key, value in new.items()] == [(key, repr(value)) for key, value in old.items()]


# =============================================================================
# D-MF7: the one intended difference
# =============================================================================


class TestDMF7Divergence:
    @pytest.mark.parametrize(
        "value, engine_nav, head",
        [("630", "-70", "63000.00"), ("700", "0", "70000.00"), ("-80", "-0.01", "-8000.00")],
        ids=["nav-below-zero", "nav-zero", "negative-holding-nav-below-zero"],
    )
    def test_no_nav_weight_where_head_divided_by_one(self, value, engine_nav, head):
        """HEAD: ``value / 1 × 100``. Now: None («—»)."""
        assert _old_nav_weight_percent(_d(value), _d(engine_nav)) == _d(head), "the old formula, as pinned here, gave this"
        assert _weights().percent_of(_d(value), _d(engine_nav)) is None

    @pytest.mark.parametrize(
        "holding_values, head",
        [(["50", "-80"], ["-166.67", "266.67"]), (["50", "-50"], ["5000.00", "-5000.00"])],
        ids=["total-below-zero", "total-zero"],
    )
    def test_no_allocation_where_head_divided_by_a_total_at_or_below_zero(self, holding_values, head):
        """HEAD: a division by the negative total, or by 1 on a zero total. Now: None for every holding."""
        values = [_d(value) for value in holding_values]
        total_market = sum(values, Decimal("0"))
        assert [_old_allocation_percent(value, values) for value in values] == [_d(text) for text in head], "the old formula, as pinned here, gave this"
        assert [_weights().percent_of(value, total_market) for value in values] == [None] * len(values)


# =============================================================================
# MF-C2: the allocation slices of a sum at or below zero
# =============================================================================

# (amounts, what the old rule gave, unrounded): every sum at or below zero
NON_POSITIVE_ALLOCATIONS = {
    "net-zero": ({"Stock": Decimal("500"), "Cash": Decimal("-500")}, {"Stock": Decimal("50000"), "Cash": Decimal("-50000")}),
    "negative-sum": ({"Stock": Decimal("100"), "Cash": Decimal("-300")}, {"Stock": Decimal("-50"), "Cash": Decimal("150")}),
    "all-zero": ({"Stock": Decimal("0"), "Cash": Decimal("0.00")}, {"Stock": Decimal("0"), "Cash": Decimal("0")}),
    "emptied-portfolio": ({"Liquidity": Decimal("0")}, {"Liquidity": Decimal("0")}),
    "every-slice-negative": ({"Stock": Decimal("-10"), "Cash": Decimal("-30")}, {"Stock": Decimal("25"), "Cash": Decimal("75")}),
}


class TestMFC2Divergence:
    @pytest.mark.parametrize("amounts, head", list(NON_POSITIVE_ALLOCATIONS.values()), ids=list(NON_POSITIVE_ALLOCATIONS))
    def test_no_slice_where_the_old_rule_divided_by_the_signed_sum_or_by_one(self, amounts, head):
        """Old: ``amt / (sum or 1) × 100``. Now: None for every slice, the keys and their order kept."""
        assert _old_alloc_percents(amounts) == head, "the old formula, as pinned here, gave this"
        percents = _weights().slice_percents(amounts)
        assert list(percents) == list(amounts)
        assert all(value is None for value in percents.values()), f"expected None for every slice, got {percents}"


def _largest(items, total):
    """The deviation alone, as ``largest_weight_deviation_at`` gives it (None without a share)."""
    found = _weights().largest_weight_deviation_at(items, total)
    return None if found is None else found[0]


class TestLargestWeightDeviation:
    """``largest_weight_deviation_at(items, total)[0]``: ``max |value / total − target|`` over the items, in the caller's
    number type (X14 of project 67: the Rebalancer's largest deviation from the target, before and after the plan)."""

    def test_t4_before_and_after_in_exact_ratios(self) -> None:
        # T4 (specifica §11): F = 10 000, targets 50/50; before B is 4 800 (2 points off), after 4 995 (1/20 of a point).
        total = R(10_000)
        assert _largest([(R(5_000), R(1, 2)), (R(4_800), R(1, 2))], total) == R(1, 50)
        assert _largest([(R(5_000), R(1, 2)), (R(4_995), R(1, 2))], total) == R(1, 2_000)

    def test_decimal_and_signs(self) -> None:
        assert _largest([(Decimal("30"), Decimal("0.1")), (Decimal("70"), Decimal("0.9"))], Decimal("100")) == Decimal("0.2")
        # A cash item may end below zero (a top-up): the distance is still a magnitude.
        assert _largest([(Decimal("-1"), Decimal("0"))], Decimal("100")) == Decimal("0.01")

    def test_no_items_and_no_total(self) -> None:
        assert _largest([], Decimal("100")) == Decimal("0")
        assert _largest([(Decimal("1"), Decimal("0"))], Decimal("0")) is None
        assert _largest([(Decimal("1"), Decimal("0"))], Decimal("-5")) is None


class TestLargestWeightDeviationAt:
    """``largest_weight_deviation_at(items, total)``: the largest deviation and the position of the item that reaches it,
    the first one on a tie, none when no item is off its target (the Rebalancer's «which entry», X14 of project 67)."""

    def test_t4_names_b_before_and_after(self) -> None:
        total = R(10_000)
        assert _weights().largest_weight_deviation_at([(R(5_000), R(1, 2)), (R(4_800), R(1, 2))], total) == (R(1, 50), 1)
        assert _weights().largest_weight_deviation_at([(R(5_000), R(1, 2)), (R(4_995), R(1, 2))], total) == (R(1, 2_000), 1)

    def test_a_tie_names_the_first_item(self) -> None:
        # Two items and nothing uninvested: 60 % against 50 % and 40 % against 50 %, the same ten points each way.
        assert _weights().largest_weight_deviation_at([(Decimal("60"), Decimal("0.5")), (Decimal("40"), Decimal("0.5"))], Decimal("100")) == (Decimal("0.1"), 0)

    def test_no_item_off_its_target_names_none(self) -> None:
        assert _weights().largest_weight_deviation_at([(Decimal("50"), Decimal("0.5")), (Decimal("50"), Decimal("0.5"))], Decimal("100")) == (Decimal("0"), None)
        assert _weights().largest_weight_deviation_at([], Decimal("100")) == (Decimal("0"), None)
        assert _weights().largest_weight_deviation_at([(Decimal("1"), Decimal("0"))], Decimal("0")) is None


class TestEffectiveNumberOfPositions:
    """RN-15 (developer's Q8 a, 16/11/2026): N_eff = 10 000 ÷ the Herfindahl index of ``concentration``, in points, over
    the weights renormalized on their own sum — the one home of the formula, which ``risk/acquired.py`` used to copy."""

    @staticmethod
    def _effective(weights: Sequence[float]) -> float | None:
        value = _weights().effective_number_of_positions({index: Decimal(weight) for index, weight in enumerate(weights)})
        return None if value is None else float(value)

    def test_it_is_ten_thousand_over_the_herfindahl_index_in_points(self):
        weights = [0.5, 0.3, 0.15, 0.05]
        _, herfindahl_points = _weights().concentration(Decimal(weight) * 100 for weight in weights)

        assert self._effective(weights) == pytest.approx(2.73972602739726, abs=1e-12)
        assert self._effective(weights) == pytest.approx(10000.0 / float(herfindahl_points), abs=1e-12)

    @pytest.mark.parametrize("count", [1, 4, 10, 37])
    def test_equal_weights_give_the_count_itself(self, count):
        assert self._effective([1.0 / count] * count) == pytest.approx(count, abs=1e-9)

    def test_the_weights_are_taken_over_their_own_sum_so_what_is_not_among_them_leaves_the_denominator(self):
        """Cash, a position without a price: not given, not counted — N_eff never exceeds the weights given."""
        assert self._effective([0.25, 0.25]) == pytest.approx(2.0, abs=1e-12)
        assert self._effective([0.5, 0.5]) == pytest.approx(2.0, abs=1e-12)
        assert self._effective([0.24919719587288608, 0.15911534301518165]) <= 2.0

    def test_none_without_a_weight_of_value_and_a_negative_weight_refused(self):
        assert self._effective([0.0, 0.0]) is None
        assert self._effective([]) is None
        with pytest.raises(ValueError):
            self._effective([0.5, -0.2])


class TestSumOrNone:
    """D0 §K8.2 (lane K8 of 1.5): the one sum of parts that may be unknown, ``sum_or_none``. It replaces two private
    copies, ``asset_groups._sum_known`` (a group of holdings over its brokers) and ``ownership._sum_or_none`` (a lot's
    realized gain over its closures), which the guard below pins out of the layer."""

    def test_the_sum_of_known_parts_unrounded(self):
        total = _weights().sum_or_none([_d("100"), _d("-30.5"), Decimal(1) / Decimal(3)])
        assert total == _d("69.5") + Decimal(1) / Decimal(3)

    def test_one_unknown_part_makes_the_sum_unknown(self):
        """A broker without a price leaves its value None: the group's value is unknown, never the other brokers' alone."""
        assert _weights().sum_or_none([_d("100"), None, _d("200")]) is None

    def test_no_parts_sum_to_zero(self):
        assert _weights().sum_or_none([]) == 0

    def test_it_reads_a_generator_once(self):
        assert _weights().sum_or_none(value for value in (_d("1"), _d("2"))) == _d("3")

    def test_guard_no_private_copy_left_in_the_layer(self):
        layer = Path(__file__).resolve().parents[3] / "app" / "services" / "financial_math"
        copies = [path.name for path in layer.rglob("*.py") if "def _sum_known(" in path.read_text() or "def _sum_or_none(" in path.read_text()]
        assert copies == []


class TestSumOfKnown:
    """F-5 (lane K8 of 1.5): the value of a group of holdings as the NAV counts it, ``sum_absent_as_zero`` (once
    ``sum_of_known``, the same code: merged with train 4). A holding without
    a price adds nothing to the NAV, so it adds nothing to its group, and the group's share of the NAV stays a share of
    the same total. The treemap summed its tiles in the browser instead."""

    def test_the_known_parts_unrounded(self):
        assert _weights().sum_absent_as_zero([_d("100"), None, Decimal(1) / Decimal(3)]) == _d("100") + Decimal(1) / Decimal(3)

    def test_none_when_no_part_is_known(self):
        assert _weights().sum_absent_as_zero([None, None]) is None

    def test_none_for_no_parts(self):
        assert _weights().sum_absent_as_zero([]) is None

    def test_a_known_zero_is_a_value(self):
        assert _weights().sum_absent_as_zero([_d("0"), None]) == 0

    def test_it_reads_a_generator_once(self):
        assert _weights().sum_absent_as_zero(value for value in (_d("1"), None, _d("2"))) == _d("3")


class TestSumOfSizes:
    """The base of a ratio over parts of either sign: an asset owned at one broker and sold short at another."""

    def test_the_sizes_add_up_whatever_the_signs(self):
        """800 paid and 480 received are 1 280 put to work, never the 320 between them."""
        assert _weights().sum_of_sizes([_d("800"), _d("-480")]) == _d("1280")

    def test_parts_above_zero_are_the_plain_sum(self):
        assert _weights().sum_of_sizes([_d("800"), _d("0"), _d("480")]) == _d("1280")

    def test_one_unknown_part_makes_it_unknown(self):
        assert _weights().sum_of_sizes([_d("800"), None]) is None

    def test_no_parts(self):
        assert _weights().sum_of_sizes([]) == 0
