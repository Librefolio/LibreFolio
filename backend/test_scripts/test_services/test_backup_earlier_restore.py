"""
A restore LibreFolio 1.3 or 1.4 left half way (``instance_backup/earlier_restore.py``): they moved the live folders to
``.restore/previous/``, which this version no longer undoes. The start stops before it touches anything, with exit status
78, and says to start once the version used before. Selector: ``services backup-earlier-restore``.

(a) ``find``: a state of those versions ``applying``, ``applied`` or ``rolling_back``, whatever ``previous/`` holds; a state
    that cannot be read, when ``previous/`` holds a folder of the data, or cannot be listed itself. Nothing else: no
    restore, one that waits or has ended (``previous/`` may be a leftover), a restore of this version at any phase, an
    unreadable state without data of before. It writes nothing.
(b) The launcher: 78 on each of them, uvicorn never run, the message on the standard error, nothing on the volume changed;
    any other data directory, or one the check cannot look at, runs the server. A real launcher in a child process, with
    one server process and with several.
(c) The startup step ``pending-restore``, for a server started without the launcher: ``RestoreOfEarlierVersionError``,
    nothing changed. It is the last guard.
(d) ``recover_unreadable_restore``: refused (``restore_apply_failed``), nothing changed, not even while a server runs.
(e) A restore those versions only confirmed is applied as one of this version.

Pure: every data directory is under ``tmp_path``. No lane database, no network; a child process only for the launcher.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from backend.app import launcher
from backend.app.config import PROJECT_ROOT
from backend.app.services.platform.instance_backup import apply, earlier_restore
from backend.app.services.platform.instance_backup.paths import RESTORE_FOLDER, SWAPPED_FOLDERS
from backend.test_scripts.test_services import test_backup_apply as base
from backend.test_scripts.test_services import test_backup_staging as cases
from backend.test_scripts.test_utils import print_success

# The module fixtures of test_backup_apply.py, re-exported, and its autouse ones.
databases = base.databases
head_archive = base.head_archive
configured_data_dir = base.configured_data_dir
checked = base.checked
fresh_boots = base.fresh_boots
no_inherited_block = base.no_inherited_block

STOPPED = 78
HALF_WAY = ("applying", "applied", "rolling_back")
WAITING_OR_ENDED = ("pending", "committed", "rolled_back")
CONFIRMED_AT = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)
needs_permissions = pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), reason="root reads everything")


def state_of_1_4(root: Path, status: str, **changes) -> dict:
    """The state file as 1.3.0 and 1.4.0 write it (their ``RestoreState`` is the same): no ``mode``, no safety backup."""
    moved = status in HALF_WAY
    ended = CONFIRMED_AT + timedelta(minutes=5) if status in ("committed", "rolled_back") else None
    return {
        "format": 1,
        "status": status,
        "stage_id": cases.VALID_ID,
        "data_dir": str(root.resolve()),
        "confirmed_at": CONFIRMED_AT.isoformat(),
        "confirmed_by": "anna",
        "confirmed_via": "admin",
        "backup_created_at": (CONFIRMED_AT - timedelta(days=1)).isoformat(),
        "backup_app_version": "v1.4.0",
        "action": "same",
        "swap": [{"name": name, "live": True, "staged": True} for name in SWAPPED_FOLDERS] if moved else [],
        "boot": {"pid": 999_999, "started": 1_760_000_000.0} if moved else None,
        "applied_at": (CONFIRMED_AT + timedelta(minutes=1)).isoformat() if status == "applied" else None,
        "finished_at": ended.isoformat() if ended else None,
        "reason": "swap_interrupted" if status in ("rolling_back", "rolled_back") else None,
        "waiting": None,
        "session_version": 1_760_000_000_000 if status == "committed" else None,
        "owner_user_id": None,
        "owner_outcome": None,
        "token_watermark": 3 if status == "applied" else None,
        **changes,
    }


def data_dir(tmp_path: Path, state: dict | str | None, *, previous: tuple[str, ...] | None = ("sqlite",)) -> Path:
    """A data directory with its live folders, ``state`` in ``.restore/restore.json`` and folders in ``previous/``."""
    root = tmp_path / "data"
    for name in SWAPPED_FOLDERS:
        cases.write_files(root / name, {"live.txt": name.encode()})
    folder = root / RESTORE_FOLDER
    folder.mkdir(mode=0o700)
    if state is not None:
        content = state if isinstance(state, str) else json.dumps(state, indent=2)
        (folder / "restore.json").write_text(content, encoding="utf-8")
    if previous is not None:
        (folder / "previous").mkdir(mode=0o700)
        for name in previous:
            cases.write_files(folder / "previous" / name, {"before.txt": name.encode()})
    return root


def everything(root: Path) -> dict[str, tuple]:
    """Every path under ``root``: its type and mode, size, times and content."""
    found: dict[str, tuple] = {}
    for path in [root, *sorted(root.rglob("*"))]:
        info = path.lstat()
        found[str(path.relative_to(root))] = (info.st_mode, info.st_size, info.st_mtime_ns, path.read_bytes() if path.is_file() and not path.is_symlink() else None)
    return found


def of_1_4(status: str, previous: tuple[str, ...] | None = ("sqlite", "custom-uploads")):
    return pytest.param(lambda tmp: data_dir(tmp, state_of_1_4(tmp / "data", status), previous=previous), "half_way", id=f"{status}-{'with' if previous else 'without'}-data-of-before")


def unreadable(content: str, name: str):
    return pytest.param(lambda tmp: data_dir(tmp, content), "unreadable", id=f"unreadable-{name}")


STOPS = [
    *(of_1_4(status) for status in HALF_WAY),
    of_1_4("applying", None),
    unreadable("{ half a sta", "not-json"),
    unreadable("[]", "not-an-object"),
    unreadable(json.dumps({"format": 9, "status": "applied"}), "another-format"),
]


# =============================================================================
# (a) What stops a start
# =============================================================================


@pytest.mark.parametrize(("arrange", "why"), STOPS)
def test_a_restore_an_earlier_version_left_half_way_is_found_and_nothing_is_written(tmp_path, arrange, why):
    root = arrange(tmp_path)
    before = everything(root)
    found = earlier_restore.find(root)
    assert found is not None and found.why == why, f"{found}"
    assert "the version you used before" in found.message and "1.4" not in found.message, f"the way out, no version number: {found.message}"
    assert everything(root) == before, "only read"
    print_success(f"{why}: found")


@needs_permissions
@pytest.mark.parametrize("closed", ["previous", ""], ids=["previous", "the-restore-folder"])
def test_a_previous_that_cannot_be_listed_stops_the_start_with_an_unreadable_state(tmp_path, closed):
    root = data_dir(tmp_path, "not a state")
    refused = root / RESTORE_FOLDER / closed
    refused.chmod(0)
    try:
        found = earlier_restore.find(root)
    finally:
        refused.chmod(0o700)
    assert found is not None and found.why == "not_listable", f"{found}"
    assert str(root / RESTORE_FOLDER / "previous") in found.message and "permissions" in found.message, f"the folder and what to check: {found.message}"
    print_success("not listable: stopped")


def test_a_readable_state_that_waits_or_ended_starts_whatever_previous_says(tmp_path, monkeypatch):
    root = data_dir(tmp_path, state_of_1_4(tmp_path / "data", "committed"))
    monkeypatch.setattr(earlier_restore, "_data_of_before", lambda _root: None)
    assert earlier_restore.find(root) is None
    print_success("a readable end needs no look at previous/")


STARTS = [
    pytest.param(lambda tmp: tmp / "data", id="no-data-directory"),
    pytest.param(lambda tmp: data_dir(tmp, None, previous=None), id="no-restore"),
    pytest.param(lambda tmp: data_dir(tmp, None), id="no-state-previous-there"),
    *(pytest.param(lambda tmp, status=status: data_dir(tmp, state_of_1_4(tmp / "data", status)), id=f"{status}-previous-there") for status in WAITING_OR_ENDED),
    *(pytest.param(lambda tmp, status=status: data_dir(tmp, state_of_1_4(tmp / "data", status, mode="replace")), id=f"this-version-{status}") for status in HALF_WAY),
    pytest.param(lambda tmp: data_dir(tmp, "not a state", previous=None), id="unreadable-no-previous"),
    pytest.param(lambda tmp: data_dir(tmp, "not a state", previous=()), id="unreadable-previous-empty"),
    pytest.param(lambda tmp: data_dir(tmp, "not a state", previous=("other",)), id="unreadable-previous-without-a-folder-of-the-data"),
]


@pytest.mark.parametrize("arrange", STARTS)
def test_anything_else_does_not_stop_a_start(tmp_path, arrange):
    root = arrange(tmp_path)
    before = everything(root) if root.exists() else None
    assert earlier_restore.find(root) is None
    assert (everything(root) if root.exists() else None) == before, "only read"
    print_success("the start goes on")


def test_a_restore_folder_that_is_a_link_is_not_looked_into(tmp_path):
    elsewhere = data_dir(tmp_path / "elsewhere", state_of_1_4(tmp_path, "applied"))
    root = tmp_path / "data"
    root.mkdir()
    (root / RESTORE_FOLDER).symlink_to(elsewhere / RESTORE_FOLDER, target_is_directory=True)
    assert earlier_restore.find(root) is None, "ignored, as the startup step ignores it"
    print_success("a link: ignored")


# =============================================================================
# (b) The launcher
# =============================================================================


@pytest.mark.parametrize(("arrange", "why"), STOPS)
def test_the_launcher_ends_with_78_before_the_server_runs(tmp_path, monkeypatch, capsys, arrange, why):
    root = arrange(tmp_path)
    monkeypatch.setenv("LIBREFOLIO_DATA_DIR", str(root))
    monkeypatch.setattr("backend.app.config.is_test_mode", lambda: False)
    before, ran = everything(root), []
    code = launcher.main(["app"], run=lambda arguments: ran.append(arguments) or 0, start_again=lambda _generation: ran.append("again"))
    said = capsys.readouterr()
    assert (code, ran) == (STOPPED, []), f"{why}: 78, the server never run: {code}, {ran}"
    assert earlier_restore.EXIT_STATUS == STOPPED
    assert "the version you used before" in said.err, f"the message on the standard error: {said.err}"
    assert everything(root) == before, "nothing on the volume changed"
    print_success(f"{why}: 78")


@pytest.mark.parametrize("problem", ["none", "a-check-that-fails"])
def test_the_launcher_runs_the_server_otherwise(tmp_path, monkeypatch, problem):
    root = data_dir(tmp_path, state_of_1_4(tmp_path / "data", "committed"))
    monkeypatch.setenv("LIBREFOLIO_DATA_DIR", str(root))
    monkeypatch.setattr("backend.app.config.is_test_mode", lambda: False)
    if problem == "a-check-that-fails":

        def broken(_root: Path) -> None:
            raise RuntimeError("the check itself failed")

        monkeypatch.setattr(earlier_restore, "find", broken)
    monkeypatch.setattr(launcher.signal, "signal", lambda *_: None)
    ran: list = []
    assert launcher.main(["app"], run=lambda arguments: ran.append(arguments) or 0) == 0 and ran == [["app"]], f"the server ran: {ran}"
    print_success(f"{problem}: the server runs")


def closed_previous(root: Path) -> Path:
    """``.restore/previous/`` made a folder nobody may list; given back by the caller."""
    refused = root / RESTORE_FOLDER / "previous"
    refused.chmod(0)
    return refused


@pytest.mark.parametrize("case", ["half-way", "half-way-workers", "unreadable", pytest.param("not-listable", marks=needs_permissions)])
def test_a_real_launcher_exits_with_78(tmp_path, case):
    """A launcher of its own, whose log would be a file of this very data directory: nothing is written there."""
    root = data_dir(tmp_path, state_of_1_4(tmp_path / "data", "applied") if case.startswith("half-way") else "not a state")
    before = everything(root)
    environment = {key: value for key, value in os.environ.items() if not key.startswith("LIBREFOLIO_")}
    environment.update(LIBREFOLIO_DATA_DIR=str(root), PYTHONPATH=str(PROJECT_ROOT), TMPDIR=str(tmp_path))
    arguments = ["no_such_app:app", "--host", "127.0.0.1", "--port", "1", *(["--workers", "2"] if case == "half-way-workers" else [])]
    refused = closed_previous(root) if case == "not-listable" else None
    try:
        ended = subprocess.run([sys.executable, "-m", "backend.app.launcher", *arguments], cwd=PROJECT_ROOT, env=environment, capture_output=True, text=True, timeout=60, check=False)
    finally:
        if refused is not None:
            refused.chmod(0o700)
    assert ended.returncode == STOPPED, f"{ended.returncode}: {ended.stderr[-1500:]}"
    said = "Check the permissions" if case == "not-listable" else "the version you used before"
    assert said in ended.stderr and "Traceback" not in ended.stderr, ended.stderr
    assert everything(root) == before, "nothing on the volume changed, no log folder made"
    print_success(f"{case}: 78")


# =============================================================================
# (c), (d) The startup step and the recovery
# =============================================================================


@pytest.mark.parametrize(("arrange", "why"), STOPS)
def test_the_startup_step_stops_too_and_changes_nothing(tmp_path, arrange, why):
    root = arrange(tmp_path)
    before = everything(root)
    with pytest.raises(apply.RestoreOfEarlierVersionError, match="the version you used before") as raised:
        apply.apply_pending_restore(root, boot=base.never_ran(apply))
    assert raised.value.code == "restore_apply_failed" and isinstance(raised.value, apply.RestoreApplyError)
    assert everything(root) == before, "nothing changed, not even the lock"
    print_success(f"{why}: the step stops the start")


@pytest.mark.parametrize("content", ["{ half a sta", "[]"], ids=["not-json", "not-an-object"])
def test_the_recovery_refuses_when_previous_holds_data(tmp_path, content):
    root = data_dir(tmp_path, content)
    before = everything(root)
    with pytest.raises(apply.RestoreOfEarlierVersionError):
        apply.recover_unreadable_restore(root)
    assert everything(root) == before, "nothing moved, written or removed"
    print_success("refused, nothing touched")


@needs_permissions
@pytest.mark.parametrize("call", ["apply_pending_restore", "recover_unreadable_restore"])
def test_a_previous_that_cannot_be_listed_stops_the_step_and_the_recovery(tmp_path, call):
    root = data_dir(tmp_path, "not a state")
    before = everything(root)
    refused = closed_previous(root)
    try:
        with pytest.raises(apply.RestoreOfEarlierVersionError, match="Check the permissions"):
            getattr(apply, call)(root)
    finally:
        refused.chmod(0o700)
    assert everything(root) == before, "nothing changed"
    print_success(f"{call}: refused")


# =============================================================================
# (e) A restore only confirmed
# =============================================================================


def test_a_restore_an_earlier_version_only_confirmed_is_applied(tmp_path, databases, checked):
    instance = base.build(tmp_path / "instance", databases, checked)
    base.confirm(apply, instance)
    path = base.state_file(instance.root)
    document = json.loads(path.read_text(encoding="utf-8"))
    for key in ("mode", "safety_backup", "replaced", "safety_backup_restored", "session_version_before"):
        document.pop(key)
    path.write_text(json.dumps(document), encoding="utf-8")
    assert earlier_restore.find(instance.root) is None
    state = apply.apply_pending_restore(instance.root, boot=base.never_ran(apply), now=instance.applied_at)
    assert (state.status, state.mode) == ("applied", "replace"), f"{state.status}, {state.mode}"
    print_success("confirmed before, applied now")
