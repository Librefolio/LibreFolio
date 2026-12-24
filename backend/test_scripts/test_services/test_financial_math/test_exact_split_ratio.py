"""
Red tests for the exact ratio a stock split implies from a broker's import (lane K3, lot IP-6, developer decision D4 of 15/12/2026).

Module under test: ``backend/app/services/financial_math/splits.py`` — the one function ``exact_split_ratio``, pure, next to
``is_valid_split_ratio``. It REPLACES ``implied_split_ratio`` / ``ImpliedSplitRatio`` (snapping to a «round» fraction, a rounding gap),
which are removed.

Why: a broker import (Revolut, Trading 212) sees a stock split only as shares added to a position, and files a ``possible_split`` todo
for it. The ratio it suggests to the user is the EXACT one the file implies, ``(held + added) / held``, rounded half-even to the 15
significant digits an event keeps. No snapping to 3, 3/2, 5/4…: if the company announced a round ratio, the user types it in the Bulk
editor.

The contract pinned here:

* ``exact_split_ratio(held, added) -> Decimal | None``;
* ``None`` when ``held <= 0`` or ``added <= 0`` (a reverse split, a missing position, nothing added);
* otherwise ``(held + added) / held`` through ``backend.app.services.financial_math.significant_digits.round_to_significant``: half-even at 15 significant digits, a
  value of 15 significant digits or fewer comes back as it is.

Every expected value below is a literal worked out once by hand: a test never recomputes the expectation with the formula it checks. The
two properties checked over a list of pairs (at most 15 significant digits, within half a unit of the 15th digit of the exact fraction)
are measured against ``fractions.Fraction``, not against the code under test.

Red by absence until IP-6: ``splits.py`` exists, ``exact_split_ratio`` does not. Each test reads the names off the module when it runs,
never at module level, so the file collects on HEAD and every test fails on ``AttributeError``. PURE: no database, no server, no network.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable
from decimal import Decimal
from fractions import Fraction
from types import ModuleType
from typing import Any

import pytest

SPLITS_MODULE = "backend.app.services.financial_math.splits"


def _splits() -> ModuleType:
    return importlib.import_module(SPLITS_MODULE)


def _exact_split_ratio() -> Callable[..., Any]:
    """``splits.exact_split_ratio``, read when a test runs: until IP-6 the module has no such name."""
    return _splits().exact_split_ratio


def _exact(held: str, added: str) -> Decimal | None:
    return _exact_split_ratio()(Decimal(held), Decimal(added))


def _significant_digits(value: Decimal) -> int:
    """The significant digits of ``value``, trailing zeros not counted."""
    digits = value.as_tuple().digits
    kept = len(digits)
    while kept > 1 and digits[kept - 1] == 0:
        kept -= 1
    return kept


# =============================================================================
# The removed names
# =============================================================================


class TestTheSnappingIsGone:
    """D4: the ratio is never snapped to a round fraction, so the function that did it and its result type no longer exist."""

    def test_exact_split_ratio_is_a_function_of_the_module(self) -> None:
        assert callable(_exact_split_ratio())

    @pytest.mark.parametrize("name", ["implied_split_ratio", "ImpliedSplitRatio"])
    def test_the_snapping_names_are_removed(self, name: str) -> None:
        # Present-day red twice over: ``exact_split_ratio`` must exist (the first assert) AND the old name must not.
        assert hasattr(_splits(), "exact_split_ratio")
        assert not hasattr(_splits(), name), f"splits.{name} must be removed (D4)"


# =============================================================================
# The Revolut sample and the values the decision names
# =============================================================================


class TestTheDecisionValues:
    def test_revolut_tsla_sample_is_not_snapped_to_three(self) -> None:
        """0.0822 held, 0.1643 added: 0.2465 / 0.0822 = 2.998783454987834549878…, 15 significant digits: …83|4549 rounds down."""
        result = _exact("0.0822", "0.1643")
        assert result == Decimal("2.99878345498783")
        assert result != 3

    def test_a_value_of_fifteen_digits_or_fewer_comes_back_as_it_is(self) -> None:
        """100 held, 7 added: 107 / 100 = 1.07 exactly. round_to_significant leaves an exact quotient alone, no padding to 15 digits."""
        result = _exact("100", "7")
        assert result == Decimal("1.07")
        assert result.as_tuple() == Decimal("1.07").as_tuple()

    def test_a_repeating_fraction_is_cut_at_fifteen_significant_digits(self) -> None:
        """7 held, 1 added: 8 / 7 = 1.142857142857142857…, 15 significant digits: …714|2857 rounds down."""
        result = _exact("7", "1")
        assert result == Decimal("1.14285714285714")
        assert _significant_digits(result) == 15

    def test_a_ratio_that_was_almost_round_is_not_snapped(self) -> None:
        """10 held, 19.99 added: 29.99 / 10 = 2.999 — the old rule said 3 within half a percent."""
        result = _exact("10", "19.99")
        assert result == Decimal("2.999")
        assert result.as_tuple() == Decimal("2.999").as_tuple()

    def test_no_round_fraction_in_reach_7_and_10_point_3(self) -> None:
        """7 held, 10.3 added: 17.3 / 7 = 2.471428571428571428…, 15 digits: …857|1428 rounds down."""
        assert _exact("7", "10.3") == Decimal("2.47142857142857")

    def test_no_round_fraction_in_reach_3_and_4_point_1(self) -> None:
        """3 held, 4.1 added: 7.1 / 3 = 2.366666666666666666…, 15 digits: …666|6666 rounds up."""
        assert _exact("3", "4.1") == Decimal("2.36666666666667")

    @pytest.mark.parametrize(
        ("held", "added", "expected"),
        [
            pytest.param("10", "10", "2", id="two-for-one"),
            pytest.param("1", "2", "3", id="three-for-one"),
            pytest.param("10", "20", "3", id="three-for-one-on-ten"),
            pytest.param("100", "50", "1.5", id="three-for-two"),
            pytest.param("8", "2", "1.25", id="five-for-four"),
            pytest.param("7", "63", "10", id="ten-for-one"),
            pytest.param("0.3333", "0.3333", "2", id="two-for-one-on-fractional-0.3333"),
        ],
    )
    def test_an_exact_ratio_is_returned_numerically_equal(self, held: str, added: str, expected: str) -> None:
        result = _exact(held, added)
        assert result == Decimal(expected)
        assert _significant_digits(result) == _significant_digits(Decimal(expected))

    def test_many_digits_that_divide_exactly_give_exactly_three(self) -> None:
        """0.08215962 held, 0.16431924 added: 0.24647886 / 0.08215962 = 3 exactly."""
        assert _exact("0.08215962", "0.16431924") == Decimal("3")


# =============================================================================
# Half-even at the 15th digit
# =============================================================================


class TestHalfEven:
    """An exact quotient of 16 significant digits ending in 5 is a tie: the 15th digit goes to the even neighbour."""

    def test_a_tie_with_an_even_fifteenth_digit_goes_down(self) -> None:
        """1 held, 0.000000000000005 added: 1.000000000000005, the 15th digit is 0, so 1.00000000000000. Half-up would say …01."""
        result = _exact("1", "0.000000000000005")
        assert result == Decimal("1")
        assert result != Decimal("1.00000000000001")

    def test_a_tie_with_an_odd_fifteenth_digit_goes_up(self) -> None:
        """1 held, 0.000000000000015 added: 1.000000000000015, the 15th digit is 1, so 1.00000000000002."""
        assert _exact("1", "0.000000000000015") == Decimal("1.00000000000002")

    def test_sixteen_digits_without_a_tie_round_to_the_nearer(self) -> None:
        """1 held, 0.000000000000006 added: 1.000000000000006 → 1.00000000000001."""
        assert _exact("1", "0.000000000000006") == Decimal("1.00000000000001")


# =============================================================================
# None: no multiplicative split
# =============================================================================


class TestNoSplit:
    @pytest.mark.parametrize(
        ("held", "added"),
        [
            pytest.param("0", "10", id="held-zero"),
            pytest.param("0.000000", "10", id="held-zero-with-exponent"),
            pytest.param("-5", "10", id="held-negative"),
            pytest.param("10", "0", id="added-zero"),
            pytest.param("10", "0.00", id="added-zero-with-exponent"),
            pytest.param("10", "-5", id="added-negative-reverse-split"),
            pytest.param("-5", "-5", id="both-negative"),
            pytest.param("0", "0", id="both-zero"),
        ],
    )
    def test_non_positive_input_gives_none(self, held: str, added: str) -> None:
        assert _exact(held, added) is None

    def test_a_tiny_added_amount_is_a_split_not_none(self) -> None:
        """No threshold any more: 100 held, 0.01 added is the ratio 1.0001 (the old snap said «not a split»)."""
        assert _exact("100", "0.01") == Decimal("1.0001")


# =============================================================================
# Properties over a fixed list of pairs
# =============================================================================


def _pairs() -> list[tuple[Decimal, Decimal]]:
    """Fifty deterministic pairs, from one to nine decimal places, held from 0.001 to 1000, added from 0.0000001 to 1000."""
    pairs: list[tuple[Decimal, Decimal]] = []
    for index in range(1, 51):
        held = Decimal((index * 37) % 1000 + 1).scaleb(-(index % 7))
        added = Decimal((index * 91) % 997 + 1).scaleb(-((index * 3) % 10))
        pairs.append((held, added))
    return pairs


class TestOverFiftyPairs:
    def test_the_list_is_fifty_distinct_positive_pairs(self) -> None:
        pairs = _pairs()
        assert len(pairs) == 50 and len(set(pairs)) == 50
        assert all(held > 0 and added > 0 for held, added in pairs)

    def test_never_more_than_fifteen_significant_digits(self) -> None:
        for held, added in _pairs():
            result = _exact_split_ratio()(held, added)
            assert isinstance(result, Decimal), f"{held} / {added}: {result!r}"
            assert _significant_digits(result) <= 15, f"{held} / {added} gave {result}"

    def test_within_half_a_unit_of_the_fifteenth_digit_of_the_exact_fraction(self) -> None:
        """The result is the exact fraction (held + added) / held to 15 significant digits, so it is at most half a unit of its 15th digit
        away; the leading digit of a ratio above 1 is at least 1, so half a unit of the 15th digit is at most 5e-15 relative."""
        limit = Fraction(5, 10**15)
        for held, added in _pairs():
            result = _exact_split_ratio()(held, added)
            exact = (Fraction(held) + Fraction(added)) / Fraction(held)
            assert abs(Fraction(result) - exact) / exact <= limit, f"{held} / {added}: {result} vs {float(exact)!r}"

    def test_always_above_one(self) -> None:
        """Added shares are positive, so the ratio is above 1 (a pair with a tiny added amount may round to exactly 1, never below)."""
        for held, added in _pairs():
            assert _exact_split_ratio()(held, added) >= 1
