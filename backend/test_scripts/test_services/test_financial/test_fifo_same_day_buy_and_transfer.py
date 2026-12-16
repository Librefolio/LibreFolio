"""LIFO-1 (lane K8 of 1.5) — a transfer that leaves on the day its units are bought.

Pure: ``run_fifo_lot_engine`` on hand-written rows, and the lots analysis' own event rows on its result. No DB, no
server, no FX.

THE DEFECT. Within one day the lot engine replays transfer departures first (phase 0), then arrivals, splits, merged
rewards, the inflows (BUY, REWARD, ADJUSTMENT-in, phase 4) and last the outflows (phase 5). A departure whose units are
bought that same day therefore found nothing on its broker: ``FIFO_SOURCE_QUANTITY_MISSING``, and the lots analysis of
the asset was FAILED, while the Dashboard (inflows before outflows) and the balance check (end of day) accepted the day.

THE RULE (road B of EX, 14/12/2026, ``05_aiExport/studio-EX.md`` §5; ``23_portfolioBackend/analisi-K8.md`` §5):

1. A departure whose broker holds fewer units than it sends, at the start of its day, waits **whole** for the day's
   inflows and runs after the last of them, before the outflows. It then takes the lots the method takes (FIFO the
   oldest, LIFO the most recent) from everything the broker holds by then.
2. Only on a broker without shorting, and never on a day with a split of the asset at its source or destination broker:
   that day keeps today's order and today's failure.
3. Its arrival, when it is the same day, runs right after it. An arrival on a later day finds the pieces in transit, as
   before.
4. Units still missing after the inflows are today's ``FIFO_SOURCE_QUANTITY_MISSING``, with the true missing quantity.
5. A departure its broker can serve at the start of the day runs there, as before: no day that works today changes.

Before L11: every test marked RED fails with ``FIFO_SOURCE_QUANTITY_MISSING`` and a FAILED analysis.
"""

from datetime import date
from decimal import Decimal

import pytest

from backend.app.services.financial_math.fifo.engine import FifoLotEngine
from backend.app.services.financial_math.fifo.models import FifoEngineResult, LotMatchingMethod
from backend.app.services.financial_math.lots.conversions import FxRateResolver
from backend.app.services.portfolio.lots_analysis_service import LotsAnalysisService
from backend.test_scripts.test_services.test_financial.test_lifo_lot_engine import BROKER_A, BROKER_B, _adjustment, _buy, _run, _sell, _transfer

D = Decimal
BROKER_C = 3
FIFO = LotMatchingMethod.FIFO
LIFO = LotMatchingMethod.LIFO
JAN = "2025-01-10"
MAR = "2025-03-01"
MAR_DAY = date(2025, 3, 1)


def _on(result: FifoEngineResult, broker_id: int) -> dict[int, tuple[Decimal, Decimal]]:
    """The open units and unit cost of each lot at a broker, by lot id."""
    return {fragment.lot_id: (fragment.quantity, fragment.unit_price) for fragment in result.active_fragments(broker_id=broker_id)}


def _issues(result: FifoEngineResult) -> list[tuple[str, object]]:
    return [(issue.code, issue.params.get("missing_quantity")) for issue in result.issues]


def _ten_in_january_then_five_and_a_transfer(quantity: str, *, arrives: str = MAR) -> list:
    """Broker A holds 10 units bought in January at 100; on 1 March it buys 5 at 120 and sends ``quantity`` to B."""
    return [
        _buy(1, "10", "100", on=JAN),
        _buy(2, "5", "120", on=MAR),
        *_transfer(3, 4, quantity, out_on=MAR, in_on=arrives, out_broker=BROKER_A, in_broker=BROKER_B),
    ]


# --------------------------------------------------------------------------- #
# Rule 1 — the departure waits for the day's inflows, whole
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
def test_an_empty_broker_buys_ten_and_sends_them_all_the_same_day(method):
    """RED. The plan's case: A holds nothing, buys 10 at 100 and sends the 10 to B that day. B receives the lot of 10 at
    100, dated the day of the purchase, at A's broker of opening; A is left empty; the analysis is COMPLETE."""
    rows = [_buy(1, "10", "100", on=MAR), *_transfer(3, 4, "10", out_on=MAR, in_on=MAR, out_broker=BROKER_A, in_broker=BROKER_B)]

    result = _run(rows, method)

    assert _issues(result) == []
    assert result.analysis_status == "COMPLETE"
    assert _on(result, BROKER_A) == {}
    assert _on(result, BROKER_B) == {1: (D("10"), D("100"))}
    lot = result.get_lot(1)
    assert (lot.opening_date, lot.opening_broker_id, lot.original_quantity, lot.original_cost) == (MAR_DAY, BROKER_A, D("10"), D("1000"))


@pytest.mark.parametrize(
    ("method", "on_b", "left_on_a"),
    [
        (FIFO, {1: (D("10"), D("100")), 2: (D("2"), D("120"))}, {2: (D("3"), D("120"))}),
        (LIFO, {2: (D("5"), D("120")), 1: (D("7"), D("100"))}, {1: (D("3"), D("100"))}),
    ],
    ids=["fifo-ten-of-january-and-two-of-march", "lifo-five-of-march-and-seven-of-january"],
)
def test_twelve_sent_out_of_ten_and_five_follow_the_method(method, on_b, left_on_a):
    """RED. EX's table: 10 of January at 100, 5 bought on 1 March at 120, 12 sent the same day. FIFO sends the 10 of
    January and 2 of March, and leaves 3 of March at 120; LIFO sends the 5 of March and 7 of January, and leaves 3 of
    January at 100. Sending only the missing part later would have made LIFO behave as FIFO (D2 of plan 69)."""
    result = _run(_ten_in_january_then_five_and_a_transfer("12"), method)

    assert _issues(result) == []
    assert result.analysis_status == "COMPLETE"
    assert _on(result, BROKER_B) == on_b
    assert _on(result, BROKER_A) == left_on_a


@pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
def test_a_sale_of_the_same_day_closes_what_the_departure_left(method):
    """RED. The postponed departure runs before the day's outflows: after sending 12 of 10 + 5, A sells 3 on the same day,
    and the sale closes the 3 units the departure left (March in FIFO, January in LIFO), with nothing missing."""
    rows = [*_ten_in_january_then_five_and_a_transfer("12"), _sell(5, "3", "130", on=MAR)]

    result = _run(rows, method)

    assert _issues(result) == []
    assert _on(result, BROKER_A) == {}
    closed_lot = 2 if method is FIFO else 1
    assert [(closure.lot_id, closure.quantity) for closure in result.closures] == [(closed_lot, D("3"))]


# --------------------------------------------------------------------------- #
# Rules 3 and 4 — the arrival, and what still misses
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
def test_an_arrival_on_a_later_day_comes_off_the_transit(method):
    """RED. The 12 units leave on 1 March and arrive on 4 March: in transit from 1 March, on B from 4 March, the same lots
    as a same-day arrival."""
    result = _run(_ten_in_january_then_five_and_a_transfer("12", arrives="2025-03-04"), method)

    assert _issues(result) == []
    transit = [fragment for fragment in result.fragment_intervals if fragment.custody_type == "IN_TRANSIT"]
    assert {(fragment.lot_id, fragment.quantity, fragment.start_date, fragment.end_date) for fragment in transit} == (
        {(1, D("10"), MAR_DAY, date(2025, 3, 4)), (2, D("2"), MAR_DAY, date(2025, 3, 4))} if method is FIFO else {(2, D("5"), MAR_DAY, date(2025, 3, 4)), (1, D("7"), MAR_DAY, date(2025, 3, 4))}
    )
    assert sum(quantity for quantity, _ in _on(result, BROKER_B).values()) == D("12")


@pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
def test_units_still_missing_after_the_inflows_fail_with_the_true_missing_quantity(method):
    """RED. Sending 20 of 10 + 5 still lacks 5 once the purchase is in: today's error, with 5 missing (before L11 it said 10,
    the units missing at the start of the day)."""
    result = _run(_ten_in_january_then_five_and_a_transfer("20"), method)

    assert _issues(result) == [("FIFO_SOURCE_QUANTITY_MISSING", D("5"))]
    assert result.analysis_status == "FAILED"


@pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
def test_a_chain_through_an_empty_broker_on_one_day_reaches_the_last_broker(method):
    """RED. A sends its 10 to B and B sends them on to C, all on 1 March: B's departure finds nothing at the start of the
    day, waits for the day's inflows (A's arrival is among the transfers already run) and then sends the 10 to C."""
    rows = [
        _buy(1, "10", "100", on=JAN),
        *_transfer(3, 4, "10", out_on=MAR, in_on=MAR, out_broker=BROKER_A, in_broker=BROKER_B),
        *_transfer(5, 6, "10", out_on=MAR, in_on=MAR, out_broker=BROKER_B, in_broker=BROKER_C),
    ]

    result = _run(rows, method)

    assert _issues(result) == []
    assert (_on(result, BROKER_A), _on(result, BROKER_B), _on(result, BROKER_C)) == ({}, {}, {1: (D("10"), D("100"))})


# --------------------------------------------------------------------------- #
# Rules 2 and 5 — the days that keep today's replay (GUARDS, green before and after)
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
def test_guard_buy_five_and_send_five_sends_january_as_today(method):
    """GUARD. A holds 10 of January, buys 5 at 120 and sends 5 that day: the departure is served at the start of the day,
    so both methods send 5 of January (the only lot held then), and A keeps 5 of January and the 5 of March."""
    result = _run(_ten_in_january_then_five_and_a_transfer("5"), method)

    assert _issues(result) == []
    assert _on(result, BROKER_B) == {1: (D("5"), D("100"))}
    assert _on(result, BROKER_A) == {1: (D("5"), D("100")), 2: (D("5"), D("120"))}


@pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
def test_guard_a_broker_with_shorting_does_not_wait(method):
    """GUARD. On a broker with shorting the departure runs at the start of the day as before: 12 of 10 lacks 2."""
    result = _run(_ten_in_january_then_five_and_a_transfer("12"), method, shorting={BROKER_A: True})

    assert _issues(result) == [("FIFO_SOURCE_QUANTITY_MISSING", D("2"))]


@pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
def test_guard_a_split_day_at_the_source_keeps_todays_failure(method):
    """GUARD. A holds 10, a 2:1 split that day (+10), buys 5 and sends 24. The departure still runs before the split, in
    pre-split units: it finds 10 and lacks 14, as today — waiting would ask 14 units in which unit, pre- or post-split?"""
    rows = [
        _buy(1, "10", "100", on=JAN),
        _adjustment(2, "10", on=MAR),
        _buy(5, "5", "60", on=MAR),
        *_transfer(3, 4, "24", out_on=MAR, in_on=MAR, out_broker=BROKER_A, in_broker=BROKER_B),
    ]

    result = _run(rows, method, split_ratios={2: D("2")})

    assert _issues(result) == [("FIFO_SOURCE_QUANTITY_MISSING", D("14"))]


@pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
def test_guard_a_split_day_at_the_destination_keeps_todays_failure(method):
    """GUARD. A split at the destination broker rescales the units in transit towards it: a departure waiting past the
    split would escape it, so that day keeps today's failure too (12 of 10 lacks 2)."""
    rows = [
        *_ten_in_january_then_five_and_a_transfer("12", arrives="2025-03-03"),
        _buy(6, "4", "50", on="2025-01-12", broker_id=BROKER_B),
        _adjustment(7, "4", on=MAR, broker_id=BROKER_B),
    ]

    result = _run(rows, method, split_ratios={7: D("2")})

    assert _issues(result) == [("FIFO_SOURCE_QUANTITY_MISSING", D("2"))]


def _split_day_at(broker: str) -> tuple[list, dict[int, Decimal]]:
    """A day that cannot wait: A holds 10 of January, buys 5 on 1 March and sends 12 to B, while a 2:1 split of the asset
    falls that day at ``broker`` (the source A or the destination B, which holds 4 of its own)."""
    split_broker = BROKER_A if broker == "source" else BROKER_B
    rows = [
        *_ten_in_january_then_five_and_a_transfer("12", arrives="2025-03-03"),
        _buy(6, "4", "50", on="2025-01-12", broker_id=BROKER_B),
        _adjustment(7, "10" if broker == "source" else "4", on=MAR, broker_id=split_broker),
    ]
    return rows, {7: D("2")}


def _whole_result(result: FifoEngineResult) -> tuple:
    """Everything the replay leaves: lots, fragment intervals, closures, issues, split snapshots."""
    return (
        [repr(lot) for lot in result.lots],
        [repr(fragment) for fragment in result.fragment_intervals],
        [repr(closure) for closure in result.closures],
        [repr(issue) for issue in result.issues],
        sorted(result.split_quantities_by_transaction_id.items()),
    )


@pytest.mark.parametrize("broker", ["source", "destination"])
@pytest.mark.parametrize("method", [FIFO, LIFO], ids=["fifo", "lifo"])
def test_guard_a_split_day_gives_the_same_whole_result_as_the_replay_without_waiting(method, broker, monkeypatch):
    """GUARD (EX, 14/12/2026). On a day with a split at the source or at the destination broker no departure waits: the
    whole result — lots, fragments, closures, issues, split snapshots — equals the replay of an engine that never waits,
    the engine before LIFO-1."""
    rows, split_ratios = _split_day_at(broker)
    replayed = _whole_result(_run(rows, method, split_ratios=split_ratios))

    monkeypatch.setattr(FifoLotEngine, "_waits_for_the_days_inflows", lambda self, *args: False)
    without_waiting = _whole_result(_run(rows, method, split_ratios=split_ratios))

    assert replayed == without_waiting
    assert [issue for issue in replayed[3] if "FIFO_SOURCE_QUANTITY_MISSING" in issue]


# --------------------------------------------------------------------------- #
# The lots analysis reads the replay
# --------------------------------------------------------------------------- #


def test_the_lots_analysis_writes_the_purchase_and_the_transfer_of_the_day():
    """RED. The plan's case read by the lots analysis' own event rows: the opening BUY of the lot at A, then its departure
    from A and its arrival at B, all on 1 March, for the 10 units of the lot."""
    rows = [_buy(1, "10", "100", on=MAR), *_transfer(3, 4, "10", out_on=MAR, in_on=MAR, out_broker=BROKER_A, in_broker=BROKER_B)]
    result = _run(rows, FIFO)
    lots_by_id = {lot.lot_id: lot for lot in result.lots}

    event_rows = LotsAnalysisService(db=None)._build_lot_event_rows(engine_result=result, selected_ids=[1], fx_resolver=FxRateResolver("EUR"), lots_by_id=lots_by_id)

    assert [(str(row.kind), row.date, row.quantity, row.source_broker_id, row.destination_broker_id) for row in event_rows] == [
        ("BUY", MAR_DAY, D("10"), None, None),
        ("TRANSFER_DEPART", MAR_DAY, D("10"), BROKER_A, BROKER_B),
        ("TRANSFER_ARRIVE", MAR_DAY, D("10"), BROKER_A, BROKER_B),
    ]
