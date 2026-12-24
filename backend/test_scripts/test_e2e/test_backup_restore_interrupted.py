"""
A restore applied in place, and the start that applies it killed half way (CLD-3c, ``replace.py``). Selector:
``e2e backup-restore-interrupted``.

The start that applies a confirmed restore first makes a **safety backup** of the live data (``replace.make_safety_backup``:
a kept backup, origin ``pre-restore``, read back before anything is removed), then replaces the four data folders one at a
time (``replace.replace_folder``, in the order of ``SWAPPED_FOLDERS``). If that start dies, the next one puts the data of
before back from the safety backup (``replace.restore_from_safety_backup``). The safety backup goes once the restore is
settled, after the commit and after a way back (``replace.remove_safety_backup``).

1. **Success.** An archive restored onto a target with data of its own: the start commits, the target holds the
   archive's rows and files, and no ``pre-restore`` backup is left.
2. **Killed after the first folder.** The start dies by ``SIGKILL`` right after the first folder is really replaced: the
   target is half replaced (its database the archive's, its uploads still its own), the safety backup the journal names
   is on disk. The next start rolls back: ``rolled_back``, ``safety_backup_restored``, the data as it was before the
   restore, the safety backup gone.
3. **Killed while the safety backup is made**, before anything is removed: once while its archive is being written
   (``writing-safety-backup``: a ``.part`` in the work folder), once right after it was made and checked, before the
   journal names it (``safety-backup-made``). The kill leaves the data untouched and the restore ``pending``: the journal
   is written only after the safety backup. So the next start applies the restore again from the start, a new safety
   backup and all, and commits it. No half-written archive is left, nor a safety backup of the killed start.

The safety backup a start killed at ``safety-backup-made`` had kept is named by no journal: the step ``backup-leftovers``
of the next start removes it (``retention.remove_stray_safety_backups``), which is why «a start» runs up to that step.

Real processes, no hook in the product. The archive is the populated source of ``test_backup_roundtrip.py`` (its module
fixture, imported: the project's mock data, files of its own, a first start, ``jobs.run_backup``). The target is a copy of
that module's empty instance (a database at the head, a first start) given data of its own: two accounts, a broker and
files in ``custom-uploads/`` and ``broker_reports/``. Confirmed by ``scripts/backup_cli.py --test-db restore ARCHIVE --yes``,
then «a start» in a fresh process: the steps of ``app_lifespan.STARTUP_STEPS`` from ``work-folders`` (which empties the
work folder's jobs, before the restore's steps) to ``backup-leftovers`` (which ends the backup jobs a killed process left
and applies the clean-up of the kept backups), run by ``lifecycle.run_startup_steps`` as the lifespan runs them. A killed
start is the same program behind a prelude that wraps one function of ``replace`` (or ``jobs.run_backup``, which
``make_safety_backup`` calls) to write a marker file, synced, then ``os.kill(os.getpid(), SIGKILL)``: a return code of
-9 with the marker is this kill, not the kernel's.

«As before» is the data, not the bytes of the disk: the rows of every table, the accounts and brokers by name, the
SHA-256 of every file of the three archived folders and the mode of the four folders. The way back unpacks a snapshot of
the database (not its file byte for byte) and writes files ``0600``: neither is data.

Pure: every data directory, work folder and archive under ``tmp_path``; each child runs in test mode on its target, with
the work and cache folders of the test (``LIBREFOLIO_WORK_DIR``, ``LIBREFOLIO_CACHE_DIR``) and a production data
directory that must stay absent. Every wait is a child process with a timeout. POSIX-only.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import signal
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from backend.app.config.work_dir import JOBS_FOLDER, instance_id
from backend.app.services.platform.instance_backup.paths import ARCHIVED_FOLDERS, DATABASE_ENTRY, SWAPPED_FOLDERS, backups_dir, jobs_dir
from backend.app.services.platform.instance_backup.replace import SAFETY_ORIGIN
from backend.test_scripts.test_e2e import test_backup_roundtrip as roundtrip
from backend.test_scripts.test_services import test_backup_staging as cases
from backend.test_scripts.test_utils import print_section, print_success

# The module fixtures of test_backup_roundtrip.py, re-exported: the databases made by alembic, the populated source and
# its archive, the empty instance; and the autouse configured data directory of this process, which must stay absent.
databases = roundtrip.databases
configured_data_dir = roundtrip.configured_data_dir
source = roundtrip.source
empty_instance = roundtrip.empty_instance

pytestmark = roundtrip.pytestmark

#: «A start»: the steps of today's start from the work folder's sweep to the backup leftovers' clean-up, both included.
START = ("work-folders", "backup-leftovers")
#: The target's own data: what the restore replaces, and what a way back must bring back.
TARGET_ACCOUNTS = (("cld3c_target_admin", 1, 1), ("cld3c_target_user", 1, 0))
TARGET_BROKER = "CLD-3c target broker"
TARGET_FILES = {
    "custom-uploads/cld3c-target/own-receipt.pdf": b"%PDF-1.7 the target's own receipt\n" + bytes(range(256)) * 4,
    "custom-uploads/cld3c-target/notes.txt": "the target's own notes: é ü 漢字\n".encode(),
    "broker_reports/uploaded/cld3c-target-2026-11.csv": b"date,amount,currency\n2026-11-30,42.00,EUR\n",
}
#: The file of the target's own that stays while only the database was replaced.
TARGET_UPLOAD = "custom-uploads/cld3c-target/own-receipt.pdf"

#: Before ``START_PROGRAM``: one function wrapped to kill the process with ``SIGKILL`` at a point of the restore.
#: ``argv[3]`` the point, ``argv[4]`` the marker file written (and synced) right before the kill; both are removed from
#: ``argv``, so ``START_PROGRAM`` reads its two steps as ever.
KILL_PRELUDE = """
import os
import signal
import sys

from backend.app.services.platform.instance_backup import replace

point, marker = sys.argv.pop(3), sys.argv.pop(3)


def die(note):
    with open(marker, "w", encoding="utf-8") as handle:
        handle.write(note)
        handle.flush()
        os.fsync(handle.fileno())
    os.kill(os.getpid(), signal.SIGKILL)


if point == "after-first-folder":
    real_replace_folder = replace.replace_folder

    def replace_folder(data_dir, copy, name, **kwargs):
        real_replace_folder(data_dir, copy, name, **kwargs)
        die(f"replaced {name}")

    replace.replace_folder = replace_folder
elif point == "writing-safety-backup":
    real_run_backup = replace.jobs.run_backup

    def run_backup(*args, **kwargs):
        if kwargs.get("origin") != replace.SAFETY_ORIGIN:
            return real_run_backup(*args, **kwargs)

        def progress(phase, done, total):
            # The database is in the archive, a file is being written: the archive is half written
            if phase == "files" and done > 0:
                die(f"writing the safety backup: {phase} {done}/{total}")

        return real_run_backup(*args, progress=progress, **kwargs)

    replace.jobs.run_backup = run_backup
elif point == "safety-backup-made":
    real_make_safety_backup = replace.make_safety_backup

    def make_safety_backup(data_dir, **options):
        ref = real_make_safety_backup(data_dir, **options)
        die(f"safety backup made: {ref.folder}/{ref.file_name}")

    replace.make_safety_backup = make_safety_backup
else:
    sys.exit(f"no kill point named {point}")
"""
KILL_PROGRAM = KILL_PRELUDE + roundtrip.START_PROGRAM


# =============================================================================
# Children
# =============================================================================


def work_base(data_dir: Path) -> Path:
    """The work folder the children of ``data_dir`` are given (``LIBREFOLIO_WORK_DIR``): a folder of the test, beside it."""
    return data_dir.parent / f"{data_dir.name}-work"


def work_jobs(data_dir: Path) -> Path:
    """The jobs folder of the instance's work folder: where a backup builds its archive, where the checked copy waits."""
    return work_base(data_dir) / instance_id(data_dir) / JOBS_FOLDER


def env_of(data_dir: Path) -> dict[str, str]:
    """The round trip's environment for a child on ``data_dir``, with the work and cache folders of the test."""
    env = roundtrip.child_env(data_dir)
    env.update(LIBREFOLIO_WORK_DIR=str(work_base(data_dir)), LIBREFOLIO_CACHE_DIR=str(data_dir.parent / f"{data_dir.name}-cache"))
    return env


def run(command: list[str], data_dir: Path, what: str) -> subprocess.CompletedProcess:
    """``command`` in a child in test mode on ``data_dir``; its end, within the timeout."""
    try:
        return subprocess.run(command, cwd=data_dir.parent, env=env_of(data_dir), stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=roundtrip.CHILD_TIMEOUT_S, check=False)
    except subprocess.TimeoutExpired as exc:
        pytest.fail(f"{what} did not end within {roundtrip.CHILD_TIMEOUT_S}s: {exc.stdout!r} {exc.stderr!r}")


def start(data_dir: Path) -> subprocess.CompletedProcess:
    """«A start» of the instance at ``data_dir``, a fresh process."""
    done = run([sys.executable, "-c", roundtrip.START_PROGRAM, *START], data_dir, "a start")
    assert done.returncode == 0, f"the start ends: {roundtrip.shown(done)}"
    return done


def killed_start(data_dir: Path, point: str) -> str:
    """«A start» killed with ``SIGKILL`` at ``point``: what its marker says. Fails unless the child died by this kill."""
    marker = data_dir.parent / f"{data_dir.name}-killed-{point}.txt"
    done = run([sys.executable, "-c", KILL_PROGRAM, *START, point, str(marker)], data_dir, f"a start killed at {point}")
    assert done.returncode == -signal.SIGKILL and marker.is_file(), f"the start died by its own SIGKILL at {point} (exit -9, the marker written): {roundtrip.shown(done)}"
    return marker.read_text(encoding="utf-8")


def confirm(archive: Path, data_dir: Path) -> dict[str, Any]:
    """``backup --test-db restore ARCHIVE --yes`` on ``data_dir``: the restore's state, pending."""
    done = run([sys.executable, str(roundtrip.SCRIPT), "--test-db", "restore", str(archive), "--yes"], data_dir, "backup restore --yes")
    assert done.returncode == 0, f"restore --yes checks the archive on a copy and confirms it: {roundtrip.shown(done)}"
    pending = roundtrip.restore_state(data_dir)
    assert pending is not None and pending["status"] == "pending", f"the restore waits for the next start: {pending}"
    return pending


# =============================================================================
# The data
# =============================================================================


def data_of(root: Path) -> dict[str, Any]:
    """The data of the instance at ``root``: the rows of every table, the accounts and brokers by name, the SHA-256 of
    every file of the archived folders, the mode of the four folders."""
    database = root / DATABASE_ENTRY
    files = {}
    for folder in ARCHIVED_FOLDERS:
        for path in sorted((root / folder).rglob("*")):
            if path.is_file() and not path.is_symlink():
                files[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return {
        "rows": roundtrip.table_rows(database),
        "users": [row[0] for row in cases.rows_of(database, "SELECT username FROM users ORDER BY username")],
        "brokers": [row[0] for row in cases.rows_of(database, "SELECT name FROM brokers ORDER BY name")],
        "files": files,
        "folders": {name: cases.mode(root / name) for name in SWAPPED_FOLDERS if os.path.lexists(root / name)},
    }


def archive_data(src: roundtrip.Source) -> dict[str, Any]:
    """What the archive holds, as ``data_of`` reads it: the rows and files its manifest recorded, the source's accounts
    and brokers."""
    database = src.root / DATABASE_ENTRY
    return {
        "rows": dict(src.manifest.database.tables),
        "users": [row[0] for row in cases.rows_of(database, "SELECT username FROM users ORDER BY username")],
        "brokers": [row[0] for row in cases.rows_of(database, "SELECT name FROM brokers ORDER BY name")],
        "files": {entry.path: entry.sha256 for entry in src.manifest.files[1:]},
    }


def assert_same(expected: dict[str, Any], found: dict[str, Any], what: str) -> None:
    """``found`` holds ``expected``'s data, key by key (the keys ``expected`` has), each difference named."""
    for key in expected:
        if isinstance(expected[key], dict):
            assert roundtrip.differences(expected[key], found[key]) == [], f"{what}, {key}: {roundtrip.differences(expected[key], found[key])}"
        else:
            assert expected[key] == found[key], f"{what}, {key}: {expected[key]} expected, {found[key]} found"


def safety_backups(root: Path) -> list[str]:
    """The kept folders of ``backups/`` that hold a safety backup of a restore (origin ``pre-restore``)."""
    folder = backups_dir(root)
    return sorted(path.name for path in folder.iterdir() if f"-{SAFETY_ORIGIN}-" in path.name) if folder.is_dir() else []


def partial_archives(root: Path) -> list[str]:
    """Every archive, whole or half written (``*.zip``, ``*.part``), in the backup jobs' folders: ``backups/.jobs/`` on
    the data directory and the jobs of the work folder."""
    found = []
    for folder in (jobs_dir(root), work_jobs(root)):
        if folder.is_dir():
            found += [path.as_posix() for path in sorted(folder.rglob("*")) if path.is_file() and (path.name.endswith(".part") or path.name.endswith(".zip"))]
    return found


@pytest.fixture
def target(empty_instance, tmp_path) -> Iterator[Path]:
    """A copy of the empty instance with data of its own, for one test: two accounts, a broker, files in the uploads and
    the broker reports. At its end, its children wrote nothing in their production data directory."""
    root = tmp_path / "target"
    shutil.copytree(empty_instance, root, symlinks=True)
    database = root / DATABASE_ENTRY
    cases.add_accounts(database, TARGET_ACCOUNTS)
    cases.execute(database, f"INSERT INTO brokers (name, created_at, updated_at) VALUES ('{TARGET_BROKER}', '{cases.CREATED}', '{cases.CREATED}')")
    cases.write_files(root, TARGET_FILES)
    assert safety_backups(root) == [], f"precondition: the target keeps no safety backup: {safety_backups(root)}"
    yield root
    assert not roundtrip.production_of(root).exists(), f"a child wrote in its production data directory: {cases.listing(roundtrip.production_of(root))}"


def own_data(target: Path, src: roundtrip.Source) -> dict[str, Any]:
    """The target's data before the restore, checked to differ from the archive's where this test reads it."""
    before = data_of(target)
    archived = archive_data(src)
    assert TARGET_BROKER in before["brokers"] and TARGET_BROKER not in archived["brokers"], "precondition: the target's broker is its own"
    assert {name for name, *_ in TARGET_ACCOUNTS} <= set(before["users"]) and not set(before["users"]) & set(archived["users"]), "precondition: the target's accounts are its own"
    assert set(TARGET_FILES) <= set(before["files"]) and not set(TARGET_FILES) & set(archived["files"]), "precondition: the target's files are its own"
    return before


# =============================================================================
# The cases
# =============================================================================


def test_a_restore_onto_an_instance_with_data_commits_and_leaves_no_safety_backup(source, target):
    """1. The start makes a safety backup (the journal names it), replaces the folders and commits: the target holds the
    archive's rows, accounts, brokers and files, and the safety backup is gone with every ``pre-restore`` folder."""
    print_section("CLD-3c 1. A restore onto an instance with data of its own")
    own_data(target, source)
    confirm(source.archive, target)
    start(target)
    state = roundtrip.restore_state(target)
    assert state is not None and (state["status"], state["mode"]) == ("committed", "replace"), f"committed, applied in place: {state}"
    ref = state["safety_backup"]
    assert ref is not None, f"the data of the target was protected by a safety backup: {state}"
    assert not (backups_dir(target) / ref["folder"]).exists(), f"the safety backup goes after the commit: {ref['folder']}"
    assert safety_backups(target) == [], f"no pre-restore backup is left: {safety_backups(target)}"
    assert partial_archives(target) == [], f"no archive is left in the jobs' folders: {partial_archives(target)}"
    assert_same(archive_data(source), data_of(target), "the target holds the archive's data")
    print_success(f"committed, the archive's data in place, safety backup {ref['folder']} removed")


def test_a_start_killed_after_the_first_folder_is_rolled_back_from_the_safety_backup(source, target):
    """2. Killed right after the first folder is replaced: half replaced (the database the archive's, the uploads still
    the target's), the journal ``applying`` naming the safety backup, which is on disk. The next start rolls back from
    it: ``rolled_back``, ``safety_backup_restored``, the target's data exactly as before, the safety backup gone."""
    print_section("CLD-3c 2. A start killed after the first folder")
    assert SWAPPED_FOLDERS[0] == "sqlite", f"precondition: the database's folder is replaced first: {SWAPPED_FOLDERS}"
    before = own_data(target, source)
    archived = archive_data(source)
    confirm(source.archive, target)

    note = killed_start(target, "after-first-folder")
    assert note == f"replaced {SWAPPED_FOLDERS[0]}", f"killed after the first folder: {note}"
    journal = roundtrip.restore_state(target)
    assert journal is not None and (journal["status"], journal["mode"]) == ("applying", "replace"), f"the journal says the run was under way: {journal}"
    ref = journal["safety_backup"]
    assert ref is not None and (backups_dir(target) / ref["folder"] / ref["file_name"]).is_file(), f"the safety backup the journal names is on disk: {ref}, {safety_backups(target)}"
    assert safety_backups(target) == [ref["folder"]], f"one safety backup: {safety_backups(target)}"
    half = data_of(target)
    assert (half["users"], half["brokers"]) == (archived["users"], archived["brokers"]), f"half replaced: the database is the archive's: {half['users']}, {half['brokers']}"
    assert half["files"].get(TARGET_UPLOAD) == before["files"][TARGET_UPLOAD], "half replaced: the uploads are still the target's"

    start(target)
    state = roundtrip.restore_state(target)
    assert state is not None and (state["status"], state["reason"], state["safety_backup_restored"]) == ("rolled_back", "swap_interrupted", True), f"rolled back from the safety backup: {state}"
    assert_same(before, data_of(target), "the target's data is back as before the restore")
    assert not (backups_dir(target) / ref["folder"]).exists(), f"the safety backup goes after the way back: {ref['folder']}"
    assert safety_backups(target) == [], f"no pre-restore backup is left: {safety_backups(target)}"
    assert partial_archives(target) == [], f"no archive is left in the jobs' folders: {partial_archives(target)}"
    print_success(f"half replaced at the kill, rolled back by the next start, safety backup {ref['folder']} removed")


@pytest.mark.parametrize("point", ["writing-safety-backup", "safety-backup-made"])
def test_a_start_killed_while_the_safety_backup_is_made_leaves_the_data_and_retries(source, target, point):
    """3. Killed while the safety backup is made, before anything is removed: the data untouched, the restore still
    ``pending`` (the journal is written after the safety backup). The next start applies it again from the start and
    commits it: the archive's data in place, no half-written archive, no safety backup left, the killed start's
    neither."""
    print_section(f"CLD-3c 3. A start killed while the safety backup is made ({point})")
    before = own_data(target, source)
    pending = confirm(source.archive, target)

    note = killed_start(target, point)
    assert note.startswith("writing the safety backup" if point == "writing-safety-backup" else "safety backup made"), f"killed at {point}: {note}"
    state = roundtrip.restore_state(target)
    assert state is not None and (state["status"], state["stage_id"], state.get("safety_backup")) == ("pending", pending["stage_id"], None), f"the restore still waits, no safety backup named: {state}"
    assert_same(before, data_of(target), "the kill left the target's data untouched")
    if point == "writing-safety-backup":
        assert any(path.endswith(".part") for path in partial_archives(target)), f"the kill fell while the archive was written: {partial_archives(target)}"
        assert safety_backups(target) == [], f"no safety backup was kept: {safety_backups(target)}"
        orphan = None
    else:
        kept = safety_backups(target)
        assert len(kept) == 1, f"the kill fell after the safety backup was kept: {kept}"
        orphan = kept[0]

    start(target)
    state = roundtrip.restore_state(target)
    assert state is not None and (state["status"], state["mode"]) == ("committed", "replace"), f"the next start applies the restore again and commits it: {state}"
    assert state["safety_backup"] is not None and state["safety_backup"]["folder"] != orphan, f"with a safety backup of its own: {state['safety_backup']}"
    assert_same(archive_data(source), data_of(target), "the target holds the archive's data")
    assert partial_archives(target) == [], f"no half-written archive is left: {partial_archives(target)}"
    left = safety_backups(target)
    # The journal names a safety backup only once it is made (apply._swap): the one a killed start kept is named by
    # nothing, and the retry's commit removes only its own. The start's step backup-leftovers removes it
    # (retention.remove_stray_safety_backups); without it, red on 22/12/2026, the data of before stayed in backups/.
    assert orphan not in left, f"the safety backup the killed start kept, which no journal names, is still in backups/ after the start: {orphan}"
    assert left == [], f"no pre-restore backup is left: {left}"
    print_success(f"killed at {point}: data untouched, restore pending; the next start committed it, nothing left")
