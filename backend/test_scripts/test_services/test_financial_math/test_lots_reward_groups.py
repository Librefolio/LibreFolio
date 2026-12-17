"""The reward lots of one broker as one row of the Lots table: the group and its totals, from the backend.

The Lots table shows the REWARD lots of a broker as one row when there are at least two, under the «Open | Closed»
toggle. The toggle leaves three sets in view — every lot, the open ones, the closed ones — so the groups have three
fixed variants per broker, and ``financial_math.lots.reward_groups.reward_lot_groups`` gives them all: the lots of the
group in the table's order (opening date, then lot id), their column sums and the returns of those sums.

The sums follow the lots' own rule for an unknown part: an amount is None as soon as one lot's is (``sum_or_none``),
since a partial sum would read as the total. The returns are Σ P&L ÷ Σ opening cost of the lots with a real cost, as
a lot's own return, and None on a cost at or below zero; a free reward's gain comes apart, and a lot whose cost is not
known leaves the group without a return (EX-L1). Quantities are always known.

What is tested (pure: hand-made ``LotSummarySchema``s, no database, no server, no network):

1. ``TestWhichLots`` — REWARD lots only, by broker, two at least, in the table's order; the three variants and which
   lots each holds («open» = a quantity still open, or the OPEN state, as the table's toggle reads it).
2. ``TestTotals`` — the sums, the returns of the sums, an unknown amount, a cost at zero, the net metrics status.
3. ``TestWhatTheCostIs`` — the group's cost basis and returns with free rewards and a lot whose cost is not known.
4. ``TestTheContract`` — ``LotsMethodAnalysis.reward_lot_groups`` exists, None by default.

Runs in ``./dev.py test services financial-math`` (the runner collects the whole ``test_financial_math/`` directory).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from backend.app.schemas.portfolio.lots import LotsMethodAnalysis, LotSummarySchema, LotTimelineEventKind
from backend.app.services.financial_math.lots.cost_basis import LotCostBasis
from backend.app.services.financial_math.lots.reward_groups import reward_lot_groups

BROKER_A, BROKER_B = 7, 9


def _lot(lot_id: int, *, broker: int = BROKER_A, kind: LotTimelineEventKind | None = LotTimelineEventKind.REWARD, day: int = 1, open_qty: str = "1", cost_basis: LotCostBasis = LotCostBasis.KNOWN, **figures: str | None) -> LotSummarySchema:
    """A LONG lot opened on 2026-01-``day``; ``figures`` set the summary's amounts (strings, or None for unknown)."""
    defaults: dict[str, str | None] = {
        "original_cost": "10",
        "open_value": "12",
        "asset_income": "0",
        "total_pnl": "2",
        "allocated_fees": "0",
        "allocated_taxes": "0",
        "net_total_pnl": "2",
    }
    amounts = {name: (Decimal(value) if value is not None else None) for name, value in (defaults | figures).items()}
    return LotSummarySchema(
        lot_id=lot_id,
        opening_transaction_id=lot_id,
        opening_kind=kind,
        asset_id=1,
        direction="LONG",
        opening_broker_id=broker,
        opening_date=date(2026, 1, day),
        original_quantity=Decimal("1"),
        open_quantity=Decimal(open_qty),
        realized_quantity=Decimal("1") - Decimal(open_qty),
        cost_basis=cost_basis,
        **amounts,
    )


def _groups(lots: list[LotSummarySchema]) -> dict[tuple[int, str], list[int]]:
    return {(group.opening_broker_id, group.visibility): group.lot_ids for group in reward_lot_groups(lots)}


class TestWhichLots:
    def test_reward_lots_of_one_broker_in_the_tables_order(self):
        lots = [_lot(3, day=5), _lot(1, day=5), _lot(2, day=2), _lot(4, kind=LotTimelineEventKind.BUY), _lot(5, kind=None)]
        assert _groups(lots) == {(BROKER_A, "ALL"): [2, 1, 3], (BROKER_A, "OPEN"): [2, 1, 3]}

    def test_a_broker_with_one_reward_lot_has_no_group(self):
        lots = [_lot(1), _lot(2), _lot(3, broker=BROKER_B)]
        assert _groups(lots) == {(BROKER_A, "ALL"): [1, 2], (BROKER_A, "OPEN"): [1, 2]}

    def test_the_three_variants_follow_the_toggle(self):
        lots = [_lot(1, open_qty="1"), _lot(2, open_qty="0"), _lot(3, open_qty="0.5"), _lot(4, open_qty="0", day=3)]
        assert _groups(lots) == {(BROKER_A, "ALL"): [1, 2, 3, 4], (BROKER_A, "OPEN"): [1, 3], (BROKER_A, "CLOSED"): [2, 4]}

    def test_a_lot_in_the_open_state_counts_as_open(self):
        lots = [_lot(1, open_qty="0").model_copy(update={"states": ["OPEN"]}), _lot(2, open_qty="0.2")]
        assert _groups(lots) == {(BROKER_A, "ALL"): [1, 2], (BROKER_A, "OPEN"): [1, 2]}

    def test_groups_are_listed_by_broker_then_all_open_closed(self):
        lots = [_lot(1, broker=BROKER_B), _lot(2, broker=BROKER_B, open_qty="0"), _lot(3), _lot(4)]
        assert [(group.opening_broker_id, group.visibility) for group in reward_lot_groups(lots)] == [(BROKER_A, "ALL"), (BROKER_A, "OPEN"), (BROKER_B, "ALL")]

    def test_no_lots_no_group(self):
        assert reward_lot_groups([]) == []


class TestTotals:
    def _all(self, lots: list[LotSummarySchema]):
        return next(group for group in reward_lot_groups(lots) if group.visibility == "ALL")

    def test_the_sums_and_the_returns_of_the_sums(self):
        lots = [
            _lot(1, original_cost="10", open_value="12", asset_income="1", total_pnl="3", allocated_fees="0.5", allocated_taxes="0.25", net_total_pnl="2.25"),
            _lot(2, open_qty="0.5", original_cost="30", open_value="20", asset_income="2", total_pnl="-1", allocated_fees="1", allocated_taxes="0", net_total_pnl="-2"),
        ]
        group = self._all(lots)
        assert (group.original_quantity, group.open_quantity) == (Decimal("2"), Decimal("1.5"))
        assert (group.original_cost, group.open_value, group.asset_income) == (Decimal("40"), Decimal("32"), Decimal("3"))
        assert (group.total_pnl, group.allocated_fees, group.allocated_taxes, group.net_total_pnl) == (Decimal("2"), Decimal("1.5"), Decimal("0.25"), Decimal("0.25"))
        assert group.total_return == Decimal("2") / Decimal("40")
        assert group.net_total_return == Decimal("0.25") / Decimal("40")
        assert (group.first_date, group.last_date) == (date(2026, 1, 1), date(2026, 1, 1))

    def test_an_unknown_amount_leaves_its_sum_unknown(self):
        group = self._all([_lot(1, open_value=None, total_pnl=None, net_total_pnl=None), _lot(2)])
        assert (group.open_value, group.total_pnl, group.total_return, group.net_total_pnl, group.net_total_return) == (None, None, None, None, None)
        assert group.original_cost == Decimal("20")

    def test_an_unknown_cost_leaves_the_returns_unknown(self):
        group = self._all([_lot(1, original_cost=None), _lot(2)])
        assert (group.original_cost, group.total_return, group.net_total_return) == (None, None, None)
        assert group.total_pnl == Decimal("4")

    def test_a_cost_at_zero_has_no_return(self):
        group = self._all([_lot(1, original_cost="0"), _lot(2, original_cost="0")])
        assert (group.total_return, group.net_total_return) == (None, None)

    def test_one_lot_with_unavailable_net_metrics_makes_the_group_unavailable(self):
        lots = [_lot(1).model_copy(update={"net_metrics_status": "UNAVAILABLE"}), _lot(2)]
        assert self._all(lots).net_metrics_status == "UNAVAILABLE"
        assert self._all([_lot(1), _lot(2)]).net_metrics_status == "AVAILABLE"


class TestWhatTheCostIs:
    """EX-L1: the group's returns follow what each lot's cost is, the rule of the table's footer (``selectionReturn``)."""

    def _all(self, lots: list[LotSummarySchema]):
        return next(group for group in reward_lot_groups(lots) if group.visibility == "ALL")

    def test_a_free_reward_gives_its_gain_apart(self):
        group = self._all([_lot(1), _lot(2, cost_basis=LotCostBasis.FREE_REWARD, original_cost="5", total_pnl="7", net_total_pnl="6")])
        assert (group.cost_basis, group.total_return, group.net_total_return, group.free_reward_gain) == (LotCostBasis.KNOWN, Decimal("0.2"), Decimal("0.2"), Decimal("7"))
        assert (group.original_cost, group.total_pnl) == (Decimal("15"), Decimal("9"))

    def test_a_group_of_free_rewards_has_no_return(self):
        free = {"cost_basis": LotCostBasis.FREE_REWARD}
        group = self._all([_lot(1, **free), _lot(2, **free)])
        assert (group.cost_basis, group.total_return, group.net_total_return, group.free_reward_gain) == (LotCostBasis.FREE_REWARD, None, None, Decimal("4"))

    def test_a_lot_whose_cost_is_not_known_leaves_no_return(self):
        group = self._all([_lot(1), _lot(2, cost_basis=LotCostBasis.UNKNOWN, original_cost=None, total_pnl=None, net_total_pnl=None)])
        assert (group.cost_basis, group.total_return, group.net_total_return, group.free_reward_gain) == (LotCostBasis.UNKNOWN, None, None, None)

    def test_known_costs_keep_the_plain_rule(self):
        group = self._all([_lot(1), _lot(2)])
        assert (group.cost_basis, group.total_return, group.free_reward_gain) == (LotCostBasis.KNOWN, Decimal("0.2"), None)


class TestTheContract:
    def test_the_method_block_carries_the_groups(self):
        assert LotsMethodAnalysis(calculation_status="COMPLETE").reward_lot_groups is None
