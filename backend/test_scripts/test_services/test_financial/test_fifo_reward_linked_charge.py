"""Guards a charge (TAX or FEE) linked to a REWARD in the FIFO/LIFO lot engine.

A REWARD is income in kind (its value on receipt) as well as the lot it opens. A charge linked to it goes where the
reward's income goes, as a charge linked to a dividend does (rule ``LINKED_INCOME``), whatever the charge's day and
whatever trades or income share it:

- the normal view (``OWN_LOT``): the lots held at the reward's broker the day before, by quantity — the income's own
  eligibility; with none, the lot the reward opens itself (the income's ``REWARD_OWN_LOT``); when that lot is not a LONG
  one (its units covered a short) the income is orphan, and the charge stays orphan with it
  (``ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS``);
- the «rewards spread over the lots» view (``MERGED``): the lots that took its units, by the units each took; with none,
  the lot of its own the reward keeps at no cost;
- a reward after the end of the replay: the charge waits, orphan (``ASSET_COST_LINKED_PARENT_AFTER_RANGE``);
- a reward of another broker: the ladder, as for any parent edited after the link.

Before, a REWARD was never a parent: its linked charge took the ladder — orphan on a day with no lot held, or on the
lots of a trade of the same day. Pure: ``run_fifo_lot_engine`` on hand-written inputs, no DB, no FX.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from backend.app.services.financial_math.fifo.engine import run_fifo_lot_engine
from backend.app.services.financial_math.fifo.models import (
    EconomicAllocationGroup,
    EconomicEvent,
    FifoEngineResult,
    FifoInputTransaction,
    LinkedParent,
    RewardAllocation,
)
from backend.test_scripts.test_utils import print_section, print_success

D = Decimal
ASSET = 7902
BROKER, OTHER_BROKER = 1, 2
LOT_A, LOT_B, REWARD_ID, BUY_ID, SHORT_SELL_ID = 1, 2, 10, 3, 4
CHARGE_ID = 20
DAY_A, DAY_B = date(2026, 1, 5), date(2026, 2, 5)
REWARD_DAY = date(2026, 3, 4)
NEXT_DAY = REWARD_DAY + timedelta(days=1)
OWN_LOT, MERGED = RewardAllocation.OWN_LOT, RewardAllocation.MERGED


def _buy(tx_id: int, quantity: str, on: date, *, broker: int = BROKER) -> FifoInputTransaction:
    return FifoInputTransaction(id=tx_id, broker_id=broker, asset_id=ASSET, date=on, type="BUY", quantity=D(quantity), amount=-D(quantity), currency="EUR")


def _sell(tx_id: int, quantity: str, on: date) -> FifoInputTransaction:
    return FifoInputTransaction(id=tx_id, broker_id=BROKER, asset_id=ASSET, date=on, type="SELL", quantity=-D(quantity), amount=D(quantity), currency="EUR")


def _reward(quantity: str = "4", on: date = REWARD_DAY, *, broker: int = BROKER) -> FifoInputTransaction:
    """A REWARD as stored: units in, amount 0, its per-unit value (2.50 EUR) in cost_basis_*."""
    return FifoInputTransaction(id=REWARD_ID, broker_id=broker, asset_id=ASSET, date=on, type="REWARD", quantity=D(quantity), amount=D("0"), currency=None, cost_basis_override=D("2.5"), cost_basis_currency="EUR")


def _reward_income(amount: str = "10", on: date = REWARD_DAY, *, broker: int = BROKER) -> EconomicEvent:
    """The reward's income in kind, as ``build_income_economic_events`` builds it in the OWN_LOT view."""
    return EconomicEvent(transaction_id=REWARD_ID, broker_id=broker, asset_id=ASSET, date=on, economic_type="REWARD", native_amount=D(amount), native_currency="EUR", target_amount=D(amount), target_currency="EUR")


def _charge(economic_type: str = "TAX", amount: str = "2", on: date = REWARD_DAY, *, parent: LinkedParent | None = None) -> EconomicEvent:
    """A charge linked to the reward (``parent`` are the facts the service read, for a reward the engine does not see)."""
    return EconomicEvent(
        transaction_id=CHARGE_ID,
        broker_id=BROKER,
        asset_id=ASSET,
        date=on,
        economic_type=economic_type,  # type: ignore[arg-type]
        native_amount=-D(amount),
        native_currency="EUR",
        target_amount=-D(amount),
        target_currency="EUR",
        parent_transaction_id=REWARD_ID,
        parent=parent,
    )


#: Lot A 100 units, lot B 300 units, both held the day before the reward.
HELD = (_buy(LOT_A, "100", DAY_A), _buy(LOT_B, "300", DAY_B))


def _run(transactions, events, view: RewardAllocation = OWN_LOT, *, shorting: bool = False, replay_until: date | None = None) -> FifoEngineResult:
    return run_fifo_lot_engine(list(transactions), {BROKER: shorting, OTHER_BROKER: shorting}, economic_events=list(events), target_currency="EUR", reward_allocation=view, replay_until=replay_until)


def _group(result: FifoEngineResult, source_id: int) -> EconomicAllocationGroup:
    matching = [group for group in result.economic_allocation_groups if source_id in group.source_transaction_ids]
    assert len(matching) == 1, [(group.rule, group.source_transaction_ids) for group in result.economic_allocation_groups]
    return matching[0]


def _lots(group: EconomicAllocationGroup) -> dict[int, Decimal]:
    out: dict[int, Decimal] = {}
    for operation in group.operation_allocations:
        for allocation in operation.lot_allocations:
            out[allocation.lot_id] = out.get(allocation.lot_id, D("0")) + allocation.target_amount
    return out


def _issue_codes(result: FifoEngineResult) -> set[str]:
    return {issue.code for issue in result.issues}


def _charged(result: FifoEngineResult, field: str) -> dict[int, Decimal]:
    return {lot_id: getattr(accumulator, field) for lot_id, accumulator in result.economic_accumulators_by_lot.items() if getattr(accumulator, field) != D("0")}


# =============================================================================
# 1. The normal view: the charge goes where the reward's income goes
# =============================================================================


class TestOwnLotView:
    @pytest.mark.parametrize("economic_type,field", [("TAX", "allocated_taxes"), ("FEE", "allocated_fees")])
    def test_with_lots_held_the_charge_follows_the_income_onto_them(self, economic_type, field):
        print_section(f"IP-7b: a {economic_type} linked to a reward, lots held the day before")
        result = _run([*HELD, _reward()], [_reward_income(), _charge(economic_type)])
        income, charge = _group(result, REWARD_ID), _group(result, CHARGE_ID)
        assert income.rule == "ASSET_INCOME_HOLDINGS" and _lots(income) == {LOT_A: D("2.5"), LOT_B: D("7.5")}, "precondition: the income on A and B"
        assert charge.rule == "LINKED_INCOME", charge.rule
        assert _lots(charge) == {LOT_A: D("0.5"), LOT_B: D("1.5")}, "the charge on the income's lots, by the income's weights"
        assert set(_lots(charge)) == set(_lots(income))
        assert [operation.operation_transaction_id for operation in charge.operation_allocations] == [REWARD_ID]
        assert _charged(result, field) == {LOT_A: D("0.5"), LOT_B: D("1.5")}
        assert charge.target_orphan == D("0")
        print_success("✓ the charge on A and B, as the reward's income")

    @pytest.mark.parametrize("economic_type,field", [("TAX", "allocated_taxes"), ("FEE", "allocated_fees")])
    def test_with_no_lot_held_the_charge_goes_on_the_lot_the_reward_opens(self, economic_type, field):
        print_section(f"IP-7b: a {economic_type} linked to a reward, nothing held the day before")
        result = _run([_reward()], [_reward_income(), _charge(economic_type)])
        income, charge = _group(result, REWARD_ID), _group(result, CHARGE_ID)
        assert income.rule == "REWARD_OWN_LOT" and _lots(income) == {REWARD_ID: D("10")}, "precondition: the income on the reward's own lot"
        assert charge.rule == "LINKED_INCOME", charge.rule
        assert _lots(charge) == {REWARD_ID: D("2")}
        assert [operation.context for operation in charge.operation_allocations] == ["OPENING"]
        assert _charged(result, field) == {REWARD_ID: D("2")}
        assert "ASSET_COST_NO_ELIGIBLE_LOTS" not in _issue_codes(result), "the charge is no longer orphan"
        print_success("✓ the charge on the reward's own lot")

    def test_a_trade_of_the_same_day_does_not_take_the_charge(self):
        print_section("IP-7b: a BUY on the reward's day does not take its linked tax")
        result = _run([*HELD, _reward(), _buy(BUY_ID, "50", REWARD_DAY)], [_reward_income(), _charge()])
        charge = _group(result, CHARGE_ID)
        assert (charge.rule, _lots(charge)) == ("LINKED_INCOME", {LOT_A: D("0.5"), LOT_B: D("1.5")})
        assert BUY_ID not in _charged(result, "allocated_taxes")
        print_success("✓ the tax follows the reward, not the BUY")

    def test_the_charge_day_plays_no_part(self):
        print_section("IP-7b: a tax dated the day after its reward, a BUY that day")
        result = _run([*HELD, _reward(), _buy(BUY_ID, "50", NEXT_DAY)], [_reward_income(), _charge(on=NEXT_DAY)])
        charge = _group(result, CHARGE_ID)
        assert (charge.rule, _lots(charge), charge.date) == ("LINKED_INCOME", {LOT_A: D("0.5"), LOT_B: D("1.5")}, NEXT_DAY)
        print_success("✓ the tax follows the reward's day, its group dated on the tax")

    def test_a_reward_of_unknown_value_still_places_the_charge(self):
        """A reward whose value is unknown has no income event: the charge still goes where its income would."""
        print_section("IP-7b: a reward with no income event")
        held = _run([*HELD, _reward()], [_charge()])
        alone = _run([_reward()], [_charge()])
        assert (_group(held, CHARGE_ID).rule, _lots(_group(held, CHARGE_ID))) == ("LINKED_INCOME", {LOT_A: D("0.5"), LOT_B: D("1.5")})
        assert (_group(alone, CHARGE_ID).rule, _lots(_group(alone, CHARGE_ID))) == ("LINKED_INCOME", {REWARD_ID: D("2")})
        print_success("✓ on the lots held, else on the reward's own lot")

    def test_a_reward_that_covered_a_short_leaves_the_charge_orphan_with_its_income(self):
        print_section("IP-7b: the reward's units covered a short, nothing held the day before")
        result = _run([_sell(SHORT_SELL_ID, "10", DAY_A), _reward()], [_reward_income(), _charge()], shorting=True)
        income, charge = _group(result, REWARD_ID), _group(result, CHARGE_ID)
        assert income.target_orphan == D("10"), "precondition: the income is orphan"
        assert (charge.rule, charge.operation_allocations, charge.target_orphan) == ("LINKED_INCOME", (), D("2"))
        issue = next(issue for issue in result.issues if issue.code == "ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS")
        assert (issue.transaction_id, issue.params["parent_transaction_id"]) == (CHARGE_ID, REWARD_ID)
        print_success("✓ orphan with its income")


# =============================================================================
# 2. The MERGED view: the charge follows the units
# =============================================================================


class TestMergedView:
    def test_the_charge_goes_on_the_lots_that_took_the_units(self):
        print_section("IP-7b: MERGED view, the tax on the lots the reward's units joined")
        result = _run([*HELD, _reward()], [_charge()], MERGED)
        merges = {merge.lot_id: merge.added_quantity for merge in result.reward_merges if merge.transaction_id == REWARD_ID}
        assert merges == {LOT_A: D("1"), LOT_B: D("3")}, "precondition: the units joined A and B"
        charge = _group(result, CHARGE_ID)
        assert (charge.rule, _lots(charge)) == ("LINKED_INCOME", {LOT_A: D("0.5"), LOT_B: D("1.5")})
        assert [operation.operation_transaction_id for operation in charge.operation_allocations] == [REWARD_ID]
        print_success("✓ the tax on A and B, by the units each took")

    def test_the_charge_follows_the_units_not_the_holdings(self):
        """Lot A, in transit the day before (it left for another broker), took no unit: it takes none of the charge, though the
        income's holdings count it."""
        print_section("IP-7b: MERGED view, the tax by the merge rows")
        departure = FifoInputTransaction(id=5, broker_id=BROKER, asset_id=ASSET, date=DAY_B + timedelta(days=1), type="TRANSFER", quantity=-D("100"), amount=D("0"), currency=None, related_transaction_id=6)
        arrival = FifoInputTransaction(id=6, broker_id=OTHER_BROKER, asset_id=ASSET, date=NEXT_DAY, type="TRANSFER", quantity=D("100"), amount=D("0"), currency=None, related_transaction_id=5)
        result = _run([*HELD, departure, arrival, _reward()], [_charge()], MERGED)
        merged_lots = {merge.lot_id for merge in result.reward_merges if merge.transaction_id == REWARD_ID}
        assert merged_lots == {LOT_B}, f"precondition: only B took units ({merged_lots})"
        assert _lots(_group(result, CHARGE_ID)) == {LOT_B: D("2")}
        print_success("✓ only the lot that took units pays")

    def test_with_no_lot_held_the_charge_goes_on_the_reward_s_own_lot(self):
        print_section("IP-7b: MERGED view, nothing held: the reward keeps a lot of its own")
        result = _run([_reward()], [_charge()], MERGED)
        assert "REWARD_NOT_MERGED_NO_OPEN_LOT" in _issue_codes(result), "precondition"
        charge = _group(result, CHARGE_ID)
        assert (charge.rule, _lots(charge)) == ("LINKED_INCOME", {REWARD_ID: D("2")})
        assert "ASSET_COST_NO_ELIGIBLE_LOTS" not in _issue_codes(result)
        print_success("✓ the tax on the reward's own lot")


# =============================================================================
# 3. A reward the engine does not see
# =============================================================================


class TestParentOutsideTheReplay:
    def test_a_reward_after_the_end_makes_the_charge_wait(self):
        print_section("IP-7b: the reward lies after the end of the replay")
        later = REWARD_DAY + timedelta(days=5)
        result = _run(HELD, [_charge(parent=LinkedParent(date=later, type="REWARD", broker_id=BROKER))], replay_until=REWARD_DAY)
        charge = _group(result, CHARGE_ID)
        assert (charge.rule, charge.operation_allocations, charge.target_orphan) == ("LINKED_INCOME", (), D("2"))
        issue = next(issue for issue in result.issues if issue.code == "ASSET_COST_LINKED_PARENT_AFTER_RANGE")
        assert (issue.transaction_id, issue.params["parent_date"]) == (CHARGE_ID, later.isoformat())
        print_success("✓ the tax waits for its reward, orphan")

    def test_a_reward_of_another_broker_keeps_the_ladder(self):
        print_section("IP-7b: the reward is at another broker")
        result = _run([*HELD, _reward(broker=OTHER_BROKER)], [_reward_income(broker=OTHER_BROKER), _charge()])
        assert _group(result, CHARGE_ID).rule == "OPEN_LOTS_FALLBACK"
        print_success("✓ the ladder, as before")


# =============================================================================
# 4. A free TAX on a reward's day: the reward is that day's income (IP-7c)
# =============================================================================

FREE_TAX_ID = 21
BOTH_VIEWS = pytest.mark.parametrize("view", [pytest.param(OWN_LOT, id="own-lot"), pytest.param(MERGED, id="merged")])


def _free(economic_type: str = "TAX", amount: str = "2", on: date = REWARD_DAY) -> EconomicEvent:
    """A charge linked to nothing (no ``parent_transaction_id``): it takes the ladder."""
    return EconomicEvent(transaction_id=FREE_TAX_ID, broker_id=BROKER, asset_id=ASSET, date=on, economic_type=economic_type, native_amount=-D(amount), native_currency="EUR", target_amount=-D(amount), target_currency="EUR")  # type: ignore[arg-type]


def _income_events(view: RewardAllocation) -> list[EconomicEvent]:
    """The reward's income event as the service sends it: in the OWN_LOT view only (MERGED books no income)."""
    return [_reward_income()] if view is OWN_LOT else []


class TestFreeTaxOnARewardDay:
    """A TAX linked to nothing, on the day of a REWARD at its broker, is taxed income: like a TAX on a dividend's day it
    goes where the income goes (``SAME_DAY_INCOME``), the lots held the day before or, with none, the reward's own lot —
    the same numbers in both views. Before, the ladder did not see the reward: the tax went on a trade of the day, on the
    lots held, or stayed orphan."""

    @BOTH_VIEWS
    def test_with_lots_held_the_tax_goes_on_the_income_s_lots(self, view):
        print_section(f"IP-7c: a free tax on a reward's day, lots held ({view.value})")
        result = _run([*HELD, _reward()], [*_income_events(view), _free()], view)
        tax = _group(result, FREE_TAX_ID)
        assert (tax.rule, _lots(tax)) == ("SAME_DAY_INCOME", {LOT_A: D("0.5"), LOT_B: D("1.5")})
        assert _charged(result, "allocated_taxes") == {LOT_A: D("0.5"), LOT_B: D("1.5")}
        print_success("✓ on A and B, as the reward's income")

    @BOTH_VIEWS
    def test_a_trade_of_the_same_day_does_not_take_the_tax(self, view):
        print_section(f"IP-7c: a free tax on a reward's day with a BUY that day ({view.value})")
        result = _run([*HELD, _reward(), _buy(BUY_ID, "50", REWARD_DAY)], [*_income_events(view), _free()], view)
        tax = _group(result, FREE_TAX_ID)
        assert (tax.rule, _lots(tax)) == ("SAME_DAY_INCOME", {LOT_A: D("0.5"), LOT_B: D("1.5")})
        assert BUY_ID not in _charged(result, "allocated_taxes")
        print_success("✓ the tax follows the income, not the BUY")

    @BOTH_VIEWS
    def test_with_no_lot_held_the_tax_goes_on_the_reward_s_own_lot(self, view):
        print_section(f"IP-7c: a free tax on a reward's day, nothing held ({view.value})")
        result = _run([_reward()], [*_income_events(view), _free()], view)
        tax = _group(result, FREE_TAX_ID)
        assert (tax.rule, _lots(tax), tax.target_orphan) == ("SAME_DAY_INCOME", {REWARD_ID: D("2")}, D("0"))
        assert "ASSET_COST_NO_ELIGIBLE_LOTS" not in _issue_codes(result), "the tax is no longer orphan"
        print_success("✓ on the reward's own lot")

    @BOTH_VIEWS
    def test_a_tax_the_day_after_the_reward_is_its_previous_day_income(self, view):
        """No trade on the tax's day: the reward of the day before is the income it taxes (``PREVIOUS_DAY_INCOME``), not
        the lots held at the end of the reward's day (which hold the reward's own lot in the OWN_LOT view)."""
        print_section(f"IP-7c: a free tax the day after a reward ({view.value})")
        result = _run([*HELD, _reward()], [*_income_events(view), _free(on=NEXT_DAY)], view)
        tax = _group(result, FREE_TAX_ID)
        assert (tax.rule, _lots(tax)) == ("PREVIOUS_DAY_INCOME", {LOT_A: D("0.5"), LOT_B: D("1.5")})
        print_success("✓ on the lots of the reward's income")

    def test_a_reward_of_unknown_value_is_still_that_day_s_income(self):
        """Its value unknown, a reward has no income event: its income is unknown, never zero (``income.py``)."""
        print_section("IP-7c: a free tax on the day of a reward of unknown value")
        held = _run([*HELD, _reward()], [_free()])
        alone = _run([_reward()], [_free()])
        assert (_group(held, FREE_TAX_ID).rule, _lots(_group(held, FREE_TAX_ID))) == ("SAME_DAY_INCOME", {LOT_A: D("0.5"), LOT_B: D("1.5")})
        assert (_group(alone, FREE_TAX_ID).rule, _lots(_group(alone, FREE_TAX_ID))) == ("SAME_DAY_INCOME", {REWARD_ID: D("2")})
        print_success("✓ on the lots held, else on the reward's own lot")

    @BOTH_VIEWS
    def test_two_rewards_the_same_day_share_the_tax_by_their_units(self, view):
        """Nothing held: each reward opens its own lot. The tax is shared by the units each brought (4 and 12 → 0.50 and
        1.50), one operation per reward, their weights summing to the pool."""
        print_section(f"IP-7c: a free tax on the day of two rewards ({view.value})")
        second = FifoInputTransaction(id=11, broker_id=BROKER, asset_id=ASSET, date=REWARD_DAY, type="REWARD", quantity=D("12"), amount=D("0"), currency=None, cost_basis_override=D("2.5"), cost_basis_currency="EUR")
        result = _run([_reward(), second], [_free()], view)
        tax = _group(result, FREE_TAX_ID)
        assert (tax.rule, _lots(tax)) == ("SAME_DAY_INCOME", {REWARD_ID: D("0.5"), 11: D("1.5")})
        assert [operation.operation_transaction_id for operation in tax.operation_allocations] == [REWARD_ID, 11]
        assert sum(operation.weight for operation in tax.operation_allocations) == D("1")
        print_success("✓ by the units of each reward")

    def test_a_reward_that_covered_a_short_leaves_the_tax_orphan_with_its_income(self):
        print_section("IP-7c: a free tax on the day of a reward whose income is orphan")
        result = _run([_sell(SHORT_SELL_ID, "10", DAY_A), _reward()], [_reward_income(), _free()], shorting=True)
        assert _group(result, REWARD_ID).target_orphan == D("10"), "precondition: the income is orphan"
        tax = _group(result, FREE_TAX_ID)
        assert (tax.rule, tax.operation_allocations, tax.target_orphan) == ("SAME_DAY_INCOME", (), D("2"))
        assert "ASSET_COST_NO_ELIGIBLE_LOTS" in _issue_codes(result)
        print_success("✓ orphan with the income it taxes, as for a dividend")


class TestFreeChargeWithoutARewardDay:
    """What IP-7c leaves as it is: a TAX on a day with no income, a FEE on a reward's day, a reward of another broker."""

    @pytest.mark.parametrize(
        "trades,rule,lots",
        [
            pytest.param((), "OPEN_LOTS_FALLBACK", {LOT_A: D("0.5"), LOT_B: D("1.5")}, id="quiet-day"),
            pytest.param((_buy(BUY_ID, "50", REWARD_DAY),), "SAME_DAY_TRADES", {BUY_ID: D("2")}, id="a-buy-that-day"),
        ],
    )
    def test_a_tax_on_a_day_with_no_income_keeps_the_ladder(self, trades, rule, lots):
        print_section(f"IP-7c: a free tax on a day with no income ({rule})")
        result = _run([*HELD, *trades], [_free()])
        tax = _group(result, FREE_TAX_ID)
        assert (tax.rule, _lots(tax)) == (rule, lots)
        print_success("✓ the ladder, as before")

    def test_a_fee_on_a_reward_s_day_keeps_the_ladder(self):
        print_section("IP-7c: a free FEE on a reward's day, a BUY that day")
        result = _run([*HELD, _reward(), _buy(BUY_ID, "50", REWARD_DAY)], [_reward_income(), _free("FEE")])
        fee = _group(result, FREE_TAX_ID)
        assert (fee.rule, _lots(fee)) == ("SAME_DAY_TRADES", {BUY_ID: D("2")})
        print_success("✓ a fee follows the trades, as before")

    def test_a_reward_of_another_broker_is_not_this_broker_s_income(self):
        print_section("IP-7c: a free tax at a broker, the reward at another")
        result = _run([*HELD, _reward(broker=OTHER_BROKER)], [_reward_income(broker=OTHER_BROKER), _free()])
        assert _group(result, FREE_TAX_ID).rule == "OPEN_LOTS_FALLBACK"
        print_success("✓ the ladder, as before")

    def test_a_dividend_and_a_reward_the_same_day_keep_the_dividend_s_rule(self):
        print_section("IP-7c: a dividend and a reward the same day, lots held")
        dividend = EconomicEvent(transaction_id=30, broker_id=BROKER, asset_id=ASSET, date=REWARD_DAY, economic_type="DIVIDEND", native_amount=D("40"), native_currency="EUR", target_amount=D("40"), target_currency="EUR")
        result = _run([*HELD, _reward()], [dividend, _reward_income(), _free()])
        tax = _group(result, FREE_TAX_ID)
        assert (tax.rule, _lots(tax)) == ("SAME_DAY_INCOME", {LOT_A: D("0.5"), LOT_B: D("1.5")})
        print_success("✓ the income's lots")

    def test_a_dividend_and_a_reward_with_no_lot_held_go_on_the_reward_s_lot(self):
        """The dividend reaches no lot (nothing held the day before); the reward's income reaches the lot it opens, and the
        tax goes there rather than orphan."""
        print_section("IP-7c: a dividend and a reward the same day, nothing held")
        dividend = EconomicEvent(transaction_id=30, broker_id=BROKER, asset_id=ASSET, date=REWARD_DAY, economic_type="DIVIDEND", native_amount=D("40"), native_currency="EUR", target_amount=D("40"), target_currency="EUR")
        result = _run([_reward()], [dividend, _reward_income(), _free()])
        tax = _group(result, FREE_TAX_ID)
        assert (tax.rule, _lots(tax)) == ("SAME_DAY_INCOME", {REWARD_ID: D("2")})
        print_success("✓ on the reward's own lot")
