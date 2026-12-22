"""CLD-14 — the «data changed» mark for what the ``Session`` listener cannot see.

``test_data_mark.py`` pins the mark itself and the listener. A change made outside a ``Session`` (a file, raw
``sqlite3``), or in a table the listener ignores (``price_history``, ``fx_rates``), is said with an explicit
``data_mark.mark_changed()``. A hosting provider's copy is fresh while the mark is not later than the backup's creation,
so a missed move loses data.

The contract pinned here, one prefix per point (``-k p1``):

* **p1** manual prices: an upsert moves the mark, later than the LAST commit of the request (one commit per asset), also
  when it fails after a first commit; a refusal before any write does not; a deletion only when it removes rows.
* **p2** manual FX rates: the same for the upsert (one commit per rate) and for the deletions, also when the date-range
  deletion fails after a ``delete_all`` removed rows.
* **p3** uploaded files: upload, deletion and scope change move it; a refusal does not.
* **p4** broker reports: a saved, deleted or moved file moves it; a read, a plugin re-detection and a saved parse result
  do not; a combined report-set file moves it.
* **p5** a restore: applied, committed, rolled back and recovered move it; a restore that waits does not; the two files
  of the mark are no part of an archive nor of the swap.
* **p6** a price refresh that writes a provider's asset event does not move it.
* **p7** the panel's status answers the mark's instant and does not move it, with the static token and with a ticket.

Everything is called in-process: endpoint functions with every parameter passed, services as they are. Every database
and every file is under ``tmp_path``. No server, no network, no clock wait.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import secrets
import shutil
import zipfile
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI, HTTPException, UploadFile
from sqlalchemy import event
from sqlalchemy.orm import Session
from starlette.datastructures import Headers
from structlog.testing import capture_logs

from backend.app.api.v1 import uploads
from backend.app.api.v1.assets.prices import delete_prices_bulk, upsert_prices_bulk
from backend.app.api.v1.fx import currencies
from backend.app.config import API_V1_PREFIX
from backend.app.db.models import AssetEventType, FxRate, PriceHistory
from backend.app.schemas.assets.events import FAAssetEventPoint
from backend.app.schemas.brim import BRIMCombinedTable, BRIMDerivedRef
from backend.app.schemas.common import Currency, DateRangeModel
from backend.app.schemas.fx import FXDeleteItem, FXUpsertItem
from backend.app.schemas.prices import FAAssetDelete, FAPriceWritePoint, FAUpsert
from backend.app.schemas.refresh import FARefreshItem, SyncStatus
from backend.app.schemas.uploads import UploadScope, UploadUpdateRequest
from backend.app.services.assets.manager import AssetSourceManager
from backend.app.services.assets.registry import AssetProviderRegistry
from backend.app.services.brim import combined_files, storage
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.files import static_uploads
from backend.app.services.platform import data_mark
from backend.app.services.platform.hosting_panel import access as panel_access_module
from backend.app.services.platform.sleep_wake import activity as activity_module
from backend.app.utils.runtime.cache import clear_cache
from backend.app.utils.runtime.rate_window import SlidingWindowLimiter
from backend.app.utils.runtime.version import get_git_version
from backend.test_scripts.test_api import test_panel_restore_api as panel_cases
from backend.test_scripts.test_services import test_backup_apply as restores
from backend.test_scripts.test_services import test_backup_staging as cases
from backend.test_scripts.test_services import test_data_mark as marks

# The data directory of each test (autouse) and the app's own engine on its database.
configured = marks.configured
app_db = marks.app_db
# The real databases and the checked backup a restore starts from; the two autouse fixtures of the restore tests.
databases = restores.databases
head_archive = restores.head_archive
checked = restores.checked
fresh_boots = restores.fresh_boots
no_inherited_block = restores.no_inherited_block

DAY = marks.DAY
NEXT_DAY = DAY + timedelta(days=1)
LOCK_FILE = ".data_changed.lock"


# =============================================================================
# Helpers
# =============================================================================


@contextlib.contextmanager
def _commits() -> Iterator[list[datetime]]:
    """A moment taken at every commit of a session (a released savepoint is none), BEFORE the mark's own listener runs:
    a mark written by the last commit, or after it, is never earlier than the last moment."""
    taken: list[datetime] = []

    def record(session: Session) -> None:
        if not session.in_nested_transaction():
            taken.append(datetime.now(UTC))

    event.listen(Session, "after_commit", record, insert=True)
    try:
        yield taken
    finally:
        event.remove(Session, "after_commit", record)


def _assert_after_last_commit(database: marks.Db, commits: list[datetime], at_least: int) -> None:
    assert len(commits) >= at_least, f"barrier: the request commits at least {at_least} times, not {len(commits)}"
    moment = marks._stamp(database.root)
    assert moment >= commits[-1], f"the mark ({moment.isoformat()}) is not later than the last commit ({commits[-1].isoformat()}): a backup taken between them would pass for fresh"


def _assert_mark_untouched(root: Path) -> None:
    assert (root / marks.MARK_FILE).read_bytes() == marks.OLD_BYTES, f"the mark moved: {(root / marks.MARK_FILE).read_text()}"


def _files(folder: Path) -> dict[str, bytes]:
    """Every file below ``folder`` with its bytes, the lock files aside."""
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and ".locks" not in path.parts}


def _prices_of(database: marks.Db, asset_id: int) -> int:
    return database.rows("SELECT COUNT(*) FROM price_history WHERE asset_id = ?", asset_id)[0][0]


def _rates_of(database: marks.Db, base: str, quote: str) -> int:
    return database.rows("SELECT COUNT(*) FROM fx_rates WHERE base = ? AND quote = ?", base, quote)[0][0]


def _point(asset_id: int, *, day: date = DAY, close: str = "1", currency: str | None = None) -> FAUpsert:
    return FAUpsert(asset_id=asset_id, prices=[FAPriceWritePoint(date=day, close=Decimal(close), currency=currency)])


async def _store_prices(database: marks.Db, asset_id: int) -> None:
    async with database.session() as session:
        session.add_all([PriceHistory(asset_id=asset_id, date=day, close=Decimal("1"), currency="USD", source_plugin_key="MANUAL") for day in (DAY, NEXT_DAY)])
        await session.commit()


async def _store_rates(database: marks.Db) -> None:
    async with database.session() as session:
        session.add_all([FxRate(date=DAY, base=base, quote="USD", rate=Decimal("1.1"), source="MANUAL") for base in ("EUR", "GBP")])
        await session.commit()


# =============================================================================
# p1. Manual prices
# =============================================================================


@pytest.mark.asyncio
async def test_p1_an_upsert_moves_the_mark_after_its_last_commit(app_db: marks.Db) -> None:
    world = await marks._seed(app_db)
    request = [_point(world.asset_id), _point(world.bare_asset_id)]
    async with marks._moves(app_db):
        with _commits() as commits:
            async with app_db.session() as session:
                response = await upsert_prices_bulk(request, session=session, _current_user=None)
        assert response.inserted_count == 2, f"barrier: both assets were written: {response}"
    _assert_after_last_commit(app_db, commits, 2)


@pytest.mark.asyncio
@pytest.mark.parametrize(("error", "status"), [(RuntimeError, 500), (ValueError, 400)], ids=["unexpected-500", "domain-400"])
async def test_p1_an_upsert_that_fails_after_a_first_commit_moves_the_mark(app_db: marks.Db, monkeypatch: pytest.MonkeyPatch, error: type[Exception], status: int) -> None:
    """The second asset's commit fails: the first asset's prices are stored all the same."""
    world = await marks._seed(app_db)
    async with marks._moves(app_db):
        with _commits() as commits:
            async with app_db.session() as session:
                real, calls = session.commit, []

                async def commit() -> None:
                    calls.append(None)
                    if len(calls) == 2:
                        raise error("the second asset's commit fails")
                    await real()

                monkeypatch.setattr(session, "commit", commit)
                with pytest.raises(HTTPException) as failure:
                    await upsert_prices_bulk([_point(world.asset_id), _point(world.bare_asset_id)], session=session, _current_user=None)
        assert failure.value.status_code == status, failure.value.detail
        assert (_prices_of(app_db, world.asset_id), _prices_of(app_db, world.bare_asset_id)) == (1, 0), "barrier: half of the request is on disk"
    _assert_after_last_commit(app_db, commits, 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("refused", ["date-out-of-range", "currency-mismatch"])
async def test_p1_an_upsert_refused_before_any_write_does_not_move_the_mark(app_db: marks.Db, refused: str) -> None:
    world = await marks._seed(app_db)
    wrong = {"date-out-of-range": {"day": date.today() + timedelta(days=30)}, "currency-mismatch": {"currency": "GBP"}}[refused]
    async with marks._stays(app_db):
        async with app_db.session() as session:
            with pytest.raises(HTTPException) as failure:
                await upsert_prices_bulk([_point(world.asset_id), _point(world.bare_asset_id, **wrong)], session=session, _current_user=None)
        assert failure.value.status_code == 422, failure.value.detail
        assert (_prices_of(app_db, world.asset_id), _prices_of(app_db, world.bare_asset_id)) == (0, 0), "barrier: nothing was written"


@pytest.mark.asyncio
async def test_p1_deleting_stored_prices_moves_the_mark(app_db: marks.Db) -> None:
    world = await marks._seed(app_db)
    await _store_prices(app_db, world.asset_id)
    async with marks._moves(app_db):
        with _commits() as commits:
            async with app_db.session() as session:
                response = await delete_prices_bulk([FAAssetDelete(asset_id=world.asset_id, date_ranges=[DateRangeModel(start=DAY, end=NEXT_DAY)])], session=session, _current_user=None)
        assert response.total_deleted == 2, response
    _assert_after_last_commit(app_db, commits, 1)


@pytest.mark.asyncio
async def test_p1_deleting_no_price_does_not_move_the_mark(app_db: marks.Db) -> None:
    world = await marks._seed(app_db)
    await _store_prices(app_db, world.asset_id)
    elsewhere = DateRangeModel(start=date(2020, 1, 1), end=date(2020, 1, 31))
    async with marks._stays(app_db):
        async with app_db.session() as session:
            response = await delete_prices_bulk([FAAssetDelete(asset_id=world.asset_id, date_ranges=[elsewhere])], session=session, _current_user=None)
        assert response.total_deleted == 0, response
        assert _prices_of(app_db, world.asset_id) == 2, "barrier: the stored prices are there"


# =============================================================================
# p2. Manual FX rates
# =============================================================================


def _rate(base: str, quote: str = "USD", rate: str = "1.1", day: date = DAY) -> FXUpsertItem:
    return FXUpsertItem(rate_date=day, base=base, quote=quote, rate=Decimal(rate))


@pytest.mark.asyncio
async def test_p2_a_rate_upsert_moves_the_mark_after_its_last_commit(app_db: marks.Db) -> None:
    async with marks._moves(app_db):
        with _commits() as commits:
            async with app_db.session() as session:
                response = await currencies.upsert_rates_endpoint([_rate("EUR"), _rate("GBP")], session=session, _current_user=None)
        assert response.success_count == 2, f"barrier: both rates were written: {response}"
    _assert_after_last_commit(app_db, commits, 2)


@pytest.mark.asyncio
@pytest.mark.parametrize("refused", ["every-item", "date-out-of-range"])
async def test_p2_a_refused_rate_upsert_does_not_move_the_mark(app_db: marks.Db, refused: str) -> None:
    items, status = {
        "every-item": ([_rate("USD"), _rate("EUR", rate="1E-101")], 400),
        "date-out-of-range": ([_rate("EUR"), _rate("GBP", day=date.today() + timedelta(days=30))], 422),
    }[refused]
    async with marks._stays(app_db):
        async with app_db.session() as session:
            with pytest.raises(HTTPException) as failure:
                await currencies.upsert_rates_endpoint(items, session=session, _current_user=None)
        assert failure.value.status_code == status, failure.value.detail
        assert app_db.rows("SELECT COUNT(*) FROM fx_rates") == [(0,)], "barrier: nothing was written"


def _deletion(base: str, *, all_of_it: bool = False, day: date = DAY) -> FXDeleteItem:
    return FXDeleteItem(from_currency=base, to_currency="USD", delete_all=all_of_it, date_range=None if all_of_it else DateRangeModel(start=day))


@pytest.mark.asyncio
@pytest.mark.parametrize("all_of_it", [False, True], ids=["date-range", "delete-all"])
async def test_p2_deleting_stored_rates_moves_the_mark(app_db: marks.Db, all_of_it: bool) -> None:
    await _store_rates(app_db)
    async with marks._moves(app_db):
        with _commits() as commits:
            async with app_db.session() as session:
                response = await currencies.delete_rates_endpoint([_deletion("EUR", all_of_it=all_of_it)], session=session, _current_user=None)
        assert response.total_deleted == 1, response
    _assert_after_last_commit(app_db, commits, 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("deletion", [_deletion("EUR", day=date(2020, 1, 1)), _deletion("CHF", all_of_it=True)], ids=["date-range", "delete-all"])
async def test_p2_deleting_no_rate_does_not_move_the_mark(app_db: marks.Db, deletion: FXDeleteItem) -> None:
    await _store_rates(app_db)
    async with marks._stays(app_db):
        async with app_db.session() as session:
            response = await currencies.delete_rates_endpoint([deletion], session=session, _current_user=None)
        assert response.total_deleted == 0, response
        assert app_db.rows("SELECT COUNT(*) FROM fx_rates") == [(2,)], "barrier: the stored rates are there"


@pytest.mark.asyncio
async def test_p2_a_failed_range_deletion_after_a_delete_all_still_moves_the_mark(app_db: marks.Db, monkeypatch: pytest.MonkeyPatch) -> None:
    await _store_rates(app_db)

    async def broken(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("the date-range deletion fails")

    monkeypatch.setattr(currencies, "delete_rates_bulk", broken)
    async with marks._moves(app_db):
        with _commits() as commits:
            async with app_db.session() as session:
                with pytest.raises(HTTPException) as failure:
                    await currencies.delete_rates_endpoint([_deletion("EUR", all_of_it=True), _deletion("GBP")], session=session, _current_user=None)
        assert failure.value.status_code == 500, failure.value.detail
        assert (_rates_of(app_db, "EUR", "USD"), _rates_of(app_db, "GBP", "USD")) == (0, 1), "barrier: the delete_all is on disk, the range is not"
    _assert_after_last_commit(app_db, commits, 1)


# =============================================================================
# p3. Uploaded files
# =============================================================================


def _person(user_id: int) -> SimpleNamespace:
    return SimpleNamespace(id=user_id, is_superuser=False)


async def _upload(database: marks.Db, user_id: int, filename: str = "notes.csv", content: bytes = b"a,b\n1,2\n", content_type: str = "text/csv") -> Any:
    file = UploadFile(file=io.BytesIO(content), filename=filename, headers=Headers({"content-type": content_type}))
    async with database.session() as session:
        return await uploads.upload_file(file=file, description=None, scope=None, current_user=_person(user_id), session=session)


def _stored_upload(user_id: int, scope: UploadScope) -> str:
    return static_uploads.save_upload(content=b"a,b\n1,2\n", original_filename="stored.csv", user_id=user_id, mime_type="text/csv", scope=scope).id


@pytest.mark.asyncio
async def test_p3_an_upload_moves_the_mark(app_db: marks.Db) -> None:
    world = await marks._seed(app_db)
    async with marks._moves(app_db):
        response = await _upload(app_db, world.user_id)
        assert [name for name in _files(app_db.root / "custom-uploads") if name.startswith(response.file.id)], "barrier: the file is in this test's data directory"


@pytest.mark.asyncio
async def test_p3_deleting_an_upload_moves_the_mark(app_db: marks.Db) -> None:
    world = await marks._seed(app_db)
    file_id = _stored_upload(world.user_id, UploadScope.PERSONAL)
    async with marks._moves(app_db):
        response = await uploads.delete_file(file_id, current_user=_person(world.user_id))
        assert response.success and static_uploads.get_upload_info(file_id) is None


@pytest.mark.asyncio
async def test_p3_changing_an_uploads_scope_moves_the_mark(app_db: marks.Db) -> None:
    world = await marks._seed(app_db)
    file_id = _stored_upload(world.user_id, UploadScope.PERSONAL)
    async with marks._moves(app_db):
        info = await uploads.update_file(file_id, UploadUpdateRequest(scope=UploadScope.COMMON), current_user=_person(world.user_id))
        assert info.scope == UploadScope.COMMON, info


@pytest.mark.asyncio
@pytest.mark.parametrize("refused", ["blocked-type", "too-large"])
async def test_p3_a_refused_upload_does_not_move_the_mark(app_db: marks.Db, monkeypatch: pytest.MonkeyPatch, refused: str) -> None:
    world = await marks._seed(app_db)
    filename, content, status = "notes.csv", b"a,b\n1,2\n", 400
    if refused == "blocked-type":
        filename = "run.sh"
    else:

        async def one_mb(_session: Any) -> int:
            return 1

        monkeypatch.setattr(uploads, "get_max_upload_mb", one_mb)
        content, status = b"a" * (1024 * 1024 + 1), 413
    async with marks._stays(app_db):
        with pytest.raises(HTTPException) as failure:
            await _upload(app_db, world.user_id, filename, content)
        assert failure.value.status_code == status, failure.value.detail
        assert _files(app_db.root / "custom-uploads") == {}, "barrier: nothing was written"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("action", "target", "status"),
    [("delete", "unknown", 404), ("update", "unknown", 404), ("delete", "common", 403), ("update", "common", 403), ("delete", "personal", 404), ("update", "personal", 404)],
    ids=lambda value: str(value),
)
async def test_p3_a_refused_deletion_or_change_does_not_move_the_mark(app_db: marks.Db, action: str, target: str, status: int) -> None:
    """``common`` and ``personal`` are another user's files."""
    world = await marks._seed(app_db)
    file_id = "00000000-0000-0000-0000-000000000000" if target == "unknown" else _stored_upload(world.user_id, UploadScope(target))
    before = _files(app_db.root / "custom-uploads")
    stranger = _person(world.spare_user_id)
    async with marks._stays(app_db):
        with pytest.raises(HTTPException) as failure:
            if action == "delete":
                await uploads.delete_file(file_id, current_user=stranger)
            else:
                await uploads.update_file(file_id, UploadUpdateRequest(scope=UploadScope.COMMON), current_user=stranger)
        assert failure.value.status_code == status, failure.value.detail
        assert _files(app_db.root / "custom-uploads") == before, "barrier: nothing changed"


# =============================================================================
# p4. Broker reports
# =============================================================================

BROKER_ID = 7
UNKNOWN_FILE = "00000000-0000-0000-0000-000000000000"


def _report(name: str = "report.csv") -> Any:
    BRIMProviderRegistry.auto_discover()
    return storage.save_uploaded_file(b"date;amount\n2025-01-02;1\n", name, user_id=1, broker_id=BROKER_ID)


def _sidecar(file_id: str) -> dict[str, Any]:
    path = storage._find_metadata_path(file_id)
    assert path is not None, f"no sidecar of {file_id}"
    return json.loads(path.read_text())


@pytest.mark.asyncio
async def test_p4_saving_a_report_moves_the_mark(app_db: marks.Db) -> None:
    async with marks._moves(app_db):
        info = _report()
        assert storage.get_file_path(info.file_id).is_relative_to(app_db.root), "barrier: the file is in this test's data directory"


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["delete", "move-to-parsed", "move-to-failed"])
async def test_p4_deleting_or_moving_a_report_moves_the_mark(app_db: marks.Db, action: str) -> None:
    info = _report()
    act = {"delete": storage.delete_file, "move-to-parsed": storage.move_to_parsed, "move-to-failed": lambda file_id: storage.move_to_failed(file_id, "cannot be read")}[action]
    async with marks._moves(app_db):
        assert act(info.file_id) is True


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["delete-unknown", "move-unknown-to-parsed", "move-unknown-to-failed", "move-parsed-to-failed", "move-failed-to-parsed"])
async def test_p4_a_report_call_that_does_nothing_does_not_move_the_mark(app_db: marks.Db, action: str) -> None:
    info = _report()
    if action == "move-parsed-to-failed":
        assert storage.move_to_parsed(info.file_id)
    if action == "move-failed-to-parsed":
        assert storage.move_to_failed(info.file_id, "cannot be read")
    act = {
        "delete-unknown": lambda: storage.delete_file(UNKNOWN_FILE),
        "move-unknown-to-parsed": lambda: storage.move_to_parsed(UNKNOWN_FILE),
        "move-unknown-to-failed": lambda: storage.move_to_failed(UNKNOWN_FILE, "cannot be read"),
        "move-parsed-to-failed": lambda: storage.move_to_failed(info.file_id, "cannot be read"),
        "move-failed-to-parsed": lambda: storage.move_to_parsed(info.file_id),
    }[action]
    before = _files(storage.get_broker_reports_dir())
    async with marks._stays(app_db):
        assert act() is False
        assert _files(storage.get_broker_reports_dir()) == before, "barrier: nothing changed"


@pytest.mark.asyncio
async def test_p4_listing_reports_does_not_move_the_mark(app_db: marks.Db) -> None:
    info = _report()
    async with marks._stays(app_db):
        assert [found.file_id for found in storage.list_files()] == [info.file_id]


@pytest.mark.asyncio
async def test_p4_a_plugin_redetection_does_not_move_the_mark(app_db: marks.Db, monkeypatch: pytest.MonkeyPatch) -> None:
    info = _report()
    monkeypatch.setattr(storage, "detection_signature", lambda: "a-later-version")
    async with marks._stays(app_db):
        assert [found.file_id for found in storage.list_files()] == [info.file_id]
        assert _sidecar(info.file_id)["plugins_signature"] == "a-later-version", "barrier: the listing rewrote the sidecar"


@pytest.mark.asyncio
async def test_p4_saving_a_parse_result_does_not_move_the_mark(app_db: marks.Db) -> None:
    info = _report()
    async with marks._stays(app_db):
        assert storage.save_parse_result(info.file_id, {"transactions": []}) is True
        assert _sidecar(info.file_id)["last_parse_result"] == {"transactions": []}, "barrier: the result was saved"


@pytest.mark.asyncio
async def test_p4_save_combined_file_moves_the_mark(app_db: marks.Db) -> None:
    """Kept apart: a combined file is rebuilt from its members, so this one case may be dropped."""
    member = _report()
    table = BRIMCombinedTable(headers=["lf_row_kind", "lf_source"], rows=[["row", "report.csv"]])
    async with marks._moves(app_db):
        combined = combined_files.save_combined_file(broker_id=BROKER_ID, plugin_code="cld14", plugin_version="1", members=[BRIMDerivedRef(file_id=member.file_id, filename=member.filename)], table=table, filename="combined", user_id=1)
        assert storage.get_file_path(combined.file_id) is not None, "barrier: the combined file was written"


# =============================================================================
# p5. A restore
# =============================================================================


def _restore_world(tmp_path: Path, databases: Any, checked: Any) -> tuple[Any, Any]:
    """``apply`` and an instance with a confirmed restore waiting."""
    apply = restores.apply_module()
    instance = restores.build(tmp_path / "data", databases, checked)
    restores.confirm(apply, instance)
    return apply, instance


@contextlib.contextmanager
def _moves_in(root: Path) -> Iterator[None]:
    marks._set_old(root)
    since = datetime.now(UTC)
    yield
    marks._assert_moved(root, since)


def _swapped_folders(instance: Any) -> dict[str, Any]:
    return {name: restores.tree(instance.root / name) for name in restores.SWAPPED}


def test_p5_applying_a_restore_moves_the_mark(tmp_path, databases, checked) -> None:
    apply, instance = _restore_world(tmp_path, databases, checked)
    with _moves_in(instance.root):
        state = apply.apply_pending_restore(instance.root, boot=restores.never_ran(apply), now=instance.applied_at)
        assert state.status == "applied", state
        assert _swapped_folders(instance) == instance.staged, "barrier: the restored data are live"


def test_p5_committing_a_restore_moves_the_mark_again(tmp_path, databases, checked) -> None:
    """The commit rewrites accounts and links with raw ``sqlite3``."""
    apply, instance = _restore_world(tmp_path, databases, checked)
    boot = restores.never_ran(apply)
    apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at)
    with _moves_in(instance.root):
        state = apply.finish_pending_restore(instance.root, boot=boot, now=instance.committed_at)
        assert state.status == "committed" and state.session_version, f"barrier: the accounts were rewritten: {state}"


@pytest.mark.parametrize("reason", ["first_start_failed", "swap_failed", "swap_interrupted"])
def test_p5_rolling_a_restore_back_moves_the_mark(tmp_path, databases, checked, reason) -> None:
    """The way back from the safety backup (CLD-3c) rewrites the four folders: their data as ``data_of`` reads them,
    the database by its rows, each file 0600 and each folder 0700 as the way back writes them."""
    apply, instance = _restore_world(tmp_path, databases, checked)
    first, second = restores.never_ran(apply), restores.never_ran(apply, 1)
    fails: frozenset[int] = frozenset()
    if reason == "first_start_failed":
        apply.apply_pending_restore(instance.root, boot=first, now=instance.applied_at)
    elif reason == "swap_interrupted":
        restores.killed(apply, instance, 3, boot=first, now=instance.applied_at)
    else:
        fails = frozenset({3})
    with _moves_in(instance.root):
        with restores.running(apply, fail_at=fails) if fails else contextlib.nullcontext():
            state = apply.apply_pending_restore(instance.root, boot=second, now=instance.applied_at)
        assert (state.status, state.reason) == ("rolled_back", reason), state
        assert restores.data_of(instance.root) == instance.data_before, "barrier: the data of before are back"


def test_p5_recovering_an_unreadable_restore_moves_the_mark(tmp_path, databases, checked) -> None:
    """The recovery moves folders back from ``.restore/previous/``, which only a swap of a release before CLD-3c
    leaves: a restore applied in place keeps the data of before in its safety backup instead."""
    apply, instance = _restore_world(tmp_path, databases, checked)
    restores.as_an_earlier_release_left_it(apply, instance, status="applied")
    restores.state_file(instance.root).write_bytes(b"not json")
    with _moves_in(instance.root):
        recovered = apply.recover_unreadable_restore(instance.root)
        assert recovered.moved_back == restores.SWAPPED, recovered
        assert _swapped_folders(instance) == instance.live, "barrier: the data of before are back"


@pytest.mark.parametrize("waiting", ["instance_blocked", "other_data_directory"])
def test_p5_a_restore_that_waits_does_not_move_the_mark(tmp_path, databases, checked, monkeypatch, waiting) -> None:
    apply, instance = _restore_world(tmp_path, databases, checked)
    root = instance.root
    if waiting == "instance_blocked":
        monkeypatch.setenv(restores.BLOCKED_VARIABLE, "true")
    else:
        root = tmp_path / "copy-of-data"
        shutil.copytree(instance.root, root, symlinks=True)
    marks._set_old(root)
    state = apply.apply_pending_restore(root, boot=restores.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.waiting) == ("pending", waiting), state
    _assert_mark_untouched(root)


def test_p5_a_start_with_nothing_left_to_restore_does_not_move_the_mark(tmp_path, databases, checked) -> None:
    """Every later start runs both steps again, on a restore already applied by it or committed."""
    apply, instance = _restore_world(tmp_path, databases, checked)
    boot = restores.never_ran(apply)
    apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at)
    marks._set_old(instance.root)
    assert apply.apply_pending_restore(instance.root, boot=boot, now=instance.applied_at).status == "applied"
    _assert_mark_untouched(instance.root)
    apply.finish_pending_restore(instance.root, boot=boot, now=instance.committed_at)
    marks._set_old(instance.root)
    later = restores.never_ran(apply, 1)
    assert apply.apply_pending_restore(instance.root, boot=later, now=instance.committed_at).status == "committed"
    assert apply.finish_pending_restore(instance.root, boot=later, now=instance.committed_at).status == "committed"
    _assert_mark_untouched(instance.root)


def test_p5_the_swap_leaves_the_files_of_the_mark_where_they_are(tmp_path, databases, checked) -> None:
    apply, instance = _restore_world(tmp_path, databases, checked)
    data_mark.mark_changed(instance.root)
    lock = os.stat(instance.root / LOCK_FILE).st_ino
    assert apply.apply_pending_restore(instance.root, boot=restores.never_ran(apply), now=instance.applied_at).status == "applied"
    assert data_mark.read_mark(instance.root) is not None, "the mark stays at the root of the data directory"
    assert os.stat(instance.root / LOCK_FILE).st_ino == lock, "the lock file is the same file"
    assert _swapped_folders(instance) == instance.staged, "barrier: the restored data are live"
    assert not [name for name in restores.SWAPPED if [path for path in (instance.root / name).rglob("*") if path.name in {marks.MARK_FILE, LOCK_FILE}]], "neither file of the mark is in a folder the restore replaced"


def test_p5_an_archive_carries_neither_file_of_the_mark(tmp_path, databases, monkeypatch) -> None:
    data = cases.make_data_dir(tmp_path / "data", databases.head)
    data_mark.mark_changed(data)
    assert (data / marks.MARK_FILE).is_file() and (data / LOCK_FILE).is_file(), "precondition: both files of the mark are there"
    monkeypatch.setenv("LF_APP_VERSION", cases.APP_VERSION)
    get_git_version.cache_clear()
    try:
        built = cases.build_into(data, tmp_path / "work")
    finally:
        get_git_version.cache_clear()
    with zipfile.ZipFile(built.path) as archive:
        names = archive.namelist()
    assert [name for name in names if name.endswith(cases.LOGO)], f"barrier: the archive holds the data: {names}"
    assert not [name for name in names if "data_changed" in name], names


# =============================================================================
# p6. A price refresh that writes a provider's asset event
# =============================================================================

#: A day of the refreshed range on which the seed holds no event.
EVENT_DAY = date(2025, 1, 3)


@pytest.fixture
def fresh_history_cache() -> Iterator[None]:
    clear_cache("asset_history_fetch")
    yield
    clear_cache("asset_history_fetch")


@pytest.mark.asyncio
async def test_p6_a_refresh_that_writes_a_provider_event_does_not_move_the_mark(app_db: marks.Db, monkeypatch: pytest.MonkeyPatch, fresh_history_cache: None) -> None:
    """The first refresh adds the dividend, the second changes it in place."""
    AssetProviderRegistry.auto_discover()
    world = await marks._seed(app_db)
    provider = type(AssetProviderRegistry.get_provider_instance("mockprov"))
    real = provider.get_history_value
    amount = [Decimal("0.5")]

    async def with_a_dividend(self: Any, *args: Any, **kwargs: Any) -> Any:
        history = await real(self, *args, **kwargs)
        dividend = FAAssetEventPoint(date=EVENT_DAY, type=AssetEventType.DIVIDEND.value, value=Currency(code="USD", amount=amount[0]))
        return history.model_copy(update={"events": [dividend]})

    monkeypatch.setattr(provider, "get_history_value", with_a_dividend)
    request = FARefreshItem(asset_id=world.asset_id, date_range=DateRangeModel(start=date(2025, 1, 1), end=EVENT_DAY))
    for value in (Decimal("0.5"), Decimal("0.75")):
        amount[0] = value
        clear_cache("asset_history_fetch")
        async with marks._stays(app_db):
            async with app_db.session() as session:
                response = await AssetSourceManager.bulk_refresh_prices([request], session)
            assert [result.status for result in response.results] == [SyncStatus.OK], f"barrier: the refresh ran: {response}"
            stored = app_db.rows("SELECT value FROM asset_events WHERE asset_id = ? AND date = ? AND provider_assignment_id = ?", world.asset_id, EVENT_DAY.isoformat(), world.assignment_id)
            assert [Decimal(str(row[0])) for row in stored] == [value], f"barrier: the provider's event was written: {stored}"


# =============================================================================
# p7 — the panel's status reads the mark
# =============================================================================


def _panel_credentials(monkeypatch: pytest.MonkeyPatch, credential: str) -> list[str]:
    """Two ``Authorization`` values of ``credential``, with no other switch or credential of the panel from the runner; a
    ticket serves once, so each call has its own."""
    for name in (*panel_cases.PANEL_ENVIRONMENT, panel_cases.AWAIT_VARIABLE, panel_cases.BLOCKED_VARIABLE, "LIBREFOLIO_INSTANCE_KEY", "LIBREFOLIO_INSTANCE_KEY_FILE", "LIBREFOLIO_INSTANCE_KEY_ACCEPT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(activity_module, "ACTIVITY", activity_module.Activity())
    monkeypatch.setattr(panel_access_module, "PANEL_ATTEMPTS", SlidingWindowLimiter(20, 600, clock=lambda: 1_000_000.0))
    if credential == "static-token":
        token = secrets.token_hex(32)
        monkeypatch.setenv(panel_cases.STATUS_TOKEN_VARIABLE, token)
        return [f"Bearer {token}"] * 2
    monkeypatch.setenv(panel_cases.PUBLIC_URL_VARIABLE, panel_cases.PUBLIC_URL)
    monkeypatch.setenv(panel_cases.KEYS_VARIABLE, panel_cases.KEY.entry)
    return [panel_cases.ticket("status").authorization for _ in range(2)]


@pytest.fixture(scope="module")
def server_app() -> FastAPI:
    """The server's app. Of the module, so it is imported before any test opens an engine: its first import empties the
    engines, and the next use would be a start, which moves the mark."""
    from backend.app.main import app  # noqa: PLC0415 — only this point needs the whole app

    return app


@pytest.mark.asyncio
@pytest.mark.parametrize("credential", ["static-token", "signed-ticket"])
async def test_p7_the_panels_status_answers_the_mark_and_does_not_move_it(server_app: FastAPI, app_db: marks.Db, monkeypatch: pytest.MonkeyPatch, credential: str) -> None:
    """Two calls on the app's own database, where the listener would see a write: the file keeps its bytes, and each call
    answered the instant it holds."""
    authorizations = _panel_credentials(monkeypatch, credential)
    async with marks._stays(app_db):
        with capture_logs():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server_app), base_url="http://librefolio.test") as client:
                responses = [await client.get(f"{API_V1_PREFIX}/panel/status", headers={"Authorization": value}) for value in authorizations]
        assert [response.status_code for response in responses] == [200, 200], f"barrier: the status answered: {[response.text for response in responses]}"

    answered = [response.json().get("data_changed_at") for response in responses]
    assert all(answered), f"each answer holds data_changed_at: {[response.text for response in responses]}"
    assert [datetime.fromisoformat(value) for value in answered] == [marks.OLD, marks.OLD], f"the instant of the mark, {marks.OLD.isoformat()}: {answered}"
