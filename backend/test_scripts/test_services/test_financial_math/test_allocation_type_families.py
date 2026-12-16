"""The type allocation summed by family (``ETF_STOCK`` → ``ETF``): the totals the allocation pie's inner ring shows.

The pie draws one arc per family on its inner ring, and the outer ring splits a family into its subtypes. The family's
amount and share are the backend's: ``DerivedViewsBuilder.build_allocation_type_families`` sums the type slices of the
last day by ``type_rules.asset_type_family_name`` (``weights.amounts_by_group``), then takes the share of each sum, as
every slice does. So the share of a family is the share of its amount, never the sum of its members' rounded shares.

What is tested (pure: hand-made ``DailyPortfolioState``s, no database, no server, no network):

1. ``TestFamilies`` — subtypes join their family, a type with no subtype and the replay's «Liquidity» / «Unknown» are
   their own family; the share of a family is its amount's (33.33 + 33.33 reads 66.67, not 66.66); largest first.
2. ``TestEdges`` — no state, and a day whose slices add up to zero or less: every share None, the amounts stay (MF-C2).
3. ``TestAmountsByGroup`` — the grouping itself.
4. ``TestTheContract`` — ``PortfolioSummary.allocation_by_type_family`` exists and defaults to an empty list.

Runs in ``./dev.py test services financial-math`` (the runner collects the whole ``test_financial_math/`` directory).
"""

from __future__ import annotations

from dataclasses import MISSING, fields
from datetime import date
from decimal import Decimal

from backend.app.schemas.portfolio.summary import PortfolioSummary
from backend.app.services.financial_math.portfolio.derived_views import DerivedViewsBuilder
from backend.app.services.financial_math.portfolio.models import DailyPortfolioState
from backend.app.services.financial_math.weights import amounts_by_group

ZERO = Decimal("0")
DAY = date(2026, 3, 2)

# Every required field of the dataclass the views do not read: zero, read off the dataclass (as in
# test_allocation_non_positive_sum.py) so that a new field does not break a test about the allocation.
_UNRELATED = {f.name: ZERO for f in fields(DailyPortfolioState) if f.init and f.default is MISSING and f.default_factory is MISSING and f.name not in {"date", "cash_value", "in_transit_cash_value"}}


def _families(by_type: dict[str, str]) -> list[dict]:
    """The families of one day whose type slices are ``by_type``."""
    state = DailyPortfolioState(
        date=DAY,
        **_UNRELATED,
        cash_value=ZERO,
        in_transit_cash_value=ZERO,
        by_type={name: Decimal(amount) for name, amount in by_type.items()},
        by_sector={},
        by_geography={},
        by_asset={},
    )
    return DerivedViewsBuilder([state], "EUR").build_allocation_type_families()


def _read(items: list[dict]) -> list[tuple[str, Decimal | None, Decimal]]:
    return [(item["name"], item["value"], item["amount"]) for item in items]


class TestFamilies:
    def test_subtypes_join_their_family_and_the_rest_stand_alone(self):
        items = _families({"ETF_STOCK": "300", "ETF_BOND": "100", "STOCK": "450", "CROWDFUND_REAL_ESTATE": "50", "Liquidity": "100"})
        assert _read(items) == [
            ("STOCK", Decimal("45.00"), Decimal("450")),
            ("ETF", Decimal("40.00"), Decimal("400")),
            ("Liquidity", Decimal("10.00"), Decimal("100")),
            ("CROWDFUND", Decimal("5.00"), Decimal("50")),
        ]

    def test_the_share_of_a_family_is_the_share_of_its_amount(self):
        """Three equal slices: each member reads 33.33, the ETF family 66.67 (the sum of the rounded shares is 66.66)."""
        items = _families({"ETF_STOCK": "1", "ETF_BOND": "1", "STOCK": "1"})
        assert _read(items) == [("ETF", Decimal("66.67"), Decimal("2")), ("STOCK", Decimal("33.33"), Decimal("1"))]

    def test_a_name_that_is_not_a_type_is_its_own_family(self):
        items = _families({"Unknown": "20", "ETF": "30", "ETF_MONETARY": "50"})
        assert _read(items) == [("ETF", Decimal("80.00"), Decimal("80")), ("Unknown", Decimal("20.00"), Decimal("20"))]

    def test_no_family_has_an_emoji(self):
        assert all(item["emoji"] is None for item in _families({"ETF_STOCK": "1", "Liquidity": "1"}))


class TestEdges:
    def test_no_state_no_family(self):
        assert DerivedViewsBuilder([], "EUR").build_allocation_type_families() == []

    def test_slices_at_or_below_zero_have_no_share(self):
        items = _families({"ETF_STOCK": "300", "ETF_BOND": "200", "Liquidity": "-500"})
        assert _read(items) == [("ETF", None, Decimal("500")), ("Liquidity", None, Decimal("-500"))]


class TestAmountsByGroup:
    def test_sums_by_group_in_the_order_groups_first_appear(self):
        grouped = amounts_by_group({"a1": Decimal("1"), "b1": Decimal("2"), "a2": Decimal("3")}, lambda key: key[0])
        assert list(grouped.items()) == [("a", Decimal("4")), ("b", Decimal("2"))]

    def test_no_amounts_no_group(self):
        assert amounts_by_group({}, lambda key: key) == {}


class TestTheContract:
    def test_the_summary_carries_the_families(self):
        field = PortfolioSummary.model_fields["allocation_by_type_family"]
        assert field.default_factory is list
