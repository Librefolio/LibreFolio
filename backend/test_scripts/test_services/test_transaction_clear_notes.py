"""
An update empties the description and the tags of a saved transaction (release 1.5, FM-14).

Why. ``_apply_update_values`` (``batch_edits.py``) wrote ``description`` and ``tags`` only when they were not None, so an
explicit null, or an empty list (``validate_tags_list`` turns it into None), read as a field left out: the update was
accepted and the old note and the old tags stayed.

The rule, the one ``cost_basis_override`` already follows: a field SENT empty (null, ``[]``, a text of spaces only; the key
is in ``model_fields_set``) clears the stored value; a field left out changes nothing. A cleared description is stored as
NULL, never as an empty text. A text with content is stored as it came, its outer spaces included.

A linked pair holds one description and one set of tags on both rows. ``validate_updated_pairs`` skipped an update whose two
fields were both None, so once a null clears, emptying ONE row of a pair would have gone through: it now looks at the
fields sent, and refuses it.

Reds — fail before the cure:

- ``TestAnEmptyFieldClears``: null, ``[]``, an empty text and spaces only clear the note or the tags, alone or together.
- ``TestAPairIsEmptiedOnBothRows``: one row emptied is refused (``pairDescriptionMismatch``, ``pairTagsMismatch``) and
  nothing is written; both rows emptied go, also when each row says «empty» in its own way.

Guards — green before the cure, and the cure must keep them green:

- ``TestAFieldLeftOutStays``: a change of date alone, of the note alone or of the tags alone leaves the rest, on a single row
  and on a pair; a text with content keeps its spaces.

Each test runs the batch as ``POST /transactions/commit`` does, inside a savepoint, on rows of its own; the session is
rolled back at the end.
"""

import sys
import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

import pytest
import pytest_asyncio

from backend.app.config import PROJECT_ROOT

sys.path.insert(0, str(PROJECT_ROOT))

# Before any app module that reads DATABASE_URL: this lane's test database.
from backend.test_scripts.test_db_config import setup_test_database

setup_test_database()

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Broker, Transaction, TransactionType
from backend.app.db.session import get_async_engine
from backend.app.schemas.transactions.batch import TXBatchResponse
from backend.app.services.transactions.transaction_service import TransactionService
from backend.app.utils.datetime_utils import utcnow

DAY = date(2025, 2, 3)
NEXT_DAY = DAY + timedelta(days=1)
NOTE = "a saved note"
TAGS = "alpha,beta"
SPACES = "  \t "


# ============================================================================
# FIXTURES
# ============================================================================


@pytest.fixture(scope="module")
def engine():
    """The app's async engine, on this lane's test database."""
    return get_async_engine()


@dataclass
class World:
    """One test's own rows: a deposit, and a cash transfer between two brokers, all with the same note and tags."""

    session: AsyncSession
    single_id: int
    pair_ids: tuple[int, int]


def _row(broker_id: int, tx_type: TransactionType, amount: str) -> Transaction:
    now = utcnow()
    return Transaction(broker_id=broker_id, type=tx_type, date=DAY, quantity=Decimal("0"), amount=Decimal(amount), currency="EUR", description=NOTE, tags=TAGS, created_at=now, updated_at=now)


@pytest_asyncio.fixture
async def world(engine):
    async with AsyncSession(engine, expire_on_commit=False) as session:
        marker = f"clear-notes {uuid.uuid4().hex}"
        now = utcnow()
        brokers = [Broker(name=f"{marker} {side}", allow_cash_overdraft=True, allow_asset_shorting=False, created_at=now, updated_at=now) for side in ("source", "dest")]
        session.add_all(brokers)
        await session.flush()
        source_id, dest_id = (broker.id for broker in brokers)

        single = _row(source_id, TransactionType.DEPOSIT, "100")
        sent, received = _row(source_id, TransactionType.CASH_TRANSFER, "-10"), _row(dest_id, TransactionType.CASH_TRANSFER, "10")
        session.add_all([single, sent, received])
        await session.flush()
        sent.related_transaction_id, received.related_transaction_id = received.id, sent.id
        await session.flush()

        yield World(session=session, single_id=single.id, pair_ids=(sent.id, received.id))
        await session.rollback()


# ============================================================================
# HELPERS
# ============================================================================


async def _commit(world: World, *updates: dict) -> TXBatchResponse:
    """The updates as ``POST /transactions/commit`` runs them, its transaction included (a savepoint stands in for it)."""
    savepoint = await world.session.begin_nested()
    response = await TransactionService(world.session).execute_batch(creates_raw=[], updates_raw=list(updates), deletes=[], commit=True)
    if response.committed:
        await savepoint.commit()
    else:
        await savepoint.rollback()
    return response


async def _committed(world: World, *updates: dict) -> None:
    response = await _commit(world, *updates)
    assert response.committed is True, f"the update must be accepted: {[(i.operation, i.index, i.code, i.error) for i in response.issues]}"


async def _stored(world: World, tx_id: int) -> tuple:
    """``(description, tags, date)`` of the row, read again from the database."""
    row = (await world.session.execute(select(Transaction).where(Transaction.id == tx_id).execution_options(populate_existing=True))).scalar_one()
    return row.description, row.tags, row.date


# ============================================================================
# THE REDS
# ============================================================================


class TestAnEmptyFieldClears:
    """A field sent empty clears the stored value, and only that one."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("empty", [pytest.param(None, id="null"), pytest.param("", id="empty-text"), pytest.param(SPACES, id="spaces-only")])
    async def test_an_empty_description_is_stored_as_null(self, world, empty):
        await _committed(world, {"id": world.single_id, "description": empty})
        assert await _stored(world, world.single_id) == (None, TAGS, DAY)

    @pytest.mark.asyncio
    @pytest.mark.parametrize("empty", [pytest.param(None, id="null"), pytest.param([], id="empty-list"), pytest.param([" ", ""], id="blank-items"), pytest.param(" , ", id="blank-text")])
    async def test_empty_tags_are_stored_as_null(self, world, empty):
        await _committed(world, {"id": world.single_id, "tags": empty})
        assert await _stored(world, world.single_id) == (NOTE, None, DAY)

    @pytest.mark.asyncio
    async def test_both_are_cleared_together(self, world):
        await _committed(world, {"id": world.single_id, "description": None, "tags": []})
        assert await _stored(world, world.single_id) == (None, None, DAY)


class TestAPairIsEmptiedOnBothRows:
    """The two rows of a pair hold the same note and tags, empty ones included."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("side", [pytest.param(0, id="the-row-that-gives"), pytest.param(1, id="the-row-that-receives")])
    @pytest.mark.parametrize(
        ("empty", "code"),
        [pytest.param({"description": None}, "pairDescriptionMismatch", id="description"), pytest.param({"tags": []}, "pairTagsMismatch", id="tags")],
    )
    async def test_one_row_alone_is_refused(self, world, side, empty, code):
        tx_id = world.pair_ids[side]
        response = await _commit(world, {"id": tx_id, **empty})

        assert response.committed is False, f"one row of a pair was emptied alone ({empty})"
        assert [(i.operation, i.index, i.ref_id, i.code) for i in response.issues] == [("update", 0, tx_id, code)]
        for row_id in world.pair_ids:
            assert await _stored(world, row_id) == (NOTE, TAGS, DAY), "a refused update writes nothing"

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("first", "second"),
        [
            pytest.param({"description": None, "tags": []}, {"description": None, "tags": []}, id="the-same-way"),
            pytest.param({"description": SPACES, "tags": None}, {"description": None, "tags": []}, id="each-in-its-own-way"),
        ],
    )
    async def test_both_rows_together_go(self, world, first, second):
        sent_id, received_id = world.pair_ids
        await _committed(world, {"id": sent_id, **first}, {"id": received_id, **second})
        for row_id in world.pair_ids:
            assert await _stored(world, row_id) == (None, None, DAY)


# ============================================================================
# THE GUARDS
# ============================================================================


class TestAFieldLeftOutStays:
    """What the update does not name does not change."""

    @pytest.mark.asyncio
    async def test_a_change_of_date_alone_keeps_note_and_tags(self, world):
        await _committed(world, {"id": world.single_id, "date": NEXT_DAY.isoformat()})
        assert await _stored(world, world.single_id) == (NOTE, TAGS, NEXT_DAY)

    @pytest.mark.asyncio
    async def test_a_change_of_date_alone_keeps_them_on_a_pair(self, world):
        await _committed(world, *({"id": row_id, "date": NEXT_DAY.isoformat()} for row_id in world.pair_ids))
        for row_id in world.pair_ids:
            assert await _stored(world, row_id) == (NOTE, TAGS, NEXT_DAY)

    @pytest.mark.asyncio
    async def test_a_new_note_keeps_the_tags_and_its_own_spaces(self, world):
        await _committed(world, {"id": world.single_id, "description": " another note "})
        assert await _stored(world, world.single_id) == (" another note ", TAGS, DAY)

    @pytest.mark.asyncio
    async def test_new_tags_keep_the_note(self, world):
        await _committed(world, {"id": world.single_id, "tags": ["gamma"]})
        assert await _stored(world, world.single_id) == (NOTE, "gamma", DAY)
