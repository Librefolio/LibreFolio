"""
MF-H (workstream MF, lot H) — the holding window of a position, one module in the house.

Module under test: ``backend/app/services/financial_math/holding_window.py``, new. Three functions:

* ``quantity_moves(transactions, split_linked_ids)``: the quantity stream of one (broker, asset) position, one
  ``QuantityMove(date, order, quantity, split)`` per transaction, sorted by (date, id) — an id of None orders as 0 —
  ``quantity`` None read as 0, ``split`` True only for a transaction whose id is in ``split_linked_ids`` (an id of
  None never);
* ``oldest_open_lot_date(moves)``: the opening date of the oldest FIFO lot still open, None when nothing is open;
* ``closed_position_window(moves, dust=QUANTITY_DUST_THRESHOLD)``: ``(first opening, last close)``, the last close
  being the date the running quantity last fell from above ``dust`` to ``dust`` or below.

They replace ``portfolio_service._oldest_open_lot_date`` and ``portfolio_service._closed_position_window`` (HEAD
0fcbeb310), written out below as ``_head_oldest_open_lot_date`` and ``_head_closed_position_window``, verbatim but
for their names and type hints. One rule changes: the ADJUSTMENT of a stock split (a transaction linked to a SPLIT asset event)
rescales every open lot by ``(held + q) / held`` and keeps their dates, where HEAD opened a lot dated at the split
(``+q``) or consumed the oldest lots (``−q``). A split never opens nor closes a position in the window. An incoming
TRANSFER or ADJUSTMENT that is not a split still opens a lot dated at its arrival at that broker (D-MF2 (a)).

Green after MF-H, red on HEAD by absence: the module is imported while each test runs (``_holding_window()``),
never at module level, so the file collects on HEAD and every test fails there on ``ModuleNotFoundError``.

- ``TestParityOnSplitFreeStreams`` — on a corpus without splits the new functions give what HEAD's gave: each case
  pins the expected value, checks HEAD's algorithm gives it, then the new one. Same-day ordering by id, partial
  consumption, full close and reopen, transfer in and out, an ADJUSTMENT in, a dust residual (its window;
  its oldest open lot is MF-A7's, below), quantities of None and 0. A sale of more units than are owned at that point is
  aside (``SALES_PAST_THE_UNITS_OWNED``);
- ``TestSplitRescalesTheOpenLots`` — the change: a forward split keeps the date, a reverse split keeps it with lots
  5 / 5, a split with nothing open is ignored, a split then a full sale leaves nothing open; the same +10 without
  the split link is still an acquisition. Each case names HEAD's answer next to the new one;
- ``TestClosedPositionWindowIgnoresASplit`` — a reverse split on a tiny position is no close, a split on nothing is
  no opening, a split then a full sale closes on the sale;
- ``TestQuantityMoves`` — replay order, the split flag, a quantity of None.

MF-A5 adds ``exits_in(moves, date_from, end)``: how many outgoing quantity moves the position had in
``(date_from, end]``, a split's aside — what a closed position's base must cover (``contributions.closed_position_base``).
``TestExitsIn``, red on HEAD by absence (AttributeError): the window's bounds (``date_from`` exclusive, ``end``
inclusive, no ``date_from`` = from the beginning), each outgoing move counted once even on the same day, splits and
incoming or zero moves never counted.

MF-A7 gives ``oldest_open_lot_date(moves, dust=QUANTITY_DUST_THRESHOLD)`` the threshold ``closed_position_window``
already has: walking the open lots oldest first, the date is that of the lot at which the accumulated open quantity
first exceeds ``dust``, None when the whole position holds ``dust`` or less — the residual a sale leaves is set aside.
Before it (HEAD f2824c20d) the first open lot counted whatever its quantity; on a split-free stream that is
``_head_oldest_open_lot_date``, and with ``dust=0`` it is the new function. The two corpus cases of a dust residual now
expect None (``DUST_SET_ASIDE_BY_MF_A7`` keeps HEAD's D1), their window unchanged.

- ``TestDustResidualIsNotAnOpenLot`` — red on HEAD: a residual of 0.000001 before a new BUY gives the BUY's date, a
  residual at the threshold itself (0.00001) or below with nothing after it gives None, the threshold applies to the
  accumulated quantity of the oldest lots (0.000006 + 0.000006 open past it on the second lot, 0.000006 + 0.000004 does
  not), a reverse split that shrinks an old lot to dust sets it aside; green on HEAD too: a residual of 0.000011 is an
  open lot, a forward split that lifts a residual of 0.000004 above the threshold keeps its date;
- ``TestTheDustIsAParameterOfTheOldestOpenLot`` — red on HEAD by absence (TypeError, no ``dust``): ``dust=0`` is HEAD's
  rule on every stream above and on the corpus, a larger dust sets more aside, the default is the platform threshold.

MF-A10 gives ``quantity_moves(transactions, split_linked_ids, share=Decimal("1"))`` the owner's share of the broker
(``native_cash.effective_share``): every quantity is scaled by it, as the engine scales its own (``daily_state``:
``tx.quantity * ctxn.share``), so the dust threshold the windows apply is the one the rows apply to the engine's
quantity. Before it (HEAD 79d526d9d) the moves carried the raw quantity: on a broker owned at s < 1 a residual in
(dust, dust / s] was dust for the row and an open lot for the window.

- ``TestQuantityMovesAtTheOwnersShare`` — red on HEAD by absence (TypeError, no ``share``): the share scales every
  quantity and keeps dates, order and split flags; J's case — BUY 10 (2015), SELL 9.999988, BUY 5 (2024): 0.000012
  left, 0.000006 at half — dates from the 2024 BUY at half and from 2015 at the whole broker; BUY 10, SELL 9.999988
  closes on the sale at half and never at the whole broker; the default share is the whole broker on the corpus; a
  split at half still rescales and keeps the dates; a share of 0 moves nothing, as the engine's; ``exits_in`` counts
  the same at any positive share.

A position can be sold short, and then its quantity is below zero. The old functions could not read that: they dropped the
units sold past the ones owned. Now:

- ``TestSalesPastTheUnitsOwned`` — a sale entered before the purchase of the same day sells what that purchase brought in,
  so nothing is left open and nothing is short; a sale of more units than were ever owned leaves a short lot of its own day.
  Each case names the old answer next to the new one;
- ``TestTheDayOrder`` — on a day whose sales in id order would go past the units owned, what came in goes first; every
  other day, and one that starts with a short open, stays in id order;
- ``TestAShortPosition`` — a sale opens lots, a purchase closes the oldest first, one move can close a position and open the
  opposite one, a split rescales the units owed and keeps their dates;
- ``TestExitsOfAShort`` — a purchase that buys back is an exit, the sale that opened the short is not.

PF-C8 adds ``lowest_quantity_between(moves, start, end)``: the lowest quantity at the END of a day, on the days from
``start`` to ``end``, both included — the nominal a holder kept without a break. ``TestLowestQuantityBetween``, red before
it by absence (AttributeError): the seven cases of the plan's table, the two bounds, the moves of one day summed before
the balance is read, never below zero, an ``end`` before ``start``.

Pure: no database, no server, no network.
"""

from __future__ import annotations

import importlib
from collections import deque
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from types import ModuleType

import pytest

from backend.app.services.platform.data_quality_thresholds import QUANTITY_DUST_THRESHOLD

HOLDING_WINDOW_MODULE = "backend.app.services.financial_math.holding_window"

D1 = date(2024, 1, 2)
D2 = date(2024, 2, 5)
D3 = date(2024, 3, 4)
D4 = date(2024, 4, 2)
D5 = date(2024, 5, 6)


def _holding_window() -> ModuleType:
    """``financial_math/holding_window.py``, imported when a test runs: until MF-H it does not exist."""
    return importlib.import_module(HOLDING_WINDOW_MODULE)


@dataclass(frozen=True)
class _Tx:
    """What the window reads of a transaction: its date, its id (replay order within a day) and its signed quantity."""

    date: date
    id: int | None
    quantity: Decimal | None


def _tx(day: date, tx_id: int | None, quantity: str | None) -> _Tx:
    return _Tx(date=day, id=tx_id, quantity=None if quantity is None else Decimal(quantity))


# =============================================================================
# HEAD's algorithms (portfolio_service.py @ 0fcbeb310), verbatim but for their names and type hints
# =============================================================================


def _head_oldest_open_lot_date(txns: list[_Tx]) -> date | None:
    """``portfolio_service._oldest_open_lot_date`` at HEAD: every positive move opens a lot, a split's too."""
    open_lots: deque[tuple[date, Decimal]] = deque()
    for tx in sorted(txns, key=lambda t: (t.date, t.id or 0)):
        qty = tx.quantity or Decimal("0")
        if qty > 0:
            open_lots.append((tx.date, qty))
        elif qty < 0:
            remaining = -qty
            while remaining > 0 and open_lots:
                lot_date, lot_qty = open_lots[0]
                if lot_qty > remaining:
                    open_lots[0] = (lot_date, lot_qty - remaining)
                    remaining = Decimal("0")
                else:
                    remaining -= lot_qty
                    open_lots.popleft()
    return open_lots[0][0] if open_lots else None


def _head_closed_position_window(txns: list[_Tx]) -> tuple[date | None, date | None]:
    """``portfolio_service._closed_position_window`` at HEAD: a split opens and closes like any other move."""
    open_date: date | None = None
    last_close: date | None = None
    running = Decimal("0")
    for tx in sorted(txns, key=lambda t: (t.date, t.id or 0)):
        qty = tx.quantity or Decimal("0")
        prev = running
        running += qty
        if qty > 0 and open_date is None:
            open_date = tx.date
        if qty < 0 and prev > QUANTITY_DUST_THRESHOLD and running <= QUANTITY_DUST_THRESHOLD:
            last_close = tx.date
    return open_date, last_close


def _oldest(txns: list[_Tx], split_ids: tuple[int, ...] = ()) -> date | None:
    module = _holding_window()
    return module.oldest_open_lot_date(module.quantity_moves(txns, set(split_ids)))


def _window(txns: list[_Tx], split_ids: tuple[int, ...] = ()) -> tuple[date | None, date | None]:
    module = _holding_window()
    return module.closed_position_window(module.quantity_moves(txns, set(split_ids)))


# =============================================================================
# Parity: on a stream without splits nothing changes
# =============================================================================

# name -> (transactions, often given out of order on purpose, expected oldest open lot date, expected window)
SPLIT_FREE_CORPUS: dict[str, tuple[list[_Tx], date | None, tuple[date | None, date | None]]] = {
    "empty": ([], None, (None, None)),
    "one-buy": ([_tx(D1, 1, "10")], D1, (D1, None)),
    # BUY 10, BUY 10, SELL 15: the first lot is gone, 5 left of the second.
    "partial-consumption": ([_tx(D3, 3, "-15"), _tx(D1, 1, "10"), _tx(D2, 2, "10")], D2, (D1, None)),
    # BUY 10, SELL 4, SELL 3: 3 left of the only lot.
    "partial-sales-of-one-lot": ([_tx(D2, 2, "-4"), _tx(D3, 3, "-3"), _tx(D1, 1, "10")], D1, (D1, None)),
    # BUY 10, SELL 10 (closed), BUY 5: the open lot is the reopening; the first opening and the close stay.
    "full-close-and-reopen": ([_tx(D3, 3, "5"), _tx(D2, 2, "-10"), _tx(D1, 1, "10")], D3, (D1, D2)),
    "full-close": ([_tx(D2, 2, "-10"), _tx(D1, 1, "10")], None, (D1, D2)),
    # Same day, SELL (id 1) entered before BUY (id 2) with nothing owned: what came in goes first, so the 5 bought are the 5
    # sold. Nothing is left open, and nothing was sold short.
    "same-day-sell-before-buy-by-id": ([_tx(D1, 2, "5"), _tx(D1, 1, "-5")], None, (D1, D1)),
    # BUY 5 on D1; on D2 SELL 5 (id 2) then BUY 5 (id 3): closed on D2 and reopened the same day.
    "same-day-close-and-reopen-by-id": ([_tx(D2, 3, "5"), _tx(D2, 2, "-5"), _tx(D1, 1, "5")], D2, (D1, D2)),
    # The other way round on D2: BUY 5 (id 2) then SELL 5 (id 3) — FIFO sells the D1 lot, never closed.
    "same-day-buy-before-sell-by-id": ([_tx(D2, 3, "-5"), _tx(D2, 2, "5"), _tx(D1, 1, "5")], D2, (D1, None)),
    # An id of None orders as 0, so the SELL without id comes before the BUY id 1 of the same day: the same case.
    "id-none-orders-first": ([_tx(D1, 1, "5"), _tx(D1, None, "-5")], None, (D1, D1)),
    # A transfer in opens a lot dated at its arrival here (D-MF2 (a)); a transfer out consumes the oldest.
    "transfer-in-then-out": ([_tx(D3, 3, "-4"), _tx(D2, 2, "10"), _tx(D1, 1, "3")], D2, (D1, None)),
    "transfer-in-only": ([_tx(D2, 7, "10")], D2, (D2, None)),
    "transfer-out-whole-then-back": ([_tx(D1, 1, "10"), _tx(D2, 2, "-10"), _tx(D4, 4, "10")], D4, (D1, D2)),
    # An ADJUSTMENT in (not a split) opens a lot like a BUY.
    "adjustment-in": ([_tx(D1, 1, "10"), _tx(D2, 2, "5"), _tx(D3, 3, "-12")], D2, (D1, None)),
    # SELL 12 of 10 owned: the 10 are closed on D2, and the 2 not owned are a short opened on D2.
    "oversell": ([_tx(D1, 1, "10"), _tx(D2, 2, "-12")], D2, (D1, D2)),
    # BUY 1, SELL 0.999998: a residual of 0.000002 is a close for the window and, since MF-A7, no open lot — a residual
    # of dust or less is set aside (HEAD: the D1 lot still open, see DUST_SET_ASIDE_BY_MF_A7).
    "dust-residual": ([_tx(D1, 1, "1"), _tx(D2, 2, "-0.999998")], None, (D1, D2)),
    # The tranches of a CROWDFUND redemption: 8 × 0.031102 + 0.751182 against 1 bought, 0.000002 left — set aside too.
    "dust-residual-in-tranches": ([_tx(D1, 1, "1")] + [_tx(D2, 10 + index, "-0.031102") for index in range(8)] + [_tx(D3, 30, "-0.751182")], None, (D1, D3)),
    # Quantities of None and 0 move nothing.
    "none-and-zero-quantities": ([_tx(D1, 1, None), _tx(D2, 2, "0"), _tx(D3, 3, "4")], D3, (D3, None)),
}

# MF-A7: the corpus cases whose oldest open lot date departs from HEAD's, with HEAD's — a residual of dust or less set
# aside. Their window is still HEAD's; their new date is checked by TestDustResidualIsNotAnOpenLot.
DUST_SET_ASIDE_BY_MF_A7: dict[str, date] = {"dust-residual": D1, "dust-residual-in-tranches": D1}

# The corpus cases with a sale past the units owned when it replays, with the old functions' answers (oldest open lot date,
# window): they sold nothing, or dropped the units past the ones owned. The new answers are the corpus's.
SALES_PAST_THE_UNITS_OWNED: dict[str, tuple[date | None, tuple[date | None, date | None]]] = {
    "same-day-sell-before-buy-by-id": (D1, (D1, None)),
    "id-none-orders-first": (D1, (D1, None)),
    "oversell": (None, (D1, D2)),
}
NEVER_PAST_THE_UNITS_OWNED = {name: case for name, case in SPLIT_FREE_CORPUS.items() if name not in SALES_PAST_THE_UNITS_OWNED}
OLDEST_PARITY_CORPUS = {name: case for name, case in NEVER_PAST_THE_UNITS_OWNED.items() if name not in DUST_SET_ASIDE_BY_MF_A7}


class TestParityOnSplitFreeStreams:
    @pytest.mark.parametrize("txns, expected_oldest, expected_window", list(OLDEST_PARITY_CORPUS.values()), ids=list(OLDEST_PARITY_CORPUS))
    def test_oldest_open_lot_date_is_heads(self, txns, expected_oldest, expected_window):
        """The expected date, from HEAD's algorithm and from the new one (the dust residuals aside: MF-A7)."""
        assert _head_oldest_open_lot_date(txns) == expected_oldest, "the case is not what HEAD gave: fix the corpus"
        assert _oldest(txns) == expected_oldest

    @pytest.mark.parametrize("txns, expected_oldest, expected_window", list(NEVER_PAST_THE_UNITS_OWNED.values()), ids=list(NEVER_PAST_THE_UNITS_OWNED))
    def test_closed_position_window_is_heads(self, txns, expected_oldest, expected_window):
        """The expected (first opening, last close), from HEAD's algorithm and from the new one."""
        assert _head_closed_position_window(txns) == expected_window, "the case is not what HEAD gave: fix the corpus"
        assert _window(txns) == expected_window

    @pytest.mark.parametrize("txns, expected_oldest, expected_window", list(SPLIT_FREE_CORPUS.values()), ids=list(SPLIT_FREE_CORPUS))
    def test_split_ids_of_other_transactions_change_nothing(self, txns, expected_oldest, expected_window):
        """Split ids that belong to no transaction of the stream leave it a split-free stream."""
        assert (_oldest(txns, split_ids=(998, 999)), _window(txns, split_ids=(998, 999))) == (expected_oldest, expected_window)

    def test_the_dust_is_a_parameter(self):
        """With no dust tolerance the residual of 0.000002 is no close; the default is the platform threshold."""
        module = _holding_window()
        moves = module.quantity_moves([_tx(D1, 1, "1"), _tx(D2, 2, "-0.999998")], set())

        assert module.closed_position_window(moves, dust=Decimal("0")) == (D1, None)
        assert module.closed_position_window(moves) == module.closed_position_window(moves, dust=QUANTITY_DUST_THRESHOLD) == (D1, D2)


# =============================================================================
# Sales past the units owned, and the positions sold short
# =============================================================================


class TestSalesPastTheUnitsOwned:
    @pytest.mark.parametrize("name", list(SALES_PAST_THE_UNITS_OWNED))
    def test_the_old_answer_and_the_new_one(self, name):
        """On the first two the net quantity is 0, yet the old functions kept a lot of 5 open; on the third they lost the 2
        units owed."""
        txns, expected_oldest, expected_window = SPLIT_FREE_CORPUS[name]
        old_oldest, old_window = SALES_PAST_THE_UNITS_OWNED[name]
        assert (_head_oldest_open_lot_date(txns), _head_closed_position_window(txns)) == (old_oldest, old_window), "precondition: the old answers"

        assert (_oldest(txns), _window(txns)) == (expected_oldest, expected_window)

    @pytest.mark.parametrize("bought", [pytest.param("5", id="part"), pytest.param("12", id="more-than-the-sale")])
    def test_a_sale_entered_before_the_days_purchase_is_no_short(self, bought):
        """3 owned from D1; on D2 a SELL of 7 (id 2) and a BUY (id 3) of 5 or of 12: the sale takes the 3, then 4 of the
        day's purchase, whose rest of 1 or of 8 is a lot of D2. Never closed: with what came in first the units go 8 → 1,
        or 15 → 8."""
        txns = [_tx(D1, 1, "3"), _tx(D2, 2, "-7"), _tx(D2, 3, bought)]

        assert _oldest(txns) == D2
        assert _window(txns) == (D1, None)

    def test_a_sale_past_what_the_day_brought_in_too_is_short(self):
        """SELL 12 (id 1) and BUY 5 (id 2) on D1: the 5 are sold, the other 7 are owed since D1."""
        txns = [_tx(D1, 1, "-12"), _tx(D1, 2, "5")]

        assert _oldest(txns) == D1
        assert _oldest([*txns, _tx(D2, 3, "7")]) is None, "the 7 bought on D2 are the ones owed"


class TestTheDayOrder:
    @staticmethod
    def _orders(txns: list[_Tx]) -> list[int]:
        return [move.order for move in _holding_window().quantity_moves(txns, set())]

    def test_what_came_in_goes_first_only_on_the_day_that_needs_it(self):
        """D2 sells 5 of the 10 owned, then buys: in id order. D3 would sell 20 of 9: the purchases go first, each side
        still by id."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "-5"), _tx(D2, 3, "4"), _tx(D3, 4, "-12"), _tx(D3, 5, "6"), _tx(D3, 6, "-8"), _tx(D3, 7, "5")]

        assert self._orders(txns) == [1, 2, 3, 5, 7, 4, 6]

    def test_a_sale_of_exactly_the_units_owned_moves_nothing(self):
        assert self._orders([_tx(D1, 1, "10"), _tx(D2, 2, "-10"), _tx(D2, 3, "10")]) == [1, 2, 3]

    def test_a_day_that_starts_with_a_short_open_stays_in_id_order(self):
        assert self._orders([_tx(D1, 1, "-10"), _tx(D2, 2, "-5"), _tx(D2, 3, "20")]) == [1, 2, 3]


class TestAShortPosition:
    def test_a_sale_of_units_not_owned_opens_a_lot_of_its_day(self):
        txns = [_tx(D1, 1, "-10")]

        assert _oldest(txns) == D1
        assert _window(txns) == (D1, None)

    @pytest.mark.parametrize(
        ("bought", "expected"),
        [
            pytest.param("4", D1, id="part-of-the-first-lot"),
            pytest.param("10", D2, id="the-first-lot-exactly"),
            pytest.param("12", D2, id="into-the-second-lot"),
        ],
    )
    def test_a_purchase_buys_back_the_oldest_lot_first(self, bought, expected):
        """10 sold short on D1, 5 on D2: still short after the purchase of D3, so never closed."""
        txns = [_tx(D1, 1, "-10"), _tx(D2, 2, "-5"), _tx(D3, 3, bought)]

        assert _oldest(txns) == expected
        assert _window(txns) == (D1, None)

    def test_bought_back_whole_it_is_closed_on_that_day(self):
        txns = [_tx(D1, 1, "-10"), _tx(D2, 2, "-5"), _tx(D3, 3, "15")]

        assert _oldest(txns) is None
        assert _window(txns) == (D1, D3)

    def test_a_dust_residual_of_a_short_is_no_open_lot(self):
        """0.000002 still owed: closed. 0.00002: open."""
        closed, still_open = ([_tx(D1, 1, "-10"), _tx(D2, 2, bought)] for bought in ("9.999998", "9.99998"))

        assert (_oldest(closed), _window(closed)) == (None, (D1, D2))
        assert (_oldest(still_open), _window(still_open)) == (D1, (D1, None))

    @pytest.mark.parametrize(
        "first, second",
        [pytest.param("10", "-15", id="owned-then-short"), pytest.param("-10", "15", id="short-then-owned")],
    )
    def test_one_move_closes_a_position_and_opens_the_opposite_one(self, first, second):
        """The first position is closed on D2 and the 5 units past it are a lot of D2: 5 the other way on D3 leave nothing."""
        txns = [_tx(D1, 1, first), _tx(D2, 2, second)]
        back = _tx(D3, 3, "5" if second.startswith("-") else "-5")

        assert (_oldest(txns), _window(txns)) == (D2, (D1, D2))
        assert (_oldest([*txns, back]), _window([*txns, back])) == (None, (D1, D3))

    @pytest.mark.parametrize(
        ("split", "bought", "expected"),
        [
            # 2:1, 20 more owed: lots of 20 and 20.
            pytest.param("-20", "19.99", D1, id="forward-the-first-lot-is-twenty"),
            pytest.param("-20", "20", D2, id="forward-the-first-lot-bought-back"),
            # 1:2, 10 fewer owed: lots of 5 and 5.
            pytest.param("10", "4.99", D1, id="reverse-the-first-lot-is-five"),
            pytest.param("10", "5", D2, id="reverse-the-first-lot-bought-back"),
        ],
    )
    def test_a_split_rescales_the_units_owed_and_keeps_their_dates(self, split, bought, expected):
        """10 sold short on D1 and 10 on D2, the split on D3, a purchase on D4 that shows how large the D1 lot is."""
        txns = [_tx(D1, 1, "-10"), _tx(D2, 2, "-10"), _tx(D3, 3, split), _tx(D4, 4, bought)]

        assert _oldest(txns, split_ids=(3,)) == expected
        assert _window(txns, split_ids=(3,)) == (D1, None)

    def test_at_the_owners_share_the_dates_are_the_same(self):
        module = _holding_window()
        moves = module.quantity_moves([_tx(D1, 1, "-10"), _tx(D2, 2, "-5"), _tx(D3, 3, "10")], set(), share=Decimal("0.5"))

        assert [move.quantity for move in moves] == [Decimal("-5"), Decimal("-2.5"), Decimal("5")]
        assert module.oldest_open_lot_date(moves) == D2

    def test_a_coupon_is_paid_on_owned_units_only(self):
        """A short opened on D1 and bought back past zero on D2: held from D2, 5 units."""
        module = _holding_window()
        short, crossing = module.quantity_moves([_tx(D1, 1, "-10"), _tx(D2, 2, "15")], set())

        assert module.holding_spans([short]) == []
        assert [(span.start, span.through, span.quantity) for span in module.holding_spans([short, crossing])] == [(D2, None, Decimal("5"))]


# =============================================================================
# The change: a split rescales the open lots and keeps their dates
# =============================================================================


class TestSplitRescalesTheOpenLots:
    def test_a_forward_split_keeps_the_buy_date(self):
        """BUY 10 on D1, split +10 on D2, SELL 15 on D3: the 20 units are one lot of D1, 5 left of it.
        HEAD opened a lot of 10 on D2 and sold the D1 lot first: D2."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "10"), _tx(D3, 3, "-15")]

        assert _oldest(txns, split_ids=(2,)) == D1
        assert _head_oldest_open_lot_date(txns) == D2

    def test_a_reverse_split_keeps_the_buy_date_with_lots_halved(self):
        """BUY 10 on D1, BUY 10 on D2, split −10 on D3: lots of 5 (D1) and 5 (D2), so D1.
        HEAD consumed the D1 lot with the −10: D2."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "10"), _tx(D3, 3, "-10")]

        assert _oldest(txns, split_ids=(3,)) == D1
        assert _head_oldest_open_lot_date(txns) == D2

    @pytest.mark.parametrize(
        "sold, expected",
        [
            # 4.99 of the D1 lot of 5: 0.01 of it left.
            pytest.param("-4.99", D1, id="sell-less-than-the-first-lot"),
            # The whole D1 lot of 5: the D2 lot is next.
            pytest.param("-5", D2, id="sell-the-first-lot-exactly"),
            # 5 + 4.99: 0.01 of the D2 lot left.
            pytest.param("-9.99", D2, id="sell-into-the-second-lot"),
            pytest.param("-10", None, id="sell-everything"),
        ],
    )
    def test_the_reverse_split_lots_are_five_and_five(self, sold, expected):
        """After BUY 10 (D1), BUY 10 (D2), split −10 (D3), a SELL on D4 proves the lots are 5 and 5:
        the factor (20 − 10) / 20 = 0.5 applies to each lot."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "10"), _tx(D3, 3, "-10"), _tx(D4, 4, sold)]

        assert _oldest(txns, split_ids=(3,)) == expected

    def test_the_forward_split_factor_applies_to_every_lot(self):
        """BUY 10 (D1), BUY 30 (D2), split 3:1 +80 on D3: lots of 30 (D1) and 90 (D2). SELL 30 on D4 empties the D1
        lot exactly, SELL 29.99 leaves 0.01 of it."""
        stream = [_tx(D1, 1, "10"), _tx(D2, 2, "30"), _tx(D3, 3, "80")]

        assert _oldest(stream + [_tx(D4, 4, "-30")], split_ids=(3,)) == D2
        assert _oldest(stream + [_tx(D4, 4, "-29.99")], split_ids=(3,)) == D1

    def test_a_split_with_nothing_open_is_ignored(self):
        """A split +10 on D1 with nothing held opens nothing: alone, nothing is open; with a BUY on D2 after it, the
        BUY's lot is the oldest. HEAD opened a lot of 10 on D1."""
        alone = [_tx(D1, 1, "10")]
        then_buy = [_tx(D1, 1, "10"), _tx(D2, 2, "5")]

        assert _oldest(alone, split_ids=(1,)) is None
        assert _oldest(then_buy, split_ids=(1,)) == D2
        assert (_head_oldest_open_lot_date(alone), _head_oldest_open_lot_date(then_buy)) == (D1, D1)

    def test_a_split_after_a_full_close_is_ignored(self):
        """BUY 10, SELL 10, then a split +10 on D3 on nothing: still nothing open (HEAD: a lot of D3)."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "-10"), _tx(D3, 3, "10")]

        assert _oldest(txns, split_ids=(3,)) is None
        assert _head_oldest_open_lot_date(txns) == D3

    def test_a_split_then_a_full_sale_leaves_nothing_open(self):
        """BUY 10 (D1), split +10 (D2), SELL 20 (D3): nothing open, as on HEAD."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "10"), _tx(D3, 3, "-20")]

        assert _oldest(txns, split_ids=(2,)) is None
        assert _head_oldest_open_lot_date(txns) is None

    def test_a_reverse_split_that_takes_everything_leaves_nothing_open(self):
        """BUY 10 (D1), a split −10 (D2): no quantity left after it, so no lot."""
        assert _oldest([_tx(D1, 1, "10"), _tx(D2, 2, "-10")], split_ids=(2,)) is None

    def test_the_same_plus_ten_without_the_split_link_is_an_acquisition(self):
        """The control of the forward split: the same stream with no split id, the +10 of D2 opens a lot of D2 and
        the SELL 15 empties the D1 lot first — D2, as HEAD gave for every +10."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "10"), _tx(D3, 3, "-15")]

        assert _oldest(txns) == D2
        assert _oldest(txns, split_ids=(99,)) == D2


# =============================================================================
# closed_position_window: a split never opens nor closes
# =============================================================================


class TestClosedPositionWindowIgnoresASplit:
    def test_a_reverse_split_on_a_tiny_position_is_no_close(self):
        """BUY 0.00002 (D1), split 1:4 −0.000015 (D2): 0.000005 is left, under the dust threshold, but a split never
        closes — (D1, None). HEAD read it as a close on D2."""
        txns = [_tx(D1, 1, "0.00002"), _tx(D2, 2, "-0.000015")]
        assert Decimal("0.000005") <= QUANTITY_DUST_THRESHOLD < Decimal("0.00002"), "precondition: the split crosses the threshold"

        assert _window(txns, split_ids=(2,)) == (D1, None)
        assert _head_closed_position_window(txns) == (D1, D2)

    def test_a_split_on_nothing_is_no_opening(self):
        """A split +10 on D1 with nothing held, a BUY on D2: the position opens on D2. HEAD opened it on D1."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "5")]

        assert _window(txns, split_ids=(1,))[0] == D2
        assert _head_closed_position_window(txns)[0] == D1

    def test_a_split_then_a_full_sale_closes_on_the_sale(self):
        """BUY 10 (D1), split +10 (D2), SELL 20 (D3): (D1, D3), as on HEAD."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "10"), _tx(D3, 3, "-20")]

        assert _window(txns, split_ids=(2,)) == (D1, D3)
        assert _head_closed_position_window(txns) == (D1, D3)

    def test_a_reverse_split_then_a_full_sale_closes_on_the_sale(self):
        """BUY 10 (D1), split −5 (D2), SELL 5 (D3): (D1, D3). The −5 left 5, above the threshold, so HEAD gave the
        same."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "-5"), _tx(D3, 3, "-5")]

        assert _window(txns, split_ids=(2,)) == (D1, D3)
        assert _head_closed_position_window(txns) == (D1, D3)


# =============================================================================
# quantity_moves
# =============================================================================


class TestQuantityMoves:
    def test_replay_order_is_date_then_id(self):
        """Given out of order: by date, then by id within a day, an id of None as 0."""
        module = _holding_window()
        txns = [_tx(D2, 5, "1"), _tx(D1, 9, "2"), _tx(D1, 3, "3"), _tx(D1, None, "4")]

        moves = module.quantity_moves(txns, set())

        assert [(move.date, move.order, move.quantity) for move in moves] == [(D1, 0, Decimal("4")), (D1, 3, Decimal("3")), (D1, 9, Decimal("2")), (D2, 5, Decimal("1"))]

    def test_the_split_flag_follows_the_ids(self):
        """Only the ids given are splits; a transaction with no id never is, even with None among the ids."""
        module = _holding_window()
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "10"), _tx(D2, None, "3"), _tx(D3, 3, "-15")]

        moves = module.quantity_moves(txns, [2, None])

        assert [(move.order, move.split) for move in moves] == [(1, False), (0, False), (2, True), (3, False)]

    def test_a_quantity_of_none_is_zero(self):
        module = _holding_window()

        (move,) = module.quantity_moves([_tx(D1, 1, None)], set())

        assert move.quantity == Decimal("0") and isinstance(move.quantity, Decimal)
        assert move.split is False

    def test_no_transaction_no_move(self):
        assert _holding_window().quantity_moves([], {1, 2}) == []


# =============================================================================
# exits_in (MF-A5): the outgoing moves of a period
# =============================================================================


def _exits(txns: list[_Tx], date_from: date | None, end: date, split_ids: tuple[int, ...] = ()) -> int:
    module = _holding_window()
    return module.exits_in(module.quantity_moves(txns, set(split_ids)), date_from, end)


class TestExitsIn:
    # BUY 10 on D1, then one SELL of 1 on each of D2, D3, D4, D5.
    ONE_EXIT_A_DAY = [_tx(D1, 1, "10"), _tx(D2, 2, "-1"), _tx(D3, 3, "-1"), _tx(D4, 4, "-1"), _tx(D5, 5, "-1")]

    @pytest.mark.parametrize(
        ("date_from", "end", "expected"),
        [
            # (D2, D4]: the exit on D2 is the start state's, the one on D4 the period's.
            pytest.param(D2, D4, 2, id="from-exclusive-end-inclusive"),
            pytest.param(D1, D5, 4, id="all-four"),
            pytest.param(D3, D3, 0, id="empty-window"),
            pytest.param(D4, D5, 1, id="last-day-only"),
            pytest.param(D5, D5, 0, id="after-the-last-exit"),
            # No date_from: from the beginning.
            pytest.param(None, D3, 2, id="no-start"),
            pytest.param(None, D1, 0, id="no-start-before-any-exit"),
        ],
    )
    def test_the_window_bounds(self, date_from, end, expected):
        assert _exits(self.ONE_EXIT_A_DAY, date_from, end) == expected

    def test_every_outgoing_move_counts_once(self):
        """A SELL, a TRANSFER out and an ADJUSTMENT out on the same day: three exits — the quantity stream cannot tell
        them apart, and each must be covered by the base."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "-3"), _tx(D2, 3, "-3"), _tx(D2, 4, "-4")]

        assert _exits(txns, D1, D2) == 3

    def test_a_split_is_no_exit(self):
        """A reverse split (−10) between two SELLs: two exits. Without the split link the same −10 is a third."""
        txns = [_tx(D1, 1, "20"), _tx(D2, 2, "-5"), _tx(D3, 3, "-10"), _tx(D4, 4, "-5")]

        assert _exits(txns, D1, D4, split_ids=(3,)) == 2
        assert _exits(txns, D1, D4) == 3

    def test_incoming_and_zero_moves_are_no_exit(self):
        """BUYs, a TRANSFER in, a forward split and quantities of 0 or None: no exit."""
        txns = [_tx(D2, 1, "10"), _tx(D3, 2, "5"), _tx(D3, 3, "15"), _tx(D4, 4, "0"), _tx(D4, 5, None)]

        assert _exits(txns, D1, D5, split_ids=(3,)) == 0

    def test_no_move_no_exit(self):
        assert _holding_window().exits_in([], D1, D5) == 0


class TestExitsOfAShort:
    def test_a_purchase_that_buys_back_is_an_exit_and_the_sales_are_not(self):
        """10 and 5 sold short on D1 and D2, 4 and 11 bought back on D3 and D4: two exits."""
        txns = [_tx(D1, 1, "-10"), _tx(D2, 2, "-5"), _tx(D3, 3, "4"), _tx(D4, 4, "11")]

        assert _exits(txns, None, D5) == 2
        assert _exits(txns, D3, D4) == 1, "the start day is out, the end day in"

    @pytest.mark.parametrize("first, second", [("10", "-15"), ("-10", "15")], ids=["owned-then-short", "short-then-owned"])
    def test_a_move_past_zero_is_one_exit(self, first, second):
        """It closes the first position; the units past it only open the other."""
        txns = [_tx(D1, 1, first), _tx(D2, 2, second)]

        assert _exits(txns, None, D5) == 1

    def test_a_split_of_a_short_is_no_exit(self):
        """A reverse split takes 5 off the 10 owed: units come in, and no purchase bought them back."""
        txns = [_tx(D1, 1, "-10"), _tx(D2, 2, "5"), _tx(D3, 3, "5")]

        assert _exits(txns, None, D5, split_ids=(2,)) == 1
        assert _exits(txns, None, D5) == 2, "without the split link the same 5 are a buy-back"


# =============================================================================
# MF-A7: a dust residual is no open lot
# =============================================================================


def _oldest_with(txns: list[_Tx], dust: Decimal, split_ids: tuple[int, ...] = ()) -> date | None:
    module = _holding_window()
    return module.oldest_open_lot_date(module.quantity_moves(txns, set(split_ids)), dust=dust)


def _tiny_lots(credited: str) -> list[_Tx]:
    """BUY 1 (D1), SELL 0.999994 (D2): 0.000006 left of the D1 lot; an ADJUSTMENT in of ``credited`` (D3, a fractional
    credit) opens a second tiny lot; BUY 5 (D4) a third."""
    return [_tx(D1, 1, "1"), _tx(D2, 2, "-0.999994"), _tx(D3, 3, credited), _tx(D4, 4, "5")]


# Split-free streams whose oldest open lot date MF-A7 moves; HEAD gave D1 for each.
DUST_STREAMS: dict[str, list[_Tx]] = {
    # 0.000001 left of the D1 lot, then BUY 5 (D3).
    "residual-before-a-buy": [_tx(D1, 1, "10"), _tx(D2, 2, "-9.999999"), _tx(D3, 3, "5")],
    "residual-alone": [_tx(D1, 1, "10"), _tx(D2, 2, "-9.999999")],
    # 0.00001 left: the threshold itself.
    "residual-at-the-threshold": [_tx(D1, 1, "10"), _tx(D2, 2, "-9.99999")],
    "tiny-lots-past-the-threshold": _tiny_lots("0.000006"),
    "tiny-lots-at-the-threshold": _tiny_lots("0.000004"),
}


class TestDustResidualIsNotAnOpenLot:
    def test_a_dust_residual_before_a_new_buy_is_set_aside(self):
        """BUY 10 (D1), SELL 9.999999 (D2), BUY 5 (D3): the D1 lot keeps 0.000001, dust; the oldest lot past the threshold
        is the D3 BUY's. HEAD: D1, the residual's."""
        txns = DUST_STREAMS["residual-before-a-buy"]
        assert Decimal("10") - Decimal("9.999999") <= QUANTITY_DUST_THRESHOLD, "precondition: the residual is dust"

        assert _oldest(txns) == D3
        assert _head_oldest_open_lot_date(txns) == D1

    @pytest.mark.parametrize(
        "name, residual",
        [
            pytest.param("residual-alone", "0.000001", id="residual-below-the-threshold"),
            # The boundary: the threshold itself is dust or less, so set aside.
            pytest.param("residual-at-the-threshold", "0.00001", id="residual-at-the-threshold"),
        ],
    )
    def test_a_position_holding_only_dust_has_no_open_lot(self, name, residual):
        """BUY 10 (D1), then a SELL that leaves ``residual`` of the D1 lot (D2): nothing open, as closed_position_window
        reads the same residual as a close on D2. HEAD: the D1 lot."""
        txns = DUST_STREAMS[name]
        assert sum((tx.quantity for tx in txns), Decimal("0")) == Decimal(residual) <= QUANTITY_DUST_THRESHOLD, "precondition: the residual"

        assert _oldest(txns) is None
        assert _window(txns) == (D1, D2)
        assert _head_oldest_open_lot_date(txns) == D1

    @pytest.mark.parametrize("name", list(DUST_SET_ASIDE_BY_MF_A7))
    def test_the_corpus_dust_residuals_are_set_aside(self, name):
        """The corpus's 0.000002 left of the D1 lot, by one SELL or in tranches: nothing open. HEAD: the D1 lot."""
        txns, _expected_oldest, _expected_window = SPLIT_FREE_CORPUS[name]

        assert _oldest(txns) is None
        assert _head_oldest_open_lot_date(txns) == DUST_SET_ASIDE_BY_MF_A7[name]

    @pytest.mark.parametrize("then_buy", [pytest.param(False, id="alone"), pytest.param(True, id="before-a-new-buy")])
    def test_a_residual_just_above_the_threshold_is_an_open_lot(self, then_buy):
        """BUY 10 (D1), SELL 9.999989 (D2): 0.000011 is left, more than dust — the D1 lot is open, alone or before a
        BUY 5 on D3. The same on HEAD."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "-9.999989")] + ([_tx(D3, 3, "5")] if then_buy else [])
        assert Decimal("10") - Decimal("9.999989") > QUANTITY_DUST_THRESHOLD, "precondition: the residual is not dust"

        assert _oldest(txns) == D1
        assert _head_oldest_open_lot_date(txns) == D1

    @pytest.mark.parametrize(
        "name, expected",
        [
            # 0.000006, then 0.000006 + 0.000006 = 0.000012 > 0.00001: past the threshold on the D3 lot.
            pytest.param("tiny-lots-past-the-threshold", D3, id="past-the-threshold-on-the-second-lot"),
            # 0.000006, then 0.000006 + 0.000004 = 0.00001, the threshold itself: past it only on the D4 BUY.
            pytest.param("tiny-lots-at-the-threshold", D4, id="at-the-threshold-after-the-second-lot"),
        ],
    )
    def test_the_threshold_applies_to_the_accumulated_quantity(self, name, expected):
        """Open lots 0.000006 (D1), a credit (D3), 5 (D4), each tiny lot dust: the date is that of the lot at which the
        quantity accumulated from the oldest first exceeds the threshold — D3 when the credit is 0.000006, not the D4
        BUY as if each lot were tested alone. HEAD: D1 in both."""
        txns = DUST_STREAMS[name]
        assert max(Decimal("0.000006"), txns[2].quantity) <= QUANTITY_DUST_THRESHOLD, "precondition: each tiny lot is dust"

        assert _oldest(txns) == expected
        assert _head_oldest_open_lot_date(txns) == D1

    def test_a_forward_split_lifts_a_dust_residual_above_the_threshold(self):
        """BUY 10 (D1), SELL 9.999996 (D2): 0.000004 left, dust. A 10:1 split (ADJUSTMENT +0.000036, D3) rescales it to
        0.00004, more than dust, and keeps its date: the D1 lot is open, alone or before BUY 5 (D4). The same on HEAD."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "-9.999996"), _tx(D3, 3, "0.000036"), _tx(D4, 4, "5")]

        assert _oldest(txns[:3], split_ids=(3,)) == D1
        assert _oldest(txns, split_ids=(3,)) == D1

    def test_the_same_credit_without_the_split_link_is_a_tiny_lot_of_its_own(self):
        """The control of the forward split: without the link the +0.000036 opens a lot of D3, and 0.000004 + 0.000036
        exceeds the threshold there: D3. HEAD: D1, the residual's."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "-9.999996"), _tx(D3, 3, "0.000036"), _tx(D4, 4, "5")]

        assert _oldest(txns) == D3
        assert _head_oldest_open_lot_date(txns) == D1

    def test_a_reverse_split_shrinks_an_old_lot_to_dust(self):
        """BUY 1 (D1), SELL 0.99995 (D2): 0.00005 left, more than dust, so the D1 lot is open; BUY 10 (D3). A 1:10 split
        (ADJUSTMENT −9.000045, D4) rescales both lots by 1.000005 / 10.00005 = 0.1: 0.000005 of D1, now dust, and 1 of
        D3 — the D3 lot. HEAD: D1, the shrunken lot."""
        before_split = [_tx(D1, 1, "1"), _tx(D2, 2, "-0.99995"), _tx(D3, 3, "10")]
        txns = before_split + [_tx(D4, 4, "-9.000045")]
        assert _oldest(before_split) == D1, "precondition: 0.00005 is more than dust"

        assert _oldest(txns, split_ids=(4,)) == D3


class TestTheDustIsAParameterOfTheOldestOpenLot:
    @pytest.mark.parametrize("name", list(DUST_STREAMS))
    def test_no_tolerance_is_heads_rule_on_the_dust_streams(self, name):
        """``dust=0``: the first open lot whatever its quantity, HEAD's D1 on every stream MF-A7 moves."""
        txns = DUST_STREAMS[name]

        assert _oldest_with(txns, Decimal("0")) == _head_oldest_open_lot_date(txns) == D1

    @pytest.mark.parametrize("txns, expected_oldest, expected_window", list(NEVER_PAST_THE_UNITS_OWNED.values()), ids=list(NEVER_PAST_THE_UNITS_OWNED))
    def test_no_tolerance_is_heads_rule_on_the_corpus(self, txns, expected_oldest, expected_window):
        """``dust=0`` on the split-free corpus, its dust residuals included: HEAD's date on every case without a sale past
        the units owned."""
        assert _oldest_with(txns, Decimal("0")) == _head_oldest_open_lot_date(txns)

    def test_no_tolerance_keeps_a_lot_a_reverse_split_shrank_to_dust(self):
        """The reverse split of TestDustResidualIsNotAnOpenLot with ``dust=0``: the D1 lot, 0.000005 of it, as on HEAD."""
        txns = [_tx(D1, 1, "1"), _tx(D2, 2, "-0.99995"), _tx(D3, 3, "10"), _tx(D4, 4, "-9.000045")]

        assert _oldest_with(txns, Decimal("0"), split_ids=(4,)) == D1

    @pytest.mark.parametrize(
        "dust, expected",
        [
            # 0.005 is left of the D1 lot: more than this dust.
            pytest.param("0.004999", D1, id="below-the-residual"),
            # The residual is this dust: set aside, the D3 BUY.
            pytest.param("0.005", D3, id="at-the-residual"),
            pytest.param("0.01", D3, id="above-the-residual"),
            # 0.005 + 5 = 5.005 open in all: more than this dust on the D3 lot, not more than the next.
            pytest.param("5.004999", D3, id="below-the-whole-position"),
            pytest.param("5.005", None, id="at-the-whole-position"),
        ],
    )
    def test_a_larger_dust_sets_more_aside(self, dust, expected):
        """BUY 10 (D1), SELL 9.995 (D2), BUY 5 (D3): 0.005 left of the D1 lot, an open lot at the platform threshold."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "-9.995"), _tx(D3, 3, "5")]
        assert _oldest(txns) == D1, "precondition: 0.005 is more than the platform's dust"

        assert _oldest_with(txns, Decimal(dust)) == expected

    @pytest.mark.parametrize("name", list(DUST_STREAMS))
    def test_the_default_is_the_platform_threshold(self, name):
        """No ``dust`` given: ``QUANTITY_DUST_THRESHOLD``, 0.00001, the threshold closed_position_window and the rows use."""
        txns = DUST_STREAMS[name]
        assert QUANTITY_DUST_THRESHOLD == Decimal("0.00001")

        assert _oldest(txns) == _oldest_with(txns, QUANTITY_DUST_THRESHOLD)


# =============================================================================
# MF-A10: the quantities at the owner's share of the broker
# =============================================================================

WHOLE = Decimal("1")
HALF = Decimal("0.5")
J_BUY = date(2015, 3, 2)
J_SALE = date(2015, 9, 1)
J_REBUY = date(2024, 4, 2)

# J's case: BUY 10 (2015), SELL 9.999988 (2015) — 0.000012 left of the 2015 lot, 0.000006 at half — then BUY 5 (2024).
J_RESIDUAL_THEN_BUY = [_tx(J_BUY, 1, "10"), _tx(J_SALE, 2, "-9.999988"), _tx(J_REBUY, 3, "5")]
# The same sale with nothing bought after it: closed at dust over the share, not at dust.
J_SOLD_DOWN = J_RESIDUAL_THEN_BUY[:2]


def _at_share(txns: list[_Tx], share: Decimal, split_ids: tuple[int, ...] = ()) -> list:
    return _holding_window().quantity_moves(txns, set(split_ids), share=share)


class TestQuantityMovesAtTheOwnersShare:
    def test_the_share_scales_every_quantity_and_keeps_the_rest(self):
        """At half: each quantity halved — a None as 0 — with the replay order (date, then id, None as 0) and the split
        flags of the whole broker's moves."""
        txns = [_tx(D2, 5, "-3"), _tx(D1, 9, "10"), _tx(D1, None, "4"), _tx(D3, 7, "10"), _tx(D4, 8, None)]

        whole = _holding_window().quantity_moves(txns, {7})
        half = _at_share(txns, HALF, split_ids=(7,))

        assert [(move.date, move.order, move.quantity, move.split) for move in half] == [
            (D1, 0, Decimal("2"), False),
            (D1, 9, Decimal("5"), False),
            (D2, 5, Decimal("-1.5"), False),
            (D3, 7, Decimal("5"), True),
            (D4, 8, Decimal("0"), False),
        ]
        assert [(move.date, move.order, move.split) for move in half] == [(move.date, move.order, move.split) for move in whole]
        assert [move.quantity for move in half] == [move.quantity * HALF for move in whole]

    def test_a_residual_dust_at_the_share_is_set_aside(self):
        """J's case: 0.000012 left of the 2015 lot is more than dust, 0.000006 — the owner's half of it — is not. At half
        the oldest lot past the threshold is the 2024 BUY's, as the row reads the engine's 0.000006 as not held; at the
        whole broker it is still the 2015 lot. HEAD's callers passed the raw quantity: 2015 at any share."""
        raw_residual = Decimal("10") - Decimal("9.999988")
        assert QUANTITY_DUST_THRESHOLD < raw_residual <= QUANTITY_DUST_THRESHOLD / HALF, "precondition: the residual is in (dust, dust / share]"
        module = _holding_window()

        assert module.oldest_open_lot_date(_at_share(J_RESIDUAL_THEN_BUY, HALF)) == J_REBUY, f"HEAD gave {J_BUY}"
        assert module.oldest_open_lot_date(_at_share(J_RESIDUAL_THEN_BUY, WHOLE)) == J_BUY
        assert _oldest(J_RESIDUAL_THEN_BUY) == J_BUY

    def test_a_position_closed_at_dust_over_the_share_closes_on_the_sale(self):
        """BUY 10, SELL 9.999988: at half 5 fall to 0.000006, dust — closed on the sale, nothing open. At the whole broker
        0.000012 stays, more than dust: never closed, the 2015 lot open. HEAD's callers: (J_BUY, None) at any share."""
        module = _holding_window()
        half = _at_share(J_SOLD_DOWN, HALF)

        assert module.closed_position_window(half) == (J_BUY, J_SALE), f"HEAD gave {(J_BUY, None)}"
        assert module.oldest_open_lot_date(half) is None, f"HEAD gave {J_BUY}"
        assert module.closed_position_window(_at_share(J_SOLD_DOWN, WHOLE)) == _window(J_SOLD_DOWN) == (J_BUY, None)
        assert module.oldest_open_lot_date(_at_share(J_SOLD_DOWN, WHOLE)) == J_BUY

    @pytest.mark.parametrize("txns, expected_oldest, expected_window", list(SPLIT_FREE_CORPUS.values()), ids=list(SPLIT_FREE_CORPUS))
    def test_the_default_share_is_the_whole_broker(self, txns, expected_oldest, expected_window):
        """No ``share`` given: the whole broker, on the whole corpus."""
        module = _holding_window()
        default = module.quantity_moves(txns, set())

        assert module.quantity_moves(txns, set(), share=WHOLE) == default
        assert (module.oldest_open_lot_date(default), module.closed_position_window(default)) == (expected_oldest, expected_window)

    def test_a_forward_split_at_the_share_keeps_the_buy_date(self):
        """TestSplitRescalesTheOpenLots' forward split at half: BUY 5 (D1), split +5 (D2) doubles the D1 lot to 10, SELL
        7.5 (D3) leaves 2.5 of it — D1, as at the whole broker. A split and a full sale still close on the sale."""
        module = _holding_window()

        assert module.oldest_open_lot_date(_at_share([_tx(D1, 1, "10"), _tx(D2, 2, "10"), _tx(D3, 3, "-15")], HALF, split_ids=(2,))) == D1
        assert module.closed_position_window(_at_share([_tx(D1, 1, "10"), _tx(D2, 2, "10"), _tx(D3, 3, "-20")], HALF, split_ids=(2,))) == (D1, D3)

    @pytest.mark.parametrize(
        "sold, expected",
        [
            # 2.495 of the D1 lot of 2.5: 0.005 of it left, more than dust.
            pytest.param("-4.99", D1, id="sell-less-than-the-first-lot"),
            # The whole D1 lot of 2.5: the D2 lot is next.
            pytest.param("-5", D2, id="sell-the-first-lot-exactly"),
            pytest.param("-10", None, id="sell-everything"),
        ],
    )
    def test_a_reverse_split_at_the_share_halves_the_lots_and_keeps_their_dates(self, sold, expected):
        """TestSplitRescalesTheOpenLots' reverse split at half: BUY 5 (D1), BUY 5 (D2), split −5 (D3) → lots of 2.5 and
        2.5, the factor (10 − 5) / 10 the same as at the whole broker; a SELL on D4, at half too, proves it."""
        txns = [_tx(D1, 1, "10"), _tx(D2, 2, "10"), _tx(D3, 3, "-10"), _tx(D4, 4, sold)]

        assert _holding_window().oldest_open_lot_date(_at_share(txns, HALF, split_ids=(3,))) == expected
        assert _oldest(txns, split_ids=(3,)) == expected, "the same lots as at the whole broker"

    def test_a_zero_share_moves_nothing(self):
        """An owner's 0 % share: every quantity 0, so no lot is open, the position never opens nor closes and no unit
        leaves it — as the engine, where a 0 % share moves nothing (``daily_state``: ``tx_qty == 0``)."""
        module = _holding_window()
        txns = J_RESIDUAL_THEN_BUY + [_tx(J_REBUY, 4, "-2")]

        moves = _at_share(txns, Decimal("0"))

        assert [move.quantity for move in moves] == [Decimal("0")] * len(txns)
        assert module.oldest_open_lot_date(moves) is None
        assert module.closed_position_window(moves) == (None, None)
        assert module.exits_in(moves, None, J_REBUY) == 0

    @pytest.mark.parametrize("share", ["1", "0.5", "0.333333", "0.000001"])
    def test_exits_in_counts_the_same_at_any_positive_share(self, share):
        """An exit is an outgoing move whatever its size: TestExitsIn's streams count the same at any positive share."""
        module = _holding_window()
        cases = [
            (TestExitsIn.ONE_EXIT_A_DAY, D2, D4, ()),
            (TestExitsIn.ONE_EXIT_A_DAY, None, D5, ()),
            ([_tx(D1, 1, "10"), _tx(D2, 2, "-3"), _tx(D2, 3, "-3"), _tx(D2, 4, "-4")], D1, D2, ()),
            ([_tx(D1, 1, "20"), _tx(D2, 2, "-5"), _tx(D3, 3, "-10"), _tx(D4, 4, "-5")], D1, D4, (3,)),
        ]

        counts = [module.exits_in(_at_share(txns, Decimal(share), split_ids), date_from, end) for txns, date_from, end, split_ids in cases]

        assert counts == [_exits(txns, date_from, end, split_ids) for txns, date_from, end, split_ids in cases] == [2, 4, 3, 2]


# =============================================================================
# PF-C5: the quantity at the start of a day, and the stretches a position is held
# =============================================================================
#
# ``quantity_at_start_of(moves, day)`` (PF-D50): every move of the days before ``day``, none of ``day`` itself — bought
# on the day is not held at its start, sold on the day still is; moves of several brokers, already at share, add up.
#
# ``holding_spans(moves, dust)`` (PF-D56): the stretches held above dust, never overlapping. One opened from zero
# starts on the day of the move with the quantity at its end; a change while held leaves its day with the stretch
# before and starts the next one the day after; the day the quantity falls to dust or below is the last day of its
# stretch; several moves on one day are one change; ``through`` None while still held. Red before PF-C5: both raise
# ``NotImplementedError``.

ONE_DAY = timedelta(days=1)


def _move(day: date, order: int, quantity: str, split: bool = False):
    return _holding_window().QuantityMove(date=day, order=order, quantity=Decimal(quantity), split=split)


def _span(start: date, through: date | None, quantity: str):
    return _holding_window().HoldingSpan(start=start, through=through, quantity=Decimal(quantity))


class TestQuantityAtStartOf:
    """The quantity before the moves of the day itself (PF-D50)."""

    def test_bought_on_the_day_is_not_held_at_its_start(self):
        moves = [_move(D1, 1, "10")]

        assert _holding_window().quantity_at_start_of(moves, D1) == Decimal("0")
        assert _holding_window().quantity_at_start_of(moves, D1 + ONE_DAY) == Decimal("10")

    def test_sold_on_the_day_is_still_held_at_its_start(self):
        moves = [_move(D1, 1, "10"), _move(D3, 2, "-10")]

        assert _holding_window().quantity_at_start_of(moves, D3) == Decimal("10")
        assert _holding_window().quantity_at_start_of(moves, D3 + ONE_DAY) == Decimal("0")

    def test_every_move_of_the_days_before_counts_and_none_of_the_day(self):
        moves = [_move(D1, 1, "10"), _move(D2, 2, "4"), _move(D3, 3, "-3"), _move(D3, 4, "5"), _move(D4, 5, "-6")]

        module = _holding_window()
        assert module.quantity_at_start_of(moves, D2) == Decimal("10")
        assert module.quantity_at_start_of(moves, D3) == Decimal("14")
        assert module.quantity_at_start_of(moves, D4) == Decimal("16")
        assert module.quantity_at_start_of(moves, D5) == Decimal("10")

    def test_no_moves_and_a_day_before_the_first_are_zero(self):
        module = _holding_window()

        assert module.quantity_at_start_of([], D3) == Decimal("0")
        assert module.quantity_at_start_of([_move(D2, 1, "10")], D1) == Decimal("0")

    def test_moves_of_several_brokers_already_at_share_add_up(self):
        broker_a = [_move(D1, 1, "10"), _move(D3, 2, "-4")]
        broker_b = [_move(D2, 1, "2.5"), _move(D4, 2, "-2.5")]

        module = _holding_window()
        assert module.quantity_at_start_of(broker_a + broker_b, D3) == Decimal("12.5")
        assert module.quantity_at_start_of(broker_b + broker_a, D5) == Decimal("6")

    def test_a_split_adjustment_is_a_quantity_change_like_the_others(self):
        moves = [_move(D1, 1, "10"), _move(D2, 2, "10", split=True)]

        assert _holding_window().quantity_at_start_of(moves, D3) == Decimal("20")


class TestHoldingSpans:
    """The stretches held above dust (PF-D56)."""

    def test_no_moves_no_stretch(self):
        assert _holding_window().holding_spans([]) == []

    def test_bought_and_still_held_is_one_open_stretch_from_the_day_of_the_purchase(self):
        assert _holding_window().holding_spans([_move(D1, 1, "10")]) == [_span(D1, None, "10")]

    def test_bought_and_sold_is_one_closed_stretch_ending_on_the_sale_day(self):
        moves = [_move(D1, 1, "10"), _move(D3, 2, "-10")]

        assert _holding_window().holding_spans(moves) == [_span(D1, D3, "10")]

    def test_half_sold_then_the_rest_the_change_day_stays_with_the_old_stretch(self):
        """The pinned case: bought D1, half sold D3, the rest D5 → D1–D3 whole, the day after D3–D5 half."""
        moves = [_move(D1, 1, "10"), _move(D3, 2, "-5"), _move(D5, 3, "-5")]

        assert _holding_window().holding_spans(moves) == [_span(D1, D3, "10"), _span(D3 + ONE_DAY, D5, "5")]

    def test_a_change_while_held_without_a_close_leaves_the_last_stretch_open(self):
        moves = [_move(D1, 1, "10"), _move(D3, 2, "-5")]

        assert _holding_window().holding_spans(moves) == [_span(D1, D3, "10"), _span(D3 + ONE_DAY, None, "5")]

    def test_a_purchase_while_held_is_a_change_too(self):
        moves = [_move(D1, 1, "10"), _move(D3, 2, "6")]

        assert _holding_window().holding_spans(moves) == [_span(D1, D3, "10"), _span(D3 + ONE_DAY, None, "16")]

    def test_closed_then_reopened_later_is_two_stretches(self):
        moves = [_move(D1, 1, "10"), _move(D2, 2, "-10"), _move(D4, 3, "3")]

        assert _holding_window().holding_spans(moves) == [_span(D1, D2, "10"), _span(D4, None, "3")]

    def test_reopened_the_day_after_the_close_is_still_two_stretches(self):
        moves = [_move(D1, 1, "10"), _move(D2, 2, "-10"), _move(D2 + ONE_DAY, 3, "4")]

        assert _holding_window().holding_spans(moves) == [_span(D1, D2, "10"), _span(D2 + ONE_DAY, None, "4")]

    def test_several_moves_on_one_day_are_one_change(self):
        moves = [_move(D1, 1, "10"), _move(D1, 2, "5"), _move(D3, 3, "-2"), _move(D3, 4, "-1"), _move(D3, 5, "4")]

        assert _holding_window().holding_spans(moves) == [_span(D1, D3, "15"), _span(D3 + ONE_DAY, None, "16")]

    def test_a_residual_at_dust_or_below_is_closed(self):
        residual = [_move(D1, 1, "10"), _move(D3, 2, "-9.999995")]

        assert _holding_window().holding_spans(residual) == [_span(D1, D3, "10")]
        assert _holding_window().holding_spans([_move(D1, 1, "10"), _move(D3, 2, "-9.99999")]) == [_span(D1, D3, "10")], "exactly at the threshold"

    def test_a_residual_above_dust_is_still_held(self):
        moves = [_move(D1, 1, "10"), _move(D3, 2, "-9.99998")]

        assert _holding_window().holding_spans(moves) == [_span(D1, D3, "10"), _span(D3 + ONE_DAY, None, "0.00002")]

    def test_the_dust_is_a_parameter(self):
        moves = [_move(D1, 1, "10"), _move(D3, 2, "-9.5")]

        assert _holding_window().holding_spans(moves, dust=Decimal("1")) == [_span(D1, D3, "10")]
        assert _holding_window().holding_spans(moves) == [_span(D1, D3, "10"), _span(D3 + ONE_DAY, None, "0.5")]

    def test_a_split_adjustment_is_a_quantity_change_like_the_others(self):
        moves = [_move(D1, 1, "10"), _move(D3, 2, "10", split=True)]

        assert _holding_window().holding_spans(moves) == [_span(D1, D3, "10"), _span(D3 + ONE_DAY, None, "20")]

    def test_stretches_never_overlap_and_come_in_date_order(self):
        moves = [_move(D1, 1, "10"), _move(D2, 2, "-4"), _move(D3, 3, "-6"), _move(D4, 4, "7"), _move(D5, 5, "-7")]

        spans = _holding_window().holding_spans(moves)

        assert spans == [_span(D1, D2, "10"), _span(D2 + ONE_DAY, D3, "6"), _span(D4, D5, "7")]
        for before, after in zip(spans, spans[1:], strict=False):
            assert before.through is not None and before.through < after.start


# =============================================================================
# PF-C8: the lowest quantity held at the end of a day, between two days
# =============================================================================
#
# ``lowest_quantity_between(moves, start, end)``: the balance after all the moves of a day, read on every day from
# ``start`` to ``end``; the lowest of them. What was held before ``start`` and what moved on ``start`` are in the first
# balance, so a purchase dated on the first day counts whole — ``quantity_at_start_of`` of that day would say zero. An
# invented loan of 10 000, issued on ISSUE and seen on SEEN.

ISSUE = date(2024, 3, 5)
A_YEAR_ON = date(2025, 3, 5)
SOLD_ON = date(2025, 9, 10)
BOUGHT_AGAIN = date(2025, 11, 12)
SEEN = date(2026, 6, 20)


def _lowest(moves, start: date = ISSUE, end: date = SEEN) -> Decimal:
    return _holding_window().lowest_quantity_between(moves, start, end)


class TestLowestQuantityBetween:
    """The nominal kept from the first day to the last without a break (PF-C8)."""

    @pytest.mark.parametrize(
        ("moves", "expected"),
        [
            pytest.param([(ISSUE, 1, "10000")], "10000", id="all_bought_on_the_first_day"),
            pytest.param([(ISSUE, 1, "4000"), (A_YEAR_ON, 2, "6000")], "4000", id="part_bought_a_year_on"),
            pytest.param([(ISSUE, 1, "10000"), (SOLD_ON, 2, "-3000")], "7000", id="part_sold"),
            pytest.param([(ISSUE, 1, "4000"), (A_YEAR_ON, 2, "6000"), (SOLD_ON, 3, "-3000")], "4000", id="part_bought_later_then_part_sold"),
            pytest.param([(ISSUE, 1, "10000"), (SOLD_ON, 2, "-10000"), (BOUGHT_AGAIN, 3, "10000")], "0", id="all_sold_and_bought_again"),
            pytest.param([(ISSUE + ONE_DAY, 1, "10000")], "0", id="bought_the_day_after_the_first"),
            pytest.param([(ISSUE, 1, "10000"), (SOLD_ON, 2, "-10000"), (SOLD_ON, 3, "10000")], "10000", id="moved_between_brokers_on_one_day"),
        ],
    )
    def test_the_seven_cases_of_the_plan(self, moves, expected):
        assert _lowest([_move(*move) for move in moves]) == Decimal(expected)

    def test_what_was_bought_in_the_days_before_the_first_is_in_the_first_balance(self):
        moves = [_move(ISSUE - timedelta(days=6), 1, "7000"), _move(ISSUE - ONE_DAY, 2, "3000")]

        assert _lowest(moves) == Decimal("10000")

    def test_a_move_on_the_first_day_is_in_the_first_balance(self):
        """A purchase and a sale dated on the first day are both read at its end: its start, 4 000, is no balance."""
        bought = [_move(ISSUE - ONE_DAY, 1, "4000"), _move(ISSUE, 2, "6000")]
        sold = [_move(ISSUE - ONE_DAY, 1, "10000"), _move(ISSUE, 2, "-3000")]

        assert _holding_window().quantity_at_start_of(bought, ISSUE) == Decimal("4000"), "precondition: the start of the day says another number"
        assert _lowest(bought) == Decimal("10000")
        assert _lowest(sold) == Decimal("7000")

    def test_a_low_before_the_first_day_is_not_read(self):
        """Sold in full and bought again before the first day: only the balances from the first day on count."""
        moves = [_move(D1, 1, "5000"), _move(D2, 2, "-5000"), _move(D3, 3, "8000")]

        assert _lowest(moves) == Decimal("8000")

    def test_a_sale_on_the_last_day_counts_and_the_day_after_does_not(self):
        moves = [_move(ISSUE, 1, "10000"), _move(SOLD_ON, 2, "-3000")]

        assert _lowest(moves, end=SOLD_ON - ONE_DAY) == Decimal("10000")
        assert _lowest(moves, end=SOLD_ON) == Decimal("7000")

    @pytest.mark.parametrize("out_first", [True, False], ids=["out_then_in", "in_then_out"])
    def test_the_order_of_the_moves_of_one_day_is_not_read(self, out_first):
        """Half out and in again on one day, whichever is listed first: the day ends as it began."""
        out, back = _move(SOLD_ON, 2, "-10000"), _move(SOLD_ON, 3, "10000")

        assert _lowest([_move(ISSUE, 1, "10000"), *((out, back) if out_first else (back, out))]) == Decimal("10000")

    def test_moves_of_one_day_that_do_not_cancel_leave_their_sum(self):
        moves = [_move(ISSUE, 1, "10000"), _move(SOLD_ON, 2, "-10000"), _move(SOLD_ON, 3, "6000"), _move(BOUGHT_AGAIN, 4, "4000")]

        assert _lowest(moves) == Decimal("6000")

    def test_out_of_one_broker_a_day_and_into_another_the_next_is_a_break(self):
        """The known limit of the rule: the end of the day between the two moves holds nothing."""
        assert _lowest([_move(ISSUE, 1, "10000"), _move(SOLD_ON, 2, "-10000"), _move(SOLD_ON + ONE_DAY, 3, "10000")]) == Decimal("0")

    def test_never_below_zero(self):
        """Units sold and not owned: nothing was held, never a negative nominal."""
        assert _lowest([_move(ISSUE, 1, "2000"), _move(SOLD_ON, 2, "-5000"), _move(BOUGHT_AGAIN, 3, "9000")]) == Decimal("0")

    def test_an_end_before_the_start_reads_the_end_of_that_day(self):
        """The first day still to come: what is held at the end of ``end``, that day's moves included, nothing after it."""
        seen = ISSUE - timedelta(days=10)
        moves = [_move(seen - ONE_DAY, 1, "4000"), _move(seen, 2, "6000"), _move(seen + ONE_DAY, 3, "-9000")]

        assert _lowest(moves, end=seen) == Decimal("10000")

    def test_one_day_only_reads_its_end(self):
        assert _lowest([_move(ISSUE, 1, "10000"), _move(ISSUE + ONE_DAY, 2, "-10000")], end=ISSUE) == Decimal("10000")

    def test_no_moves_is_zero(self):
        assert _lowest([]) == Decimal("0")

    def test_the_moves_may_come_from_an_iterator(self):
        """``moves`` is read once: any iterable will do."""
        assert _lowest(iter([_move(ISSUE, 1, "4000"), _move(A_YEAR_ON, 2, "6000")])) == Decimal("4000")

    def test_a_split_adjustment_is_a_quantity_change_like_the_others(self):
        assert _lowest([_move(ISSUE, 1, "10"), _move(A_YEAR_ON, 2, "10", split=True)]) == Decimal("10")
