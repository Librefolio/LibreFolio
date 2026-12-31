"""
The rules of a position's Performance row — the base of its return (PB-1) and the split of an internal transfer (P22).

Module under test: ``backend/app/services/financial_math/portfolio/contributions.py``.

**The split.** ``counted_tract(transfer, date_from, end)``: the period's rows split the transfer's result — it departs after
``date_from`` (or there is none), arrives on or before ``end``, its value on arrival and its cost moved both known. It is the
one condition of ``transfer_tract_adjustments`` (guarded against the code it had before the condition was shared, written out
below verbatim but for its name) and of the value an arrival enters the receiver's base at.

**The base** (developer, 31/12/2026): the size of the value at the start + everything that entered the position in the period;
sales never taken off. ``base_entries`` says what entered, ``period_base`` adds it up, ``return_on_base`` and
``annualized_on_base`` divide by it. What entered:

* a purchase at its cost, a reward at its value, free units at nothing; an unknown cost leaves the base unknown
  (``acquisitions_from_average_costs``, from the real average-cost fold);
* units an internal transfer brings in, at their value on arrival when its result is split (bought for 500, moved when worth
  600, sold for 660: +60 on 600), else at the cost moved;
* what the sale that opens a short brings in; a transfer can open one, when it takes units its sender does not own, or buy one
  back at its receiver.

``BaseEntry.new_money`` is what the asset summed over its brokers adds up: a move between two of them is not new money.

The whole chain through ``PortfolioService`` is in ``test_financial/test_positions_contribution_one_base.py`` and
``test_positions_contribution_engine.py``. Pure: no database, no server, no network.
"""

from __future__ import annotations

import itertools
from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

import pytest

import backend.app.services.financial_math.average_cost as average_cost
import backend.app.services.financial_math.portfolio.contributions as contributions
from backend.app.services.financial_math.average_cost import CostMovement, CostMovementKind, CostPosition, compute_average_costs
from backend.app.services.financial_math.portfolio.models import InternalAssetTransfer, RealizedSale

ZERO = Decimal("0")

# The period: (FROM, TO]
BEFORE = date(2025, 1, 3)
FROM = date(2025, 1, 15)
AFTER_FROM = date(2025, 1, 16)
MIDDLE = date(2025, 2, 17)
TO = date(2025, 4, 30)
AFTER_TO = date(2025, 5, 1)

# Brokers and assets: ids only
A, B, C = 11, 12, 13
X, Y = 101, 102


def _transfer(departure: date = MIDDLE, arrival: date = MIDDLE, *, sender: int = A, receiver: int = B, asset: int = X, value: str | None = "600", cost: str | None = "500", **short: Decimal) -> InternalAssetTransfer:
    return InternalAssetTransfer(
        departure=departure,
        arrival=arrival,
        asset_id=asset,
        sender_broker_id=sender,
        receiver_broker_id=receiver,
        value_at_arrival=None if value is None else Decimal(value),
        cost_moved=None if cost is None else Decimal(cost),
        **short,
    )


# =============================================================================
# HEAD's transfer_tract_adjustments (contributions.py @ 953a34944), verbatim but for its name
# =============================================================================


def _head_transfer_tract_adjustments(transfers: Iterable[InternalAssetTransfer], date_from: date | None, end: date) -> dict[tuple[int, int], Decimal]:
    adjustments: dict[tuple[int, int], Decimal] = defaultdict(lambda: ZERO)
    for transfer in transfers:
        if date_from is not None and transfer.departure <= date_from:
            continue
        if transfer.arrival > end or transfer.value_at_arrival is None or transfer.cost_moved is None:
            continue
        tract = transfer.value_at_arrival - transfer.cost_moved
        adjustments[(transfer.sender_broker_id, transfer.asset_id)] += tract
        adjustments[(transfer.receiver_broker_id, transfer.asset_id)] -= tract
    return dict(adjustments)


# =============================================================================
# The truth table: four conditions, each one able to exclude a transfer on its own
# =============================================================================


def _truth_case(departs_after_start: bool, arrives_by_end: bool, value_known: bool, cost_known: bool) -> InternalAssetTransfer:
    """A transfer meeting exactly the conditions asked, against the period (FROM, TO]: at their edges, so each one is
    decided by a day — departing on FROM is not after it, arriving on TO is by it."""
    return _transfer(
        departure=AFTER_FROM if departs_after_start else FROM,
        arrival=TO if arrives_by_end else AFTER_TO,
        value=None if not value_known else "600",
        cost=None if not cost_known else "500",
    )


TRUTH_TABLE = list(itertools.product((True, False), repeat=4))
TRUTH_IDS = ["-".join(name if flag else f"not-{name}" for name, flag in zip(("after-start", "by-end", "value", "cost"), row, strict=True)) for row in TRUTH_TABLE]


class TestLeftAfterStart:
    """The first condition of the tract, on its own (J5-4): the one place that says whether the sender held the units on the start day."""

    def test_a_transfer_leaving_after_the_start_left_after_it(self):
        assert contributions.left_after_start(_transfer(departure=AFTER_FROM), FROM) is True

    def test_leaving_on_the_start_day_or_before_is_in_transit_at_the_start(self):
        assert contributions.left_after_start(_transfer(departure=FROM), FROM) is False
        assert contributions.left_after_start(_transfer(departure=date(2025, 1, 2)), FROM) is False

    def test_a_period_with_no_start_has_no_transfer_in_transit_at_it(self):
        assert contributions.left_after_start(_transfer(departure=date(2025, 1, 2)), None) is True


class TestCountedTract:
    @pytest.mark.parametrize("conditions", TRUTH_TABLE, ids=TRUTH_IDS)
    def test_counted_only_when_every_condition_holds(self, conditions):
        """16 rows: counted exactly when the four conditions hold together."""
        transfer = _truth_case(*conditions)

        assert contributions.counted_tract(transfer, FROM, TO) is all(conditions)

    @pytest.mark.parametrize(
        ("transfer", "counted"),
        [
            # Departing on FROM is the start state's (movements dated ≤ date_from are in the start): not this period's.
            pytest.param(_transfer(departure=FROM, arrival=AFTER_FROM), False, id="departs-on-the-start-day"),
            pytest.param(_transfer(departure=BEFORE, arrival=MIDDLE), False, id="in-transit-at-the-start"),
            pytest.param(_transfer(departure=AFTER_FROM, arrival=AFTER_FROM), True, id="departs-the-day-after-the-start"),
            # Arriving on TO is inside (FROM, TO].
            pytest.param(_transfer(departure=MIDDLE, arrival=TO), True, id="arrives-on-the-end-day"),
            pytest.param(_transfer(departure=MIDDLE, arrival=AFTER_TO), False, id="in-transit-at-the-end"),
            pytest.param(_transfer(departure=TO, arrival=TO), True, id="same-day-on-the-end-day"),
            # A value or a cost of exactly 0 is known: only None excludes.
            pytest.param(_transfer(value="0"), True, id="value-zero-is-known"),
            pytest.param(_transfer(cost="0"), True, id="cost-zero-is-known"),
        ],
    )
    def test_the_edges(self, transfer, counted):
        assert contributions.counted_tract(transfer, FROM, TO) is counted

    @pytest.mark.parametrize(
        ("transfer", "counted"),
        [
            pytest.param(_transfer(departure=BEFORE, arrival=MIDDLE), True, id="any-departure"),
            pytest.param(_transfer(departure=MIDDLE, arrival=AFTER_TO), False, id="still-in-transit"),
            pytest.param(_transfer(value=None), False, id="value-unknown"),
            pytest.param(_transfer(cost=None), False, id="cost-unknown"),
        ],
    )
    def test_without_a_start_only_the_end_and_the_figures_count(self, transfer, counted):
        """``date_from`` None (a period from the beginning): every departure is inside it."""
        assert contributions.counted_tract(transfer, None, TO) is counted

    @pytest.mark.parametrize("conditions", TRUTH_TABLE, ids=TRUTH_IDS)
    def test_the_adjustments_and_the_base_read_it(self, conditions):
        """A counted transfer is split between the rows and enters the receiver's base at its value; any other does neither."""
        transfer = _truth_case(*conditions)
        counted = contributions.counted_tract(transfer, FROM, TO)

        assert bool(contributions.transfer_tract_adjustments([transfer], FROM, TO)) is counted
        assert (transfer.value_at_arrival in [entry.amount for entry in _entries(transfer)] and transfer.value_at_arrival is not None) is counted


# =============================================================================
# transfer_tract_adjustments: the same answer as HEAD's (guard)
# =============================================================================

# name -> (transfers, date_from, end, expected adjustments)
TRACT_CORPUS: dict[str, tuple[list[InternalAssetTransfer], date | None, date, dict[tuple[int, int], Decimal]]] = {
    "empty": ([], FROM, TO, {}),
    # V − C = 100 to the sender, −100 to the receiver.
    "one-counted": ([_transfer()], FROM, TO, {(A, X): Decimal("100"), (B, X): Decimal("-100")}),
    # Each excluded on one condition: nothing.
    "none-counted": ([_transfer(departure=FROM), _transfer(arrival=AFTER_TO), _transfer(value=None), _transfer(cost=None)], FROM, TO, {}),
    # A → B then B → C of the same units: B gets −100 then +50 (650 − 600).
    "a-chain": (
        [_transfer(), _transfer(departure=TO, arrival=TO, sender=B, receiver=C, value="650", cost="600")],
        FROM,
        TO,
        {(A, X): Decimal("100"), (B, X): Decimal("-50"), (C, X): Decimal("-50")},
    ),
    # Two tracts from A of X, one of Y, a loss among them, one excluded.
    "mixed": (
        [_transfer(), _transfer(value="450", cost="500"), _transfer(asset=Y, value="300", cost="200"), _transfer(departure=BEFORE)],
        FROM,
        TO,
        {(A, X): Decimal("50"), (B, X): Decimal("-50"), (A, Y): Decimal("100"), (B, Y): Decimal("-100")},
    ),
    # V = C: a tract of 0 still keys both rows.
    "a-tract-of-zero": ([_transfer(value="500")], FROM, TO, {(A, X): ZERO, (B, X): ZERO}),
    "no-start": ([_transfer(departure=BEFORE), _transfer(arrival=AFTER_TO)], None, TO, {(A, X): Decimal("100"), (B, X): Decimal("-100")}),
}


class TestCountedSales:
    """MF-A5: which realized results measured the units that left at what they were worth."""

    TRANSFER = 7

    def _count(self, *, transaction_id: int = TRANSFER, buy_back: bool = True, transfers: Iterable[InternalAssetTransfer] = ()) -> int:
        sale = RealizedSale(transaction_id=transaction_id, asset_id=X, broker_id=B, date=MIDDLE, quantity=Decimal("10"), proceeds=Decimal("800"), cost=Decimal("800"), cost_complete=True, buy_back=buy_back)
        return contributions.counted_sales([sale], carried_cost_ids={self.TRANSFER}, transfers=transfers, date_from=FROM, end=TO)[(B, X)]

    def test_a_sale_and_a_purchase_that_buys_a_short_back_count(self):
        assert self._count(transaction_id=8, buy_back=False) == 1
        assert self._count(transaction_id=8) == 1

    def test_a_short_bought_back_with_units_from_outside_the_scope_does_not(self):
        assert self._count() == 0

    def test_a_short_bought_back_by_a_counted_tract_counts(self):
        assert self._count(transfers=[_transfer(covering_share=Decimal("1"))]) == 1

    def test_not_by_units_in_transit_at_the_start_nor_by_the_tract_of_another_position(self):
        assert self._count(transfers=[_transfer(departure=FROM, covering_share=Decimal("1"))]) == 0
        assert self._count(transfers=[_transfer(asset=Y), _transfer(sender=B, receiver=A)]) == 0


class TestTransferTractAdjustmentsUnchanged:
    @pytest.mark.parametrize(("transfers", "date_from", "end", "expected"), list(TRACT_CORPUS.values()), ids=list(TRACT_CORPUS))
    def test_the_adjustments_are_heads(self, transfers, date_from, end, expected):
        """The expected adjustments, from HEAD's code and from today's: the shared predicate changed nothing."""
        assert _head_transfer_tract_adjustments(transfers, date_from, end) == expected, "the case is not what HEAD gave: fix the corpus"
        assert contributions.transfer_tract_adjustments(transfers, date_from, end) == expected


# =============================================================================
# What entered the base
# =============================================================================


def _entries(*transfers: InternalAssetTransfer, broker: int = B, bought: Iterable[tuple[date, Decimal | None]] = (), date_from: date | None = FROM) -> list[contributions.BaseEntry]:
    return contributions.base_entries((broker, X), acquisitions=bought, transfers=transfers, date_from=date_from, end=TO)


def _amounts(entries: list[contributions.BaseEntry]) -> list[tuple[Decimal | None, Decimal | None]]:
    """``(amount, new money)`` of each entry."""
    return [(entry.amount, entry.new_money) for entry in entries]


def _not_owned(units: str = "10", owned: str = "0", unit_cost: str = "20", unit_value: str = "22", **where) -> InternalAssetTransfer:
    """``units`` leave a broker that owns only ``owned`` of them, at a cost of 20 each, worth 22 each on arrival."""
    moved, short = Decimal(units), Decimal(units) - Decimal(owned)
    return _transfer(value=str(moved * Decimal(unit_value)), cost=str(moved * Decimal(unit_cost)), shorted_share=short / moved, shorted_cost=short * Decimal(unit_cost), **where)


class TestWhatWasBought:
    def test_only_what_entered_after_the_start_day_up_to_the_end(self):
        """What was bought by the end of the start day is in the start value: counting it again would halve a return."""
        bought = [(day, Decimal(amount)) for day, amount in ((BEFORE, "1"), (FROM, "2"), (AFTER_FROM, "4"), (TO, "8"), (AFTER_TO, "16"))]

        assert _amounts(_entries(bought=bought)) == [(Decimal("4"), Decimal("4")), (Decimal("8"), Decimal("8"))]

    def test_without_a_start_everything_up_to_the_end(self):
        bought = [(BEFORE, Decimal("1")), (TO, Decimal("8")), (AFTER_TO, Decimal("16"))]

        assert _amounts(_entries(bought=bought, date_from=None)) == [(Decimal("1"), Decimal("1")), (Decimal("8"), Decimal("8"))]

    def test_an_unknown_cost_stays_unknown(self):
        assert _amounts(_entries(bought=[(MIDDLE, None)])) == [(None, None)]


class TestWhatATransferBringsIn:
    def test_split_it_enters_the_receiver_at_its_value_and_is_not_new_money(self):
        """Bought for 500 elsewhere, worth 600 on arrival: 600 to the receiver; to the two together, nothing. The sender gets no entry."""
        assert _amounts(_entries(_transfer())) == [(Decimal("600"), ZERO)]
        assert _entries(_transfer(), broker=A) == []

    @pytest.mark.parametrize("left", [BEFORE, FROM])
    def test_in_transit_at_the_start_it_enters_at_its_cost_and_is_new_money(self, left):
        """No broker held the units at the start: the receiver's base is the only one that can hold them."""
        assert _amounts(_entries(_transfer(departure=left))) == [(Decimal("500"), Decimal("500"))]

    def test_in_transit_at_the_end_or_arrived_by_the_start_day_it_does_not_enter(self):
        assert _entries(_transfer(arrival=AFTER_TO), _transfer(departure=BEFORE, arrival=FROM)) == []

    def test_a_value_not_known_enters_at_the_cost(self):
        assert _amounts(_entries(_transfer(value=None))) == [(Decimal("500"), ZERO)]

    def test_neither_known_the_receiver_s_base_is_unknown_and_the_two_together_are_not(self):
        """The sender's base holds the units whatever they are worth: what nobody knows is only the receiver's part."""
        assert _amounts(_entries(_transfer(value=None, cost=None))) == [(None, ZERO)]

    def test_another_asset_or_another_receiver_brings_nothing(self):
        assert _entries(_transfer(asset=Y), _transfer(receiver=C)) == []

    @pytest.mark.parametrize(
        ("covering", "expected"),
        [
            pytest.param("1", [], id="all-buys-back"),
            # A quarter of the units buys back a short of the receiver: it keeps three quarters of the 600.
            pytest.param("0.25", [(Decimal("450"), ZERO)], id="a-quarter-buys-back"),
        ],
    )
    def test_units_that_buy_back_a_short_bring_nothing_in(self, covering, expected):
        assert _amounts(_entries(_transfer(covering_share=Decimal(covering)))) == expected


class TestATransferThatOpensAShort:
    """10 units that cost 200 and are worth 220 on arrival, sent by a broker that does not own them."""

    def test_the_sender_s_short_stands_on_the_value_on_arrival(self):
        """The basis, 200, entered when they left (``acquisitions``); on arrival the 20 they gained on the way."""
        entries = _entries(_not_owned(), broker=A, bought=[(MIDDLE, Decimal("200"))])

        assert contributions.period_base(ZERO, [entry.amount for entry in entries]) == Decimal("220")

    def test_part_owned_only_the_rest_is_short(self):
        """4 of the 10 owned: the 6 owed are worth 132, on a basis of 120."""
        assert contributions.shorted_value(_not_owned(owned="4")) == Decimal("132")
        assert _amounts(_entries(_not_owned(owned="4"), broker=A)) == [(Decimal("12"), Decimal("12"))]

    def test_units_nobody_owned_are_new_money_at_the_receiver(self):
        """No start value holds them: all 220 without any owned, 132 of them with 4 owned."""
        assert _amounts(_entries(_not_owned())) == [(Decimal("220"), Decimal("220"))]
        assert _amounts(_entries(_not_owned(owned="4"))) == [(Decimal("220"), Decimal("132"))]

    @pytest.mark.parametrize("when", [{"departure": FROM}, {"arrival": AFTER_TO}], ids=["left-by-the-start-day", "in-transit-at-the-end"])
    def test_not_split_it_adds_nothing_to_the_sender(self, when):
        assert _entries(_not_owned(**when), broker=A) == []

    def test_the_split_between_the_two_brokers_is_the_same_as_for_owned_units(self):
        """The tract is worth 20 whoever owned the units: +20 to the sender, −20 to the receiver, 0 together."""
        assert contributions.transfer_tract_adjustments([_not_owned()], FROM, TO) == {(A, X): Decimal("20"), (B, X): Decimal("-20")}


def _move(kind: str, on: date, quantity: str, cost: str | None = None, currency: str = "EUR") -> CostMovement:
    movement_kind = CostMovementKind.ACQUISITION if Decimal(quantity) > 0 else CostMovementKind.REDUCTION
    return CostMovement(movement_id=None, transaction_type=kind, date=on, kind=movement_kind, quantity=Decimal(quantity), cost_amount=None if cost is None else Decimal(cost), cost_currency=None if cost is None else currency)


async def _acquired(*moves: CostMovement, transfers: Iterable[InternalAssetTransfer] = ()) -> list[tuple[date, Decimal | None]]:
    """What entered broker B, from the real average-cost fold."""
    costs = await compute_average_costs(None, [CostPosition(key=(X, B), asset_currency="EUR", movements=moves)], report_currency="EUR", asset_leg=False)
    return contributions.acquisitions_from_average_costs(costs, transfers).get((B, X), [])


@pytest.mark.asyncio
class TestAcquisitions:
    async def test_a_purchase_at_its_cost_a_reward_at_its_value_a_sale_never(self):
        moves = (_move("BUY", BEFORE, "10", "1000"), _move("SELL", AFTER_FROM, "-4", "500"), _move("REWARD", MIDDLE, "1", "110"))

        assert await _acquired(*moves) == [(BEFORE, Decimal("1000")), (MIDDLE, Decimal("110"))]

    async def test_free_units_bring_nothing_in_and_units_of_unknown_cost_an_unknown(self):
        """The two must never be confused: a known 0 is all gain, an unknown cost is no percentage."""
        assert await _acquired(_move("ADJUSTMENT", MIDDLE, "1", "0")) == []
        assert await _acquired(_move("ADJUSTMENT", MIDDLE, "1")) == [(MIDDLE, None)]

    async def test_a_cost_with_no_exchange_rate_is_unknown(self, monkeypatch):
        async def no_rates(_session, requests, **_options):
            return [None] * len(requests), []

        monkeypatch.setattr(average_cost, "convert_bulk", no_rates)
        assert await _acquired(_move("BUY", MIDDLE, "1", "100", "USD")) == [(MIDDLE, None)]

    async def test_a_short_enters_at_what_its_sale_brought_in_and_buying_back_adds_nothing(self):
        moves = (_move("SELL", FROM, "-10", "1000"), _move("BUY", MIDDLE, "10", "900"))

        assert await _acquired(*moves) == [(FROM, Decimal("1000"))]

    async def test_a_sale_past_zero_enters_for_the_units_sold_short_and_a_purchase_past_zero_for_the_units_kept(self):
        """10 owned, 15 sold for 1 500: 5 short, 500. Then 20 bought for 2 400: 5 buy back, 15 are kept, 1 800."""
        moves = (_move("BUY", BEFORE, "10", "1000"), _move("SELL", FROM, "-15", "1500"), _move("BUY", MIDDLE, "20", "2400"))

        assert await _acquired(*moves) == [(BEFORE, Decimal("1000")), (FROM, Decimal("500")), (MIDDLE, Decimal("1800"))]

    async def test_a_buy_back_of_unknown_cost_leaves_the_base_known(self):
        """It brings nothing in, so there is nothing unknown in the base: its result alone is."""
        assert await _acquired(_move("SELL", FROM, "-10", "1000"), _move("ADJUSTMENT", MIDDLE, "10")) == [(FROM, Decimal("1000"))]

    async def test_a_short_whose_sale_is_unknown_is_an_unknown(self):
        assert await _acquired(_move("ADJUSTMENT", MIDDLE, "-10")) == [(MIDDLE, None)]

    async def test_an_internal_arrival_is_left_to_the_transfers(self):
        """From another broker of the scope it is no purchase; from outside it enters at the cost it carries."""
        arrival = _move("TRANSFER", MIDDLE, "5", "500")

        assert await _acquired(arrival, transfers=[_transfer()]) == []
        assert await _acquired(arrival) == [(MIDDLE, Decimal("500"))]


# =============================================================================
# The base, and what stands on it
# =============================================================================


class TestPeriodBase:
    @pytest.mark.parametrize(
        ("start", "entered", "expected"),
        [
            pytest.param("1000", (), "1000", id="nothing-entered"),
            pytest.param("100", ("900",), "1000", id="start-and-a-purchase"),
            pytest.param("0", ("1000", "1100"), "2100", id="opened-in-the-period-twice"),
            pytest.param("-1000", ("500",), "1500", id="a-short-as-a-size"),
            pytest.param("0", (), "0", id="nothing-at-all"),
            pytest.param(None, ("900",), None, id="start-unknown"),
            pytest.param("100", ("900", None), None, id="an-entry-unknown"),
        ],
    )
    def test_the_size_of_the_start_and_all_that_entered(self, start, entered, expected):
        base = contributions.period_base(None if start is None else Decimal(start), [None if amount is None else Decimal(amount) for amount in entered])

        assert base == (None if expected is None else Decimal(expected))


class TestReturnOnBase:
    def test_a_fraction_to_four_decimals(self):
        assert contributions.return_on_base(Decimal("-200"), Decimal("1000")) == Decimal("-0.2000")
        assert contributions.return_on_base(Decimal("1"), Decimal("3")) == Decimal("0.3333")

    @pytest.mark.parametrize(("amount", "base"), [(None, "100"), ("100", None), ("100", "0")])
    def test_none_without_an_amount_or_a_base(self, amount, base):
        assert contributions.return_on_base(None if amount is None else Decimal(amount), None if base is None else Decimal(base)) is None


# =============================================================================
# transfer_tract: one broker's side
# =============================================================================


class TestTransferTract:
    """``transfer_tract(transfer, broker_id)``: what a counted transfer adds to the unrealized change of one of its two brokers —
    ``V − C`` to the sender, ``−(V − C)`` to the receiver. The position series (#48) and ``transfer_tract_adjustments`` read it
    from here instead of each writing the rule; red by absence until it exists (AttributeError when a case runs)."""

    @pytest.mark.parametrize("value, cost", [("600", "500"), ("400", "500"), ("500", "500"), ("0", "500")])
    def test_the_sender_gets_value_less_cost_and_the_receiver_the_opposite(self, value, cost):
        transfer = _transfer(value=value, cost=cost)

        assert contributions.transfer_tract(transfer, A) == Decimal(value) - Decimal(cost)
        assert contributions.transfer_tract(transfer, B) == Decimal(cost) - Decimal(value)

    def test_it_is_the_amount_transfer_tract_adjustments_gives_each_broker(self):
        transfers = [_transfer(sender=A, receiver=B, value="600", cost="500"), _transfer(sender=B, receiver=C, value="640", cost="500"), _transfer(sender=A, receiver=C, asset=Y, value="90", cost="100")]

        adjustments = contributions.transfer_tract_adjustments(transfers, FROM, TO)

        expected: dict[tuple[int, int], Decimal] = defaultdict(lambda: ZERO)
        for transfer in transfers:
            expected[(transfer.sender_broker_id, transfer.asset_id)] += contributions.transfer_tract(transfer, transfer.sender_broker_id)
            expected[(transfer.receiver_broker_id, transfer.asset_id)] += contributions.transfer_tract(transfer, transfer.receiver_broker_id)
        assert adjustments == dict(expected)
