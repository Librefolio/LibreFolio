"""Guards a cash income paid after its broker's position closed, in the FIFO/LIFO lot engine.

The right to a dividend belongs to whoever holds the asset at the ex-date, which comes before the payment: a broker can
pay it after the last units were sold. Example: ex-date 10 March, everything sold on 20 March, paid on 5 April. The day
before the payment (4 April) no lot is held.

- A DIVIDEND or INTEREST with no lot held the day before goes to the lots the broker held at the end of the last day it
  held any, by quantity, as the day before does (rule ``ASSET_INCOME_LAST_HOLDINGS``), when that day is at most 90
  days before the payment. Further back it stays orphan, with ``ASSET_INCOME_NO_ELIGIBLE_LOTS``: more often a data error
  (a wrong asset) than a late payment.
- The charges that follow an income follow it there: a charge linked to it (``LINKED_INCOME``), and a free TAX of its
  day or of the day after (``SAME_DAY_INCOME``, ``PREVIOUS_DAY_INCOME``).
- Unchanged: an income with lots held the day before, a broker that never held the asset, a REWARD (its own lot).

Before, such an income was orphan, and its charges with it. Pure: ``run_fifo_lot_engine`` on hand-written inputs, no
DB, no FX.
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
    LotMatchingMethod,
    RewardAllocation,
)
from backend.test_scripts.test_utils import print_section, print_success

D = Decimal
ASSET = 7903
BROKER, OTHER_BROKER = 1, 2
LOT_A, LOT_B, LOT_C = 1, 2, 3
SELL_ID, LAST_SELL_ID, INCOME_ID, CHARGE_ID, REWARD_ID = 4, 5, 80, 90, 10
TRANSFER_OUT_ID, TRANSFER_IN_ID = 6, 7
DAY_A, DAY_B = date(2026, 1, 5), date(2026, 2, 5)
SOLD_ON = date(2026, 3, 20)
LAST_HELD = SOLD_ON - timedelta(days=1)
PAID_ON = date(2026, 4, 5)
FIFO, LIFO = LotMatchingMethod.FIFO, LotMatchingMethod.LIFO
OWN_LOT, MERGED = RewardAllocation.OWN_LOT, RewardAllocation.MERGED


def _buy(tx_id: int, quantity: str, on: date, *, broker: int = BROKER) -> FifoInputTransaction:
    return FifoInputTransaction(id=tx_id, broker_id=broker, asset_id=ASSET, date=on, type="BUY", quantity=D(quantity), amount=-D(quantity), currency="EUR")


def _sell(tx_id: int, quantity: str, on: date, *, broker: int = BROKER) -> FifoInputTransaction:
    return FifoInputTransaction(id=tx_id, broker_id=broker, asset_id=ASSET, date=on, type="SELL", quantity=-D(quantity), amount=D(quantity), currency="EUR")


def _transfer(quantity: str, out_on: date, in_on: date) -> list[FifoInputTransaction]:
    """``quantity`` units leave BROKER on ``out_on`` and reach OTHER_BROKER on ``in_on``."""
    common = {"asset_id": ASSET, "type": "TRANSFER", "amount": D("0"), "currency": None}
    return [
        FifoInputTransaction(id=TRANSFER_OUT_ID, broker_id=BROKER, date=out_on, quantity=-D(quantity), related_transaction_id=TRANSFER_IN_ID, **common),
        FifoInputTransaction(id=TRANSFER_IN_ID, broker_id=OTHER_BROKER, date=in_on, quantity=D(quantity), related_transaction_id=TRANSFER_OUT_ID, **common),
    ]


def _reward(quantity: str, on: date) -> FifoInputTransaction:
    """A REWARD as stored: units in, amount 0, its per-unit value (2.50 EUR) in cost_basis_*."""
    return FifoInputTransaction(id=REWARD_ID, broker_id=BROKER, asset_id=ASSET, date=on, type="REWARD", quantity=D(quantity), amount=D("0"), currency=None, cost_basis_override=D("2.5"), cost_basis_currency="EUR")


def _income(amount: str = "40", on: date = PAID_ON, *, economic_type: str = "DIVIDEND", tx_id: int = INCOME_ID, broker: int = BROKER) -> EconomicEvent:
    return EconomicEvent(
        transaction_id=tx_id,
        broker_id=broker,
        asset_id=ASSET,
        date=on,
        economic_type=economic_type,  # type: ignore[arg-type]
        native_amount=D(amount),
        native_currency="EUR",
        target_amount=D(amount),
        target_currency="EUR",
    )


def _charge(amount: str, on: date, *, economic_type: str = "TAX", linked: bool = False) -> EconomicEvent:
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
        parent_transaction_id=INCOME_ID if linked else None,
    )


#: Lot A 10 units, lot B 30 units, all 40 sold on 20 March: 19 March is the last day held.
SOLD_OUT = (_buy(LOT_A, "10", DAY_A), _buy(LOT_B, "30", DAY_B), _sell(LAST_SELL_ID, "40", SOLD_ON))


def _run(transactions, events, method: LotMatchingMethod = FIFO, view: RewardAllocation = OWN_LOT) -> FifoEngineResult:
    return run_fifo_lot_engine(list(transactions), {BROKER: False, OTHER_BROKER: False}, economic_events=list(events), target_currency="EUR", matching_method=method, reward_allocation=view)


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


def _accumulated(result: FifoEngineResult, field: str) -> dict[int, Decimal]:
    return {lot_id: getattr(accumulator, field) for lot_id, accumulator in result.economic_accumulators_by_lot.items() if getattr(accumulator, field) != D("0")}


# =============================================================================
# 1. The income goes to the lots of the last day held
# =============================================================================


class TestIncomeAfterTheLastSale:
    @pytest.mark.parametrize("view", [OWN_LOT, MERGED], ids=["own-lot", "merged"])
    @pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
    @pytest.mark.parametrize("economic_type", ["DIVIDEND", "INTEREST"])
    def test_the_income_goes_to_the_lots_held_at_the_end_of_the_last_day(self, economic_type, method, view):
        """RED. The plan's example: everything sold on 20 March, 40 € paid on 5 April. On 19 March the broker held lot A
        (10) and lot B (30): A 10 €, B 30 €, nothing orphan, no issue."""
        print_section(f"{economic_type} after the last sale ({method.value}, {view.value})")
        result = _run(SOLD_OUT, [_income(economic_type=economic_type)], method, view)

        group = _group(result, INCOME_ID)
        assert (group.rule, group.date, _lots(group)) == ("ASSET_INCOME_LAST_HOLDINGS", PAID_ON, {LOT_A: D("10"), LOT_B: D("30")})
        assert _accumulated(result, "gross_income") == {LOT_A: D("10"), LOT_B: D("30")}
        assert (result.asset_orphan_income, _issue_codes(result), result.analysis_status) == (D("0"), set(), "COMPLETE")
        print_success("lots of the last day held")

    @pytest.mark.parametrize(
        ("method", "expected"),
        [(FIFO, {LOT_B: D("30")}), (LIFO, {LOT_A: D("10"), LOT_B: D("20")})],
        ids=["fifo-only-b-left", "lifo-a-and-part-of-b-left"],
    )
    def test_the_last_day_s_lots_follow_the_method(self, method, expected):
        """RED. 10 sold on 15 March, the other 30 on 20 March, 30 € paid on 5 April. On 19 March FIFO had left 30 of
        lot B; LIFO 10 of lot A and 20 of lot B: the income splits as the lots held that day."""
        rows = [_buy(LOT_A, "10", DAY_A), _buy(LOT_B, "30", DAY_B), _sell(SELL_ID, "10", date(2026, 3, 15)), _sell(LAST_SELL_ID, "30", SOLD_ON)]

        result = _run(rows, [_income("30")], method)

        assert (_group(result, INCOME_ID).rule, _accumulated(result, "gross_income")) == ("ASSET_INCOME_LAST_HOLDINGS", expected)

    def test_units_in_transit_count_for_the_broker_they_left(self):
        """RED. The 40 units leave on 20 March and reach the other broker on 25 March. The paying broker held them, in
        transit, to the end of 24 March: the income goes to lots A and B, as it would have during the transit."""
        rows = [_buy(LOT_A, "10", DAY_A), _buy(LOT_B, "30", DAY_B), *_transfer("40", SOLD_ON, date(2026, 3, 25))]

        result = _run(rows, [_income()])

        assert (_group(result, INCOME_ID).rule, _accumulated(result, "gross_income")) == ("ASSET_INCOME_LAST_HOLDINGS", {LOT_A: D("10"), LOT_B: D("30")})

    @pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
    def test_a_lot_opened_on_the_payment_day_takes_nothing(self, method):
        """RED. Everything sold on 20 March, lot C bought again on 5 April, the day of the payment: C was not held the
        day before, so the income goes to the lots of 19 March, not to C."""
        result = _run([*SOLD_OUT, _buy(LOT_C, "50", PAID_ON)], [_income()], method)

        assert _accumulated(result, "gross_income") == {LOT_A: D("10"), LOT_B: D("30")}


# =============================================================================
# 2. The 90-day limit
# =============================================================================


class TestNinetyDays:
    def test_ninety_days_after_the_last_day_held_is_still_in(self):
        """RED. Paid exactly 90 days after 19 March: the lots of 19 March."""
        result = _run(SOLD_OUT, [_income(on=LAST_HELD + timedelta(days=90))])

        assert (_group(result, INCOME_ID).rule, _accumulated(result, "gross_income")) == ("ASSET_INCOME_LAST_HOLDINGS", {LOT_A: D("10"), LOT_B: D("30")})
        assert result.asset_orphan_income == D("0")

    def test_ninety_one_days_after_the_last_day_held_stays_orphan(self):
        """GUARD. Paid 91 days after 19 March: orphan with the warning, as before."""
        paid_on = LAST_HELD + timedelta(days=91)
        result = _run(SOLD_OUT, [_income(on=paid_on)])

        group = _group(result, INCOME_ID)
        assert (group.rule, group.operation_allocations, group.target_orphan) == ("ASSET_INCOME_HOLDINGS", (), D("40"))
        assert (result.asset_orphan_income, "ASSET_INCOME_NO_ELIGIBLE_LOTS" in _issue_codes(result), result.analysis_status) == (D("40"), True, "DEGRADED")


# =============================================================================
# 3. The charges follow the income
# =============================================================================


class TestChargesFollowTheIncome:
    @pytest.mark.parametrize(
        ("economic_type", "field"),
        [("TAX", "allocated_taxes"), ("FEE", "allocated_fees")],
    )
    @pytest.mark.parametrize("charge_on", [PAID_ON, PAID_ON + timedelta(days=3)], ids=["same-day", "days-later"])
    def test_a_charge_linked_to_the_income_follows_it(self, economic_type, field, charge_on):
        """RED. A 4 € charge linked to the dividend goes where the dividend goes: A 1 €, B 3 €. Before, both were
        orphan (``ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS``)."""
        result = _run(SOLD_OUT, [_income(), _charge("4", charge_on, economic_type=economic_type, linked=True)])

        group = _group(result, CHARGE_ID)
        assert (group.rule, _lots(group)) == ("LINKED_INCOME", {LOT_A: D("1"), LOT_B: D("3")})
        assert _accumulated(result, field) == {LOT_A: D("1"), LOT_B: D("3")}
        assert (result.asset_orphan_fees, result.asset_orphan_taxes, _issue_codes(result)) == (D("0"), D("0"), set())

    @pytest.mark.parametrize(
        ("tax_on", "rule"),
        [(PAID_ON, "SAME_DAY_INCOME"), (PAID_ON + timedelta(days=1), "PREVIOUS_DAY_INCOME")],
        ids=["same-day", "day-after"],
    )
    def test_a_free_tax_of_the_income_s_day_follows_it(self, tax_on, rule):
        """RED. A 4 € TAX not linked to anything, on the dividend's day or the day after, taxes that dividend: it goes
        with it, A 1 €, B 3 €. Before, the dividend was orphan and the TAX with it."""
        result = _run(SOLD_OUT, [_income(), _charge("4", tax_on)])

        group = _group(result, CHARGE_ID)
        assert (group.rule, _lots(group)) == (rule, {LOT_A: D("1"), LOT_B: D("3")})
        assert (result.asset_orphan_taxes, _issue_codes(result)) == (D("0"), set())


# =============================================================================
# 4. Guards: what does not change
# =============================================================================


class TestUnchanged:
    def test_an_income_with_lots_held_the_day_before_keeps_them(self):
        """GUARD. Lot C bought on 1 April after the sale: on 4 April C is held, so the income goes to C alone, under
        ``ASSET_INCOME_HOLDINGS``, never to the lots of 19 March."""
        result = _run([*SOLD_OUT, _buy(LOT_C, "50", date(2026, 4, 1))], [_income()])

        assert (_group(result, INCOME_ID).rule, _accumulated(result, "gross_income")) == ("ASSET_INCOME_HOLDINGS", {LOT_C: D("40")})

    def test_a_broker_that_never_held_the_asset_stays_orphan(self):
        """GUARD. The lots sat at the other broker; the income is paid by this one, which never held the asset: orphan,
        with the warning."""
        rows = [_buy(LOT_A, "10", DAY_A, broker=OTHER_BROKER), _sell(LAST_SELL_ID, "10", SOLD_ON, broker=OTHER_BROKER)]

        result = _run(rows, [_income()])

        assert (result.asset_orphan_income, "ASSET_INCOME_NO_ELIGIBLE_LOTS" in _issue_codes(result)) == (D("40"), True)

    def test_a_reward_after_the_last_sale_opens_its_own_lot(self):
        """GUARD. A REWARD with no lot held the day before is income on the lot it opens itself (an airdrop), never on
        the lots of the last day held."""
        result = _run([*SOLD_OUT, _reward("4", PAID_ON)], [_income("10", economic_type="REWARD", tx_id=REWARD_ID)])

        assert (_group(result, REWARD_ID).rule, _accumulated(result, "gross_income")) == ("REWARD_OWN_LOT", {REWARD_ID: D("10")})

    def test_a_lot_bought_and_sold_within_one_day_is_not_the_last_day_held(self):
        """GUARD of the rule. Lot C bought and sold on 1 April, after the sale of 20 March: it is held at no day's end,
        so the last day held stays 19 March and the income goes to lots A and B."""
        rows = [*SOLD_OUT, _buy(LOT_C, "50", date(2026, 4, 1)), _sell(SELL_ID, "50", date(2026, 4, 1))]

        result = _run(rows, [_income()])

        assert (_group(result, INCOME_ID).rule, _accumulated(result, "gross_income")) == ("ASSET_INCOME_LAST_HOLDINGS", {LOT_A: D("10"), LOT_B: D("30")})

    @pytest.mark.parametrize("economic_type", ["FEE", "TAX"])
    def test_a_free_charge_with_no_income_after_the_last_sale_stays_orphan(self, economic_type):
        """GUARD. A FEE, or a TAX with no income on its day or the day before, on 5 April after the sale: the ladder's
        holdings of the day before find nothing, as before (``OPEN_LOTS_FALLBACK``). Only an income reaches back."""
        result = _run(SOLD_OUT, [_charge("4", PAID_ON, economic_type=economic_type)])

        group = _group(result, CHARGE_ID)
        assert (group.rule, group.operation_allocations, group.target_orphan) == ("OPEN_LOTS_FALLBACK", (), D("4"))
        assert "ASSET_COST_NO_ELIGIBLE_LOTS" in _issue_codes(result)
