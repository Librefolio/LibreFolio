"""The realized gain of a short sale: nothing at the sale, the whole of it at the buy-back.

Under test: ``DailyStateBuilder`` (``backend/app/services/financial_math/portfolio/daily_state.py``) reading the average
cost of a position sold beyond what it holds.

- ``realized_sales``: a sale that only opens a short realizes nothing; a sale across zero realizes the held units with
  their part of the proceeds; a buy-back realizes, on its own day, the basis it releases against what it paid, and says
  so with ``buy_back=True``.
- The two cash pools of the broker (``end_state.capital_pool`` K, ``end_state.returns_pool`` R): the proceeds of units
  sold short are money to give back, so they go to K; at the buy-back that cash leaves K and the gain, or the loss, goes
  to R by the rule every result follows (a loss larger than R comes out of K). The pools follow the cash, not the basis:
  a short no cash came from (a transfer's, an adjustment's) is paid out of R first, and its gain never enters R.
- Units that leave without a sale: an ADJUSTMENT out hands over nothing, so its short has a basis of zero; a TRANSFER out
  hands over the cost its other leg receives, so the costs of the two brokers add up to zero. Without that cost the basis
  is unknown, and the buy-back tells no gain.
- ``compute_acquisition_funding``: the part of a purchase that buys back a short acquires nothing, so it has no funding,
  whatever the basis of the short.

The book (invented figures, one asset, all in EUR, one broker and a second one for the transfers): DEPOSIT 1000 on 01-01, a sale on 01-02, a purchase on
01-03. The two pools always add up to the cash, so once a short is closed they end where they ended before this rule:
those tests are controls, and the ones that discriminate stop on a day the short is still open.

Pure: no database, no server, no network.
"""

from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from backend.app.db.models import TransactionType
from backend.app.services.financial_math.portfolio.daily_state import DailyStateBuilder
from backend.app.services.financial_math.portfolio.models import ClassifiedTransaction, PortfolioCalculationResult, RealizedSale
from backend.app.services.financial_math.portfolio.period import period_realized_sales
from backend.app.services.financial_math.price_marks import build_asset_price_series
from backend.test_scripts.test_services._engine_average_costs import engine_average_costs
from backend.test_scripts.test_services._engine_native_cash import engine_native_cash

D = Decimal
ZERO = D("0")

BROKER = 10
OTHER_BROKER = 20
ASSET = 100

DAY_1 = date(2025, 1, 1)
DAY_2 = date(2025, 1, 2)
DAY_3 = date(2025, 1, 3)
DAY_4 = date(2025, 1, 4)


# =============================================================================
# HELPERS — the shape of test_daily_state_dust_threshold.py's
# =============================================================================


def _tx(id: int, type: str, dt: date, amount: str = "0", quantity: str = "0", unit_cost: str | None = None, broker: int = BROKER) -> MagicMock:
    tx = MagicMock()
    tx.id = id
    tx.broker_id = broker
    tx.type = TransactionType(type)
    tx.date = dt
    tx.amount = D(amount)
    tx.currency = "EUR"
    tx.quantity = D(quantity)
    tx.asset_id = ASSET if tx.quantity else None
    tx.related_transaction_id = None
    tx.cost_basis_override = None if unit_cost is None else D(unit_cost)
    tx.cost_basis_currency = None if unit_cost is None else "EUR"
    return tx


def _deposit() -> MagicMock:
    return _tx(1, "DEPOSIT", DAY_1, "1000")


def _buy(id: int, dt: date, quantity: str, paid: str) -> MagicMock:
    return _tx(id, "BUY", dt, f"-{paid}", quantity)


def _sell(id: int, dt: date, quantity: str, received: str) -> MagicMock:
    """A SELL of ``quantity`` units, given positive."""
    return _tx(id, "SELL", dt, received, f"-{quantity}")


def _pair(quantity: str, unit_cost: str | None) -> tuple[MagicMock, MagicMock]:
    """The two legs of a TRANSFER on DAY_2, ids 12 and 13: ``quantity`` units from BROKER to OTHER_BROKER, received at
    ``unit_cost`` each or at no known cost."""
    out = _tx(12, "TRANSFER", DAY_2, quantity=f"-{quantity}")
    received = _tx(13, "TRANSFER", DAY_2, quantity=quantity, unit_cost=unit_cost, broker=OTHER_BROKER)
    out.related_transaction_id, received.related_transaction_id = received.id, out.id
    return out, received


def _both_legs(quantity: str, unit_cost: str | None, *, sender_share: str = "1") -> list[ClassifiedTransaction]:
    """The pair with both brokers in the view."""
    out, received = _pair(quantity, unit_cost)
    return [
        ClassifiedTransaction(tx=out, classification="linked_internal", share=D(sender_share), paired_tx=received),
        ClassifiedTransaction(tx=received, classification="linked_internal", share=D("1"), paired_tx=out),
    ]


def _sent_out_of_the_view(quantity: str, unit_cost: str | None) -> ClassifiedTransaction:
    """The leg going out alone: its broker is in the view, the receiving one is not."""
    out, received = _pair(quantity, unit_cost)
    return ClassifiedTransaction(tx=out, classification="linked_external_outflow", share=D("1"), paired_tx=received)


def _replay(*txs: MagicMock | ClassifiedTransaction, share: str = "1", date_to: date = DAY_4, split_ids: frozenset[int] = frozenset(), **flags) -> PortfolioCalculationResult:
    """One replay of the deposit and ``txs``, fed as PortfolioCalculationEngine feeds it; the marks come from the trades.
    A bare row is an ordinary one at ``share``; a leg of a transfer comes already classified. ``split_ids`` are the rows a
    split added."""
    classified = [tx if isinstance(tx, ClassifiedTransaction) else ClassifiedTransaction(tx=tx, classification="normal", share=D(share), paired_tx=None) for tx in (_deposit(), *txs)]
    rows = [ctxn.tx for ctxn in classified]
    marks = build_asset_price_series(
        price_rows=[],
        transactions=[tx for tx in rows if tx.asset_id is not None],
        split_linked_tx_ids=set(split_ids),
        asset_currency="EUR",
        quote_base_quantity=1,
    )
    return DailyStateBuilder(
        classified_txs=classified,
        in_transit_intervals=[],
        external_cash_flows=[(DAY_1, BROKER, D("1000") * D(share), "EUR")],
        price_map={},
        quote_base_map={},
        fx_rate_map={},
        asset_classifications={},
        asset_types={ASSET: "STOCK"},
        asset_currencies={ASSET: "EUR"},
        average_costs=engine_average_costs(classified, asset_currencies={ASSET: "EUR"}, target_currency="EUR", fx_rate_map={}, split_linked_tx_ids=split_ids, date_to=date_to),
        native_cash=engine_native_cash(classified, target_currency="EUR", fx_rate_map={}, date_to=date_to),
        target_currency="EUR",
        date_from=DAY_1,
        date_to=date_to,
        mark_series={ASSET: marks} if marks.has_observations else {},
        split_linked_tx_ids=set(split_ids),
        **flags,
    ).build()


def _sale(row: RealizedSale) -> tuple[int | None, date, Decimal, Decimal | None, Decimal, bool]:
    return row.transaction_id, row.date, row.quantity, row.proceeds, row.cost, row.cost_complete


def _sales(result: PortfolioCalculationResult) -> list[tuple]:
    return [_sale(row) for row in result.realized_sales]


def _buy_backs(result: PortfolioCalculationResult) -> list[bool]:
    return [row.buy_back for row in result.realized_sales]


def _gain(result: PortfolioCalculationResult, after: date, until: date) -> Decimal:
    """The realized gain of the period ``(after, until]``, as the summary adds it up."""
    return sum((row.proceeds - row.cost for row in period_realized_sales(result.realized_sales, after, until)), ZERO)


def _pools(result: PortfolioCalculationResult) -> tuple[Decimal, Decimal]:
    """The broker's capital and returns pools at the end of the replay."""
    return result.end_state.capital_pool.get(BROKER, ZERO), result.end_state.returns_pool.get(BROKER, ZERO)


def _position(result: PortfolioCalculationResult, broker: int = BROKER) -> tuple[Decimal, Decimal]:
    """The units and the cost the average cost ends with at ``broker``."""
    return result.end_state.wac_pool_qty[(ASSET, broker)], result.end_state.wac_pool_cost[(ASSET, broker)]


def _cost_moved(result: PortfolioCalculationResult) -> list[tuple[int, int, Decimal | None]]:
    """Each transfer between two brokers of the view: sender, receiver, cost it carried."""
    return [(move.sender_broker_id, move.receiver_broker_id, move.cost_moved) for move in result.internal_asset_transfers]


def _funding(result: PortfolioCalculationResult, day: date) -> Decimal:
    """What the day's acquisitions drew from the cash, new capital and reinvested together; 0 when there was none."""
    funding = next(state.acquisition_funding for state in result.daily_states if state.date == day)
    return ZERO if funding is None else funding.from_new_capital + funding.from_reinvested


# =============================================================================
# The realized gain
# =============================================================================


class TestRealizedAtTheBuyBack:
    def test_a_short_sale_realizes_nothing(self):
        result = _replay(_sell(2, DAY_2, "10", "500"), date_to=DAY_2)

        assert _sales(result) == []
        assert _position(result) == (D("-10"), D("-500"))

    def test_the_buy_back_realizes_what_was_received_less_what_was_paid(self):
        """Sold at 50, bought back at 45: 0 on the day of the sale, +50 on the day of the buy-back."""
        result = _replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_3, "10", "450"))

        assert _sales(result) == [(3, DAY_3, D("10"), D("500"), D("450"), True)]
        assert (_gain(result, DAY_1, DAY_2), _gain(result, DAY_2, DAY_3)) == (ZERO, D("50"))
        assert _position(result) == (ZERO, ZERO)
        assert _buy_backs(result) == [True]

    def test_a_buy_back_at_a_higher_price_realizes_a_loss(self):
        result = _replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_3, "10", "550"))

        assert _sales(result) == [(3, DAY_3, D("10"), D("500"), D("550"), True)]
        assert _gain(result, DAY_1, DAY_4) == D("-50")

    def test_a_partial_buy_back_realizes_its_units_only(self):
        result = _replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_3, "4", "180"))

        assert _sales(result) == [(3, DAY_3, D("4"), D("200"), D("180"), True)]
        assert _position(result) == (D("-6"), D("-300"))

    def test_a_purchase_after_a_closed_short_realizes_nothing(self):
        result = _replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_3, "10", "450"), _buy(4, DAY_4, "5", "300"))

        assert [row.transaction_id for row in result.realized_sales] == [3]
        assert _position(result) == (D("5"), D("300"))

    def test_the_owners_share_scales_the_short_and_its_gain(self):
        """Half a broker: 5 units short for 250, bought back for 225, +25."""
        result = _replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_3, "10", "450"), share="0.5")

        assert _sales(result) == [(3, DAY_3, D("5"), D("250"), D("225"), True)]
        assert _buy_backs(result) == [True]


class TestRealizedAcrossZero:
    def test_a_sale_across_zero_realizes_the_held_units_with_their_part_of_the_proceeds(self):
        """10 held at 40, 15 sold at 50: 500 less 400 for the 10; the 250 of the other 5 are the basis of a short."""
        result = _replay(_buy(2, DAY_1, "10", "400"), _sell(3, DAY_2, "15", "750"))

        assert _sales(result) == [(3, DAY_2, D("10"), D("500"), D("400"), True)]
        assert _position(result) == (D("-5"), D("-250"))
        assert _buy_backs(result) == [False]

    def test_a_sale_across_zero_and_its_buy_back_realize_each_its_own_part(self):
        result = _replay(_buy(2, DAY_1, "10", "400"), _sell(3, DAY_2, "15", "750"), _buy(4, DAY_3, "5", "225"))

        assert _sales(result) == [(3, DAY_2, D("10"), D("500"), D("400"), True), (4, DAY_3, D("5"), D("250"), D("225"), True)]
        assert (_gain(result, DAY_1, DAY_2), _gain(result, DAY_2, DAY_3)) == (D("100"), D("25"))
        assert _buy_backs(result) == [False, True]

    def test_a_purchase_across_zero_realizes_the_units_bought_back(self):
        """10 short at 50, 15 bought at 60: 500 less 600 for the 10; the other 5 are held at 300."""
        result = _replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_3, "15", "900"))

        assert _sales(result) == [(3, DAY_3, D("10"), D("500"), D("600"), True)]
        assert _position(result) == (D("5"), D("300"))
        assert _buy_backs(result) == [True]


class TestUnknownBasis:
    def test_the_gain_of_a_short_nobody_knows_the_basis_of_stays_out(self):
        """10 units left by a transfer without its other leg, nothing held: their buy-back is recorded, with an incomplete cost."""
        result = _replay(_tx(2, "TRANSFER", DAY_2, quantity="-10"), _buy(3, DAY_3, "10", "450"), _buy(4, DAY_4, "5", "300"))

        assert _position(result) == (D("5"), D("300"))
        buy_backs = [row for row in result.realized_sales if row.transaction_id == 3]
        assert [(row.quantity, row.cost, row.cost_complete, row.buy_back) for row in buy_backs] == [(D("10"), D("450"), False, True)]
        assert _gain(result, DAY_2, DAY_4) == ZERO


class TestUnitsOutWithoutASale:
    """An ADJUSTMENT out has no value: the held units it takes are a loss of their cost, the ones beyond them realize nothing."""

    def test_an_adjustment_out_with_nothing_held_realizes_nothing(self):
        result = _replay(_tx(2, "ADJUSTMENT", DAY_2, quantity="-10"))

        assert _sales(result) == []

    def test_an_adjustment_out_across_zero_loses_the_held_units_only(self):
        """4 held at 40, 10 out: the 4 leave with their 160."""
        result = _replay(_buy(2, DAY_1, "4", "160"), _tx(3, "ADJUSTMENT", DAY_2, quantity="-10"))

        assert _sales(result) == [(3, DAY_2, D("4"), ZERO, D("160"), True)]
        assert _position(result) == (D("-6"), ZERO)
        assert _buy_backs(result) == [False]

    def test_buying_back_what_an_adjustment_took_realizes_its_whole_price_as_a_loss(self):
        """Nothing came in for the 10 units, 450 are paid for them: −450, out of the capital since there is no return."""
        result = _replay(_tx(2, "ADJUSTMENT", DAY_2, quantity="-10"), _buy(3, DAY_3, "10", "450"), compute_acquisition_funding=True)

        assert _sales(result) == [(3, DAY_3, D("10"), ZERO, D("450"), True)]
        assert _buy_backs(result) == [True]
        assert _gain(result, DAY_1, DAY_4) == D("-450")
        assert _pools(result) == (D("550"), ZERO)
        assert _funding(result, DAY_3) == ZERO


class TestTransferOfUnitsNotHeld:
    """A broker sends units it does not hold: it owes them at the cost the other broker receives them at."""

    def test_the_costs_of_the_two_brokers_add_up_to_zero(self):
        result = _replay(*_both_legs("10", "50"))

        assert (_position(result), _position(result, OTHER_BROKER)) == ((D("-10"), D("-500")), (D("10"), D("500")))
        assert _sales(result) == []
        assert _cost_moved(result) == [(BROKER, OTHER_BROKER, D("500"))]

    def test_the_buy_back_realizes_the_cost_handed_over_less_the_price_paid(self):
        result = _replay(*_both_legs("10", "50"), _buy(14, DAY_3, "10", "450"), compute_acquisition_funding=True)

        assert _sales(result) == [(14, DAY_3, D("10"), D("500"), D("450"), True)]
        assert _buy_backs(result) == [True]
        assert _gain(result, DAY_1, DAY_4) == D("50")
        assert (_position(result), _position(result, OTHER_BROKER)) == ((ZERO, ZERO), (D("10"), D("500")))
        assert _funding(result, DAY_3) == ZERO

    def test_the_other_leg_counts_also_when_its_broker_is_out_of_the_view(self):
        result = _replay(_sent_out_of_the_view("10", "50"), _buy(14, DAY_3, "10", "450"))

        assert _sales(result) == [(14, DAY_3, D("10"), D("500"), D("450"), True)]
        assert _position(_replay(_sent_out_of_the_view("10", "50"), date_to=DAY_2)) == (D("-10"), D("-500"))

    def test_the_basis_is_at_the_senders_share(self):
        result = _replay(*_both_legs("10", "50", sender_share="0.5"))

        assert (_position(result), _position(result, OTHER_BROKER)) == ((D("-5"), D("-250")), (D("10"), D("500")))

    def test_units_held_in_part_carry_their_cost_and_the_rest_the_other_legs(self):
        """4 held at 40, 10 sent at 50: 160 for the 4 and 300 for the 6 owed."""
        result = _replay(_buy(2, DAY_1, "4", "160"), *_both_legs("10", "50"))

        assert _position(result) == (D("-6"), D("-300"))
        assert _sales(result) == []
        assert _cost_moved(result) == [(BROKER, OTHER_BROKER, D("460"))]

    def test_a_transfer_out_of_the_view_carries_the_same_cost(self):
        """The same units towards a broker out of the view: 400 of capital go out, 10 at the 40 last paid, and 460 of cost."""
        result = _replay(_buy(2, DAY_1, "4", "160"), _sent_out_of_the_view("10", "50"))

        assert [(move.transaction_id, move.capital, move.cost) for move in result.market_value_transfers] == [(12, D("-400"), D("-460"))]

    def test_a_transfer_out_of_the_view_with_no_price_is_worth_its_basis(self):
        """Nothing held and never priced: the capital that goes out is the cost handed over, as for units held."""
        result = _replay(_sent_out_of_the_view("10", "50"))

        assert [(move.transaction_id, move.capital, move.cost) for move in result.market_value_transfers] == [(12, D("-500"), D("-500"))]
        assert result.end_state.cumulative_ecf == D("500")

    def test_without_the_other_legs_cost_the_basis_is_unknown(self):
        result = _replay(*_both_legs("10", None), _buy(14, DAY_3, "10", "450"))

        assert _cost_moved(result) == [(BROKER, OTHER_BROKER, None)]
        assert [(row.transaction_id, row.quantity, row.cost_complete, row.buy_back) for row in result.realized_sales] == [(14, D("10"), False, True)]
        assert _gain(result, DAY_1, DAY_4) == ZERO
        assert _pools(result) == (D("550"), ZERO)


class TestRealizedWithoutAShort:
    def test_a_purchase_and_a_sale_of_one_day_are_an_ordinary_sale(self):
        """The sale is recorded first: the purchase still comes before it, so nothing is short."""
        result = _replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_2, "10", "450"))

        assert _sales(result) == [(2, DAY_2, D("10"), D("500"), D("450"), True)]
        assert _position(result) == (ZERO, ZERO)

    def test_an_ordinary_sale_is_not_a_buy_back(self):
        result = _replay(_buy(2, DAY_1, "10", "400"), _sell(3, DAY_2, "4", "200"))

        assert _sales(result) == [(3, DAY_2, D("4"), D("200"), D("160"), True)]
        assert _buy_backs(result) == [False]

    def test_a_realized_sale_is_not_a_buy_back_unless_it_says_so(self):
        row = RealizedSale(transaction_id=None, asset_id=ASSET, broker_id=BROKER, date=DAY_1, quantity=D("1"), proceeds=D("1"), cost=D("1"), cost_complete=True)

        assert row.buy_back is False


# =============================================================================
# The capital and returns pools
# =============================================================================


class TestCashPools:
    def test_the_proceeds_of_a_short_are_not_returns(self):
        """The 500 received are to be given back for the units: capital 1500, returns 0."""
        assert _pools(_replay(_sell(2, DAY_2, "10", "500"), date_to=DAY_2)) == (D("1500"), ZERO)

    def test_a_sale_across_zero_returns_only_the_gain_of_the_held_units(self):
        """1000 − 400 of purchase = 600 of capital; + 400 of cost back + 250 of the short = 1250; the gain is 100."""
        assert _pools(_replay(_buy(2, DAY_1, "10", "400"), _sell(3, DAY_2, "15", "750"), date_to=DAY_2)) == (D("1250"), D("100"))

    def test_a_partial_buy_back_gives_back_its_part_of_the_basis(self):
        """1500 − 200 of basis = 1300 of capital, and 200 − 180 = 20 of gain."""
        assert _pools(_replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_3, "4", "180"))) == (D("1300"), D("20"))

    @pytest.mark.parametrize(
        ("units", "paid", "capital", "returns"),
        [
            pytest.param("10", "450", "1000", "50", id="a-gain-goes-to-the-returns"),
            pytest.param("10", "550", "950", "0", id="a-loss-beyond-the-returns-comes-out-of-the-capital"),
            pytest.param("15", "900", "600", "0", id="across-zero-the-units-held-are-paid-as-any-purchase"),
        ],
    )
    def test_the_pools_once_the_short_is_closed(self, units, paid, capital, returns):
        """A control: closed, the pools add up to the same cash as before this rule."""
        assert _pools(_replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_3, units, paid))) == (D(capital), D(returns))


class TestCashPoolsOfAShortWithoutCash:
    """Units owed because of a transfer or an adjustment: no cash came in, so nothing waits in the capital to be given back."""

    @pytest.mark.parametrize("unit_cost", ["50", "120", "200"])
    def test_the_basis_of_a_transfer_never_moves_the_pools(self, unit_cost):
        """Whatever the 10 units were handed over at, 450 of the 1000 are spent: 550 left. The gain is realized all the same."""
        result = _replay(*_both_legs("10", unit_cost), _buy(14, DAY_3, "10", "450"))

        assert _gain(result, DAY_1, DAY_4) == D(unit_cost) * 10 - D("450")
        assert _pools(result) == (D("550"), ZERO)
        assert result.end_state.cumulative_cash == D("550")

    @pytest.mark.parametrize("opening", ["transfer", "adjustment"])
    def test_its_buy_back_is_paid_out_of_the_returns_first(self, opening):
        """A gain of 100 already made: the 450 take it whole, and the other 350 come out of the 1000 of capital."""
        out = _sent_out_of_the_view("10", "50") if opening == "transfer" else _tx(12, "ADJUSTMENT", DAY_2, quantity="-10")
        earned = (_buy(2, DAY_1, "10", "400"), _sell(3, DAY_1, "10", "500"))
        assert _pools(_replay(*earned, out, date_to=DAY_2)) == (D("1000"), D("100")), "precondition: the units going out moved no pool"

        assert _pools(_replay(*earned, out, _buy(14, DAY_3, "10", "450"))) == (D("650"), ZERO)

    @pytest.mark.parametrize(
        ("until", "capital", "cash"),
        [
            pytest.param(DAY_2, "1500", "1500", id="open"),
            pytest.param(DAY_3, "1050", "1050", id="half-bought-back"),
            pytest.param(DAY_4, "600", "600", id="closed"),
        ],
    )
    def test_a_short_sold_in_part_gives_back_its_cash_in_proportion(self, until, capital, cash):
        """10 sold for 500 and 10 more sent at 80: 20 owed, 500 in cash. Each 10 bought back for 450 give back 250 of it, and
        the 200 missing come out of the capital: given back whole at the first, the 500 would leave a return of 50."""
        result = _replay(_sell(2, DAY_1, "10", "500"), _sent_out_of_the_view("10", "80"), _buy(14, DAY_3, "10", "450"), _buy(15, DAY_4, "10", "450"), date_to=until)

        assert _pools(result) == (D(capital), ZERO)
        assert result.end_state.cumulative_cash == D(cash)

    def test_each_buy_back_of_a_short_sold_in_part_realizes_against_the_whole_basis(self):
        """500 + 800 of basis over 20 units: 650 every 10."""
        result = _replay(_sell(2, DAY_1, "10", "500"), _sent_out_of_the_view("10", "80"), _buy(14, DAY_3, "10", "450"), _buy(15, DAY_4, "10", "450"))

        assert _sales(result) == [(14, DAY_3, D("10"), D("650"), D("450"), True), (15, DAY_4, D("10"), D("650"), D("450"), True)]

    def test_in_kind_it_moves_nothing(self):
        """No cash at the opening, none at the closing: the 450 are a loss of the position, and the 100 already gained stay
        returns."""
        earned = (_buy(2, DAY_1, "10", "400"), _sell(3, DAY_1, "10", "500"))
        in_kind = (_tx(4, "ADJUSTMENT", DAY_2, quantity="-10"), _tx(5, "ADJUSTMENT", DAY_3, quantity="10", unit_cost="45"))

        without_returns, with_returns = _replay(*in_kind), _replay(*earned, *in_kind)

        assert _sales(without_returns) == [(5, DAY_3, D("10"), ZERO, D("450"), True)]
        assert _pools(without_returns) == (D("1000"), ZERO)
        assert _pools(with_returns) == (D("1000"), D("100"))
        assert (without_returns.end_state.cumulative_cash, with_returns.end_state.cumulative_cash) == (D("1000"), D("1100"))


class TestCashPoolsAcrossASplit:
    def test_a_split_of_an_open_short_leaves_its_cash_and_spreads_it_on_the_new_units(self):
        """10 sold for 500, then two for one: 20 owed. 10 bought back for 225 are half of them, so 250 of the cash leaves the
        capital and 25 are a gain; counted on the units first sold, the 10 would close the whole short."""
        rows = (_sell(2, DAY_2, "10", "500"), _tx(3, "ADJUSTMENT", DAY_3, quantity="-10"), _buy(4, DAY_4, "10", "225"))
        split = _replay(*rows, split_ids=frozenset({3}), date_to=DAY_3)
        assert (_position(split), _pools(split)) == ((D("-20"), D("-500")), (D("1500"), ZERO))

        result = _replay(*rows, split_ids=frozenset({3}))

        assert _sales(result) == [(4, DAY_4, D("10"), D("250"), D("225"), True)]
        assert _position(result) == (D("-10"), D("-250"))
        assert _pools(result) == (D("1250"), D("25"))
        assert result.end_state.cumulative_cash == D("1275")


class TestCashPoolsOfABuyBackInKind:
    """Units that come in without cash and close the short: the pools still add up to the cash, which did not move."""

    @pytest.mark.parametrize("tx_type", ["REWARD", "ADJUSTMENT"])
    def test_at_a_known_cost_only_the_gain_moves_to_the_returns(self, tx_type):
        """500 received, 10 units in at 45: of the 1500 of cash, 50 are a gain and 1450 stay capital."""
        result = _replay(_sell(2, DAY_2, "10", "500"), _tx(3, tx_type, DAY_3, quantity="10", unit_cost="45"))

        assert _sales(result) == [(3, DAY_3, D("10"), D("500"), D("450"), True)]
        assert _buy_backs(result) == [True]
        assert _pools(result) == (D("1450"), D("50"))
        assert result.end_state.cumulative_cash == D("1500")

    def test_at_an_unknown_cost_nothing_moves(self):
        """How much was gained is not known, so no part of the proceeds becomes a return."""
        result = _replay(_sell(2, DAY_2, "10", "500"), _tx(3, "ADJUSTMENT", DAY_3, quantity="10"))

        assert [(row.transaction_id, row.quantity, row.cost_complete, row.buy_back) for row in result.realized_sales] == [(3, D("10"), False, True)]
        assert _gain(result, DAY_1, DAY_4) == ZERO
        assert _pools(result) == (D("1500"), ZERO)


# =============================================================================
# The funding of acquisitions
# =============================================================================


class TestAcquisitionFunding:
    def test_a_buy_back_is_no_acquisition(self):
        result = _replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_3, "10", "450"), compute_acquisition_funding=True)

        assert _funding(result, DAY_3) == ZERO

    def test_a_purchase_across_zero_funds_only_the_units_held(self):
        """900 paid for 15 units, 10 of them bought back: 300 acquire the 5 held."""
        result = _replay(_sell(2, DAY_2, "10", "500"), _buy(3, DAY_3, "15", "900"), compute_acquisition_funding=True)

        assert _funding(result, DAY_3) == D("300")

    def test_a_purchase_without_a_short_is_funded_whole(self):
        result = _replay(_buy(3, DAY_3, "5", "300"), compute_acquisition_funding=True)

        assert _funding(result, DAY_3) == D("300")

    def test_a_buy_back_of_an_unknown_basis_is_no_acquisition_either(self):
        """10 units left by a transfer without its other leg, nothing held: the 450 paid for them come out of the capital, but
        no unit is acquired."""
        result = _replay(_tx(2, "TRANSFER", DAY_2, quantity="-10"), _buy(3, DAY_3, "10", "450"), compute_acquisition_funding=True)

        assert [(row.transaction_id, row.cost_complete, row.buy_back) for row in result.realized_sales] == [(3, False, True)]
        assert _pools(result) == (D("550"), ZERO)
        assert _funding(result, DAY_3) == ZERO
