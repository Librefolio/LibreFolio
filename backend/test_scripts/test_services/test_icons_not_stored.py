"""
PV-I3 · a served address of an icon is never stored (LibreFolio 1.5, Privacy).

An answer's JSON gives an icon as ``/api/v1/icons/<address>.<signature>``, and a form sends back what it was given. The
signature works on this instance only, and a backup can go to another: what is stored is always the original address.

- INS-001: the payload of an asset patch (``AssetPatchMixin._prepare_patch_payloads``) is made with ``model_dump(mode="json")``,
  which serves: it still gives the original. INS-002: ``null`` clears the icon, a patch without it leaves it.
- INS-003: every write a browser does with an icon in it — a broker created and updated, an asset created and patched, the
  user's settings, the welcome of a new user — sent with served addresses: afterwards no cell of the database and no file of
  the data directory holds one, and each row holds the original. The answer to the
  asset's patch says the old and the new icon as they are stored (``updated_fields``, on purpose: a history, never shown as an
  image). INS-004: the same for what a provider's probe gives, sent back.
- INS-005: barrier: the search of INS-003 finds a served address in a cell and in a file.

How. A data directory and an SQLite file of the test under ``tmp_path``, with the models' tables; the services called with
the bodies as FastAPI reads them (``model_validate_json``). No server, no lane database, no network.

Red until PV-I3: what is sent is what is stored.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import AsyncIterator, Iterator
from contextlib import closing
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.base import SQLModel  # every model, for create_all
from backend.app.db.models import Asset, Broker, OnboardingFlow, User, UserSettings
from backend.app.schemas.assets.assets import FAAssetCreateItem, FAAssetPatchItem
from backend.app.schemas.brokers import BRCreateItem, BRUpdateItem
from backend.app.schemas.settings import OnboardingWelcomeSettings, UserSettingsUpdate
from backend.app.services.accounts.onboarding_service import ONBOARDING_FLOW_VERSIONS, complete_welcome_onboarding
from backend.app.services.accounts.settings_service import update_user_settings
from backend.app.services.assets.crud import AssetCRUDService
from backend.app.services.assets.crud_patch import AssetPatchMixin
from backend.app.services.brokers.broker_service import BrokerService
from backend.app.services.icons.signing import SERVED_ICON_PREFIX, served_icon_url, signing_key
from backend.test_scripts.test_services._icon_lab import own_instance

ADDRESS = "https://site.example/icon.png?size=64"


@pytest.fixture(autouse=True)
def data_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Path]:
    """A data directory of the test, and its instance key: none of another test in memory, nor this one afterwards."""
    folder = own_instance(monkeypatch, tmp_path)
    signing_key.cache_clear()
    yield folder
    signing_key.cache_clear()


@pytest_asyncio.fixture
async def session(data_dir: Path) -> AsyncIterator[AsyncSession]:
    (data_dir / "sqlite").mkdir()
    engine = create_async_engine(f"sqlite+aiosqlite:///{data_dir / 'sqlite' / 'app.db'}", poolclass=NullPool)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)
        async with AsyncSession(engine, expire_on_commit=False) as opened:
            yield opened
    finally:
        await engine.dispose()


def _served(address: str) -> str:
    """The address as the browser was given it; every other time in its absolute form, as «copy image address» gives it."""
    served = served_icon_url(address)
    assert served is not None and served.startswith(SERVED_ICON_PREFIX)
    return served if len(address) % 2 else f"https://folio.example{served}"


def _body[TModel: BaseModel](model: type[TModel], **fields: Any) -> TModel:
    """``fields`` as the body of a request: read from its JSON."""
    return model.model_validate_json(json.dumps(fields))


def _served_in(data_dir: Path) -> list[str]:
    """Where a served address is: ``table.column`` of the database, or the file's path."""
    found = []
    with closing(sqlite3.connect(data_dir / "sqlite" / "app.db")) as connection:
        for (table,) in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
            cursor = connection.execute(f'SELECT * FROM "{table}"')  # noqa: S608 - the names are the database's own
            columns = [column[0] for column in cursor.description]
            found += [f"{table}.{column}" for row in cursor.fetchall() for column, value in zip(columns, row, strict=True) if SERVED_ICON_PREFIX in str(value)]
    found += [str(path.relative_to(data_dir)) for path in data_dir.rglob("*") if path.is_file() and SERVED_ICON_PREFIX.encode() in path.read_bytes()]
    return sorted(found)


# =============================================================================
# INS-001 · 002 · THE PAYLOAD OF AN ASSET PATCH
# =============================================================================


@pytest.mark.parametrize("address", [ADDRESS, "/api/v1/uploads/file/3", "data:image/png;base64,AAAA", ""])
def test_a_patch_saves_the_original(address: str) -> None:
    """INS-001: sent served or raw, the payload is the same."""
    raw, sent_back = (_body(FAAssetPatchItem, asset_id=1, icon_url=value, user_url="https://site.example/page") for value in (address, served_icon_url(address)))
    payloads = [payload for _patch, payload in AssetPatchMixin._prepare_patch_payloads([raw, sent_back])]
    assert payloads == [{"icon_url": address, "user_url": "https://site.example/page"}] * 2


def test_a_patch_clears_the_icon_with_null_and_leaves_it_when_absent() -> None:
    """INS-002: as before."""
    cleared, absent = (_body(FAAssetPatchItem, asset_id=1, **fields) for fields in ({"icon_url": None}, {"active": True}))
    assert [payload for _patch, payload in AssetPatchMixin._prepare_patch_payloads([cleared, absent])] == [{"icon_url": None}, {"active": True}]


# =============================================================================
# INS-003…005 · NOTHING SIGNED AT REST
# =============================================================================


async def _new_user(session: AsyncSession, name: str) -> int:
    user = User(username=name, email=f"{name}@example.com", hashed_password="x")
    session.add(user)
    await session.commit()
    assert user.id is not None
    return user.id


@pytest.mark.asyncio
async def test_no_write_of_a_browser_stores_a_served_address(session: AsyncSession, data_dir: Path) -> None:
    """INS-003."""
    ann, bob = await _new_user(session, "ann"), await _new_user(session, "bob")
    brokers, assets = BrokerService(session), AssetCRUDService()

    made = await brokers.create_bulk([_body(BRCreateItem, name=name, icon_url=_served(f"https://{name}.example/new.png")) for name in ("kept", "changed")], user_id=ann)
    ids = {result.name: result.broker_id for result in made.results}
    changed = await brokers.update_bulk([_body(BRUpdateItem, icon_url=_served("https://changed.example/other.png"))], [ids["changed"]], user_id=ann)
    await session.commit()

    created = await assets.create_assets_bulk([_body(FAAssetCreateItem, display_name=name, currency="EUR", icon_url=_served(f"https://{name}.example/new.png")) for name in ("fund", "stock")], session, ann)
    asset_ids = {result.display_name: result.asset_id for result in created.results}
    patched = await assets.patch_assets_bulk([_body(FAAssetPatchItem, asset_id=asset_ids["stock"], icon_url=_served("https://stock.example/other.png"))], session, user_id=ann)

    await update_user_settings(ann, _body(UserSettingsUpdate, avatar_url=_served("https://ann.example/face.png")), session)
    welcome = _body(OnboardingWelcomeSettings, language="en", base_currency="EUR", avatar_url=_served("https://bob.example/face.png"))
    await complete_welcome_onboarding(user_id=bob, expected_version=ONBOARDING_FLOW_VERSIONS[OnboardingFlow.WELCOME], welcome_settings=welcome, session=session)

    assert all(result.success for result in [*made.results, *changed.results, *created.results, *patched.results]), "barrier: every write went through"
    (change,) = patched.results[0].updated_fields
    assert change.model_dump(mode="json") == {"info": "icon_url", "old": "https://stock.example/new.png", "new": "https://stock.example/other.png"}
    assert _served_in(data_dir) == []
    assert dict((await session.execute(select(Broker.name, Broker.icon_url))).all()) == {"kept": "https://kept.example/new.png", "changed": "https://changed.example/other.png"}
    assert dict((await session.execute(select(Asset.display_name, Asset.icon_url))).all()) == {"fund": "https://fund.example/new.png", "stock": "https://stock.example/other.png"}
    assert dict((await session.execute(select(UserSettings.user_id, UserSettings.avatar_url))).all()) == {ann: "https://ann.example/face.png", bob: "https://bob.example/face.png"}


@pytest.mark.asyncio
async def test_what_a_probe_gave_is_stored_as_the_original(session: AsyncSession, data_dir: Path) -> None:
    """INS-004: the asset form takes the icon from ``patch_data`` of a provider's probe, the JSON of an ``FAAssetPatchItem``, and
    saves it."""
    created = await AssetCRUDService().create_assets_bulk([FAAssetCreateItem(display_name="coin", currency="EUR")], session)
    (asset,) = created.results
    patch_data = FAAssetPatchItem(asset_id=0, icon_url=ADDRESS).model_dump(mode="json", exclude_none=True)
    await AssetCRUDService().patch_assets_bulk([_body(FAAssetPatchItem, **{**patch_data, "asset_id": asset.asset_id})], session)
    assert _served_in(data_dir) == []
    assert (await session.execute(select(Asset.icon_url).where(Asset.id == asset.asset_id))).scalar_one() == ADDRESS


@pytest.mark.asyncio
async def test_the_search_finds_a_served_address(session: AsyncSession, data_dir: Path) -> None:
    """INS-005: written past the models, in a column and in a file."""
    session.add(Asset(display_name="fund", currency="EUR", icon_url=_served(ADDRESS)))
    await session.commit()
    (data_dir / "logs").mkdir()
    (data_dir / "logs" / "a.jsonl").write_text(json.dumps({"icon_url": served_icon_url(ADDRESS)}))
    assert _served_in(data_dir) == ["assets.icon_url", "logs/a.jsonl", "sqlite/app.db"]
