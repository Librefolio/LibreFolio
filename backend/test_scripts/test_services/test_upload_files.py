"""
UP-1 (release 1.5): an uploaded file reaches the disk in blocks, never whole in memory. Selector: ``services upload-files``.

What is tested:

(a) ``store_stream``: the target appears only when whole, with the bytes and the size of the source and the permissions any
    written file gets; an error half way leaves neither the target nor a provisional file; while it writes, the
    provisional file has a name no uploaded file can have.
(b) ``remove_abandoned_uploads``: a provisional file nobody writes goes, one being written stays, nothing else is touched.
(c) The two savers, ``static_uploads.save_upload`` and ``storage.save_uploaded_file``: a failure at any point (the copy,
    the detection, the sidecar) leaves the folder as it was; the real type is told from the first block, a long ``.json``
    included.
(d) The two routes, through a real multipart request in process: the answers (400, 413, 507) and nothing written; the
    memory of a 50 MB upload stays within a few blocks.
(e) The startup step ``upload-leftovers`` and the backup: a provisional file is never archived nor reported as left out.

Pure: data directories under ``tmp_path``, the routes on a small app in process; no lane server, no network.
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import tracemalloc
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from backend.app.api.v1 import uploads as uploads_api
from backend.app.api.v1.auth import get_current_user
from backend.app.api.v1.brokers import files as broker_files_api
from backend.app.db import get_session_generator
from backend.app.schemas.brim import BRIMFileInfo
from backend.app.services.brim import storage
from backend.app.services.brim.registry import BRIMProviderRegistry
from backend.app.services.files import static_uploads
from backend.app.services.files.upload_leftovers import sweep_upload_leftovers
from backend.app.services.platform import app_lifespan
from backend.app.services.platform.instance_backup.archive import collect_files
from backend.app.services.platform.storage_limit import StorageLimitExceededError, StorageLimitProblem
from backend.app.utils.runtime import upload_files
from backend.app.utils.runtime.upload_files import is_provisional_upload, remove_abandoned_uploads, store_stream, stream_size
from backend.test_scripts.test_utils import print_section, print_success

MB = 1024 * 1024
USER_ID = 7
BROKER_ID = 3
LIMIT_MB = 60
BIG_BYTES = 50 * MB


@pytest.fixture(autouse=True)
def data_dir(monkeypatch, tmp_path) -> Path:
    """A data directory of the test's own, with the folders of the two savers."""
    root = tmp_path / "data"
    monkeypatch.setattr(static_uploads, "get_data_dir", lambda: root)
    monkeypatch.setattr(storage, "get_data_dir", lambda: root)
    for name in ("custom-uploads", "broker_reports"):
        (root / name).mkdir(parents=True)
    # The mark of the last change is another file's subject (test_data_mark_outside.py) and writes in the lane's own folder.
    monkeypatch.setattr(uploads_api.data_mark, "mark_changed", lambda: None)
    return root


def _files(root: Path) -> list[str]:
    """Every file below ``root``, the lock files of the reports aside."""
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file() and ".locks" not in path.parts)


class _BreaksHalfWay(io.BytesIO):
    """A source whose read fails once ``after`` bytes were given: a disk or a network error in the middle of the copy."""

    def __init__(self, content: bytes, after: int) -> None:
        super().__init__(content)
        self.after = after

    def readinto(self, buffer: Any) -> int:
        self._check()
        return super().readinto(buffer)

    def read(self, size: int | None = -1) -> bytes:
        self._check()
        return super().read(size)

    def _check(self) -> None:
        if self.tell() >= self.after:
            raise OSError("broken half way")


class _Repeated(io.RawIOBase):
    """``size`` bytes of a text file, made while they are read: never whole in memory, so the measure sees only the app."""

    BLOCK = b"2024-01-01;a line of a long file\n" * 1986

    def __init__(self, size: int) -> None:
        self.left = size

    def __iter__(self):
        while self.left > 0:
            block = self.BLOCK[: self.left]
            self.left -= len(block)
            yield block


# =============================================================================
# (a) store_stream
# =============================================================================


@pytest.mark.parametrize("size", [0, 1, MB - 1, MB, MB + 1, 3 * MB + 5])
def test_the_target_holds_the_source_whole_and_nothing_else_stays(tmp_path, size):
    content = os.urandom(size)
    source = io.BytesIO(content)
    source.seek(min(size, 10))  # wherever a check left the source, the copy starts from its beginning
    target = tmp_path / "file.bin"

    assert stream_size(source) == size
    assert store_stream(source, target) == size
    assert target.read_bytes() == content
    assert _files(tmp_path) == ["file.bin"]


def test_the_stored_file_has_the_permissions_of_any_written_file(tmp_path):
    (tmp_path / "written").write_bytes(b"x")
    store_stream(io.BytesIO(b"x"), tmp_path / "stored")
    assert (tmp_path / "stored").stat().st_mode == (tmp_path / "written").stat().st_mode


def test_an_error_half_way_leaves_neither_the_target_nor_a_provisional_file(tmp_path):
    source = _BreaksHalfWay(os.urandom(3 * MB), after=2 * MB)
    with pytest.raises(OSError, match="broken half way"):
        store_stream(source, tmp_path / "file.bin")
    assert source.tell() >= 2 * MB, "barrier: the copy was under way"
    assert _files(tmp_path) == []


def test_until_it_is_whole_the_file_is_there_only_under_a_provisional_name(tmp_path):
    """The name starts with a dot: an uploaded file is ``<uuid><suffix>``, and even a ``.part`` one never does."""
    seen: list[str] = []

    class Watched(io.BytesIO):
        def read(self, size: int | None = -1) -> bytes:
            seen.extend(_files(tmp_path))
            return super().read(size)

        def readinto(self, buffer: Any) -> int:
            seen.extend(_files(tmp_path))
            return super().readinto(buffer)

    store_stream(Watched(os.urandom(2 * MB)), tmp_path / "file.part")
    assert seen and "file.part" not in seen, f"the target must not be there before the copy ends: {seen}"
    assert all(is_provisional_upload(name) for name in seen), seen
    assert _files(tmp_path) == ["file.part"] and not is_provisional_upload("file.part")


# =============================================================================
# (b) What a run killed outright leaves
# =============================================================================


def _provisional(folder: Path, name: str = ".0a1b.csv.part") -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(b"half a file")
    assert is_provisional_upload(path.name), "barrier: a provisional name"
    return path


def test_an_abandoned_provisional_file_goes_and_nothing_else(tmp_path):
    _provisional(tmp_path)
    _provisional(tmp_path / "uploaded" / "broker_3")
    kept = ["0a1b.part", "0a1b.json", ".avatars_seeded", ".0a1b.x.tmp"]
    for name in kept:
        (tmp_path / name).write_bytes(b"kept")
    outside = tmp_path.parent / "outside.bin"
    outside.write_bytes(b"outside")
    (tmp_path / ".link.part").symlink_to(outside)

    assert remove_abandoned_uploads(tmp_path) == 2
    assert _files(tmp_path) == sorted([*kept, ".link.part"]) and outside.read_bytes() == b"outside"
    assert remove_abandoned_uploads(tmp_path / "missing") == 0


def test_a_provisional_file_being_written_is_left_to_its_writer(tmp_path):
    """Another worker starts while this one receives a file: its clean-up must not take the file from under the copy."""
    removed: list[int] = []

    class CleanedUpMeanwhile(io.BytesIO):
        def read(self, size: int | None = -1) -> bytes:
            removed.append(remove_abandoned_uploads(tmp_path))
            return super().read(size)

        def readinto(self, buffer: Any) -> int:
            removed.append(remove_abandoned_uploads(tmp_path))
            return super().readinto(buffer)

    content = os.urandom(2 * MB)
    store_stream(CleanedUpMeanwhile(content), tmp_path / "file.bin")
    assert removed and set(removed) == {0}, removed
    assert (tmp_path / "file.bin").read_bytes() == content


def test_a_provisional_file_taken_before_it_was_locked_is_made_again(tmp_path, monkeypatch):
    """The clean-up may come between the creation of the file and its lock: the writer sees it and starts again."""
    real, calls = upload_files._lock, []

    def lock_after_a_clean_up(descriptor: int) -> None:
        calls.append(descriptor)
        if len(calls) == 1:
            assert remove_abandoned_uploads(tmp_path) == 1, "barrier: not locked yet, the clean-up takes it"
        real(descriptor)

    monkeypatch.setattr(upload_files, "_lock", lock_after_a_clean_up)
    store_stream(io.BytesIO(b"content"), tmp_path / "file.bin")
    assert len(calls) == 2 and (tmp_path / "file.bin").read_bytes() == b"content"
    assert _files(tmp_path) == ["file.bin"]


def test_the_startup_step_cleans_both_folders_and_never_raises(data_dir, monkeypatch):
    monkeypatch.setattr("backend.app.services.files.upload_leftovers.get_data_dir", lambda: data_dir)
    _provisional(data_dir / "custom-uploads")
    _provisional(data_dir / "broker_reports" / "uploaded" / "broker_3")
    steps = {step.name: step for step in app_lifespan.STARTUP_STEPS}
    assert "upload-leftovers" in steps and steps["upload-leftovers"].skip_when is None
    asyncio.run(_run(steps["upload-leftovers"]))
    assert _files(data_dir) == []

    def broken(_root: Path) -> int:
        raise PermissionError("not readable")

    monkeypatch.setattr("backend.app.services.files.upload_leftovers.remove_abandoned_uploads", broken)
    sweep_upload_leftovers()


async def _run(step: Any) -> None:
    await step.run()


def test_a_backup_made_during_an_upload_neither_holds_the_provisional_file_nor_reports_it(data_dir):
    (data_dir / "custom-uploads" / "0a1b.csv").write_bytes(b"whole")
    _provisional(data_dir / "custom-uploads")
    _provisional(data_dir / "broker_reports" / "uploaded" / "broker_3")
    files, skipped = collect_files(data_dir)
    assert ([file.entry for file in files], skipped) == (["custom-uploads/0a1b.csv"], [])


# =============================================================================
# (c) The two savers
# =============================================================================


def _save_static(content: Any) -> Any:
    return static_uploads.save_upload(content, "notes.csv", user_id=USER_ID)


def _save_report(content: Any) -> Any:
    return storage.save_uploaded_file(content, "report.csv", user_id=USER_ID, broker_id=BROKER_ID)


SAVERS = [pytest.param(_save_static, id="static"), pytest.param(_save_report, id="report")]


@pytest.mark.parametrize("save", SAVERS)
def test_a_saver_takes_an_open_file_as_it_takes_bytes(data_dir, save):
    content = b"date,amount\n2024-01-01,10\n"
    from_bytes, from_file = save(content), save(io.BytesIO(content))
    assert from_bytes.size_bytes == from_file.size_bytes == len(content)
    stored = list(data_dir.rglob("*.csv"))
    assert len(stored) == 2 and all(path.read_bytes() == content for path in stored)


@pytest.mark.parametrize("save", SAVERS)
def test_a_copy_that_fails_leaves_the_folders_as_they_were(data_dir, save):
    with pytest.raises(OSError, match="broken half way"):
        save(_BreaksHalfWay(b"a,b\n" * MB, after=2 * MB))
    assert _files(data_dir) == []


def _fail(*_args: Any, **_kwargs: Any) -> Any:
    raise OSError("no sidecar")


@pytest.mark.parametrize(
    ("save", "module", "name"),
    [
        pytest.param(_save_static, static_uploads, "_save_metadata", id="static-sidecar"),
        pytest.param(_save_report, storage, "_write_metadata_atomic", id="report-sidecar"),
        pytest.param(_save_report, BRIMProviderRegistry, "get_compatible_plugins", id="report-detection"),
    ],
)
def test_a_failure_after_the_copy_leaves_no_file_without_its_sidecar(data_dir, monkeypatch, save, module, name):
    monkeypatch.setattr(module, name, _fail)
    with pytest.raises(OSError, match="no sidecar"):
        save(b"a,b\n1,2\n")
    assert _files(data_dir) == []


@pytest.mark.skipif(not static_uploads.MAGIC_AVAILABLE, reason="libmagic is not installed")
@pytest.mark.parametrize(
    ("name", "content", "expected"),
    [
        pytest.param("photo.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00" + b"\0" * (3 * MB), "image/png", id="png"),
        pytest.param("report.pdf", b"%PDF-1.7\n" + b"x" * (3 * MB), "application/pdf", id="pdf"),
        pytest.param("rows.csv", b"date,type,amount\n" + b"2024-01-01,BUY,10.5\n" * 150_000, "text/csv", id="csv"),
        # libmagic knows a JSON only when it reads it whole: the first block of a longer one looks like plain text.
        pytest.param("data.json", json.dumps([{"day": "2024-01-01", "value": i} for i in range(60_000)]).encode(), "application/json", id="json"),
        pytest.param("notes.json", b"not a json at all\n" * 100_000, "text/plain", id="text-named-json"),
    ],
)
def test_the_type_of_a_file_longer_than_the_first_block_is_the_one_of_the_whole_file(name, content, expected):
    import magic  # noqa: PLC0415 — an optional library: only where the test runs

    assert len(content) > static_uploads.TYPE_HEAD_BYTES, "barrier: longer than what the type is read from"
    assert magic.from_buffer(content, mime=True) == expected, "barrier: what libmagic says of the whole content"
    assert static_uploads.save_upload(io.BytesIO(content), name, user_id=USER_ID).mime_type == expected


#: The first bytes of a Windows program: the DOS header, then the PE signature it points to.
WINDOWS_PROGRAM = b"MZ" + b"\0" * 58 + (64).to_bytes(4, "little") + b"PE\0\0" + b"\x64\x86" + b"\0" * 200


@pytest.mark.skipif(not static_uploads.MAGIC_AVAILABLE, reason="libmagic is not installed")
def test_a_refused_type_writes_nothing(data_dir):
    with pytest.raises(static_uploads.UploadSecurityError):
        static_uploads.save_upload(io.BytesIO(WINDOWS_PROGRAM + b"\0" * (2 * MB)), "notes.txt", user_id=USER_ID)
    assert _files(data_dir) == []


# =============================================================================
# (d) The two routes, through a real multipart request
# =============================================================================


@pytest.fixture
def app(monkeypatch) -> FastAPI:
    """The two upload routes alone, a signed-in user who may write to the broker, and a limit of ``LIMIT_MB``."""
    application = FastAPI()
    application.include_router(uploads_api.router)
    application.include_router(broker_files_api.file_router, prefix="/reports")
    application.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=USER_ID, is_superuser=True)
    application.dependency_overrides[get_session_generator] = lambda: None

    async def limit(_session: Any) -> int:
        return LIMIT_MB

    class Brokers:
        def __init__(self, _session: Any) -> None: ...

        async def _check_user_access(self, *_args: Any, **_kwargs: Any) -> str:
            return "OWNER"

    for module in (uploads_api, broker_files_api):
        monkeypatch.setattr(module, "get_max_upload_mb", limit)
        monkeypatch.setattr(module, "require_room_for", lambda _size: None)
    monkeypatch.setattr(broker_files_api, "BrokerService", Brokers)
    return application


ROUTES = [pytest.param("/uploads", id="static"), pytest.param("/reports/upload", id="report")]


async def _post(app: FastAPI, route: str, content: Any, filename: str = "notes.csv") -> httpx.Response:
    """The multipart body is written by hand, in blocks: httpx would hold a file given to ``files=`` in the same process."""
    line = "up1boundary"
    fields = f'--{line}\r\nContent-Disposition: form-data; name="broker_id"\r\n\r\n{BROKER_ID}\r\n'
    head = f'{fields}--{line}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\nContent-Type: text/plain\r\n\r\n'.encode()

    async def body():
        yield head
        for block in [content] if isinstance(content, bytes) else content:
            yield block
        yield f"\r\n--{line}--\r\n".encode()

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        return await client.post(route, content=body(), headers={"content-type": f"multipart/form-data; boundary={line}"})


@pytest.mark.asyncio
@pytest.mark.parametrize("route", ROUTES)
async def test_an_upload_past_the_limit_is_413_and_writes_nothing(app, data_dir, monkeypatch, route):
    async def one(_session: Any) -> int:
        return 1

    for module in (uploads_api, broker_files_api):
        monkeypatch.setattr(module, "get_max_upload_mb", one)
    exact = await _post(app, route, b"a" * MB)
    assert exact.status_code == 200, f"barrier: a file of exactly the limit is kept: {exact.text}"
    before = _files(data_dir)
    for module in (uploads_api, broker_files_api):
        monkeypatch.setattr(module, "require_room_for", lambda _size: pytest.fail("the size is checked before the room"))
    refused = await _post(app, route, b"a" * (MB + 1))
    assert (refused.status_code, refused.json()["detail"]) == (413, "File too large. Maximum size is 1 MB")
    assert _files(data_dir) == before


@pytest.mark.asyncio
@pytest.mark.parametrize("route", ROUTES)
async def test_an_upload_without_room_is_507_and_writes_nothing(app, data_dir, monkeypatch, route):
    asked: list[int] = []

    def no_room(size: int) -> None:
        asked.append(size)
        raise StorageLimitExceededError(StorageLimitProblem(limit_mb=5, used_bytes=4 * MB, required_bytes=6 * MB, disk_missing_bytes=0))

    for module in (uploads_api, broker_files_api):
        monkeypatch.setattr(module, "require_room_for", no_room)
    refused = await _post(app, route, b"a,b\n" * 1000)
    assert (refused.status_code, refused.json()["detail"]["code"]) == (507, "storage_limit_exceeded")
    assert asked == [4000], "the room is asked for the size of the file"
    assert _files(data_dir) == []


@pytest.mark.asyncio
async def test_a_blocked_extension_is_400_on_both_and_only_a_report_may_not_be_empty(app, data_dir):
    for route in ("/uploads", "/reports/upload"):
        blocked = await _post(app, route, b"x = 1\n", filename="notes.py")
        assert (blocked.status_code, blocked.json()["detail"]) == (400, "File extension '.py' is not allowed")
    empty = await _post(app, "/reports/upload", b"")
    assert (empty.status_code, empty.json()["detail"]) == (400, "Empty file")
    assert _files(data_dir) == []
    assert (await _post(app, "/uploads", b"")).json()["file"]["size_bytes"] == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("route", ROUTES)
async def test_a_large_upload_never_sits_whole_in_memory(app, data_dir, monkeypatch, route):
    """50 MB through the whole route: the peak of the memory Python asks for stays within a few blocks. The detection of
    the plugins is left out: it reads the report as each plugin does, which this lot does not change."""
    monkeypatch.setattr(BRIMProviderRegistry, "get_compatible_plugins", lambda _path: [])
    assert (await _post(app, route, b"warm-up\n")).status_code == 200, "barrier: what is loaded once is loaded before the measure"
    tracemalloc.start()
    try:
        response = await _post(app, route, _Repeated(BIG_BYTES))
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert response.status_code == 200, response.text
    body = response.json()
    stored = [path for path in data_dir.rglob("*.csv") if path.stat().st_size == BIG_BYTES]
    assert (body.get("file") or body)["size_bytes"] == BIG_BYTES and len(stored) == 1, "barrier: the whole file was stored"
    print_section(f"{route}: peak {peak / MB:.1f} MB for a file of {BIG_BYTES // MB} MB")
    assert peak < 8 * upload_files.COPY_BLOCK_BYTES, f"the peak is {peak / MB:.1f} MB: the file is held in memory"
    print_success("the file went to the disk in blocks")


def test_the_report_answer_is_unchanged():
    """The fields of the answer of the report upload: this lot changes how a file is written, not what is said of it."""
    info = _save_report(b"a,b\n1,2\n")
    assert isinstance(info, BRIMFileInfo) and (info.filename, info.size_bytes, info.target_broker_id) == ("report.csv", 8, BROKER_ID)
