"""EX-L1 (DEC-2 of release 1.5): what a lot's cost is, and what the lot summary does with it.

A lot's cost is one of three things (``financial_math/lots/cost_basis.py``):

- **KNOWN**: a purchase, a reward that arrived where the asset was already held (staking), an adjustment with a cost
  basis, zero included (a known zero);
- **FREE_REWARD**: a reward that arrived where nothing of the asset was held the day before (an airdrop). In the
  normal view (``OWN_LOT``) its income goes to the lot itself (rule ``REWARD_OWN_LOT``), so its arrival value would
  count twice, as income and as cost: 120 % on a lot that cost nothing. In the «spread» view (``MERGED``) it has no lot
  to join and opens at cost 0 (``REWARD_NOT_MERGED_NO_OPEN_LOT``). Either way the lot keeps its gain in money and
  shows no percentage;
- **UNKNOWN**: the lot was opened by a movement whose cost nobody knows — a reward with no value, an adjustment in
  without a cost basis. The rule is the average cost's (``average_cost.acquisition_cost_unknown``, the movements it
  lists in ``unknown_cost_movement_ids``), read on the stored row: never «cost = 0». Its gain and every ratio are
  unknown, as are its cost and its realized result; its value is known.

The engine's own cost is untouched (0 for those lots): only the summary reads the classification.

The worked example of the study (§5 bis): lot A, 10 coins bought at 100, worth 110 today. Pure: the lot engine on
hand-written rows, the service built with no session, all in EUR.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from backend.app.services.financial_math.average_cost import acquisition_cost_unknown
from backend.app.services.financial_math.fifo.engine import run_fifo_lot_engine
from backend.app.services.financial_math.fifo.models import EconomicEvent, FifoEngineResult, FifoInputTransaction, RewardAllocation
from backend.app.services.financial_math.lots.conversions import FxRateResolver
from backend.app.services.financial_math.lots.cost_basis import LotCostBasis, lot_cost_bases
from backend.app.services.financial_math.lots.histories import build_return_history, build_value_history
from backend.app.services.financial_math.lots.reward_groups import reward_lot_groups
from backend.app.services.financial_math.lots.summary import lot_summary_figures
from backend.app.services.financial_math.price_marks import AssetPriceSeries, ObservationKind, PriceObservation
from backend.app.services.portfolio.lots_analysis_service import LotsAnalysisService

D = Decimal
ASSET = 7915
HOME, ELSEWHERE = 1, 2
LOT_A, REWARD_ID, ADJ_ID = 1, 2, 3
BUY_DAY = date(2026, 1, 10)
REWARD_DAY = date(2026, 3, 1)
TODAY = date(2026, 6, 1)
PRICE_TODAY = D("110")
OWN_LOT, MERGED = RewardAllocation.OWN_LOT, RewardAllocation.MERGED


def _tx(tx_id: int, tx_type: str, quantity: str, on: date, *, broker_id: int = HOME, amount: str = "0", currency: str | None = "EUR", cbo: str | None = None) -> FifoInputTransaction:
    return FifoInputTransaction(
        id=tx_id,
        broker_id=broker_id,
        asset_id=ASSET,
        date=on,
        type=tx_type,
        quantity=D(quantity),
        amount=D(amount),
        currency=currency,
        cost_basis_override=None if cbo is None else D(cbo),
        cost_basis_currency=None if cbo is None else "EUR",
    )


def _lot_a() -> FifoInputTransaction:
    """Lot A: 10 coins at 100, 1 000 in all."""
    return _tx(LOT_A, "BUY", "10", BUY_DAY, amount="-1000")


def _reward(*, broker_id: int, value: str | None, quantity: str = "0.5") -> FifoInputTransaction:
    """A reward as stored: units in, no cash, its per-unit value on receipt in the cost basis (None: not known)."""
    return _tx(REWARD_ID, "REWARD", quantity, REWARD_DAY, broker_id=broker_id, currency=None, cbo=value)


def _adjustment_in(*, cbo: str | None, broker_id: int = HOME) -> FifoInputTransaction:
    return _tx(ADJ_ID, "ADJUSTMENT", "0.5", REWARD_DAY, broker_id=broker_id, currency=None, cbo=cbo)


def _reward_income(rows: list[FifoInputTransaction], allocation: RewardAllocation) -> list[EconomicEvent]:
    """The income event of each reward with a value, as ``build_income_economic_events`` builds it; none in the spread
    view, where a reward books no income (the service loads none, STK-3)."""
    if allocation is MERGED:
        return []
    return [
        EconomicEvent(
            transaction_id=row.id,
            broker_id=row.broker_id,
            asset_id=ASSET,
            date=row.date,
            economic_type="REWARD",
            native_amount=row.cost_basis_override * row.quantity,
            native_currency="EUR",
            target_amount=row.cost_basis_override * row.quantity,
            target_currency="EUR",
        )
        for row in rows
        if row.type == "REWARD" and row.cost_basis_override is not None
    ]


def _replay(rows: list[FifoInputTransaction], allocation: RewardAllocation, split_ratios: dict[int, Decimal] | None = None) -> FifoEngineResult:
    return run_fifo_lot_engine(
        rows,
        {HOME: False, ELSEWHERE: False},
        split_ratios_by_tx_id=split_ratios,
        economic_events=_reward_income(rows, allocation),
        target_currency="EUR",
        reward_allocation=allocation,
    )


def _bases(rows: list[FifoInputTransaction], allocation: RewardAllocation, split_ratios: dict[int, Decimal] | None = None) -> dict[int, LotCostBasis]:
    result = _replay(rows, allocation, split_ratios)
    return lot_cost_bases(result, rows, asset_currency="EUR", split_linked_ids=frozenset(split_ratios or {}))


def _summaries(rows: list[FifoInputTransaction], allocation: RewardAllocation) -> dict[int, object]:
    """The lot summaries of the replay, valued at 110 today, each lot's income from the replay's own allocation."""
    result = _replay(rows, allocation)
    lots_by_id = {lot.lot_id: lot for lot in result.lots}
    income = {lot_id: accumulator.gross_income for lot_id, accumulator in result.economic_accumulators_by_lot.items()}
    summaries = LotsAnalysisService(db=None)._build_lot_summaries(
        engine_result=result,
        lots_by_id=lots_by_id,
        selected_ids=sorted(lots_by_id),
        fx_resolver=FxRateResolver("EUR"),
        market_prices={TODAY: PRICE_TODAY},
        price_series=AssetPriceSeries([PriceObservation(date=BUY_DAY, unit_price=D("100"), currency="EUR", kind=ObservationKind.MARKET)]),
        closures_by_lot={},
        income_by_lot=income,
        fees_by_lot={},
        taxes_by_lot={},
        estimated_mode=False,
        quote_base_quantity=1,
        analysis_end=TODAY,
        cost_bases=lot_cost_bases(result, rows, asset_currency="EUR", split_linked_ids=frozenset()),
    )
    return {row.lot_id: row for row in summaries}


# =============================================================================
# The rule of «cost not known»: the average cost's, on the stored row
# =============================================================================


class TestAcquisitionCostUnknown:
    @pytest.mark.parametrize(
        "row,unknown",
        [
            (_lot_a(), False),
            (_reward(broker_id=HOME, value="100"), False),
            (_reward(broker_id=HOME, value=None), True),
            (_adjustment_in(cbo=None), True),
            (_adjustment_in(cbo="0"), False),  # a known zero cost, not an unknown one
            (_tx(9, "SELL", "-1", REWARD_DAY, amount="100"), False),
        ],
    )
    def test_the_rule_is_the_average_costs(self, row, unknown):
        assert acquisition_cost_unknown(row, asset_currency="EUR", split_linked=False) is unknown

    def test_an_adjustment_linked_to_a_split_is_never_unknown(self):
        """A split's adjustment has no cost by nature: it rescales the lots, it buys nothing."""
        assert acquisition_cost_unknown(_adjustment_in(cbo=None), asset_currency="EUR", split_linked=True) is False


# =============================================================================
# The classification, in the two views
# =============================================================================


class TestLotCostBases:
    @pytest.mark.parametrize("allocation", [OWN_LOT, MERGED])
    def test_a_purchase_is_a_known_cost(self, allocation):
        assert _bases([_lot_a()], allocation) == {LOT_A: LotCostBasis.KNOWN}

    def test_staking_in_the_own_lot_view_is_a_known_cost(self):
        """The reward arrives where A is held: its income goes to A, its lot B costs its value on receipt."""
        assert _bases([_lot_a(), _reward(broker_id=HOME, value="100")], OWN_LOT) == {LOT_A: LotCostBasis.KNOWN, REWARD_ID: LotCostBasis.KNOWN}

    def test_staking_in_the_spread_view_joins_a(self):
        assert _bases([_lot_a(), _reward(broker_id=HOME, value="100")], MERGED) == {LOT_A: LotCostBasis.KNOWN}

    @pytest.mark.parametrize("allocation", [OWN_LOT, MERGED])
    def test_an_airdrop_is_a_free_reward_in_both_views(self, allocation):
        """Nothing held at the other broker the day before: the reward is an airdrop there."""
        bases = _bases([_lot_a(), _reward(broker_id=ELSEWHERE, value="100")], allocation)
        assert bases == {LOT_A: LotCostBasis.KNOWN, REWARD_ID: LotCostBasis.FREE_REWARD}

    @pytest.mark.parametrize("allocation", [OWN_LOT, MERGED])
    def test_a_reward_without_a_value_and_no_lot_to_join_is_unknown(self, allocation):
        """Unknown wins over free: the spread view opens it at 0, but 0 here means «not known»."""
        bases = _bases([_lot_a(), _reward(broker_id=ELSEWHERE, value=None)], allocation)
        assert bases == {LOT_A: LotCostBasis.KNOWN, REWARD_ID: LotCostBasis.UNKNOWN}

    def test_a_reward_without_a_value_in_the_own_lot_view_where_a_is_held_is_unknown(self):
        bases = _bases([_lot_a(), _reward(broker_id=HOME, value=None)], OWN_LOT)
        assert bases == {LOT_A: LotCostBasis.KNOWN, REWARD_ID: LotCostBasis.UNKNOWN}

    def test_a_reward_without_a_value_spread_over_a_leaves_a_known(self):
        """The spread view gives a reward's units no cost by its nature: the lots it joins keep their own cost."""
        assert _bases([_lot_a(), _reward(broker_id=HOME, value=None)], MERGED) == {LOT_A: LotCostBasis.KNOWN}

    @pytest.mark.parametrize("allocation", [OWN_LOT, MERGED])
    def test_an_adjustment_in_without_a_cost_is_unknown(self, allocation):
        assert _bases([_lot_a(), _adjustment_in(cbo=None)], allocation) == {LOT_A: LotCostBasis.KNOWN, ADJ_ID: LotCostBasis.UNKNOWN}

    def test_an_adjustment_in_at_a_known_zero_cost_is_known(self):
        assert _bases([_lot_a(), _adjustment_in(cbo="0")], OWN_LOT) == {LOT_A: LotCostBasis.KNOWN, ADJ_ID: LotCostBasis.KNOWN}

    def test_an_adjustment_linked_to_a_split_changes_nothing(self):
        """A 2-for-1 split's adjustment rescales A and opens no lot: A stays a known cost, nothing is «—»."""
        split = _tx(ADJ_ID, "ADJUSTMENT", "10", REWARD_DAY, currency=None)
        assert _bases([_lot_a(), split], OWN_LOT, split_ratios={ADJ_ID: D("2")}) == {LOT_A: LotCostBasis.KNOWN}


# =============================================================================
# The lot summary: the three cases of the study
# =============================================================================


class TestStakingUnchanged:
    def test_own_lot_a_and_b_keep_their_returns(self):
        """A: +100 from the price, +50 of income = +150 (15 %). B: cost 50, worth 55: +5 (10 %)."""
        rows = _summaries([_lot_a(), _reward(broker_id=HOME, value="100")], OWN_LOT)
        assert (rows[LOT_A].total_pnl, rows[LOT_A].total_return) == (D("150"), D("0.15"))
        assert (rows[REWARD_ID].original_cost, rows[REWARD_ID].total_pnl, rows[REWARD_ID].total_return) == (D("50.0"), D("5.0"), D("0.1"))
        assert rows[REWARD_ID].cost_basis == "KNOWN"

    def test_spread_a_takes_the_units_at_no_cost(self):
        """A: 10.5 coins, cost 1 000, worth 1 155: +155 (15.5 %)."""
        rows = _summaries([_lot_a(), _reward(broker_id=HOME, value="100")], MERGED)
        assert set(rows) == {LOT_A}
        assert (rows[LOT_A].total_pnl, rows[LOT_A].total_return) == (D("155.0"), D("0.155"))


class TestAirdrop:
    def test_own_lot_keeps_its_gain_and_shows_no_percentage(self):
        """X costs its arrival value, 50, and earns it as income too: +5 from the price, +50 of income = +55. No 110 %."""
        rows = _summaries([_lot_a(), _reward(broker_id=ELSEWHERE, value="100")], OWN_LOT)
        airdrop = rows[REWARD_ID]
        assert airdrop.cost_basis == "FREE_REWARD"
        assert (airdrop.original_cost, airdrop.total_pnl, airdrop.net_total_pnl) == (D("50.0"), D("55.0"), D("55.0"))
        assert (airdrop.total_return, airdrop.net_total_return, airdrop.cash_yield, airdrop.annualized_return) == (None, None, None, None)

    def test_spread_opens_at_zero_and_keeps_its_gain(self):
        """No lot to join at the other broker: X opens at 0 and is worth 55, all of it gain; still a free reward, not «—»."""
        rows = _summaries([_lot_a(), _reward(broker_id=ELSEWHERE, value="100")], MERGED)
        airdrop = rows[REWARD_ID]
        assert airdrop.cost_basis == "FREE_REWARD"
        assert (airdrop.original_cost, airdrop.total_pnl) == (D("0"), D("55.0"))
        assert (airdrop.total_return, airdrop.net_total_return) == (None, None)


class TestUnknownCost:
    @pytest.mark.parametrize("allocation", [OWN_LOT, MERGED])
    @pytest.mark.parametrize("make", [lambda: _reward(broker_id=ELSEWHERE, value=None), lambda: _adjustment_in(cbo=None)], ids=["reward-without-value", "adjustment-without-cost"])
    def test_the_lot_has_a_value_but_no_cost_and_no_gain(self, allocation, make):
        row = make()
        rows = _summaries([_lot_a(), row], allocation)
        lot = rows[row.id]
        assert lot.cost_basis == "UNKNOWN"
        assert lot.open_value == D("55.0"), "the value of what is held is known"
        assert (lot.original_cost, lot.opening_unit_price, lot.realized_pnl) == (None, None, None)
        assert (lot.pnl, lot.market_pnl, lot.total_pnl, lot.net_total_pnl) == (None, None, None, None)
        assert (lot.total_return, lot.net_total_return, lot.cash_yield, lot.annualized_return) == (None, None, None, None)
        # A is untouched
        assert (rows[LOT_A].total_pnl, rows[LOT_A].cost_basis) == (D("100"), "KNOWN")


# =============================================================================
# lot_summary_figures, the house of the figures
# =============================================================================


class TestLotSummaryFigures:
    def _figures(self, cost_basis: LotCostBasis, original_cost: str = "50"):
        lot = _replay([_reward(broker_id=ELSEWHERE, value="100")], OWN_LOT).lots[0]
        return lot_summary_figures(
            lot=lot,
            original_cost=D(original_cost),
            opening_unit_price=None,
            known_proceeds=D("0"),
            known_buybacks=D("0"),
            realized_pnl=D("0"),
            latest_market_price=PRICE_TODAY,
            reference_unit_price=None,
            income=D("50"),
            fees=D("0"),
            taxes=D("0"),
            estimated_mode=False,
            quote_base_quantity=1,
            closing_date=None,
            analysis_end=TODAY,
            cost_basis=cost_basis,
        )

    def test_known_is_the_default_behaviour(self):
        figures = self._figures(LotCostBasis.KNOWN)
        assert (figures.total_pnl, figures.total_return) == (D("55.0"), D("1.1"))

    def test_a_free_reward_keeps_every_amount_and_no_ratio(self):
        figures = self._figures(LotCostBasis.FREE_REWARD)
        assert (figures.open_value, figures.pnl, figures.total_pnl, figures.net_total_pnl) == (D("55.0"), D("5.0"), D("55.0"), D("55.0"))
        assert (figures.cash_yield, figures.total_return, figures.net_total_return, figures.annualized_return) == (None, None, None, None)

    def test_an_unknown_cost_keeps_the_value_and_no_gain(self):
        figures = self._figures(LotCostBasis.UNKNOWN, original_cost="0")
        assert (figures.open_value, figures.total_value) == (D("55.0"), D("55.0"))
        assert (figures.pnl, figures.market_pnl, figures.total_pnl, figures.net_total_pnl) == (None, None, None, None)
        assert (figures.cash_yield, figures.total_return, figures.net_total_return, figures.annualized_return) == (None, None, None, None)


# =============================================================================
# The histories of the chart read the same classification
# =============================================================================


def _histories(rows: list[FifoInputTransaction], allocation: RewardAllocation) -> tuple[dict[int, object], dict[int, object]]:
    """The last value point and the last return point of each lot, the replay valued at 110 today."""
    result = _replay(rows, allocation)
    lots_by_id = {lot.lot_id: lot for lot in result.lots}
    fragments: dict[int, list] = {}
    for fragment in result.fragment_intervals:
        fragments.setdefault(fragment.lot_id, []).append(fragment)
    income = {lot_id: {REWARD_DAY: accumulator.gross_income} for lot_id, accumulator in result.economic_accumulators_by_lot.items() if accumulator.gross_income}
    common = {
        "selected_ids": sorted(lots_by_id),
        "lots_by_id": lots_by_id,
        "fragments_by_lot": fragments,
        "closures_by_lot": {},
        "market_prices": {TODAY: PRICE_TODAY},
        "history_dates": [TODAY],
        "fx_resolver": FxRateResolver("EUR"),
        "income_prefix_by_lot": income,
        "fees_prefix_by_lot": {},
        "taxes_prefix_by_lot": {},
        "at_cost_until": None,
        "quote_base_quantity": 1,
        "cost_bases": lot_cost_bases(result, rows, asset_currency="EUR", split_linked_ids=frozenset()),
    }
    values = {point.lot_id: point for point in build_value_history(**common)}
    returns = {point.lot_id: point for point in build_return_history(**common, price_series=AssetPriceSeries([]))}
    return values, returns


class TestHistories:
    def test_staking_keeps_its_return_line(self):
        _values, returns = _histories([_lot_a(), _reward(broker_id=HOME, value="100")], OWN_LOT)
        assert returns[LOT_A].total_return == D("0.15")
        assert returns[REWARD_ID].total_return == D("0.1")

    @pytest.mark.parametrize("allocation", [OWN_LOT, MERGED])
    def test_an_airdrop_keeps_its_value_line_and_has_no_return_line(self, allocation):
        values, returns = _histories([_lot_a(), _reward(broker_id=ELSEWHERE, value="100")], allocation)
        assert values[REWARD_ID].total_value == D("55.0")
        assert values[REWARD_ID].pnl is not None
        assert (returns[REWARD_ID].total_return, returns[REWARD_ID].net_total_return) == (None, None)

    @pytest.mark.parametrize("allocation", [OWN_LOT, MERGED])
    def test_an_unknown_cost_has_a_value_but_no_cost_no_pnl_and_no_return(self, allocation):
        values, returns = _histories([_lot_a(), _adjustment_in(cbo=None)], allocation)
        point = values[ADJ_ID]
        assert (point.open_value, point.total_value) == (D("55.0"), D("55.0"))
        assert (point.original_cost, point.pnl, point.net_pnl) == (None, None, None)
        assert (returns[ADJ_ID].total_return, returns[ADJ_ID].net_total_return) == (None, None)
        assert values[LOT_A].pnl == D("100")


# =============================================================================
# The table and the chart read the same lot: the summary and its last value point agree
# =============================================================================

_SCENARIOS = {
    "staking": lambda: [_lot_a(), _reward(broker_id=HOME, value="100")],
    "airdrop": lambda: [_lot_a(), _reward(broker_id=ELSEWHERE, value="100")],
    "reward_without_value": lambda: [_lot_a(), _reward(broker_id=ELSEWHERE, value=None)],
    "adjustment_without_cost": lambda: [_lot_a(), _adjustment_in(cbo=None)],
    "adjustment_at_zero_cost": lambda: [_lot_a(), _adjustment_in(cbo="0")],
}


class TestSummaryAndHistoryAgree:
    """The table reads a lot's summary (`total_pnl`, `original_cost`), the comparison chart its value history (`pnl` plus
    `income`, `original_cost`): on the last day both must give the same gain and cost, or the selection's return differs
    between them (EX-L1)."""

    @pytest.mark.parametrize("allocation", [OWN_LOT, MERGED])
    @pytest.mark.parametrize("scenario", sorted(_SCENARIOS))
    def test_gain_and_cost_are_the_same(self, scenario, allocation):
        rows = _SCENARIOS[scenario]()
        summaries = _summaries(rows, allocation)
        values, _returns = _histories(rows, allocation)
        assert summaries.keys() == values.keys()
        for lot_id, summary in summaries.items():
            point = values[lot_id]
            chart_gain = None if point.pnl is None or point.income is None else point.pnl + point.income
            assert (summary.total_pnl, summary.original_cost) == (chart_gain, point.original_cost), (scenario, allocation, lot_id)


# =============================================================================
# The reward group row: the service's lot summaries, grouped by the backend
# =============================================================================


def _reward_at_elsewhere(tx_id: int, on: date, quantity: str) -> FifoInputTransaction:
    """A reward at the broker where lot A is not held, worth 100 a unit on receipt."""
    return _tx(tx_id, "REWARD", quantity, on, broker_id=ELSEWHERE, currency=None, cbo="100")


def _group_of_all(rows: list[FifoInputTransaction], allocation: RewardAllocation):
    """The group row of the rewards at the other broker, «Open | Closed» on All, as the service hands it to the table."""
    summaries = _summaries(rows, allocation)
    [group] = [group for group in reward_lot_groups(list(summaries.values())) if group.lot_ids == [2, 3] and group.visibility == "ALL"]
    return group


class TestRewardGroupRow:
    """The group row reads the return of the lots with a real cost only (``summary.selection_return``, EX-L1): an
    airdrop's gain is given apart and is never a return, as on its own row."""

    @pytest.mark.parametrize("allocation", [OWN_LOT, MERGED])
    def test_two_airdrops_make_a_group_with_their_gain_and_no_return(self, allocation):
        """Two airdrops on one day at the other broker, 0.5 and 0.25 units, worth 55 + 27.50 today. In the normal view
        each costs its arrival value (50 + 25) and earns it as income too: Σ gain ÷ Σ cost would read 110 %."""
        group = _group_of_all([_lot_a(), _reward_at_elsewhere(2, REWARD_DAY, "0.5"), _reward_at_elsewhere(3, REWARD_DAY, "0.25")], allocation)
        assert (group.cost_basis, group.free_reward_gain, group.total_pnl) == (LotCostBasis.FREE_REWARD, D("82.50"), D("82.50"))
        assert (group.total_return, group.net_total_return) == (None, None)

    def test_an_airdrop_and_a_staking_reward_give_the_stakings_return(self):
        """The airdrop, then 0.25 units of staking a month later, when the airdrop is held: the staking lot costs 25 and
        gains 2.50 (10 %); its income goes to the airdrop's lot, whose gain, 55 + 25 = 80, is given apart."""
        group = _group_of_all([_lot_a(), _reward_at_elsewhere(2, REWARD_DAY, "0.5"), _reward_at_elsewhere(3, date(2026, 4, 1), "0.25")], OWN_LOT)
        assert (group.cost_basis, group.free_reward_gain) == (LotCostBasis.KNOWN, D("80.00"))
        assert (group.total_return, group.net_total_return) == (D("0.1"), D("0.1"))
