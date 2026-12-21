"""``dev.py`` run as root inside the container drops to the owner of the data directory (21/12/2026).

The defect: in the Docker image the app runs as the unprivileged ``librefolio`` user, because ``entrypoint.sh`` chowns
the data directory and execs the server through ``gosu``. A command typed by hand in the container or on a Fly machine
(``docker exec``, ``fly ssh console``, e.g. ``python dev.py user reset …``) starts as root and skips the entrypoint: the
SQLite database with its ``-wal``/``-shm`` files, backups and uploads it creates end up owned by root, and the app can no
longer write them.

The fix, ``scripts/privilege_drop.py``, runs as the first statement of ``dev.py``: with ``LIBREFOLIO_DATA_DIR`` set, an
effective uid of 0, a data directory owned by a non-root uid and ``gosu`` on ``PATH``, it re-execs the same command
through ``gosu <uid>:<gid>`` with the directory owner's ids, keeping the environment and marking it with
``LIBREFOLIO_PRIVILEGES_DROPPED=1`` so the second pass never re-execs. ``LIBREFOLIO_ALLOW_ROOT=1`` keeps root on
purpose. In every other case it changes nothing and raises nothing.

Isolation: pure. The effective uid, ``os.stat`` of the data directory, ``shutil.which`` and ``os.execvp`` are stood in
for; the three environment variables are reset per test by ``monkeypatch``, which restores them at teardown, so the
flag set before the fake exec never leaks into later tests. ``dev.py`` is read with ``ast``, never run.
"""

from __future__ import annotations

import ast
import os
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts import privilege_drop  # noqa: E402

DATA_DIR = "/app/backend/data/prod-docker"
APP_IDS = (1000, 1000)
ARGV = ["dev.py", "user", "reset", "alice", "N3wPass!word"]


class ExecCalled(Exception):
    """Raised by the fake ``execvp``: a real one never returns either."""


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    """A clean slate: data dir set, no opt-out, no loop flag, the argv of a hand-typed command."""
    monkeypatch.setenv("LIBREFOLIO_DATA_DIR", DATA_DIR)
    monkeypatch.delenv("LIBREFOLIO_ALLOW_ROOT", raising=False)
    monkeypatch.delenv("LIBREFOLIO_PRIVILEGES_DROPPED", raising=False)
    monkeypatch.setattr(sys, "argv", list(ARGV))
    return monkeypatch


def _fake_stat(owners: dict[str, tuple[int, int]], is_dir: bool = True):
    """``os.stat`` that answers for the paths in ``owners`` and asks the real one for every other path."""
    real_stat = os.stat
    template = real_stat(PROJECT_ROOT if is_dir else __file__)

    def fake(path, *args, **kwargs):
        key = os.fspath(path)
        if key not in owners:
            return real_stat(path, *args, **kwargs)
        uid, gid = owners[key]
        fields = list(template)
        fields[4], fields[5] = uid, gid  # st_uid, st_gid
        return os.stat_result(fields)

    return fake


@pytest.fixture
def container(env: pytest.MonkeyPatch) -> list[tuple[str, list[str], str | None]]:
    """Root in the image: euid 0, the data dir owned by 1000:1000, gosu installed. Returns the execs recorded."""
    calls: list[tuple[str, list[str], str | None]] = []

    def fake_execvp(file: str, args: list[str]) -> None:
        # Read the flag at call time: the real exec hands this environment to the new process.
        calls.append((file, list(args), os.environ.get("LIBREFOLIO_PRIVILEGES_DROPPED")))
        raise ExecCalled

    env.setattr(privilege_drop.os, "geteuid", lambda: 0, raising=False)
    env.setattr(privilege_drop.os, "stat", _fake_stat({DATA_DIR: APP_IDS}))
    env.setattr(privilege_drop.shutil, "which", lambda name: "/usr/sbin/gosu" if name == "gosu" else None)
    env.setattr(privilege_drop.os, "execvp", fake_execvp)
    return calls


def test_root_with_an_app_owned_data_dir_re_execs_through_gosu(container) -> None:
    with pytest.raises(ExecCalled):
        privilege_drop.drop_privileges_if_root()
    assert container == [("gosu", ["gosu", "1000:1000", sys.executable, *ARGV], "1")]


def test_the_ids_are_the_data_dir_owners(container, env: pytest.MonkeyPatch) -> None:
    # Not LIBREFOLIO_UID/GID nor a fixed 1000: whoever owns the directory is whoever the app runs as.
    env.setattr(privilege_drop.os, "stat", _fake_stat({DATA_DIR: (501, 20)}))
    with pytest.raises(ExecCalled):
        privilege_drop.drop_privileges_if_root()
    assert container[0][1][:2] == ["gosu", "501:20"]


def test_a_non_root_user_changes_nothing(container, env: pytest.MonkeyPatch) -> None:
    env.setattr(privilege_drop.os, "geteuid", lambda: 1000, raising=False)
    privilege_drop.drop_privileges_if_root()
    assert container == []
    assert "LIBREFOLIO_PRIVILEGES_DROPPED" not in os.environ


def test_a_root_owned_data_dir_changes_nothing(container, env: pytest.MonkeyPatch) -> None:
    env.setattr(privilege_drop.os, "stat", _fake_stat({DATA_DIR: (0, 0)}))
    privilege_drop.drop_privileges_if_root()
    assert container == []
    assert "LIBREFOLIO_PRIVILEGES_DROPPED" not in os.environ


def test_a_missing_data_dir_changes_nothing(container, env: pytest.MonkeyPatch, tmp_path: Path) -> None:
    env.setenv("LIBREFOLIO_DATA_DIR", str(tmp_path / "absent"))
    privilege_drop.drop_privileges_if_root()
    assert container == []


def test_a_data_dir_that_is_a_file_changes_nothing(container, env: pytest.MonkeyPatch) -> None:
    env.setattr(privilege_drop.os, "stat", _fake_stat({DATA_DIR: APP_IDS}, is_dir=False))
    privilege_drop.drop_privileges_if_root()
    assert container == []


@pytest.mark.parametrize("value", [None, "", "   "], ids=["unset", "empty", "blank"])
def test_no_data_dir_in_the_environment_changes_nothing(container, env: pytest.MonkeyPatch, value: str | None) -> None:
    if value is None:
        env.delenv("LIBREFOLIO_DATA_DIR")
    else:
        env.setenv("LIBREFOLIO_DATA_DIR", value)
    privilege_drop.drop_privileges_if_root()
    assert container == []


def test_gosu_missing_changes_nothing(container, env: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    env.setattr(privilege_drop.shutil, "which", lambda name: None)
    privilege_drop.drop_privileges_if_root()
    assert container == []
    assert "LIBREFOLIO_PRIVILEGES_DROPPED" not in os.environ
    assert capsys.readouterr().out == ""  # at most a note on stderr, never on stdout


@pytest.mark.parametrize("value", ["1", "true", "yes"])
def test_the_opt_out_keeps_root(container, env: pytest.MonkeyPatch, value: str) -> None:
    env.setenv("LIBREFOLIO_ALLOW_ROOT", value)
    privilege_drop.drop_privileges_if_root()
    assert container == []


def test_the_opt_out_set_to_zero_does_not_keep_root(container, env: pytest.MonkeyPatch) -> None:
    env.setenv("LIBREFOLIO_ALLOW_ROOT", "0")
    with pytest.raises(ExecCalled):
        privilege_drop.drop_privileges_if_root()
    assert len(container) == 1


def test_the_second_pass_never_re_execs(container, env: pytest.MonkeyPatch) -> None:
    # The loop guard: whatever gosu did, a process that already went through the drop does not try again.
    env.setenv("LIBREFOLIO_PRIVILEGES_DROPPED", "1")
    privilege_drop.drop_privileges_if_root()
    assert container == []


@pytest.mark.parametrize("argv", [["dev.py", "backup", "create", "--password-file", "/run/secrets/backup_password"], ["dev.py", "backup", "restore", "a.lfbk", "--instance-key-file", "/run/secrets/key"]], ids=["create", "restore"])
def test_backup_is_left_to_its_own_switch(container, env: pytest.MonkeyPatch, argv: list[str]) -> None:
    # backup_cli reads a root-only secret first, then switches to the data dir owner itself: an earlier drop would
    # make that secret unreadable.
    env.setattr(sys, "argv", argv)
    privilege_drop.drop_privileges_if_root()
    assert container == []
    assert "LIBREFOLIO_PRIVILEGES_DROPPED" not in os.environ


def test_a_backup_word_later_in_the_command_still_drops(container, env: pytest.MonkeyPatch) -> None:
    # Only the command `backup` is exempt, not any argument spelled the same.
    env.setattr(sys, "argv", ["dev.py", "user", "list", "backup"])
    with pytest.raises(ExecCalled):
        privilege_drop.drop_privileges_if_root()
    assert len(container) == 1


def test_an_exec_that_fails_leaves_the_command_running_as_root(container, env: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def failing_execvp(file: str, args: list[str]) -> None:
        raise OSError(8, "Exec format error")

    env.setattr(privilege_drop.os, "execvp", failing_execvp)
    privilege_drop.drop_privileges_if_root()  # no error
    assert "LIBREFOLIO_PRIVILEGES_DROPPED" not in os.environ
    assert capsys.readouterr().out == ""


def test_a_platform_without_geteuid_changes_nothing(container, env: pytest.MonkeyPatch) -> None:
    env.delattr(privilege_drop.os, "geteuid", raising=False)
    privilege_drop.drop_privileges_if_root()
    assert container == []


def test_the_real_data_dir_owner_is_read_from_the_directory(tmp_path: Path) -> None:
    info = os.stat(tmp_path)
    assert privilege_drop.data_dir_owner(str(tmp_path)) == (info.st_uid, info.st_gid)
    assert privilege_drop.data_dir_owner(str(tmp_path / "absent")) is None
    file = tmp_path / "a-file"
    file.write_text("x")
    assert privilege_drop.data_dir_owner(str(file)) is None


def test_dev_py_drops_privileges_before_anything_else() -> None:
    """The call is dev.py's first statement after its docstring, guarded by ``__main__`` (tests import dev.py)."""
    source = (PROJECT_ROOT / "dev.py").read_text(encoding="utf-8")
    assert source.splitlines()[1] == "# PYTHON_ARGCOMPLETE_OK"  # argcomplete reads it near the top
    body = ast.parse(source).body
    assert isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)  # the docstring stays first
    guard = body[1]
    assert isinstance(guard, ast.If)
    assert ast.unparse(guard.test) == "__name__ == '__main__'"
    calls = [ast.unparse(node) for node in ast.walk(guard) if isinstance(node, ast.Call)]
    assert "drop_privileges_if_root()" in calls
    imports = [node for node in ast.walk(guard) if isinstance(node, ast.ImportFrom)]
    assert [(node.module, [alias.name for alias in node.names]) for node in imports] == [("scripts.privilege_drop", ["drop_privileges_if_root"])]


def test_the_module_needs_only_the_standard_library() -> None:
    """It runs before dev.py puts anything on sys.path, inside an image with no test tree."""
    tree = ast.parse((PROJECT_ROOT / "scripts" / "privilege_drop.py").read_text(encoding="utf-8"))
    modules = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    modules |= {node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}
    assert modules <= set(sys.stdlib_module_names) | {"__future__"}
