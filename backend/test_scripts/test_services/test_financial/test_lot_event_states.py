"""L4 (lane K8 of 1.5) — the lot's state before and after each row of its event history.

Pure: ``run_fifo_lot_engine`` on hand-written rows, and the lots analysis' own event rows on its result
(``_build_lot_event_rows``), with the rates put straight into the resolver. No DB, no server.

WHY. The WAC chart of the lots shows, on each marker, the lot's units and unit cost before and after the event. The
browser rebuilt them by replaying the rows in the list's order (``applyLotEvent``): wrong where the list's order is not
the replay's (a split and a sale on one day), where one sale reads as two rows (two fragments), for a SHORT lot's
closure, and for an ADJUSTMENT_IN that first covers a short.

THE CONTRACT (``21_charts/analisi-K7a.md`` §0). Four fields on ``LotTimelineEventSchema``:

- ``lot_quantity_before`` / ``lot_quantity_after``: the lot's open units, all its pieces, in transit included;
- ``lot_unit_cost_before`` / ``lot_unit_cost_after``: their cost ÷ their units, per single unit, in the target
  currency at the rate of the lot's **opening** date (the rate of every other cost of the lot); None with no units or no
  rate;
- the values follow the replay's order (the day's phases), not the list's (date, lot, transaction);
- several rows of one transaction and lot carry the state of the whole transaction;
- the row that opens a lot: ``before`` None, ``after`` the lot's open units (after a short it covered first);
- a TRANSFER leg: ``before`` = ``after``;
- a SPLIT: one row per lot and split, before and after that split.

Before L4: the fields do not exist (every test fails on the attribute or the model's extra-field refusal).
"""

from datetime import date
from decimal import Decimal
from itertools import pairwise

import pytest

from backend.app.schemas.portfolio.lots import LotTimelineEventSchema
from backend.app.services.financial_math.fifo.engine import run_fifo_lot_engine
from backend.app.services.financial_math.fifo.models import FifoEngineResult, FifoInputTransaction, LotMatchingMethod, ReferencePriceResolution, RewardAllocation
from backend.app.services.financial_math.lots.conversions import FxRateResolver
from backend.app.services.portfolio.lots_analysis_service import LotsAnalysisService

D = Decimal
ASSET = 8041
A, B = 1, 2
JAN, FEB, MAR, APR = date(2025, 1, 10), date(2025, 2, 10), date(2025, 3, 10), date(2025, 4, 10)


def _tx(tx_id: int, tx_type: str, quantity: str, on: date, *, broker_id: int = A, amount: str = "0", currency: str | None = "EUR", cost: str | None = None, related: int | None = None) -> FifoInputTransaction:
    return FifoInputTransaction(
        id=tx_id,
        broker_id=broker_id,
        asset_id=ASSET,
        date=on,
        type=tx_type,
        quantity=D(quantity),
        amount=D(amount),
        currency=currency,
        cost_basis_override=None if cost is None else D(cost),
        cost_basis_currency=None if cost is None else currency,
        related_transaction_id=related,
    )


def _buy(tx_id: int, quantity: str, price: str, on: date, *, broker_id: int = A, currency: str = "EUR") -> FifoInputTransaction:
    return _tx(tx_id, "BUY", quantity, on, broker_id=broker_id, amount=str(-(D(quantity) * D(price))), currency=currency)


def _sell(tx_id: int, quantity: str, price: str, on: date, *, broker_id: int = A) -> FifoInputTransaction:
    return _tx(tx_id, "SELL", f"-{quantity}", on, broker_id=broker_id, amount=str(D(quantity) * D(price)))


def _transfer(out_id: int, in_id: int, quantity: str, *, out_on: date, in_on: date, source: int = A, destination: int = B) -> list[FifoInputTransaction]:
    return [_tx(out_id, "TRANSFER", f"-{quantity}", out_on, broker_id=source, related=in_id), _tx(in_id, "TRANSFER", quantity, in_on, broker_id=destination, related=out_id)]


def _run(rows: list[FifoInputTransaction], *, shorting: bool = False, split_ratios: dict[int, Decimal] | None = None, split_events: dict[int, int] | None = None, allocation: RewardAllocation = RewardAllocation.OWN_LOT, method: LotMatchingMethod = LotMatchingMethod.FIFO) -> FifoEngineResult:
    return run_fifo_lot_engine(
        rows,
        {A: shorting, B: shorting},
        split_ratios_by_tx_id=split_ratios,
        split_event_ids_by_tx_id=split_events,
        reference_price_lookup=lambda _asset, _day: ReferencePriceResolution(price=D("100"), source="exact"),
        target_currency="EUR",
        matching_method=method,
        reward_allocation=allocation,
    )


def _rows(result: FifoEngineResult, lot_ids: list[int], rates: dict[tuple[str, date], Decimal] | None = None) -> list[LotTimelineEventSchema]:
    resolver = FxRateResolver("EUR")
    resolver._rates.update(rates or {})
    return LotsAnalysisService(db=None)._build_lot_event_rows(engine_result=result, selected_ids=lot_ids, fx_resolver=resolver, lots_by_id={lot.lot_id: lot for lot in result.lots})


def _states(rows: list[LotTimelineEventSchema]) -> list[tuple]:
    """Each row as (kind, transaction, lot, quantity before → after, unit cost before → after), in the list's order."""
    return [(str(row.kind), row.transaction_id, row.lot_id, row.lot_quantity_before, row.lot_quantity_after, row.lot_unit_cost_before, row.lot_unit_cost_after) for row in rows]


def test_the_opening_row_has_no_state_before():
    """A BUY of 10 at 100 opens lot 1: before None (the lot did not exist), after 10 units at 100."""
    result = _run([_buy(1, "10", "100", JAN)])

    assert _states(_rows(result, [1])) == [("BUY", 1, 1, None, D("10"), None, D("100"))]


def test_a_split_and_a_sale_on_one_day_follow_the_replay_not_the_list():
    """The contract's required case. Lot 1: 10 at 100. On 10 March a sale of 4 (id 2, the lower) and a 2:1 split (id 3).
    The list puts the sale first (it sorts by transaction id); the replay splits first (phase 2), then sells (phase 5):
    the split goes 10 at 100 → 20 at 50, the sale 20 → 16 at 50.

    Replaying the list's order, as the browser did, would read the sale as 10 → 6 at 100 and the split as 6 → 12."""
    rows = [_buy(1, "10", "100", JAN), _sell(2, "4", "70", MAR), _tx(3, "ADJUSTMENT", "10", MAR)]
    result = _run(rows, split_ratios={3: D("2")})

    assert _states(_rows(result, [1])) == [
        ("BUY", 1, 1, None, D("10"), None, D("100")),
        ("SELL", 2, 1, D("20"), D("16"), D("50"), D("50")),
        ("SPLIT", 3, 1, D("10"), D("20"), D("100"), D("50")),
    ]


def test_a_sale_over_two_fragments_carries_the_state_of_the_whole_sale():
    """Lot 1 (10 at 100) sends 4 to B in February and gets them back in March: at A it is two pieces, 6 and 4. A sale of
    8 in April closes both: two SELL rows, each with the whole sale's state, 10 → 2, never 10 → 4 → 2."""
    rows = [_buy(1, "10", "100", JAN), *_transfer(2, 3, "4", out_on=FEB, in_on=FEB), *_transfer(4, 5, "4", out_on=MAR, in_on=MAR, source=B, destination=A), _sell(6, "8", "120", APR)]
    result = _run(rows)

    sells = [row for row in _states(_rows(result, [1])) if row[0] == "SELL"]
    assert len(sells) == 2, "precondition: the sale reads as two rows"
    assert {row[3:] for row in sells} == {(D("10"), D("2"), D("100"), D("100"))}


@pytest.mark.parametrize(("arrives", "label"), [(FEB, "held-at-two-brokers"), (APR, "in-transit")])
def test_every_row_of_one_split_reads_the_whole_split(arrives, label):
    """A split of the asset is one event stored as one ADJUSTMENT row per broker (here 10 at A, 11 at B, asset event 99).
    Lot 1 (10 at 100) sent 4 units to B in February: held at both brokers on 10 March, or still in transit. Each SPLIT row
    of the lot reads the whole split, 10 at 100 → 20 at 50.

    Row by row, the lot held at two brokers would read 10 → 16 at 62.5 at A (A's units split, B's not yet), then 16 → 20;
    the lot in transit, which A's row already splits, would leave B's row with no state at all."""
    rows = [_buy(1, "10", "100", JAN), *_transfer(2, 3, "4", out_on=FEB, in_on=arrives), _tx(10, "ADJUSTMENT", "6", MAR, broker_id=A), _tx(11, "ADJUSTMENT", "4", MAR, broker_id=B)]
    result = _run(rows, split_ratios={10: D("2"), 11: D("2")}, split_events={10: 99, 11: 99})

    splits = [row for row in _states(_rows(result, [1])) if row[0] == "SPLIT"]
    assert [row[1] for row in splits] == [10, 11], label
    assert {row[3:] for row in splits} == {(D("10"), D("20"), D("100"), D("50"))}


@pytest.mark.parametrize(("arrives", "label"), [(MAR, "same-day"), (APR, "in-transit")])
def test_a_transfer_leaves_the_lot_as_it_is(arrives, label):
    """Lot 1 (10 at 100) sends 4 to B on 10 March, arriving that day or a month later: the departure and the arrival both
    read 10 → 10 at 100. Units in transit, or between the two legs of one day, are still the lot's."""
    result = _run([_buy(1, "10", "100", JAN), *_transfer(2, 3, "4", out_on=MAR, in_on=arrives)])

    transfers = [row for row in _states(_rows(result, [1])) if row[0].startswith("TRANSFER")]
    assert [row[0] for row in transfers] == ["TRANSFER_DEPART", "TRANSFER_ARRIVE"], label
    assert {row[3:] for row in transfers} == {(D("10"), D("10"), D("100"), D("100"))}


def test_a_departure_that_waits_for_the_days_purchase_keeps_the_lot_whole():
    """LIFO-1: broker A, empty, buys 10 at 100 and sends them to B on the same day. The departure runs after the
    purchase; its rows read the lot the purchase opened, 10 → 10."""
    result = _run([_buy(1, "10", "100", MAR), *_transfer(2, 3, "10", out_on=MAR, in_on=MAR)])

    assert _states(_rows(result, [1])) == [
        ("BUY", 1, 1, None, D("10"), None, D("100")),
        ("TRANSFER_DEPART", 2, 1, D("10"), D("10"), D("100"), D("100")),
        ("TRANSFER_ARRIVE", 2, 1, D("10"), D("10"), D("100"), D("100")),
    ]


def test_the_unit_cost_converts_at_the_rate_of_the_lots_opening_date():
    """The example of the contract: a USD lot of 10 at 100 $, opened when 1 $ = 1/1.10 €; a 2:1 split on a day when
    1 $ = 1/1.25 €. The split reads 10 at 100 $ → 20 at 50 $, both at the opening rate: 90.909… € → 45.454… €, the total
    cost unchanged. At the split's own rate the after would read 40.00 €."""
    opening_rate, split_rate = D("1") / D("1.10"), D("1") / D("1.25")
    result = _run([_buy(1, "10", "100", JAN, currency="USD"), _tx(2, "ADJUSTMENT", "10", MAR, currency="USD")], split_ratios={2: D("2")})

    rows = _rows(result, [1], rates={("USD", JAN): opening_rate, ("USD", MAR): split_rate})

    split = next(row for row in rows if str(row.kind) == "SPLIT")
    assert (split.lot_quantity_before, split.lot_quantity_after) == (D("10"), D("20"))
    assert (split.lot_unit_cost_before, split.lot_unit_cost_after) == (D("100") * opening_rate, D("50") * opening_rate)


def test_a_missing_opening_rate_leaves_the_unit_cost_unknown_and_the_units_known():
    result = _run([_buy(1, "10", "100", JAN, currency="USD"), _sell(2, "4", "120", MAR)])

    sale = next(row for row in _rows(result, [1]) if str(row.kind) == "SELL")
    assert (sale.lot_quantity_before, sale.lot_quantity_after, sale.lot_unit_cost_before, sale.lot_unit_cost_after) == (D("10"), D("6"), None, None)


def test_an_adjustment_in_covers_the_short_first_then_opens_the_rest():
    """A broker with shorting sells 5 it does not hold (a SHORT lot 1, at 80), then an ADJUSTMENT brings in 8 at a cost
    of 60. It closes the short first: lot 1 reads 5 → 0 (no unit cost once closed). The rest, 3, opens lot 2: before
    None, after 3 at 60 — not the 8 of the row."""
    result = _run([_sell(1, "5", "80", JAN), _tx(2, "ADJUSTMENT", "8", FEB, cost="60")], shorting=True)

    states = {(row[0], row[2]): row[3:] for row in _states(_rows(result, [1, 2]))}
    assert states[("BUY", 1)] == (D("5"), D("0"), D("80"), None)
    assert states[("ADJUSTMENT_IN", 2)] == (None, D("3"), None, D("60"))


def test_a_merged_reward_lowers_the_unit_cost_of_the_lots_it_joins():
    """MERGED view: lot 1 holds 10 at 100; a reward of 10 units on 10 March joins it at no cost. Its merge row reads
    10 at 100 → 20 at 50: the cost stays, the units double."""
    reward = _tx(2, "REWARD", "10", MAR, currency=None, cost="0")
    result = _run([_buy(1, "10", "100", JAN), reward], allocation=RewardAllocation.MERGED)

    merge = next(row for row in _rows(result, [1]) if str(row.kind) == "REWARD_MERGE")
    assert (merge.lot_quantity_before, merge.lot_quantity_after, merge.lot_unit_cost_before, merge.lot_unit_cost_after) == (D("10"), D("20"), D("100"), D("50"))


@pytest.mark.parametrize("method", [LotMatchingMethod.FIFO, LotMatchingMethod.LIFO], ids=["fifo", "lifo"])
def test_every_row_of_a_ledger_reads_after_its_own_before_in_replay_order(method):
    """A guard over a mixed ledger, both methods: replaying each lot's rows in the replay's own order, every row's before
    is the previous row's after (the first is the opening, before None), whatever order the list shows them in."""
    rows = [
        _buy(1, "10", "100", JAN),
        _buy(2, "6", "110", FEB),
        *_transfer(3, 4, "5", out_on=FEB, in_on=MAR),
        _sell(5, "3", "120", MAR, broker_id=B),
        _tx(6, "ADJUSTMENT", "8", APR, broker_id=A),
        _sell(7, "4", "125", APR),
    ]
    result = _run(rows, split_ratios={6: D("2")}, method=method)
    changes = result.lot_state_changes

    # Every row carries its state: a key the rows read wrong would leave it None
    for row in _rows(result, [lot.lot_id for lot in result.lots]):
        assert row.lot_quantity_after is not None, row
        opening = str(row.kind) in ("BUY", "ADJUSTMENT_IN", "REWARD") and row.transaction_id == row.lot_id
        assert (row.lot_quantity_before is None) == opening, row

    for lot in result.lots:
        chain = [change for (_, lot_id, _), change in changes.items() if lot_id == lot.lot_id]
        assert chain[0].before is None
        for previous, current in pairwise(chain):
            assert current.before == previous.after
