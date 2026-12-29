"""LA-1 of release 1.5 — the lots panel no longer holds every other page while it computes.

``LotsAnalysisService`` reads on the event loop and hands the rest to a worker thread: the replays and the answer
(``LotsCalculation``, which has no session) and the writing of the JSON (``get_lots_analysis_json``). With 99 purchases
that is seconds; on the event loop no other request was answered until its end.

No clock decides a test: a step under test waits for something only the event loop can do, so on the event loop's own
thread it waits in vain. ``_GIVE_UP_S`` only turns that hang into a failure. Rows are written into the test's session and
rolled back.
"""

import asyncio
import sys
import threading
import weakref
from collections.abc import Callable
from contextlib import nullcontext
from datetime import date

import pytest
import pytest_asyncio

from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1 import portfolio_api
from backend.app.db.models import Asset, TransactionType, User
from backend.app.db.session import get_async_engine
from backend.app.schemas.portfolio.lots import LotAnalysisType, LotsAnalysisQuery
from backend.app.services.financial_math.fifo.models import LotMatchingMethod
from backend.app.services.financial_math.lots.conversions import FxRateResolver
from backend.app.services.portfolio import lots_analysis_service as lots
from backend.app.services.portfolio.lots_analysis_service import LotsAnalysisService, LotsCalculation
from backend.test_scripts.test_services._scope_boundary_books import add_prices, asset_row, new_asset, new_broker, new_user

BUY, SELL = TransactionType.BUY, TransactionType.SELL
METHODS = [LotMatchingMethod.FIFO, LotMatchingMethod.LIFO]
_END = date(2025, 1, 20)
#: A currency the test database has no rate for: every conversion is a gap, whose report reads the configured pairs.
_NO_RATE = "MNT"
_GIVE_UP_S = 5.0


@pytest_asyncio.fixture
async def session():
    async with AsyncSession(get_async_engine(), expire_on_commit=False) as s:
        yield s
        await s.rollback()


@pytest_asyncio.fixture
async def book(session: AsyncSession) -> tuple[User, Asset]:
    """Three purchases and a sale, with prices, in EUR."""
    owner = await new_user(session, "owner")
    broker, asset = await new_broker(session, "A", owner), await new_asset(session, "plan")
    add_prices(session, asset, {date(2025, 1, day): str(90 + day) for day in range(3, 20)})
    session.add_all([asset_row(broker, asset, BUY, date(2025, 1, day), "10", amount=f"-{950 + day}") for day in (6, 8, 13)])
    session.add(asset_row(broker, asset, SELL, date(2025, 1, 15), "-14", amount="1500"))
    await session.flush()
    return owner, asset


def _asked(book: tuple[User, Asset], currency: str = "EUR") -> dict:
    owner, asset = book
    return {
        "user_id": owner.id,
        "asset_id": asset.id,
        "broker_ids": None,
        "date_from": None,
        "date_to": _END,
        "target_currency": currency,
        "selected_lot_ids": None,
        "requested_analyses": list(LotAnalysisType),
        "matching_methods": METHODS,
    }


async def _inputs(session: AsyncSession, book: tuple[User, Asset], currency: str = "EUR"):
    owner, asset = book
    service, analyses = LotsAnalysisService(session), list(LotAnalysisType)
    rows = await service.read_lots_rows(user_id=owner.id, asset_ids=[asset.id], broker_ids=None, date_to=_END, target_currency=currency, normalized_analyses=analyses)
    return await service._build_inputs(rows, asset_id=asset.id, date_from=None, selected_lot_ids=None, normalized_analyses=analyses, matching_methods=METHODS)


def _waits_for_the_loop(step: Callable, seen: list[str], name: str) -> Callable:
    """``step``, once the event loop has run a callback asked from inside it: it never does on the loop's own thread."""
    loop = asyncio.get_running_loop()

    def held(*args, **kwargs):
        turned = threading.Event()
        loop.call_soon_threadsafe(turned.set)
        assert turned.wait(_GIVE_UP_S), f"the event loop stands still during: {name}"
        seen.append(name)
        return step(*args, **kwargs)

    return held


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["run_fifo_lot_engine", "lot_change_days", "build_value_history", "build_return_history"])
async def test_the_event_loop_keeps_turning_during_the_calculation(session, book, monkeypatch, name):
    seen: list[str] = []
    monkeypatch.setattr(lots, name, _waits_for_the_loop(getattr(lots, name), seen, name))

    answer = await LotsAnalysisService(session).get_lots_analysis_methods(**_asked(book))

    assert name in seen
    assert answer.methods[LotMatchingMethod.FIFO].value_history


@pytest.mark.asyncio
async def test_the_event_loop_keeps_turning_while_the_endpoint_writes_its_answer(session, book, monkeypatch):
    seen: list[str] = []
    monkeypatch.setattr(lots, "to_json", _waits_for_the_loop(lots.to_json, seen, "writing"))
    owner, asset = book

    response = await portfolio_api.get_lots_analysis(LotsAnalysisQuery(asset_id=asset.id, requested_analyses=list(LotAnalysisType)), session, owner)

    assert len(seen) == 7, "three lots' values, three lots' returns, the rest"
    assert response.status_code == 200


@pytest.mark.asyncio
@pytest.mark.parametrize("currency", ["EUR", _NO_RATE], ids=["converted", "without a rate"])
async def test_the_answer_is_what_fastapi_wrote_for_the_same_model(session, book, currency):
    """Byte for byte: the endpoint's response model, written by the framework itself. In two methods, so four histories go
    back to their places."""
    [route] = [route for route in portfolio_api.portfolio_router.routes if route.path.endswith("/lots/analysis")]
    service = LotsAnalysisService(session)
    model = await service.get_lots_analysis_methods(**_asked(book, currency))

    written = await service.get_lots_analysis_json(**_asked(book, currency))

    assert written == route.response_field.serialize_json(model, by_alias=True)
    assert bool(model.methods[LotMatchingMethod.LIFO].data_quality.missing_fx_pairs) == (currency == _NO_RATE)


@pytest.mark.asyncio
async def test_the_calculation_reads_nothing_from_the_session_of_its_rows(session, book):
    """The rows are taken out of their session first: a column or a relationship still to load would be refused."""
    expected = await LotsAnalysisService(session).get_lots_analysis_methods(**_asked(book))
    inputs = await _inputs(session, book)
    session.expunge_all()

    calculation = LotsCalculation()
    response, gaps = calculation.derive(inputs, calculation.replays(inputs, METHODS))

    assert response.model_dump_json() == expected.model_dump_json()
    assert not any(gaps.values())


@pytest.mark.asyncio
@pytest.mark.parametrize("asked", [[], [LotAnalysisType.LOT_SUMMARY], [LotAnalysisType.VALUE_HISTORY], [LotAnalysisType.RETURN_HISTORY]], ids=lambda asked: str(asked[0]) if asked else "period before the lots")
async def test_an_empty_history_and_one_nobody_asked_are_written_as_fastapi_does(session, book, asked):
    """``[]`` and ``null``: a history without rows is not mistaken for the place of another one."""
    [route] = [route for route in portfolio_api.portfolio_router.routes if route.path.endswith("/lots/analysis")]
    request = _asked(book) | ({"requested_analyses": asked} if asked else {"date_to": date(2025, 1, 6), "date_from": date(2025, 1, 7)})
    service = LotsAnalysisService(session)

    model, written = await service.get_lots_analysis_methods(**request), await service.get_lots_analysis_json(**request)

    assert written == route.response_field.serialize_json(model, by_alias=True)
    fifo = model.methods[LotMatchingMethod.FIFO]
    assert [fifo.value_history is None, fifo.return_history is None] == [bool(asked) and kind not in asked for kind in (LotAnalysisType.VALUE_HISTORY, LotAnalysisType.RETURN_HISTORY)]
    assert asked or fifo.value_history == []


@pytest.mark.asyncio
async def test_written_lot_by_lot_the_rows_of_a_lot_leave_the_memory_before_the_next(session, book, monkeypatch):
    """A hundred lots alive together are half a gigabyte, and Python stops every page to look through them."""
    alive: list[weakref.ref] = []
    made: list[int] = []
    steps = lots.history_steps

    def watched(rows, **kwargs):
        assert not [row for row in alive if row() is not None], "rows of the lot before are still held"
        alive.clear()
        found = steps(rows, **kwargs)
        if rows and hasattr(rows[0], "lot_id"):
            alive.extend(weakref.ref(row) for row in found)
            made.append(len(found))
        return found

    monkeypatch.setattr(lots, "history_steps", watched)

    await LotsAnalysisService(session).get_lots_analysis_json(**_asked(book))

    assert len(made) == 3 * 2 * len(METHODS), "every lot, value and return, in both methods"
    assert all(made)


@pytest.mark.asyncio
@pytest.mark.parametrize("currency", ["EUR", _NO_RATE], ids=["converted", "without a rate"])
async def test_asked_together_they_are_calculated_one_after_the_other(session, book, monkeypatch, currency):
    """Two together end no earlier, and every other page would wait for both."""
    steps: list[str] = []
    derive, write = LotsCalculation.derive, lots._WrittenHistories.json

    def calculated(self, *args):
        assert not hasattr(self, "db"), "the thread is handed no session"
        steps.append("calculated")
        return derive(self, *args)

    def written(self, response):
        steps.append("written")
        return write(self, response)

    # The requests of the app have a session each; the rows of this test are in one, which serves one read at a time
    one_read = asyncio.Lock()

    def in_turn(read):
        async def waited(*args):
            async with one_read:
                return await read(*args)

        return waited

    monkeypatch.setattr(LotsCalculation, "derive", calculated)
    monkeypatch.setattr(lots._WrittenHistories, "json", written)
    monkeypatch.setattr(lots, "load_configured_fx_pair_sets", in_turn(lots.load_configured_fx_pair_sets))
    monkeypatch.setattr(FxRateResolver, "load", in_turn(FxRateResolver.load))
    service = LotsAnalysisService(session)
    inputs = [await _inputs(session, book, currency) for _ in range(3)]

    answers = await asyncio.gather(*(service._answer(one, METHODS, as_json=True) for one in inputs))

    assert steps == ["calculated", "written"] * 3
    assert len(set(answers)) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("fails", [False, True], ids=["answered", "failed"])
async def test_the_threads_take_short_turns_during_the_calculation_and_the_usual_ones_after(session, book, monkeypatch, fails):
    """A page asks for its turn tens of times: at Python's usual interval it waits a quarter of a second in all."""
    usual, during = sys.getswitchinterval(), []
    derive = LotsCalculation.derive

    def noted(self, *args):
        during.append(sys.getswitchinterval())
        if fails:
            raise RuntimeError("invented")
        return derive(self, *args)

    monkeypatch.setattr(LotsCalculation, "derive", noted)

    with pytest.raises(RuntimeError, match="invented") if fails else nullcontext():
        await LotsAnalysisService(session).get_lots_analysis_json(**_asked(book))

    assert during == [pytest.approx(lots._SHORT_TURNS_S)]
    assert during[0] < usual == sys.getswitchinterval()


@pytest.mark.asyncio
async def test_a_cancelled_request_leaves_at_once_and_the_next_one_is_answered(session, book, monkeypatch):
    """What runs in a thread cannot be stopped: the request does not wait for it, and its turn passes on."""
    service, loop = LotsAnalysisService(session), asyncio.get_running_loop()
    begun, released, ended = asyncio.Event(), threading.Event(), asyncio.Event()
    derive = LotsCalculation.derive

    def held(self, *args):
        loop.call_soon_threadsafe(begun.set)
        try:
            assert released.wait(_GIVE_UP_S), "nobody could leave while it was held"
            return derive(self, *args)
        finally:
            loop.call_soon_threadsafe(ended.set)

    monkeypatch.setattr(LotsCalculation, "derive", held)
    left = asyncio.create_task(service.get_lots_analysis_json(**_asked(book)))
    try:
        await asyncio.wait({left, asyncio.ensure_future(begun.wait())}, return_when=asyncio.FIRST_COMPLETED)
        left.cancel()
        with pytest.raises(asyncio.CancelledError):
            await left
        assert not ended.is_set(), "still held: the request did not wait for it"
        monkeypatch.setattr(LotsCalculation, "derive", derive)

        assert await service.get_lots_analysis_json(**_asked(book))
    finally:
        released.set()
    await ended.wait()
