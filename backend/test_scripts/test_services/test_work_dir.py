"""The work folder and the cache folder of an instance, outside its data directory — lot CLD-3b.

What a job needs only while it runs, and the caches, leave the data directory (on a hosting service, the customer's
volume). ``backend/app/config/work_dir.py`` decides where they go and refuses a folder that would expose them:

- ``LIBREFOLIO_WORK_DIR`` / ``LIBREFOLIO_CACHE_DIR`` move the base folder; unset, ``librefolio`` and ``librefolio-cache``
  in the temporary folder. One folder per instance below it, named after the data directory's real path.
- The base and the instance folder are created ``0700``; one already there must be a folder itself (not a link), the
  process user's, with no bit for group and others; never inside the data directory, nor holding it. Otherwise
  ``WorkDirError``, which names the folder and the variable.
- ``SQLITE_TMPDIR`` points to ``.sqlite-tmp/`` of the data directory, unless whoever runs the instance set it: set at the
  top of ``backend/app/main.py``, before ``sqlite3`` is imported (SQLite reads it then, measured on 3.53), the folder
  created and emptied at the start. A child process inherits its parent's ``.sqlite-tmp``, replaced by its own.
- The image declares no ``VOLUME``: the work folder is never mounted on the customer's disk.

PURE: every folder under ``tmp_path``, the variables through ``monkeypatch``. No server, no network; one test runs a
child Python that imports the app and writes SQLite's temporary file into a database of its own ``tmp_path``.
"""

from __future__ import annotations

import os
import re
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from backend.app.config import PROJECT_ROOT, work_dir
from backend.app.config.work_dir import CACHE_DIR_VARIABLE, SQLITE_TMPDIR_VARIABLE, WORK_DIR_VARIABLE, WorkDirError
from backend.test_scripts.test_utils import print_success


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A data directory and the two base folders beside it, the variables pointing to them."""
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv(WORK_DIR_VARIABLE, str(tmp_path / "work"))
    monkeypatch.setenv(CACHE_DIR_VARIABLE, str(tmp_path / "cache"))
    monkeypatch.delenv(SQLITE_TMPDIR_VARIABLE, raising=False)
    return data


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.lstat().st_mode)


@pytest.mark.parametrize("ensure, variable", [(work_dir.ensure_work_dir, WORK_DIR_VARIABLE), (work_dir.ensure_cache_dir, CACHE_DIR_VARIABLE)])
def test_the_folders_are_created_private_one_per_instance(world, tmp_path, ensure, variable):
    """Base and instance folder created 0700; the instance's name is eight hex digits, and another data directory gets
    another one."""
    folder = ensure(world)
    assert folder.parent == Path(os.environ[variable])
    assert re.fullmatch(r"[0-9a-f]{8}", folder.name), folder.name
    assert _mode(folder.parent) == 0o700 and _mode(folder) == 0o700
    other = tmp_path / "other-data"
    other.mkdir()
    assert ensure(other) != folder, "two instances share a folder"
    assert ensure(world) == folder, "the same instance moved"
    print_success(f"{variable}: {folder}")


def test_the_instance_id_follows_the_real_path(world, tmp_path):
    """A link to the data directory is the same instance."""
    link = tmp_path / "link-to-data"
    link.symlink_to(world)
    assert work_dir.instance_id(link) == work_dir.instance_id(world)


def test_without_the_variables_the_temporary_folder_is_used(world, monkeypatch):
    monkeypatch.delenv(WORK_DIR_VARIABLE)
    monkeypatch.delenv(CACHE_DIR_VARIABLE)
    import tempfile  # noqa: PLC0415

    uid = f"-{os.geteuid()}" if hasattr(os, "geteuid") else ""
    assert work_dir.work_dir(world).parent == Path(tempfile.gettempdir()) / f"librefolio{uid}"
    assert work_dir.cache_dir(world).parent == Path(tempfile.gettempdir()) / f"librefolio-cache{uid}"


@pytest.mark.skipif(not hasattr(os, "geteuid"), reason="user ids exist only on POSIX")
def test_two_users_of_one_machine_get_their_own_default_folders(world, monkeypatch):
    """The default base folder carries the user id: another user's ``librefolio-<id>`` in the temporary folder is never
    this process's, so it never stops the start."""
    monkeypatch.delenv(WORK_DIR_VARIABLE)
    monkeypatch.delenv(CACHE_DIR_VARIABLE)
    mine = work_dir.work_dir(world).parent, work_dir.cache_dir(world).parent
    monkeypatch.setattr(os, "geteuid", lambda: 4242)
    theirs = work_dir.work_dir(world).parent, work_dir.cache_dir(world).parent
    assert [path.name for path in theirs] == ["librefolio-4242", "librefolio-cache-4242"] and set(mine).isdisjoint(theirs), f"one base folder per user: {mine} {theirs}"


@pytest.mark.parametrize("ensure, variable", [(work_dir.ensure_work_dir, WORK_DIR_VARIABLE), (work_dir.ensure_cache_dir, CACHE_DIR_VARIABLE)])
def test_a_link_in_place_of_the_folder_is_refused(world, tmp_path, ensure, variable):
    """RED for a link: neither the base nor the instance folder may be one, even to a private folder."""
    target = tmp_path / "elsewhere"
    target.mkdir(mode=0o700)
    base = Path(os.environ[variable])
    base.symlink_to(target)
    with pytest.raises(WorkDirError) as caught:
        ensure(world)
    assert caught.value.path == base and caught.value.variable == variable
    assert variable in str(caught.value) and str(base) in str(caught.value)
    base.unlink()
    base.mkdir(mode=0o700)
    (base / work_dir.instance_id(world)).symlink_to(target)
    with pytest.raises(WorkDirError, match="link"):
        ensure(world)
    print_success(f"{variable}: links refused")


@pytest.mark.parametrize("ensure, variable", [(work_dir.ensure_work_dir, WORK_DIR_VARIABLE), (work_dir.ensure_cache_dir, CACHE_DIR_VARIABLE)])
def test_a_folder_open_to_others_is_refused(world, ensure, variable):
    """RED for 0755: a base or instance folder with a bit for group or others."""
    base = Path(os.environ[variable])
    base.mkdir(mode=0o700)
    base.chmod(0o755)
    with pytest.raises(WorkDirError, match="0755") as caught:
        ensure(world)
    assert caught.value.path == base
    base.chmod(0o700)
    instance = base / work_dir.instance_id(world)
    instance.mkdir(mode=0o700)
    instance.chmod(0o750)
    with pytest.raises(WorkDirError, match="0750"):
        ensure(world)


@pytest.mark.parametrize("ensure, variable", [(work_dir.ensure_work_dir, WORK_DIR_VARIABLE), (work_dir.ensure_cache_dir, CACHE_DIR_VARIABLE)])
def test_a_folder_of_another_user_is_refused(world, monkeypatch, ensure, variable):
    """RED for another owner: the folder exists, private, but the process runs as another user."""
    Path(os.environ[variable]).mkdir(mode=0o700)
    monkeypatch.setattr(work_dir.os, "geteuid", lambda: os.getuid() + 1)
    with pytest.raises(WorkDirError, match="another user"):
        ensure(world)


@pytest.mark.parametrize("ensure, variable", [(work_dir.ensure_work_dir, WORK_DIR_VARIABLE), (work_dir.ensure_cache_dir, CACHE_DIR_VARIABLE)])
def test_never_inside_the_data_directory_nor_holding_it(world, tmp_path, monkeypatch, ensure, variable):
    """Inside the data directory, the data directory itself, or a folder that holds it: refused, nothing created."""
    for base in (world / "work", world, tmp_path):
        monkeypatch.setenv(variable, str(base))
        with pytest.raises(WorkDirError, match="data directory"):
            ensure(world)
    assert not (world / "work").exists()


def test_a_relative_variable_is_refused(world, monkeypatch):
    monkeypatch.setenv(WORK_DIR_VARIABLE, "relative/work")
    with pytest.raises(WorkDirError, match="absolute"):
        work_dir.ensure_work_dir(world)


def test_a_subfolder_of_the_work_folder_is_private_too(world):
    folder = work_dir.ensure_work_subdir(world, "jobs", "upload")
    assert folder == work_dir.work_dir(world) / "jobs" / "upload"
    assert _mode(folder) == 0o700 and _mode(folder.parent) == 0o700
    cache = work_dir.ensure_cache_subdir(world, "pdf-fonts")
    assert cache == work_dir.cache_dir(world) / "pdf-fonts" and _mode(cache) == 0o700


def test_sqlite_temporary_files_stay_in_the_data_directory_emptied(world, monkeypatch):
    """``.sqlite-tmp/`` of the data directory, 0700, emptied at each call."""
    folder = work_dir.sqlite_tmp_dir(world)
    folder.mkdir()
    (folder / "etilqs_left").write_bytes(b"x")
    (folder / "nested").mkdir()
    assert work_dir.prepare_sqlite_tmp_dir(world) == folder
    assert list(folder.iterdir()) == []
    assert _mode(folder) == 0o700
    print_success(f"{folder} emptied, 0700")


def test_the_variable_sqlite_reads_is_set_without_writing_anything(world):
    """``point_sqlite_tmp_dir`` sets ``SQLITE_TMPDIR`` to the data directory's ``.sqlite-tmp`` and creates nothing."""
    folder = work_dir.sqlite_tmp_dir(world)
    assert work_dir.point_sqlite_tmp_dir(world) == folder
    assert os.environ[SQLITE_TMPDIR_VARIABLE] == str(folder) and not folder.exists()


def test_an_inherited_sqlite_tmpdir_of_another_data_directory_is_replaced(world, tmp_path, monkeypatch):
    """A process started by another LibreFolio process inherits its ``.sqlite-tmp``: never the operator's, replaced."""
    monkeypatch.setenv(SQLITE_TMPDIR_VARIABLE, str(tmp_path / "other-data" / ".sqlite-tmp"))
    assert work_dir.point_sqlite_tmp_dir(world) == work_dir.sqlite_tmp_dir(world)
    assert os.environ[SQLITE_TMPDIR_VARIABLE] == str(work_dir.sqlite_tmp_dir(world))


#: A child process: the app imported as uvicorn imports it, then a temporary table too big for SQLite's page cache, and
#: the folder of the temporary file SQLite opened for it, read from the process's open files.
SQLITE_PROBE = """
import os, sys
import backend.app.main  # noqa: F401 — as uvicorn imports it
import sqlite3
data = sys.argv[1]
os.makedirs(os.path.join(data, ".sqlite-tmp"), mode=0o700, exist_ok=True)
connection = sqlite3.connect(os.path.join(data, "probe.db"))
connection.execute("PRAGMA temp_store=FILE")
connection.execute("PRAGMA cache_size=10")
connection.execute("CREATE TEMP TABLE filler(x)")
connection.executemany("INSERT INTO filler VALUES (?)", [("x" * 500,) for _ in range(20000)])
folders = set()
for descriptor in os.listdir("/proc/self/fd"):
    try:
        target = os.readlink(f"/proc/self/fd/{descriptor}")
    except OSError:
        continue
    if "etilqs" in target:
        folders.add(os.path.dirname(target))
print(sorted(folders))
"""


@pytest.mark.skipif(not Path("/proc/self/fd").is_dir(), reason="the open files of a process are read from /proc")
def test_sqlite_really_writes_its_temporary_files_in_the_data_directory(world, tmp_path):
    """Behaviour, not the variable: a process that imports the app as uvicorn does gets its SQLite temporary file in
    ``.sqlite-tmp/`` of its data directory, not in the system's temporary folder. Red when the variable is set after
    ``sqlite3`` is imported: SQLite then keeps the folder it read at import.

    The child is never measured: under ``COVERAGE_PROCESS_START`` coverage's own start-up file imports ``sqlite3`` before
    the app's first line, so SQLite would keep the folder of a process the app never is (red in the coverage run of
    25/12)."""
    dropped = {SQLITE_TMPDIR_VARIABLE, "LIBREFOLIO_TEST_MODE", "LIBREFOLIO_TEST_DATA_DIR"}
    env = {name: value for name, value in os.environ.items() if name not in dropped and not name.startswith("COVERAGE_")}
    env.update({"LIBREFOLIO_DATA_DIR": str(world), "TMPDIR": str(tmp_path / "system-tmp"), "PYTHONPATH": str(PROJECT_ROOT)})
    (tmp_path / "system-tmp").mkdir()
    ran = subprocess.run([sys.executable, "-c", SQLITE_PROBE, str(world)], cwd=PROJECT_ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert ran.returncode == 0, ran.stderr[-2000:]
    folders = ran.stdout.strip().splitlines()[-1]
    assert folders == str([str(work_dir.sqlite_tmp_dir(world))]), f"SQLite's temporary file is in .sqlite-tmp of the data directory: {folders}"
    print_success(f"SQLite temporary file in {folders}")


def test_an_sqlite_tmpdir_set_by_the_operator_is_kept(world, tmp_path, monkeypatch):
    theirs = tmp_path / "their-tmp"
    theirs.mkdir()
    (theirs / "keep").write_bytes(b"x")
    monkeypatch.setenv(SQLITE_TMPDIR_VARIABLE, str(theirs))
    assert work_dir.prepare_sqlite_tmp_dir(world) is None
    assert os.environ[SQLITE_TMPDIR_VARIABLE] == str(theirs) and (theirs / "keep").exists()
    assert not work_dir.sqlite_tmp_dir(world).exists()


def test_the_image_declares_no_volume():
    """The work folder is never mounted on the customer's disk: the image declares no ``VOLUME`` at all."""
    dockerfile = (PROJECT_ROOT / "Dockerfile").read_text(encoding="utf-8")
    declared = [line for line in dockerfile.splitlines() if re.match(r"\s*VOLUME\b", line, re.IGNORECASE)]
    assert declared == [], declared
