"""«Vero dal» through the asset's create and patch (project PF, lot PF-M1): ``profile_since``, the day a value written by
hand is true from.

``profile`` is voice → value, and a day has nowhere to travel inside a value (a value may be a table or an object): the day
is a field beside it, ``profile_since`` (voice → day), on ``POST /assets`` and ``PATCH /assets`` (PF-D22). Pinned here, on
the service the two routes call (``AssetCRUDService``), the store of the profile behind it:

1. A voice written with a day gets its row on that day, in the user's name; a voice without a day takes today as before.
   The steps follow: the value is true from that day to the next row. «Now» does not move when the day is in the past.
2. The same value as the one in force that day writes nothing, and the item is still a success.
3. Refused at the checking phase, as the whole batch (nothing of it saved, in a dry run too, ``committed=False``): a day in
   the future (the scheduler's calendar, not the machine's), a day for a voice that is not in ``profile``, a day for a
   voice taken from a source (``{"from": …}``). The issue is ``profileSinceInvalid`` on ``profile_since.<voice>``, with
   the reason in its ``params``.
4. ``POST /assets``: the same day, the same refusals; a refused item fails by itself and creates no asset.
5. A request without ``profile_since`` behaves exactly as before.

Every database is a private SQLite file under ``tmp_path`` built with ``create_all``; the calendar is read from the same
function the code uses (``profile_today``), never from a literal date.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.base import SQLModel  # imports every model, and backend.app.db.session with its PRAGMA listener
from backend.app.db.models import Asset, AssetType, User
from backend.app.schemas.assets.assets import FAAssetCreateItem, FAAssetPatchItem, FABulkAssetCreateResponse, FABulkAssetPatchResponse
from backend.app.schemas.common import DateRangeModel
from backend.app.services.assets.crud import AssetCRUDService
from backend.app.services.assets.profile import store
from backend.app.services.assets.profile.catalogue import normalize_value

pytestmark = pytest.mark.asyncio

PROFILE_SINCE_INVALID = "profileSinceInvalid"
TER_OLD, TER_NEW = "0.0022", "0.002"


@pytest.fixture(autouse=True)
def _no_timezone_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LIBREFOLIO_DEFAULT_TIMEZONE", raising=False)


@pytest_asyncio.fixture
async def engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'asset_profile_since.db'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        yield engine
    finally:
        await engine.dispose()


async def _today(engine: AsyncEngine) -> date:
    async with AsyncSession(engine) as session:
        return await store.profile_today(session)


async def _user(engine: AsyncEngine) -> int:
    name = f"since_{uuid.uuid4().hex[:8]}"
    async with AsyncSession(engine, expire_on_commit=False) as session:
        user = User(username=name, email=f"{name}@example.com", hashed_password="$argon2id$seeded-account")
        session.add(user)
        await session.commit()
    return int(user.id)


async def _asset(engine: AsyncEngine, tag: str = "since") -> int:
    async with AsyncSession(engine, expire_on_commit=False) as session:
        asset = Asset(display_name=f"Since {tag} {uuid.uuid4().hex[:8]}", currency="EUR", asset_type=AssetType.ETF)
        session.add(asset)
        await session.commit()
    return int(asset.id)


async def _rows(engine: AsyncEngine, asset_id: int) -> list[dict[str, Any]]:
    query = "SELECT id, key, value, source, user_id, read_on FROM asset_profile_updates WHERE asset_id = :asset ORDER BY id"
    async with AsyncSession(engine) as session:
        rows = [dict(row._mapping) for row in await session.execute(text(query), {"asset": asset_id})]
    for row in rows:
        row["stored"] = None if row["value"] is None else normalize_value(row["key"], json.loads(row["value"]))
        row["read_on"] = date.fromisoformat(str(row["read_on"]))
    return rows


async def _patch(engine: AsyncEngine, items: list[dict[str, Any]], *, user_id: int, commit: bool = True) -> FABulkAssetPatchResponse:
    patches = [FAAssetPatchItem(**item) for item in items]
    async with AsyncSession(engine, expire_on_commit=False) as session:
        return await AssetCRUDService.patch_assets_bulk(patches, session, commit=commit, user_id=user_id)


async def _create(engine: AsyncEngine, items: list[dict[str, Any]], *, user_id: int) -> FABulkAssetCreateResponse:
    creates = [FAAssetCreateItem(**item) for item in items]
    async with AsyncSession(engine, expire_on_commit=False) as session:
        return await AssetCRUDService.create_assets_bulk(creates, session, user_id=user_id)


async def _asset_named(engine: AsyncEngine, name: str) -> int | None:
    async with AsyncSession(engine) as session:
        return (await session.execute(text("SELECT id FROM assets WHERE display_name = :name"), {"name": name})).scalar()


def _issues(body: FABulkAssetPatchResponse) -> list[tuple[int, int, str, str | None]]:
    return [(issue.asset_id, issue.index, str(issue.code), issue.field) for issue in body.issues]


async def _two_ter_rows(engine: AsyncEngine, asset_id: int, today: date) -> None:
    """The TER 0.22 % read 60 days ago, so a day 20 days ago is inside the history."""
    async with AsyncSession(engine, expire_on_commit=False) as session:
        await store.write_values(session, asset_id, [store.ProfileWrite(key="ter", value=TER_OLD, source="justetf")], today=today - timedelta(days=60))
        await session.commit()


async def test_a_voice_with_a_day_is_written_on_that_day_in_the_users_name_and_the_others_take_today(engine: AsyncEngine) -> None:
    today, author, asset = await _today(engine), await _user(engine), await _asset(engine)
    await _two_ter_rows(engine, asset, today)
    since = today - timedelta(days=20)

    body = await _patch(engine, [{"asset_id": asset, "profile": {"ter": TER_NEW, "description": "A fund."}, "profile_since": {"ter": since.isoformat()}}], user_id=author)

    assert body.committed is True and body.issues == [], body.issues
    rows = await _rows(engine, asset)
    written = {row["key"]: (row["read_on"], row["source"], row["user_id"]) for row in rows if row["source"] == "user"}
    assert written == {"ter": (since, "user", author), "description": (today, "user", author)}
    async with AsyncSession(engine) as session:
        steps = (await store.read_steps(session, [asset], DateRangeModel(start=today - timedelta(days=60), end=today), ["ter"]))[asset]["ter"]
        now = (await store.current_rows(session, asset, ["ter"]))["ter"]
    assert [(step.date, step.value, step.source) for step in steps] == [(today - timedelta(days=60), TER_OLD, "justetf"), (since, TER_NEW, "user")]
    assert now.source == "user" and now.read_on == since, "the dated row is the last one here: it is now"


async def test_a_day_that_is_today_is_a_value_as_before(engine: AsyncEngine) -> None:
    today, author, asset = await _today(engine), await _user(engine), await _asset(engine)

    body = await _patch(engine, [{"asset_id": asset, "profile": {"ter": TER_NEW}, "profile_since": {"ter": today.isoformat()}}], user_id=author)

    assert body.committed is True
    assert [(row["read_on"], row["source"]) for row in await _rows(engine, asset)] == [(today, "user")]


async def test_a_request_without_profile_since_behaves_as_before(engine: AsyncEngine) -> None:
    today, author, asset = await _today(engine), await _user(engine), await _asset(engine)

    body = await _patch(engine, [{"asset_id": asset, "profile": {"ter": TER_NEW}}], user_id=author)

    assert body.committed is True
    assert [(row["read_on"], row["source"], row["stored"]) for row in await _rows(engine, asset)] == [(today, "user", TER_NEW)]


async def test_the_same_value_as_the_one_in_force_that_day_writes_nothing_and_the_item_succeeds(engine: AsyncEngine) -> None:
    today, author, asset = await _today(engine), await _user(engine), await _asset(engine)
    await _two_ter_rows(engine, asset, today)
    before = await _rows(engine, asset)

    body = await _patch(engine, [{"asset_id": asset, "profile": {"ter": TER_OLD}, "profile_since": {"ter": (today - timedelta(days=20)).isoformat()}}], user_id=author)

    assert body.committed is True and [result.success for result in body.results] == [True]
    assert await _rows(engine, asset) == before


@pytest.mark.parametrize("commit", [pytest.param(True, id="save"), pytest.param(False, id="dry-run")])
@pytest.mark.parametrize(
    ("case", "reason"),
    [
        pytest.param("future", "future", id="a-day-in-the-future"),
        pytest.param("no_value", "no_value", id="a-day-for-a-voice-not-in-profile"),
        pytest.param("from_source", "from_source", id="a-day-for-a-value-taken-from-a-source"),
    ],
)
async def test_a_refused_day_refuses_the_whole_batch_and_names_the_voice_and_the_reason(engine: AsyncEngine, case: str, reason: str, commit: bool) -> None:
    today, author, good, bad = await _today(engine), await _user(engine), await _asset(engine, "good"), await _asset(engine, "bad")
    refused = {
        "future": {"profile": {"ter": TER_NEW}, "profile_since": {"ter": (today + timedelta(days=2)).isoformat()}},
        "no_value": {"profile": {"description": "A fund."}, "profile_since": {"ter": (today - timedelta(days=3)).isoformat()}},
        "from_source": {"profile": {"ter": {"from": "justetf"}}, "profile_since": {"ter": (today - timedelta(days=3)).isoformat()}},
    }[case]

    body = await _patch(engine, [{"asset_id": good, "profile": {"ter": TER_NEW}}, {"asset_id": bad, **refused}], user_id=author, commit=commit)

    # (a «from» of an enricher the asset is not bound to is refused on its own account too: only the day's issue is asked here)
    since_issues = [issue for issue in body.issues if str(issue.code) == PROFILE_SINCE_INVALID]
    assert body.committed is False and [(issue.asset_id, issue.index, issue.field) for issue in since_issues] == [(bad, 1, "profile_since.ter")], _issues(body)
    assert since_issues[0].params == {"voice": "ter", "reason": reason}
    assert await _rows(engine, good) == [] and await _rows(engine, bad) == [], "nothing of the batch is saved, the valid item before it included"


async def test_the_future_is_the_schedulers_calendar_and_today_is_never_the_future(engine: AsyncEngine) -> None:
    """One day ahead of the scheduler's today is refused; the scheduler's today itself is not (the boundary, both sides)."""
    today, author, asset = await _today(engine), await _user(engine), await _asset(engine)

    tomorrow = await _patch(engine, [{"asset_id": asset, "profile": {"ter": TER_NEW}, "profile_since": {"ter": (today + timedelta(days=1)).isoformat()}}], user_id=author)
    same_day = await _patch(engine, [{"asset_id": asset, "profile": {"ter": TER_NEW}, "profile_since": {"ter": today.isoformat()}}], user_id=author)

    assert (tomorrow.committed, same_day.committed) == (False, True)


async def test_post_writes_the_day_and_a_refused_one_fails_its_item_and_creates_no_asset(engine: AsyncEngine) -> None:
    today, author = await _today(engine), await _user(engine)
    tag = uuid.uuid4().hex[:8]
    since = today - timedelta(days=10)
    items = [
        {"display_name": f"Since POST ok {tag}", "currency": "EUR", "asset_type": "ETF", "profile": {"ter": TER_NEW}, "profile_since": {"ter": since.isoformat()}},
        {"display_name": f"Since POST future {tag}", "currency": "EUR", "asset_type": "ETF", "profile": {"ter": TER_NEW}, "profile_since": {"ter": (today + timedelta(days=2)).isoformat()}},
        {"display_name": f"Since POST no value {tag}", "currency": "EUR", "asset_type": "ETF", "profile": {"description": "A fund."}, "profile_since": {"ter": since.isoformat()}},
    ]

    body = await _create(engine, items, user_id=author)

    assert [result.success for result in body.results] == [True, False, False], body.results
    created = body.results[0].asset_id
    assert created is not None and [(row["read_on"], row["source"], row["user_id"]) for row in await _rows(engine, created)] == [(since, "user", author)]
    for item in items[1:]:
        assert await _asset_named(engine, item["display_name"]) is None, f"a refused item creates no asset: {item['display_name']}"


async def test_post_refuses_a_day_without_a_value_also_when_no_item_has_a_profile(engine: AsyncEngine) -> None:
    today, author = await _today(engine), await _user(engine)
    tag = uuid.uuid4().hex[:8]
    alone = {"display_name": f"Since POST alone {tag}", "currency": "EUR", "asset_type": "ETF", "profile_since": {"ter": (today - timedelta(days=10)).isoformat()}}
    plain = {"display_name": f"Since POST plain {tag}", "currency": "EUR", "asset_type": "ETF"}

    body = await _create(engine, [alone, plain], user_id=author)

    assert [result.success for result in body.results] == [False, True], body.results
    assert body.results[0].asset_id is None and "since.ter: no_value" in body.results[0].message, body.results[0]
    assert await _asset_named(engine, alone["display_name"]) is None, "a refused item creates no asset"
    assert await _asset_named(engine, plain["display_name"]) == body.results[1].asset_id, "the other item of the request is created"
