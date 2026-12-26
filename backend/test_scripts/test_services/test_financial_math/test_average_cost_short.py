"""The average cost carries a short position: units sold without holding them, to be bought back later.

Module under test: ``backend/app/services/financial_math/average_cost.py``.

The rule, in one line: a reduction takes the held units first, at average cost, and the units beyond them open (or
extend) a short whose basis is what the movement hands over; an acquisition buys an open short back first, and only the
units left become a held position.

- A pool with a short has a negative quantity and a negative cost: 10 sold short at 50 are −10 units and −500. The
  cost per unit stays 0 while nothing is held.
- ``cost_report_change`` / ``cost_asset_change`` speak of the held units only. What a step did to a short is in
  ``short_opened`` and ``short_covered`` (None when it did nothing), and ``moved_cost_report`` is all the
  cost a movement brought in (positive) or took out (negative), the units bought back or sold short included.
- What a movement hands over: a sale its proceeds; an adjustment out nothing, a known zero; a transfer out the cost its
  other leg receives.
- A basis nobody knows (a transfer without the other leg, or whose other leg has no cost basis; a sale with no rate)
  makes the pool incomplete until the short is closed.

Every movement is built from a transaction-shaped row through ``cost_movement_from_transaction``, as the engine
builds it, so what a sale brought in reaches the fold as it does in the app. Each test compares quantities and costs
before it reads the short's own fields.

Pure: no database, no server, no network; ``convert_bulk`` is a double (see ``test_average_cost.py``). All figures
are invented and divide exactly.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from backend.app.services.financial_math import average_cost
from backend.app.services.financial_math.average_cost import AverageCost, CostEffect, CostMovement, CostPosition, CostStep, MissingConversion, cost_movement_from_transaction, movement_unit_costs
from backend.app.services.platform.data_quality_thresholds import QUANTITY_DUST_THRESHOLD
from backend.test_scripts.test_services.test_financial_math.test_average_cost import D1, D2, D3, D4, D5, ForbiddenFx, compute_one, install_fx, transaction

D = Decimal
ZERO = D("0")


@pytest.fixture
def no_fx(monkeypatch) -> ForbiddenFx:
    """Histories where nothing needs converting: any call to the FX service is recorded and fails."""
    probe = ForbiddenFx()
    monkeypatch.setattr(average_cost, "convert_bulk", probe)
    return probe


# =============================================================================
# Builders: rows as the ledger holds them, turned into movements by the product
# =============================================================================


def _movement(asset_currency: str = "EUR", *, split_linked: bool = False, paired_tx: SimpleNamespace | None = None, **row) -> CostMovement:
    movement = cost_movement_from_transaction(transaction(**row), asset_currency=asset_currency, split_linked=split_linked, paired_tx=paired_tx)
    assert movement is not None
    return movement


def bought(tx_id: int, day: date, quantity: str, paid: str, currency: str = "EUR", *, asset_currency: str = "EUR") -> CostMovement:
    """A BUY of ``quantity`` units for ``paid`` in all."""
    return _movement(asset_currency, tx_id=tx_id, tx_type="BUY", day=day, quantity=quantity, amount=f"-{paid}", currency=currency)


def sold(tx_id: int, day: date, quantity: str, received: str, currency: str = "EUR", *, asset_currency: str = "EUR") -> CostMovement:
    """A SELL of ``quantity`` units (given positive) for ``received`` in all."""
    return _movement(asset_currency, tx_id=tx_id, tx_type="SELL", day=day, quantity=f"-{quantity}", amount=received, currency=currency)


def moved(tx_id: int, tx_type: str, day: date, quantity: str, unit_cost: str | None = None) -> CostMovement:
    """A row without cash: units in (at ``unit_cost`` each, or of unknown cost) or, with a negative quantity, out."""
    return _movement(tx_id=tx_id, tx_type=tx_type, day=day, quantity=quantity, amount="0", currency=None, cbo=unit_cost, cbo_currency=None if unit_cost is None else "EUR")


def sent(tx_id: int, day: date, quantity: str, unit_cost: str | None, currency: str = "EUR", *, asset_currency: str = "EUR") -> CostMovement:
    """A TRANSFER out of ``quantity`` units (given positive) whose other leg receives them at ``unit_cost`` each, or at no
    known cost."""
    receiver = transaction(tx_id=tx_id + 100, tx_type="TRANSFER", day=day, quantity=quantity, amount="0", currency=None, cbo=unit_cost, cbo_currency=None if unit_cost is None else currency)
    return _movement(asset_currency, paired_tx=receiver, tx_id=tx_id, tx_type="TRANSFER", day=day, quantity=f"-{quantity}", amount="0", currency=None)


def sent_at_an_unknown_cost(tx_id: int, day: date, quantity: str, *, other_leg: bool) -> CostMovement:
    """A TRANSFER out of ``quantity`` units: with an ``other_leg`` that has no cost basis, or with none at all."""
    return sent(tx_id, day, quantity, None) if other_leg else moved(tx_id, "TRANSFER", day, f"-{quantity}")


def split_row(tx_id: int, day: date, quantity: str) -> CostMovement:
    """The row a split adds: the signed units that bring the position to its new quantity."""
    return _movement(split_linked=True, tx_id=tx_id, tx_type="ADJUSTMENT", day=day, quantity=quantity, amount="0", currency=None)


async def fold(*movements: CostMovement, asset_currency: str = "EUR") -> AverageCost:
    return await compute_one(CostPosition(key="short", asset_currency=asset_currency, movements=movements), report_currency="EUR")


def pool(step: CostStep | AverageCost) -> tuple[Decimal, Decimal, Decimal | None]:
    return step.quantity, step.cost_report, step.cost_asset


def held_change(step: CostStep) -> tuple[Decimal, Decimal | None]:
    return step.cost_report_change, step.cost_asset_change


def opened(step: CostStep) -> tuple[Decimal, Decimal | None, Decimal | None] | None:
    """What the step sold short: units, proceeds in the report currency, proceeds in the asset's."""
    short = step.short_opened
    return None if short is None else (short.quantity, short.proceeds_report, short.proceeds_asset)


def covered(step: CostStep) -> tuple[Decimal, Decimal, Decimal | None, bool] | None:
    """What the step bought back: units, basis released, cost paid for them, whether both are wholly known."""
    short = step.short_covered
    return None if short is None else (short.quantity, short.proceeds_report, short.cost_report, short.complete)


# =============================================================================
# A short from its sale to its buy-back
# =============================================================================


class TestShortAndBuyBack:
    @pytest.mark.asyncio
    async def test_a_sale_of_units_not_held_opens_a_short_at_its_proceeds(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"))

        (sale,) = result.steps
        assert pool(sale) == (D("-10"), D("-500"), D("-500"))
        assert (sale.effect, held_change(sale)) == (CostEffect.REDUCE, (ZERO, ZERO)), "no held unit left"
        assert (sale.report_complete, sale.asset_complete) == (True, True)
        assert (opened(sale), covered(sale)) == ((D("10"), D("500"), D("500")), None)
        assert no_fx.calls == []

    @pytest.mark.asyncio
    async def test_a_short_has_no_cost_per_unit(self, no_fx):
        """The sale price is not a cost to write on a row: with nothing held the cost per unit is 0, as in an empty pool."""
        result = await fold(sold(1, D1, "10", "500"))

        assert result.quantity == D("-10")
        assert (result.unit_cost_report, result.unit_cost_asset) == (ZERO, ZERO)

    @pytest.mark.asyncio
    async def test_buying_back_all_the_units_closes_the_short_and_leaves_nothing(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"), bought(2, D2, "10", "450"))

        buy_back = result.steps[1]
        assert pool(buy_back) == (ZERO, ZERO, ZERO)
        assert (buy_back.effect, held_change(buy_back)) == (CostEffect.ADD, (ZERO, ZERO)), "no unit became held"
        assert (buy_back.report_complete, buy_back.asset_complete) == (True, True)
        assert (covered(buy_back), opened(buy_back)) == ((D("10"), D("500"), D("450"), True), None)
        assert buy_back.moved_cost_report == D("450")

    @pytest.mark.asyncio
    async def test_a_purchase_after_a_closed_short_holds_only_its_own_units(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"), bought(2, D2, "10", "450"), bought(3, D3, "5", "300"))

        assert pool(result) == (D("5"), D("300"), D("300"))
        assert result.unit_cost_report == D("60")
        assert held_change(result.steps[2]) == (D("300"), D("300"))

    @pytest.mark.asyncio
    async def test_the_same_purchase_without_a_short_before_it(self, no_fx):
        """The control of the test above: the same 5 units for 300."""
        result = await fold(bought(3, D3, "5", "300"))

        assert pool(result) == (D("5"), D("300"), D("300"))

    @pytest.mark.asyncio
    async def test_a_partial_buy_back_releases_its_share_of_the_basis(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"), bought(2, D2, "4", "180"), bought(3, D3, "6", "360"))

        first, second = result.steps[1:]
        assert [pool(first), pool(second)] == [(D("-6"), D("-300"), D("-300")), (ZERO, ZERO, ZERO)]
        assert (held_change(first), held_change(second)) == ((ZERO, ZERO), (ZERO, ZERO))
        assert (covered(first), covered(second)) == ((D("4"), D("200"), D("180"), True), (D("6"), D("300"), D("360"), True))

    @pytest.mark.asyncio
    async def test_two_short_sales_at_different_prices_share_an_average_basis(self, no_fx):
        """10 at 50 and 10 at 60: −20 units and −1100. Half of them bought back release 550, whichever sale they came from."""
        result = await fold(sold(1, D1, "10", "500"), sold(2, D2, "10", "600"), bought(3, D3, "10", "450"))

        assert [pool(step) for step in result.steps] == [
            (D("-10"), D("-500"), D("-500")),
            (D("-20"), D("-1100"), D("-1100")),
            (D("-10"), D("-550"), D("-550")),
        ]
        assert opened(result.steps[1]) == (D("10"), D("600"), D("600"))
        assert covered(result.steps[2]) == (D("10"), D("550"), D("450"), True)

    @pytest.mark.asyncio
    async def test_a_purchase_on_the_day_of_the_sale_comes_first_so_nothing_is_short(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"), bought(2, D1, "10", "450"))

        assert [(step.movement.movement_id, step.quantity, step.cost_report) for step in result.steps] == [(2, D("10"), D("450")), (1, ZERO, ZERO)]
        assert held_change(result.steps[1]) == (D("-450"), D("-450"))


# =============================================================================
# One movement across zero
# =============================================================================


class TestCrossingZero:
    @pytest.mark.asyncio
    async def test_a_sale_larger_than_the_position_empties_it_then_opens_a_short(self, no_fx):
        """10 held at 40, 15 sold at 50: the 10 leave with their 400, the 5 beyond are short at 250."""
        result = await fold(bought(1, D1, "10", "400"), sold(2, D2, "15", "750"))

        sale = result.steps[1]
        assert pool(sale) == (D("-5"), D("-250"), D("-250"))
        assert (sale.effect, held_change(sale)) == (CostEffect.REDUCE, (D("-400"), D("-400")))
        assert (opened(sale), covered(sale)) == ((D("5"), D("250"), D("250")), None)

    @pytest.mark.asyncio
    async def test_a_purchase_larger_than_the_short_closes_it_then_holds_the_rest(self, no_fx):
        """10 short at 50, 15 bought at 60: 600 of the 900 buy the short back, 300 are the cost of the 5 held."""
        result = await fold(sold(1, D1, "10", "500"), bought(2, D2, "15", "900"))

        purchase = result.steps[1]
        assert pool(purchase) == (D("5"), D("300"), D("300"))
        assert (purchase.effect, held_change(purchase)) == (CostEffect.ADD, (D("300"), D("300")))
        assert result.unit_cost_report == D("60")
        assert (covered(purchase), opened(purchase)) == ((D("10"), D("500"), D("600"), True), None)
        assert purchase.moved_cost_report == D("900")

    @pytest.mark.asyncio
    async def test_the_unit_cost_of_a_purchase_is_the_price_paid_whatever_part_buys_back(self, no_fx):
        """All the cost over all the units: 60, not the 300 of the held part over 15 units. A pure buy-back costs its own 45."""
        crossing = await fold(sold(1, D1, "10", "500"), bought(2, D2, "15", "900"))
        closing = await fold(sold(1, D1, "10", "500"), bought(2, D2, "10", "450"))

        assert [cost.report for cost in movement_unit_costs(crossing.steps)] == [ZERO, D("60")]
        assert [cost.report for cost in movement_unit_costs(closing.steps)] == [ZERO, D("45")]


# =============================================================================
# A split with a short open
# =============================================================================


class TestSplitOfAShort:
    @pytest.mark.asyncio
    async def test_a_split_rescales_the_units_owed_and_keeps_the_basis(self, no_fx):
        """10 short for 500, split 2:1: 20 short, still for 500; bought back at 20 they cost 400."""
        result = await fold(sold(1, D1, "10", "500"), split_row(2, D2, "-10"), bought(3, D3, "20", "400"))

        rescaled, buy_back = result.steps[1:]
        assert (rescaled.effect, pool(rescaled)) == (CostEffect.SPLIT_RESCALE, (D("-20"), D("-500"), D("-500")))
        assert held_change(rescaled) == (ZERO, ZERO)
        assert pool(buy_back) == (ZERO, ZERO, ZERO)
        assert (opened(rescaled), covered(rescaled)) == (None, None), "a split neither sells short nor buys back"
        assert covered(buy_back) == (D("20"), D("500"), D("400"), True)

    @pytest.mark.asyncio
    async def test_a_reverse_split_halves_the_units_owed_and_keeps_the_basis(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"), split_row(2, D2, "5"))

        assert pool(result) == (D("-5"), D("-500"), D("-500"))


# =============================================================================
# An asset in another currency
# =============================================================================


class TestShortInAnotherCurrency:
    @pytest.mark.asyncio
    async def test_the_basis_is_converted_at_the_sale_and_the_cost_at_the_buy_back(self, monkeypatch):
        """500 USD at 0.9 are a basis of 450 EUR; 450 USD at 0.8 cost 360 EUR: 90 EUR of gain, 50 USD in the asset currency."""
        fx = install_fx(monkeypatch, {("USD", "EUR"): {D1: "0.9", D2: "0.8"}})

        result = await fold(sold(1, D1, "10", "500", "USD", asset_currency="USD"), bought(2, D2, "10", "450", "USD", asset_currency="USD"), asset_currency="USD")

        sale, buy_back = result.steps
        assert [pool(sale), pool(buy_back)] == [(D("-10"), D("-450"), D("-500")), (ZERO, ZERO, ZERO)]
        assert opened(sale) == (D("10"), D("450"), D("500"))
        assert covered(buy_back) == (D("10"), D("450"), D("360"), True)
        assert len(fx.calls) == 1, "one batch for every conversion"
        assert fx.requests == {("USD", D("500"), "EUR", D1), ("USD", D("450"), "EUR", D2)}

    @pytest.mark.asyncio
    async def test_proceeds_in_the_report_currency_give_the_asset_basis_at_the_sales_rate(self, monkeypatch):
        """A USD asset sold short for 500 EUR, at 1.25 USD a euro: 625 USD."""
        fx = install_fx(monkeypatch, {("EUR", "USD"): {D1: "1.25"}})

        result = await fold(sold(1, D1, "10", "500", "EUR", asset_currency="USD"), asset_currency="USD")

        assert pool(result) == (D("-10"), D("-500"), D("-625"))
        assert opened(result.steps[0]) == (D("10"), D("500"), D("625"))
        assert fx.requests == {("EUR", D("1"), "USD", D1)}, "the proceeds are already in euro: only the asset leg needs a rate"

    @pytest.mark.asyncio
    async def test_a_sale_across_zero_converts_the_proceeds_of_the_short_units(self, monkeypatch):
        """10 held at 40 USD (400 USD at 0.9 = 360 EUR), 15 sold at 50 USD: 5 short for 250 USD, at 0.8 = 200 EUR."""
        fx = install_fx(monkeypatch, {("USD", "EUR"): {D1: "0.9", D2: "0.8"}})

        result = await fold(bought(1, D1, "10", "400", "USD", asset_currency="USD"), sold(2, D2, "15", "750", "USD", asset_currency="USD"), asset_currency="USD")

        sale = result.steps[1]
        assert pool(sale) == (D("-5"), D("-200"), D("-250"))
        assert held_change(sale) == (D("-360"), D("-400"))
        assert opened(sale) == (D("5"), D("200"), D("250"))
        assert len(fx.calls) == 1, "one batch for every conversion"

    @pytest.mark.asyncio
    async def test_a_converted_short_sale_shows_no_conversion_and_no_cost_per_unit(self, monkeypatch):
        """The provenance of a rate is of acquisitions only: a sale's would read as a cost paid, and per unit as a negative one."""
        install_fx(monkeypatch, {("USD", "EUR"): {D1: "0.9", D2: "0.8"}})

        result = await fold(sold(1, D1, "10", "500", "USD", asset_currency="USD"), bought(2, D2, "10", "450", "USD", asset_currency="USD"), asset_currency="USD")

        sale, buy_back = result.steps
        assert sale.cost_report == D("-450"), "precondition: the sale was converted"
        assert sale.conversion is None
        assert buy_back.conversion.original_amount == D("450"), "a buy-back is an acquisition: it keeps its own"
        assert [(cost.report, cost.original) for cost in movement_unit_costs(result.steps)] == [(ZERO, None), (D("36"), D("45"))]

    @pytest.mark.asyncio
    async def test_a_converted_sale_across_zero_costs_the_average_of_the_held_units(self, monkeypatch):
        install_fx(monkeypatch, {("USD", "EUR"): {D1: "0.9", D2: "0.8"}})

        result = await fold(bought(1, D1, "10", "400", "USD", asset_currency="USD"), sold(2, D2, "15", "750", "USD", asset_currency="USD"), asset_currency="USD")

        assert result.steps[1].conversion is None
        cost = movement_unit_costs(result.steps)[1]
        assert (cost.report, cost.original) == (D("36"), None)

    @pytest.mark.asyncio
    async def test_a_short_sale_without_a_rate_leaves_the_report_basis_unknown_until_it_is_closed(self, monkeypatch):
        """No USD rate on the day of the sale: the pair and the date are reported, the gain of the buy-back is not known, and
        a purchase after it costs exactly what was paid."""
        install_fx(monkeypatch, {("USD", "EUR"): {D2: "0.8", D3: "0.8"}})

        result = await fold(
            sold(1, D1, "10", "500", "USD", asset_currency="USD"),
            bought(2, D2, "10", "450", "USD", asset_currency="USD"),
            bought(3, D3, "5", "300", "USD", asset_currency="USD"),
            asset_currency="USD",
        )

        sale, buy_back, purchase = result.steps
        assert (sale.quantity, sale.report_complete) == (D("-10"), False)
        assert result.missing == (MissingConversion(pair="USD/EUR", dates=(D1,), leg="report"),)
        assert (buy_back.quantity, buy_back.cost_report, buy_back.report_complete) == (ZERO, ZERO, True), "a closed short leaves a complete pool"
        assert (pool(purchase), purchase.report_complete) == ((D("5"), D("240"), D("300")), True)
        assert (sale.short_opened.quantity, sale.short_opened.proceeds_report) == (D("10"), None)
        short_covered = buy_back.short_covered
        assert (short_covered.quantity, short_covered.cost_report, short_covered.complete) == (D("10"), D("360"), False)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("units", ["5", "10", "10.00001"], ids=["part-of-the-position", "the-whole-position", "a-rounding-beyond-it"])
    async def test_a_sale_that_opens_no_short_asks_for_no_conversion(self, monkeypatch, units):
        """Only the purchase is converted: an ordinary sale abroad can never make a missing rate appear."""
        fx = install_fx(monkeypatch, {("USD", "EUR"): {D1: "0.9"}})

        result = await fold(bought(1, D1, "10", "400", "USD", asset_currency="USD"), sold(2, D2, units, "500", "USD", asset_currency="USD"), asset_currency="USD")

        assert fx.requests == {("USD", D("400"), "EUR", D1)}
        assert result.missing == ()
        assert result.report_complete is True


# =============================================================================
# A rounding is not a short
# =============================================================================


class TestAveragePrice:
    """What a row shows as its average price: what the units were bought at or, sold short, sold at. Always above zero."""

    @pytest.mark.asyncio
    async def test_of_a_short_it_is_the_average_sale_price(self, no_fx):
        """10 at 48 and 5 at 60: 780 over 15 units. Buying some back does not move it."""
        result = await fold(sold(1, D1, "10", "480"), sold(2, D2, "5", "300"), bought(3, D3, "5", "100"))

        assert [step.quantity for step in result.steps] == [D("-10"), D("-15"), D("-10")]
        assert [step.average_price_report for step in result.steps] == [D("48"), D("52"), D("52")]
        assert [step.average_price_asset for step in result.steps] == [D("48"), D("52"), D("52")]

    @pytest.mark.asyncio
    async def test_across_zero_it_is_that_of_the_units_left_open(self, no_fx):
        """4 bought at 40, 10 sold at 50, 11 bought at 45: 40 paid, then 50 received for the 6 short, then 45 paid for 5."""
        result = await fold(bought(1, D1, "4", "160"), sold(2, D2, "10", "500"), bought(3, D3, "11", "495"))

        assert [step.quantity for step in result.steps] == [D("4"), D("-6"), D("5")]
        assert [step.average_price_report for step in result.steps] == [D("40"), D("50"), D("45")]

    @pytest.mark.asyncio
    async def test_of_owned_units_it_is_their_cost_per_unit(self, no_fx):
        (step,) = (await fold(bought(1, D1, "10", "800"))).steps

        assert (step.average_price_report, step.average_price_asset) == (step.unit_cost_report, step.unit_cost_asset) == (D("80"), D("80"))

    @pytest.mark.asyncio
    async def test_with_nothing_open_it_is_zero(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"), bought(2, D2, "10", "450"))

        assert result.steps[-1].quantity == ZERO
        assert (result.steps[-1].average_price_report, result.steps[-1].average_price_asset) == (ZERO, ZERO)

    @pytest.mark.asyncio
    async def test_in_the_assets_currency_at_the_sales_rate(self, monkeypatch):
        """500 USD at 0.9: 45 EUR and 50 USD a unit."""
        install_fx(monkeypatch, {("USD", "EUR"): {D1: "0.9"}})

        (sale,) = (await fold(sold(1, D1, "10", "500", "USD", asset_currency="USD"), asset_currency="USD")).steps

        assert (sale.average_price_report, sale.average_price_asset) == (D("45"), D("50"))
        assert replace(sale, cost_asset=None).average_price_asset is None, "a pool without the asset's leg"


class TestDustIsNotAShort:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("beyond", [QUANTITY_DUST_THRESHOLD, QUANTITY_DUST_THRESHOLD / 2], ids=["at-the-threshold", "below-it"])
    async def test_a_sale_a_rounding_beyond_the_position_closes_it(self, no_fx, beyond):
        result = await fold(bought(1, D1, "10", "400"), sold(2, D2, str(D("10") + beyond), "500"))

        assert pool(result) == (ZERO, ZERO, ZERO)
        assert held_change(result.steps[1]) == (D("-400"), D("-400"))
        assert (result.report_complete, result.asset_complete) == (True, True)

    @pytest.mark.asyncio
    async def test_a_sale_a_rounding_beyond_the_position_says_no_short_was_opened(self, no_fx):
        result = await fold(bought(1, D1, "10", "400"), sold(2, D2, "10.00001", "500"))

        assert opened(result.steps[1]) is None

    @pytest.mark.asyncio
    async def test_a_sale_of_a_rounding_with_nothing_held_opens_nothing(self, no_fx):
        result = await fold(sold(1, D1, "0.00001", "1"))

        assert pool(result) == (ZERO, ZERO, ZERO)

    @pytest.mark.asyncio
    async def test_just_above_the_threshold_the_units_beyond_are_short(self, no_fx):
        result = await fold(bought(1, D1, "10", "400"), sold(2, D2, "10.00002", "500"))

        assert result.quantity == D("-0.00002")
        assert opened(result.steps[1])[0] == D("0.00002")

    @pytest.mark.asyncio
    async def test_a_sale_of_a_rounding_does_not_close_an_open_short(self, no_fx):
        """The 10 units owed are still owed: whether the rounding joins them or is dropped is not pinned."""
        result = await fold(sold(1, D1, "10", "500"), sold(2, D2, "0.000005", "0"))

        assert abs(result.quantity + D("10")) <= QUANTITY_DUST_THRESHOLD
        assert result.cost_report == D("-500")


class TestMovedCost:
    """One figure for what a movement moved in all: the held units' cost and the short's part together."""

    @pytest.mark.asyncio
    async def test_it_includes_the_basis_of_the_units_not_held(self, no_fx):
        """4 held at 40, 10 sent at 50: 160 of cost and 300 of basis go out. A short opened from nothing moves its
        basis alone."""
        across = await fold(bought(1, D1, "4", "160"), sent(2, D2, "10", "50"))
        from_nothing = await fold(sold(1, D1, "10", "500"))

        assert across.steps[1].moved_cost_report == D("-460")
        assert from_nothing.steps[0].moved_cost_report == D("-500")

    @pytest.mark.asyncio
    async def test_an_unknown_basis_adds_nothing_to_the_held_units_cost(self, no_fx):
        result = await fold(bought(1, D1, "4", "160"), moved(2, "TRANSFER", D2, "-10"))

        assert (result.steps[1].moved_cost_report, result.steps[1].report_complete) == (D("-160"), False)

    @pytest.mark.asyncio
    async def test_it_adds_up_to_the_pools_change_and_the_result_realized(self, no_fx):
        """−460 out, 450 in for 10 units of which 6 buy back 300: the 4 held cost 180, and 300 − 270 = 30 were gained."""
        result = await fold(bought(1, D1, "4", "160"), sent(2, D2, "10", "50"), bought(3, D3, "10", "450"))

        gained = result.steps[2].short_covered.proceeds_report - result.steps[2].short_covered.cost_report
        assert [step.moved_cost_report for step in result.steps] == [D("160"), D("-460"), D("450")]
        assert gained == D("30")
        assert result.cost_report == D("180") == sum(step.moved_cost_report for step in result.steps) + gained


# =============================================================================
# Units that leave without a sale: the basis is what they hand over
# =============================================================================


class TestShortOpenedByAnAdjustment:
    @pytest.mark.asyncio
    async def test_its_basis_is_zero_and_known(self, no_fx):
        result = await fold(moved(1, "ADJUSTMENT", D1, "-10"), bought(2, D2, "10", "450"), bought(3, D3, "5", "300"))

        out, buy_back, purchase = result.steps
        assert [pool(step) for step in result.steps] == [(D("-10"), ZERO, ZERO), (ZERO, ZERO, ZERO), (D("5"), D("300"), D("300"))]
        assert [(step.report_complete, step.asset_complete) for step in result.steps] == [(True, True)] * 3
        assert opened(out) == (D("10"), ZERO, ZERO)
        assert covered(buy_back) == (D("10"), ZERO, D("450"), True), "the whole price of the buy-back is a loss"
        assert held_change(purchase) == (D("300"), D("300"))

    @pytest.mark.asyncio
    async def test_the_held_units_leave_first_at_their_cost(self, no_fx):
        """4 held at 40, 10 out: 160 leave with the 4, the other 6 are owed at nothing."""
        result = await fold(bought(1, D1, "4", "160"), moved(2, "ADJUSTMENT", D2, "-10"))

        out = result.steps[1]
        assert (out.effect, pool(out), held_change(out)) == (CostEffect.REDUCE, (D("-6"), ZERO, ZERO), (D("-160"), D("-160")))
        assert (opened(out), out.report_complete) == ((D("6"), ZERO, ZERO), True)

    @pytest.mark.asyncio
    async def test_it_dilutes_the_basis_of_an_open_short(self, no_fx):
        """10 sold for 500 and 10 more out for nothing: 20 units owed at 500 in all, 5 of them release 125."""
        result = await fold(sold(1, D1, "10", "500"), moved(2, "ADJUSTMENT", D2, "-10"), bought(3, D3, "5", "225"))

        assert [pool(step)[:2] for step in result.steps] == [(D("-10"), D("-500")), (D("-20"), D("-500")), (D("-15"), D("-375"))]
        assert covered(result.steps[2]) == (D("5"), D("125"), D("225"), True)


class TestShortOpenedByATransfer:
    @pytest.mark.asyncio
    async def test_its_basis_is_the_cost_the_other_leg_receives(self, no_fx):
        result = await fold(sent(1, D1, "10", "50"), bought(2, D2, "10", "450"))

        out, buy_back = result.steps
        assert [pool(step) for step in result.steps] == [(D("-10"), D("-500"), D("-500")), (ZERO, ZERO, ZERO)]
        assert (out.effect, held_change(out)) == (CostEffect.REDUCE, (ZERO, ZERO))
        assert (out.report_complete, out.asset_complete) == (True, True)
        assert opened(out) == (D("10"), D("500"), D("500"))
        assert covered(buy_back) == (D("10"), D("500"), D("450"), True)

    @pytest.mark.asyncio
    async def test_the_held_units_leave_first_at_their_cost(self, no_fx):
        """4 held at 40, 10 sent at 50: 160 leave with the 4, the other 6 are owed at 300."""
        result = await fold(bought(1, D1, "4", "160"), sent(2, D2, "10", "50"))

        out = result.steps[1]
        assert (pool(out), held_change(out)) == ((D("-6"), D("-300"), D("-300")), (D("-160"), D("-160")))
        assert (opened(out), out.report_complete) == ((D("6"), D("300"), D("300")), True)

    @pytest.mark.asyncio
    async def test_a_cost_in_another_currency_is_converted_at_the_departure(self, monkeypatch):
        fx = install_fx(monkeypatch, {("USD", "EUR"): {D1: "0.9"}})

        result = await fold(sent(1, D1, "10", "50", "USD", asset_currency="USD"), asset_currency="USD")

        assert pool(result) == (D("-10"), D("-450"), D("-500"))
        assert fx.requests == {("USD", D("500"), "EUR", D1)}

    @pytest.mark.asyncio
    async def test_units_held_leave_without_asking_for_a_conversion(self, monkeypatch):
        """The other leg's cost is read only for units not held: a transfer of held ones can never make a missing rate appear."""
        fx = install_fx(monkeypatch, {("USD", "EUR"): {D1: "0.9"}})

        result = await fold(bought(1, D1, "10", "400", "USD", asset_currency="USD"), sent(2, D2, "10", "50", "USD", asset_currency="USD"), asset_currency="USD")

        assert fx.requests == {("USD", D("400"), "EUR", D1)}
        assert (pool(result), result.missing) == ((ZERO, ZERO, ZERO), ())


class TestShortOfUnknownBasis:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("other_leg", [False, True], ids=["no-other-leg", "other-leg-without-a-cost"])
    async def test_units_out_beyond_the_position_owe_units_at_an_unknown_basis(self, no_fx, other_leg):
        result = await fold(bought(1, D1, "10", "400"), sent_at_an_unknown_cost(2, D2, "15", other_leg=other_leg))

        out = result.steps[1]
        assert (out.quantity, out.report_complete, out.asset_complete) == (D("-5"), False, False)
        assert (out.effect, held_change(out)) == (CostEffect.REDUCE, (D("-400"), D("-400")))
        assert opened(out) == (D("5"), None, None)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("other_leg", [False, True], ids=["no-other-leg", "other-leg-without-a-cost"])
    async def test_its_buy_back_is_incomplete_and_the_next_purchase_is_right(self, no_fx, other_leg):
        result = await fold(sent_at_an_unknown_cost(1, D1, "10", other_leg=other_leg), bought(2, D2, "10", "450"), bought(3, D3, "5", "300"))

        out, buy_back, purchase = result.steps
        assert [step.quantity for step in result.steps] == [D("-10"), ZERO, D("5")]
        assert [step.report_complete for step in result.steps] == [False, True, True], "closed, the pool is complete again"
        assert (pool(buy_back), pool(purchase)) == ((ZERO, ZERO, ZERO), (D("5"), D("300"), D("300")))
        assert opened(out) == (D("10"), None, None)
        short_covered = buy_back.short_covered
        assert (short_covered.quantity, short_covered.cost_report, short_covered.complete) == (D("10"), D("450"), False)

    @pytest.mark.asyncio
    async def test_a_purchase_across_zero_holds_the_rest_at_a_known_cost(self, no_fx):
        result = await fold(moved(1, "TRANSFER", D1, "-10"), bought(2, D2, "15", "900"))

        assert (pool(result), result.report_complete, result.asset_complete) == ((D("5"), D("300"), D("300")), True, True)
        assert result.steps[1].short_covered.complete is False

    @pytest.mark.asyncio
    async def test_a_short_known_only_in_part_stays_incomplete_while_open(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"), moved(2, "TRANSFER", D2, "-10"), bought(3, D3, "5", "225"))

        assert [(step.quantity, step.report_complete) for step in result.steps] == [(D("-10"), True), (D("-20"), False), (D("-15"), False)]
        assert result.steps[2].short_covered.complete is False


# =============================================================================
# Any acquisition buys back first
# =============================================================================


class TestEveryAcquisitionBuysBackFirst:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("tx_type", ["TRANSFER", "ADJUSTMENT", "REWARD"])
    async def test_units_in_at_a_known_cost_close_the_short(self, no_fx, tx_type):
        """15 units in at 60 each over a short of 10: as a purchase of 15 for 900."""
        result = await fold(sold(1, D1, "10", "500"), moved(2, tx_type, D2, "15", "60"))

        assert pool(result) == (D("5"), D("300"), D("300"))
        units_in = result.steps[1]
        assert (units_in.effect, held_change(units_in)) == (CostEffect.ADD, (D("300"), D("300")))
        assert covered(units_in) == (D("10"), D("500"), D("600"), True)
        assert units_in.moved_cost_report == D("900")

    @pytest.mark.asyncio
    async def test_a_free_reward_closes_the_short_at_no_cost(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"), moved(2, "REWARD", D2, "10", "0"))

        reward = result.steps[1]
        assert (reward.effect, pool(reward), held_change(reward)) == (CostEffect.ADD_ZERO_COST, (ZERO, ZERO, ZERO), (ZERO, ZERO))
        assert covered(reward) == (D("10"), D("500"), ZERO, True)

    @pytest.mark.asyncio
    async def test_units_of_unknown_cost_close_the_short_and_only_the_rest_is_held(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"), moved(2, "TRANSFER", D2, "15"))

        units_in = result.steps[1]
        assert (units_in.effect, pool(units_in)) == (CostEffect.ADD_UNKNOWN_COST, (D("5"), ZERO, ZERO))
        assert (units_in.report_complete, units_in.asset_complete) == (False, False), "the 5 held have no known cost"
        assert result.unknown_cost_movement_ids == (2,)
        assert covered(units_in) == (D("10"), D("500"), None, False)

    @pytest.mark.asyncio
    async def test_units_of_unknown_cost_that_close_the_short_exactly_leave_a_complete_pool(self, no_fx):
        result = await fold(sold(1, D1, "10", "500"), moved(2, "TRANSFER", D2, "10"), bought(3, D3, "5", "300"))

        assert [(step.quantity, step.report_complete) for step in result.steps] == [(D("-10"), True), (ZERO, True), (D("5"), True)]
        assert pool(result) == (D("5"), D("300"), D("300"))
        assert covered(result.steps[1]) == (D("10"), D("500"), None, False)

    @pytest.mark.asyncio
    async def test_a_buy_back_without_a_rate_has_an_unknown_cost(self, monkeypatch):
        install_fx(monkeypatch, {})

        result = await fold(sold(1, D1, "10", "500"), bought(2, D2, "10", "450", "GBP"))

        buy_back = result.steps[1]
        assert (buy_back.effect, pool(buy_back), buy_back.report_complete) == (CostEffect.ADD_MISSING_FX, (ZERO, ZERO, ZERO), True)
        assert result.missing == (MissingConversion(pair="GBP/EUR", dates=(D2,), leg="report"),)
        assert covered(buy_back) == (D("10"), D("500"), None, False)


# =============================================================================
# Without a short nothing changes
# =============================================================================


class TestHistoryWithoutAShort:
    @pytest.mark.asyncio
    async def test_no_step_speaks_of_a_short_and_the_moved_cost_is_the_held_one(self, no_fx):
        """Purchase, sale of a part, free units, split, sale of all the rest."""
        result = await fold(
            bought(1, D1, "10", "1000"),
            sold(2, D2, "4", "600"),
            moved(3, "ADJUSTMENT", D3, "6", "0"),
            split_row(4, D4, "12"),
            sold(5, D5, "24", "700"),
        )

        assert [pool(step) for step in result.steps] == [
            (D("10"), D("1000"), D("1000")),
            (D("6"), D("600"), D("600")),
            (D("12"), D("600"), D("600")),
            (D("24"), D("600"), D("600")),
            (ZERO, ZERO, ZERO),
        ]
        assert [step.cost_report_change for step in result.steps] == [D("1000"), D("-400"), ZERO, ZERO, D("-600")]
        assert [(opened(step), covered(step)) for step in result.steps] == [(None, None)] * 5
        assert [step.moved_cost_report for step in result.steps] == [step.cost_report_change for step in result.steps]

    def test_the_effects_have_no_new_name(self):
        """The preview and the API show these names: a short sale is a reduction, a buy-back an addition."""
        assert {effect.value for effect in CostEffect} == {"add", "add_zero_cost", "add_unknown_cost", "add_missing_fx", "reduce", "split_rescale"}
