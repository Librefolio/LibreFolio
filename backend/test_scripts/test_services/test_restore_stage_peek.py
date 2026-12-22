"""What the opened copy of a check tells before a restore (release 1.3, lot C9-8 and C9-10): ``stage_peek``.

- ``verify_admin_password``: the password of an active administrator of the backup matches its hash in the copy's
  database, a wrong one does not; a username that is no active administrator of the backup is
  ``StageAdminNotFoundError``; a check without its copy (gone, never there, not an id) is ``StageCopyGoneError``. The
  database is opened immutable: nothing is written beside it.
- ``admin_avatar``: the picture an administrator's avatar URL names, among the copy's uploads; ``None`` without one, for a
  URL that is no upload of the copy, and for a link.
- ``admin_avatar_addresses`` (A10): the active administrators' avatars set by a web address, by username; nothing for
  an upload, another kind of text, or a check without its copy.
- The administrator's report built on them (PV-I3, Privacy): in its JSON each address is the one the instance serves it
  at, the usernames as they are, whatever an uploaded backup wrote in its database; nothing is fetched to build it.

How: a copy built under ``tmp_path`` as a check leaves it, with the ``users`` and ``user_settings`` tables of the models (the avatar is a setting of the account). Isolation: pure.
"""

from __future__ import annotations

import json
import socket
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import create_engine

from backend.app.api.v1.backup import restore as restore_routes
from backend.app.db.models import User, UserSettings
from backend.app.schemas.backup import RestoreStage
from backend.app.services.accounts.auth_service import hash_password
from backend.app.services.platform.instance_backup import stage_peek
from backend.app.services.platform.instance_backup.paths import stage_data_dir
from backend.app.services.platform.instance_backup.staging import StagedBackup, StagingReport
from backend.test_scripts.icon_addresses import icon_key_of_the_test, stored_icon  # noqa: F401 - the fixture is used by name
from backend.test_scripts.test_utils import print_section, print_success

STAGE = "a" * 32
AVATAR_ID = "0f8fad5b-d9cb-469f-a165-70867728950e"


#: bcrypt is slow on purpose: each password of the copy is hashed once for the whole file.
_hashed = lru_cache(hash_password)


@pytest.fixture
def data_dir(tmp_path) -> Path:
    root = tmp_path / "data"
    copy = stage_data_dir(root, STAGE)
    (copy / "sqlite").mkdir(parents=True)
    (copy / "custom-uploads").mkdir()
    (copy / "custom-uploads" / f"{AVATAR_ID}.png").write_bytes(b"\x89PNG avatar")
    (copy / "custom-uploads" / f"{AVATAR_ID}.json").write_text("{}")
    # The tables of the models, as a check's copy holds them at the head: the avatar is a setting of the account.
    engine = create_engine(f"sqlite:///{copy / 'sqlite' / 'app.db'}")
    try:
        User.__table__.create(engine)
        UserSettings.__table__.create(engine)
        when = datetime(2026, 1, 1, tzinfo=UTC)
        accounts = [
            (1, "ada_admin", "Right-Pass-123!", f"/api/v1/uploads/file/{AVATAR_ID}", True, True),
            (2, "zoe_admin", "Other-Pass-456!", "https://example.org/zoe.png", True, True),
            (3, "plain_user", "User-Pass-789!", None, False, True),
            (4, "old_admin", "Old-Pass-000!", None, True, False),
            (5, "new_admin", "New-Pass-111!", "no settings", True, True),
        ]
        with engine.begin() as conn:
            for uid, name, password, avatar, superuser, active in accounts:
                conn.execute(
                    User.__table__.insert().values(
                        id=uid,
                        username=name,
                        email=f"{name}@example.org",
                        hashed_password=_hashed(password),
                        is_active=active,
                        is_superuser=superuser,
                        login_count=0,
                        donation_popup_logins_since_shown=0,
                        session_version=0,
                        is_instance_owner=False,
                        created_at=when,
                        updated_at=when,
                    )
                )
                if avatar != "no settings":
                    conn.execute(
                        UserSettings.__table__.insert().values(
                            user_id=uid,
                            base_currency="EUR",
                            language="en",
                            avatar_url=avatar,
                            created_at=when,
                            updated_at=when,
                        )
                    )
    finally:
        engine.dispose()
    return root


def test_the_password_of_an_administrator_of_the_backup_matches_and_a_wrong_one_does_not(data_dir):
    print_section("verify_admin_password")
    assert stage_peek.verify_admin_password(data_dir, STAGE, "ada_admin", "Right-Pass-123!") is True
    assert stage_peek.verify_admin_password(data_dir, STAGE, "ada_admin", "wrong") is False
    assert stage_peek.verify_admin_password(data_dir, STAGE, "zoe_admin", "Right-Pass-123!") is False
    print_success("matches only its own password")


@pytest.mark.parametrize("username", ["plain_user", "old_admin", "nobody"])
def test_only_an_active_administrator_of_the_backup_can_be_asked(data_dir, username):
    with pytest.raises(stage_peek.StageAdminNotFoundError):
        stage_peek.verify_admin_password(data_dir, STAGE, username, "anything")


@pytest.mark.parametrize("stage_id", ["b" * 32, "not-an-id"])
def test_a_check_without_its_copy_is_gone(data_dir, stage_id):
    with pytest.raises(stage_peek.StageCopyGoneError):
        stage_peek.verify_admin_password(data_dir, stage_id, "ada_admin", "Right-Pass-123!")


def test_reading_the_copy_writes_nothing_beside_its_database(data_dir):
    folder = stage_data_dir(data_dir, STAGE) / "sqlite"
    before = sorted(path.name for path in folder.iterdir())
    stage_peek.verify_admin_password(data_dir, STAGE, "ada_admin", "Right-Pass-123!")
    stage_peek.admin_avatar(data_dir, STAGE, "ada_admin")
    assert sorted(path.name for path in folder.iterdir()) == before


def test_the_avatar_of_an_administrator_is_the_upload_of_the_copy_its_url_names(data_dir):
    print_section("admin_avatar")
    picture = stage_peek.admin_avatar(data_dir, STAGE, "ada_admin")
    assert picture is not None and picture.name == f"{AVATAR_ID}.png"
    assert stage_peek.admin_avatar(data_dir, STAGE, "zoe_admin") is None, "a picture outside the copy is never fetched"
    assert stage_peek.admin_avatar(data_dir, STAGE, "new_admin") is None, "an account without settings has no picture"
    assert stage_peek.verify_admin_password(data_dir, STAGE, "new_admin", "New-Pass-111!") is True
    with pytest.raises(stage_peek.StageAdminNotFoundError):
        stage_peek.admin_avatar(data_dir, STAGE, "plain_user")
    print_success("the copy's upload, nothing else")


def test_an_avatar_that_is_a_link_is_not_served(data_dir, tmp_path):
    uploads = stage_data_dir(data_dir, STAGE) / "custom-uploads"
    (uploads / f"{AVATAR_ID}.png").unlink()
    outside = tmp_path / "secret.png"
    outside.write_bytes(b"secret")
    (uploads / f"{AVATAR_ID}.png").symlink_to(outside)
    assert stage_peek.admin_avatar(data_dir, STAGE, "ada_admin") is None


def test_an_avatar_set_by_address_is_given_as_the_copy_holds_it(data_dir):
    """A10 (T-16): the developer's administrator has an avatar set by an address on another site. The report used to show
    the initial: ``admin_avatar`` serves only the copy's uploads. The address is now given to the report, whose JSON serves it
    through the instance (PV-I3, below)."""
    print_section("admin_avatar_addresses")
    assert stage_peek.admin_avatar_addresses(data_dir, STAGE) == {"zoe_admin": "https://example.org/zoe.png"}, "only the active administrators' addresses: an upload is read from the copy"
    print_success("the address of zoe_admin, nothing else")


def test_an_avatar_that_is_no_web_address_is_not_given(data_dir):
    database = stage_data_dir(data_dir, STAGE) / "sqlite" / "app.db"
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.execute("UPDATE user_settings SET avatar_url = ? WHERE user_id = 2", ("javascript:alert(1)",))
        conn.execute("UPDATE user_settings SET avatar_url = ? WHERE user_id = 1", ("http://example.org/ada.png",))
    assert stage_peek.admin_avatar_addresses(data_dir, STAGE) == {"ada_admin": "http://example.org/ada.png"}


@pytest.mark.parametrize("stage_id", ["b" * 32, "not-an-id"])
def test_a_check_without_its_copy_gives_no_avatar_address(data_dir, stage_id):
    assert stage_peek.admin_avatar_addresses(data_dir, stage_id) == {}


# =====================================================================================================================
# PV-I3: the administrators' avatars in the report's JSON
# =====================================================================================================================


@pytest.fixture
def nothing_is_fetched(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every name asked and every connection opened from here on: each one is also an error."""
    touched: list[str] = []

    def refusing(name: str) -> Any:
        def refuse(*_args: Any, **_kwargs: Any) -> None:
            touched.append(name)
            raise AssertionError(f"{name}: the report of a check asks nothing to anybody")

        return refuse

    monkeypatch.setattr(socket.socket, "connect", refusing("connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", refusing("connect_ex"))
    monkeypatch.setattr(socket, "create_connection", refusing("create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", refusing("getaddrinfo"))
    return touched


def _set_avatar(data_dir: Path, user_id: int, avatar: str | bytes, *, as_text: bool = False) -> None:
    """``avatar`` in the database of the copy, as an archive prepared by hand may hold it: no form checked it. ``as_text``
    stores the bytes as a text, valid UTF-8 or not."""
    with closing(sqlite3.connect(stage_data_dir(data_dir, STAGE) / "sqlite" / "app.db")) as conn, conn:
        conn.execute(f"UPDATE user_settings SET avatar_url = {'CAST(? AS TEXT)' if as_text else '?'} WHERE user_id = ?", (avatar, user_id))


def _report_json(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The JSON of the report as ``GET /backup/restore/stage/{id}`` answers it, inside its check."""
    when = datetime(2026, 1, 1, tzinfo=UTC)
    report = StagingReport(
        stage_id=STAGE,
        staged_at=when,
        expires_at=when,
        backup=StagedBackup(created_at=when, app_version="9.9.9", alembic_revision="rev", origin="ui"),
        app_version="9.9.9",
        head_revision="rev",
        action="same",
        migrations=[],
        post_migration_fixes=[],
        tables={},
        foreign_key_violations_before=0,
        foreign_key_violations_after=0,
        files=0,
        files_size=0,
        database_size=0,
        instance_key_included=False,
        administrators=["ada_admin", "zoe_admin", "new_admin"],
        warnings=[],
        blockers=[],
        control_totals="absent",
        control_totals_differences=[],
        control_totals_differences_count=0,
        restorable=True,
    )
    monkeypatch.setattr(restore_routes, "get_data_dir", lambda: data_dir)
    stage = RestoreStage(stage_id=STAGE, status="done", done_bytes=1, total_bytes=1, created_at=when, report=restore_routes._report_view(report))
    return json.loads(stage.model_dump_json())["report"]


@pytest.mark.usefixtures("icon_key_of_the_test")
def test_the_report_serves_the_administrators_avatars(data_dir, monkeypatch, nothing_is_fetched):
    """PV-I3: the page of the restore asks the instance, not the sites the backup names. A username is a key of the map and
    may be anything, an address included: it stays as it is."""
    print_section("The report: avatars served, usernames intact")
    odd_name = "https://zoe.example/é"
    with closing(sqlite3.connect(stage_data_dir(data_dir, STAGE) / "sqlite" / "app.db")) as conn, conn:
        conn.execute("UPDATE users SET username = ? WHERE id = 1", (odd_name,))
    _set_avatar(data_dir, 1, "http://example.org/ada.png")

    addresses = _report_json(data_dir, monkeypatch)["administrator_avatar_addresses"]

    assert {name: stored_icon(address) for name, address in addresses.items()} == {odd_name: "http://example.org/ada.png", "zoe_admin": "https://example.org/zoe.png"}
    assert stage_peek.admin_avatar_addresses(data_dir, STAGE) == {odd_name: "http://example.org/ada.png", "zoe_admin": "https://example.org/zoe.png"}, "in the process they are the originals"
    assert nothing_is_fetched == []
    print_success("two addresses served, their usernames as they are")


#: What an uploaded backup may hold as an avatar, and what the copy gives of it: the address as it is, or nothing.
HOSTILE = {
    "private-address": ("https://10.0.0.1/a.png", True),
    "metadata-of-the-cloud": ("https://169.254.169.254/latest/meta-data/", True),
    "loopback": ("http://127.0.0.1:6040/api/v1/users", True),
    "user-info": ("https://user:pw@site.example/a.png", True),
    "broken-host": ("https://[bad/a.png", True),
    "very-long": ("https://site.example/" + "x" * 1_000_000, True),
    "control-characters": ("https://site.example/\x01\x7f\x00a.png", True),
    "file": ("file:///etc/passwd", False),
    "script": ("javascript:alert(1)", False),
    "own-route": ("/api/v1/users", False),
}


@pytest.mark.usefixtures("icon_key_of_the_test")
@pytest.mark.parametrize("kind", list(HOSTILE))
def test_a_hostile_avatar_never_breaks_the_report(data_dir, monkeypatch, nothing_is_fetched, kind):
    """PV-I3: the report is built and written whatever the database of an uploaded backup says, and asks nothing to anybody:
    the guard of the icons refuses a private address when the page asks for the picture, not before."""
    address, given = HOSTILE[kind]
    _set_avatar(data_dir, 1, address)
    assert stage_peek.admin_avatar(data_dir, STAGE, "ada_admin") is None

    addresses = _report_json(data_dir, monkeypatch)["administrator_avatar_addresses"]

    expected = {"zoe_admin": "https://example.org/zoe.png"} | ({"ada_admin": address} if given else {})
    assert stage_peek.admin_avatar_addresses(data_dir, STAGE) == expected
    assert {name: stored_icon(served) for name, served in addresses.items()} == expected
    assert nothing_is_fetched == []


@pytest.mark.usefixtures("icon_key_of_the_test")
def test_an_address_that_ends_with_a_line_never_breaks_the_report(data_dir, monkeypatch, nothing_is_fetched):
    """PV-I3: whether the copy gives it or not is free; given, it is served."""
    _set_avatar(data_dir, 1, "https://site.example/a.png\n")
    addresses = _report_json(data_dir, monkeypatch)["administrator_avatar_addresses"]
    assert stored_icon(addresses.get("ada_admin")) in (None, "https://site.example/a.png\n", "https://site.example/a.png")
    assert stored_icon(addresses["zoe_admin"]) == "https://example.org/zoe.png"
    assert nothing_is_fetched == []


@pytest.mark.usefixtures("icon_key_of_the_test")
@pytest.mark.parametrize(("avatar", "as_text"), [(b"https://a.example/\xed\xa0\x80", True), (b"https://a.example/\xff", True), (b"https://a.example/x.png", False)], ids=["lone-surrogate", "not-utf-8", "a-blob"])
def test_a_text_that_cannot_be_read_never_breaks_the_report(data_dir, monkeypatch, nothing_is_fetched, avatar, as_text):
    """PV-I3: a text that is no UTF-8 (half a surrogate pair) loses the pictures, never the report; a blob is no address."""
    _set_avatar(data_dir, 1, avatar, as_text=as_text)
    addresses = _report_json(data_dir, monkeypatch)["administrator_avatar_addresses"]
    assert "ada_admin" not in addresses
    assert {stored_icon(address) for address in addresses.values()} <= {"https://example.org/zoe.png"}
    assert nothing_is_fetched == []


# =====================================================================================================================
# C9-9: a backup the server keeps, taken as the archive of a restore
# =====================================================================================================================


def _kept(tmp_path: Path, monkeypatch, *, name: str = "librefolio-backup-20261107-120000.zip", sealed: bool = False):
    from types import SimpleNamespace  # noqa: PLC0415

    from backend.app.services.platform.instance_backup import retention  # noqa: PLC0415

    folder = tmp_path / "data" / "backups" / "kept-one"
    folder.mkdir(parents=True)
    (folder / name).write_bytes(b"PK\x03\x04 the archive")
    job = SimpleNamespace(job_id="c" * 32, file_name=name, sealed=sealed, created_at=None)
    monkeypatch.setattr(retention, "list_kept", lambda _data_dir: [SimpleNamespace(job=job, folder=folder, size=20)])
    return tmp_path / "data", folder / name


def test_a_kept_backup_becomes_an_upload_by_a_link_and_stays(tmp_path, monkeypatch):
    from backend.app.services.platform.instance_backup import restore_jobs  # noqa: PLC0415
    from backend.app.services.platform.instance_backup.paths import upload_path  # noqa: PLC0415

    print_section("upload_from_kept")
    data_dir, archive = _kept(tmp_path, monkeypatch)
    uploaded = restore_jobs.upload_from_kept("c" * 32, data_dir=data_dir)
    target = upload_path(data_dir, uploaded.upload_id)
    assert (uploaded.kind, uploaded.size) == ("zip", archive.stat().st_size)
    assert target.read_bytes() == archive.read_bytes()
    assert target.stat().st_ino == archive.stat().st_ino, "a hard link: no byte copied"
    target.unlink()
    assert archive.is_file(), "the check removes its upload, never the kept backup"
    print_success("linked, the kept backup untouched")


def test_an_unknown_or_sealed_kept_backup_is_refused(tmp_path, monkeypatch):
    from backend.app.services.platform.instance_backup import restore_jobs  # noqa: PLC0415

    data_dir, _archive = _kept(tmp_path, monkeypatch, name="librefolio-backup-20261107-120000.tar", sealed=True)
    with pytest.raises(restore_jobs.KeptBackupNotFoundError):
        restore_jobs.upload_from_kept("d" * 32, data_dir=data_dir)
    with pytest.raises(restore_jobs.KeptBackupSealedError):
        restore_jobs.upload_from_kept("c" * 32, data_dir=data_dir)
