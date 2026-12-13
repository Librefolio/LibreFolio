"""78 Q — a FIFO replay read at the user's share of each broker, piece by piece (``financial_math/lots/ownership.py``).

The positions count each leg at its own broker's share (J-43); the lots say the same: an open fragment at the share of
the broker holding it (in transit: the one it left), a closure at the share of the broker of its fragment, the lot's
base at its effective share, income and costs at the share of the broker that paid or charged them. Pure: replays are
built by hand.
"""

from datetime import date
from decimal import Decimal

import pytest

from backend.app.services.financial_math.fifo.models import EconomicEvent, FifoEngineResult, FifoLot, FragmentInterval, LotClosure
from backend.app.services.financial_math.lots.ownership import piece_broker_id, shared_economic_events, shared_engine_result

D = Decimal
A, B = 1, 2  # two brokers


def _lot(*, original=D("10"), cost=D("1000"), open_quantity=D("6"), realized_quantity=D("4"), realized_pnl=D("200"), proceeds=D("600"), direction="LONG") -> FifoLot:
    return FifoLot(
        lot_id=7,
        asset_id=9,
        direction=direction,
        opening_transaction_id=7,
        opening_broker_id=A,
        opening_date=date(2025, 1, 10),
        original_quantity=original,
        opening_unit_price=D("100"),
        original_cost=cost,
        currency="EUR",
        open_quantity=open_quantity,
        realized_quantity=realized_quantity,
        realized_pnl=realized_pnl,
        cumulative_proceeds=proceeds,
    )


def _fragment(fragment_id: str, quantity: str, broker_id: int | None, *, ended: bool = False, source: int | None = None, destination: int | None = None) -> FragmentInterval:
    return FragmentInterval(
        fragment_id=fragment_id,
        lot_id=7,
        direction="LONG",
        custody_type="BROKER" if broker_id is not None else "IN_TRANSIT",
        quantity=D(quantity),
        unit_price=D("100"),
        start_date=date(2025, 1, 10),
        broker_id=broker_id,
        end_date=date(2025, 1, 12) if ended else None,
        source_broker_id=source,
        destination_broker_id=destination,
    )


def _closure(fragment_id: str, quantity: str, proceeds: str, realized: str | None) -> LotClosure:
    return LotClosure(
        lot_id=7,
        transaction_id=20,
        quantity=D(quantity),
        close_date=date(2025, 1, 15),
        close_reason="SELL",
        fragment_id=fragment_id,
        open_unit_price=D("100"),
        close_unit_price=D("150"),
        realized_pnl=D(realized) if realized is not None else None,
        proceeds=D(proceeds),
    )


def _result(lot: FifoLot, fragments: list[FragmentInterval], closures: list[LotClosure]) -> FifoEngineResult:
    return FifoEngineResult(asset_id=9, classified_events=[], lots=[lot], fragment_intervals=fragments, closures=closures, issues=[])


def _figures(lot: FifoLot) -> tuple:
    return (lot.original_quantity, lot.original_cost, lot.open_quantity, lot.realized_quantity, lot.realized_pnl, lot.cumulative_proceeds)


def test_one_broker_scales_every_piece_by_its_share():
    """At A, 30%: bought 10 for 1000, sold 4 for 600 (P&L 200), 6 open → 3, 300, 1.8 open, 1.2 sold, 60, 180."""
    result = _result(_lot(), [_fragment("f1", "6", A)], [_closure("f0", "4", "600", "200")])
    result.fragment_intervals.append(_fragment("f0", "4", A, ended=True))

    shared = shared_engine_result(result, {A: D("0.3")})

    assert _figures(shared.lots[0]) == (D("3.0"), D("300.0"), D("1.8"), D("1.2"), D("60.0"), D("180.0"))
    assert shared.lots[0].opening_unit_price == D("100")  # unit prices never change
    assert [fragment.quantity for fragment in shared.fragment_intervals if fragment.end_date is None] == [D("1.8")]
    assert [(closure.quantity, closure.proceeds, closure.close_unit_price) for closure in shared.closures] == [(D("1.2"), D("180.0"), D("150"))]


def test_a_lot_moved_across_shares_follows_its_pieces():
    """Ledger L1 with A at 30% and B whole: opened at A, moved to B, 4 sold at B, 6 open at B. Every piece is at B,
    so the lot's base is whole, as the position at B is: 6 open, 4 sold for 600 with P&L 200, base 10 for 1000."""
    fragments = [_fragment("fa", "10", A, ended=True), _fragment("fb", "6", B), _fragment("fs", "4", B, ended=True)]
    result = _result(_lot(), fragments, [_closure("fs", "4", "600", "200")])

    shared = shared_engine_result(result, {A: D("0.3"), B: D("1")})

    assert _figures(shared.lots[0]) == (D("10"), D("1000"), D("6"), D("4"), D("200"), D("600"))


def test_a_lot_sold_in_part_before_it_moved_takes_the_weighted_share():
    """2 sold at A (30%), 8 moved to B (whole) and open there: 0.6 sold and 8 open, base 8.6 of 10."""
    fragments = [_fragment("fs", "2", A, ended=True), _fragment("fa", "8", A, ended=True), _fragment("fb", "8", B)]
    result = _result(_lot(open_quantity=D("8"), realized_quantity=D("2"), realized_pnl=D("100"), proceeds=D("300")), fragments, [_closure("fs", "2", "300", "100")])

    shared = shared_engine_result(result, {A: D("0.3"), B: D("1")})

    assert _figures(shared.lots[0]) == (D("8.6"), D("860"), D("8"), D("0.6"), D("30.0"), D("90.0"))


def test_a_fragment_in_transit_counts_at_the_share_of_the_broker_it_left():
    """10 units left A (30%) for B and have not arrived: 3, as the positions value the units in transit (F2)."""
    in_transit = _fragment("ft", "10", None, source=A, destination=B)
    result = _result(_lot(open_quantity=D("10"), realized_quantity=D("0"), realized_pnl=D("0"), proceeds=D("0")), [in_transit], [])

    shared = shared_engine_result(result, {A: D("0.3"), B: D("1")})

    assert piece_broker_id(in_transit) == A
    assert shared.lots[0].open_quantity == D("3.0")
    assert shared.lots[0].original_quantity == D("3.0")


def test_every_share_whole_changes_nothing():
    """With every share at 1 the replay reads as it is: the default of the lots page, whole brokers."""
    fragments = [_fragment("fa", "10", A, ended=True), _fragment("fb", "6", B), _fragment("fs", "4", B, ended=True)]
    result = _result(_lot(), fragments, [_closure("fs", "4", "600", "200")])

    shared = shared_engine_result(result, {A: D("1"), B: D("1")})

    assert _figures(shared.lots[0]) == _figures(result.lots[0])
    assert [fragment.quantity for fragment in shared.fragment_intervals] == [fragment.quantity for fragment in result.fragment_intervals]
    assert shared.closures == result.closures


def test_a_lot_owned_at_zero_leaves_the_result():
    """An owner at 0% owns none of the lot: it leaves, with its fragments and closures."""
    result = _result(_lot(), [_fragment("f1", "6", A), _fragment("f0", "4", A, ended=True)], [_closure("f0", "4", "600", "200")])

    shared = shared_engine_result(result, {A: D("0")})

    assert shared.lots == []
    assert shared.fragment_intervals == []
    assert shared.closures == []


def test_an_unknown_realized_pnl_stays_unknown():
    result = _result(_lot(realized_pnl=None), [_fragment("f1", "6", A), _fragment("f0", "4", A, ended=True)], [_closure("f0", "4", "600", None)])

    shared = shared_engine_result(result, {A: D("0.5")})

    assert shared.lots[0].realized_pnl is None
    assert shared.closures[0].realized_pnl is None


def test_a_short_lot_keeps_its_opening_proceeds_at_its_effective_share():
    """A short lot's proceeds are its opening sale's, at the lot's effective share."""
    lot = _lot(direction="SHORT", open_quantity=D("10"), realized_quantity=D("0"), realized_pnl=D("0"), proceeds=D("1000"))
    fragment = _fragment("f1", "10", A)
    result = _result(lot, [fragment], [])

    shared = shared_engine_result(result, {A: D("0.25")})

    assert shared.lots[0].cumulative_proceeds == D("250.00")
    assert shared.lots[0].original_cost == D("250.00")


def test_a_broker_without_a_share_is_an_error_never_a_whole_broker():
    result = _result(_lot(), [_fragment("f1", "6", B), _fragment("f0", "4", B, ended=True)], [_closure("f0", "4", "600", "200")])

    with pytest.raises(ValueError, match="Broker 2 has no share"):
        shared_engine_result(result, {A: D("0.3")})


def test_a_closure_of_a_fragment_the_replay_does_not_hold_is_an_error():
    result = _result(_lot(), [_fragment("f1", "6", A)], [_closure("gone", "4", "600", "200")])

    with pytest.raises(ValueError, match="fragment gone"):
        shared_engine_result(result, {A: D("0.3")})


def test_income_and_costs_count_at_the_share_of_the_broker_that_paid_or_charged_them():
    events = [
        EconomicEvent(transaction_id=1, broker_id=A, asset_id=9, date=date(2025, 1, 14), economic_type="DIVIDEND", native_amount=D("10"), native_currency="USD", target_amount=D("9"), target_currency="EUR"),
        EconomicEvent(transaction_id=2, broker_id=B, asset_id=9, date=date(2025, 1, 14), economic_type="FEE", native_amount=D("-2"), native_currency="EUR", target_amount=D("-2"), target_currency="EUR"),
    ]

    shared = shared_economic_events(events, {A: D("0.3"), B: D("1")})

    assert [(event.native_amount, event.target_amount) for event in shared] == [(D("3.0"), D("2.7")), (D("-2"), D("-2"))]
    assert [event.transaction_id for event in shared] == [1, 2]
