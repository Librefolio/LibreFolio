"""
The launcher of the server (lot CLD-3c): ``python -m backend.app.launcher <uvicorn's arguments>``, and how a restore asks
it to start the server again (``restart.request_restart``). Selector: ``services launcher``.

(a) Real signals, a real uvicorn in a child process, serving a tiny app that writes, at each start of its lifespan, its
    pid and ``LIBREFOLIO_BOOT_GENERATION`` in a file: SIGUSR1 starts it again in the same process, the generation one
    higher; SIGTERM and SIGINT end it (exit codes 143 and 130), never starting it again; a stop during the shutdown of a
    restart wins; a start that fails (uvicorn's exit code 3) is never started again.
(b) ``request_restart``: SIGUSR1 to the root process when it is the launcher (``LIBREFOLIO_LAUNCHER_PID``), SIGTERM
    otherwise, a pid that is not the launcher's included. No real signal: ``send_signal`` is replaced.
(c) With ``--workers``: uvicorn's supervisor runs in the launcher's process and drops SIGUSR1. A worker's
    ``request_restart`` leaves the launcher a request file and sends SIGTERM: the launcher starts again in place, the
    generation one higher, the request gone; a request left before the start is no request.
(d) The request of the command line (``restart_request``), left in the data directory by another process: with one worker and
    with two, one process takes it and the server starts again in place, once.
"""

from __future__ import annotations

import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from backend.app.config import PROJECT_ROOT
from backend.app.config.platform import BOOT_GENERATION_VARIABLE, LAUNCHER_PID_VARIABLE, RESTART_REQUEST_VARIABLE
from backend.app.services.platform.instance_backup import apply, paths, restart, restart_request
from backend.test_scripts.test_utils import print_success

pytestmark = pytest.mark.skipif(os.name == "nt" or not hasattr(signal, "SIGUSR1"), reason="POSIX signals")

DEADLINE_S = 60

APP = textwrap.dedent("""
    import os, sys
    from pathlib import Path

    STARTS = Path(os.environ["LAUNCHER_TEST_STARTS"])

    async def app(scope, receive, send):
        if scope["type"] != "lifespan":
            return
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                if os.environ.get("LAUNCHER_TEST_FAIL") == "1":
                    await send({"type": "lifespan.startup.failed", "message": "refused"})
                    return
                with STARTS.open("a") as handle:
                    handle.write(f"{os.getpid()} {os.environ.get('LIBREFOLIO_BOOT_GENERATION', '0')} {os.environ.get('LIBREFOLIO_LAUNCHER_PID')}\\n")
                watched = os.environ.get("LAUNCHER_TEST_WATCH")
                if watched:  # as the app's step restart-requests: what the command line asks
                    from backend.app.services.platform.instance_backup import restart_request
                    restart_request.start_watching(Path(watched))
                await send({"type": "lifespan.startup.complete"})
                asked = os.environ.get("LAUNCHER_TEST_ASK")
                if asked and os.environ.get("LIBREFOLIO_BOOT_GENERATION", "0") == "0":
                    try:
                        os.close(os.open(asked, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                    except FileExistsError:
                        pass
                    else:  # the first worker up asks the restart a restore asks, once
                        from backend.app.services.platform.instance_backup import restart
                        restart.request_restart()
            elif message["type"] == "lifespan.shutdown":
                if os.environ.get("LAUNCHER_TEST_WATCH"):
                    from backend.app.services.platform.instance_backup import restart_request
                    await restart_request.stop_watching()
                await send({"type": "lifespan.shutdown.complete"})
                return
    """)


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def launch(tmp_path: Path, *, fail: bool = False, workers: int = 1, ask: bool = False, reload: bool = False, watch: Path | None = None, socket_path: Path | None = None) -> tuple[subprocess.Popen, Path]:
    (tmp_path / "launcher_test_app.py").write_text(APP, encoding="utf-8")
    starts = tmp_path / "starts.txt"
    environment = {key: value for key, value in os.environ.items() if key not in (BOOT_GENERATION_VARIABLE, LAUNCHER_PID_VARIABLE, RESTART_REQUEST_VARIABLE)}
    environment.update(LAUNCHER_TEST_STARTS=str(starts), LAUNCHER_TEST_FAIL="1" if fail else "0", PYTHONPATH=str(PROJECT_ROOT), TMPDIR=str(tmp_path))
    if ask:
        environment["LAUNCHER_TEST_ASK"] = str(tmp_path / "asked")
    if watch is not None:
        environment.update(LAUNCHER_TEST_WATCH=str(watch), LIBREFOLIO_WORK_DIR=str(tmp_path / "work"), LIBREFOLIO_BLOCKED="")
    arguments = ["launcher_test_app:app", "--app-dir", str(tmp_path), *(["--uds", str(socket_path)] if socket_path else ["--host", "127.0.0.1", "--port", str(free_port())]), "--lifespan", "on", "--log-level", "warning"]
    if workers > 1:
        arguments += ["--workers", str(workers)]
    if reload:
        arguments += ["--reload", "--reload-dir", str(tmp_path)]
    process = subprocess.Popen([sys.executable, "-m", "backend.app.launcher", *arguments], cwd=PROJECT_ROOT, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return process, starts


def starts_of(path: Path) -> list[tuple[int, int, int]]:
    if not path.exists():
        return []
    return [tuple(int(part) for part in line.split()) for line in path.read_text().splitlines() if line.strip()]


def wait_for_starts(process: subprocess.Popen, path: Path, count: int) -> list[tuple[int, int, int]]:
    deadline = time.monotonic() + DEADLINE_S
    while time.monotonic() < deadline:
        found = starts_of(path)
        if len(found) >= count:
            return found
        if process.poll() is not None:
            pytest.fail(f"the launcher ended with {process.returncode} before {count} starts: {found}; {process.stderr.read().decode(errors='replace')[-2000:]}")
        time.sleep(0.05)
    process.kill()
    pytest.fail(f"no {count} starts within {DEADLINE_S} s: {starts_of(path)}")


def wait_for_exit(process: subprocess.Popen) -> int:
    try:
        return process.wait(timeout=DEADLINE_S)
    except subprocess.TimeoutExpired:
        process.kill()
        pytest.fail("the launcher did not end")


# =============================================================================
# (a) Real signals
# =============================================================================


def test_sigusr1_starts_the_server_again_in_the_same_process_one_generation_higher(tmp_path):
    process, starts = launch(tmp_path)
    first = wait_for_starts(process, starts, 1)
    assert first == [(process.pid, 0, process.pid)], f"the first start: the launcher's own process, generation 0, its pid exported: {first}"
    process.send_signal(signal.SIGUSR1)
    again = wait_for_starts(process, starts, 2)
    assert again[1] == (process.pid, 1, process.pid), f"started again in place: same pid, generation 1: {again}"
    process.send_signal(signal.SIGUSR1)
    third = wait_for_starts(process, starts, 3)
    assert third[2] == (process.pid, 2, process.pid), third
    process.send_signal(signal.SIGTERM)
    assert wait_for_exit(process) == 128 + signal.SIGTERM
    assert len(starts_of(starts)) == 3, "a stop never starts it again"
    print_success("SIGUSR1 → the same pid, generation 0 → 1 → 2; SIGTERM → exit 143")


@pytest.mark.parametrize("stop", [signal.SIGTERM, signal.SIGINT], ids=["sigterm", "sigint"])
def test_a_stop_ends_the_launcher_and_never_starts_the_server_again(tmp_path, stop):
    process, starts = launch(tmp_path)
    wait_for_starts(process, starts, 1)
    process.send_signal(stop)
    assert wait_for_exit(process) == 128 + stop, "the code of a process this signal ended"
    time.sleep(0.3)
    assert len(starts_of(starts)) == 1
    print_success(f"{stop.name} → exit {128 + stop}, one start")


def test_a_stop_right_after_a_restart_asked_wins(tmp_path):
    process, starts = launch(tmp_path)
    wait_for_starts(process, starts, 1)
    process.send_signal(signal.SIGUSR1)
    process.send_signal(signal.SIGTERM)
    assert wait_for_exit(process) == 128 + signal.SIGTERM
    assert len(starts_of(starts)) == 1, f"the stop wins over the restart: {starts_of(starts)}"
    print_success("SIGUSR1 then SIGTERM → exit, no second start")


def test_a_start_that_fails_is_never_started_again(tmp_path):
    process, starts = launch(tmp_path, fail=True)
    code = wait_for_exit(process)
    assert code == 3, f"uvicorn's code for a failed start: {code}"
    assert starts_of(starts) == []
    print_success("a failed start → exit 3, nothing started again")


def test_main_starts_again_only_after_a_restart_and_a_clean_end(monkeypatch):
    """In process: ``main`` with a fake uvicorn that sends itself the signals as a real one would see them."""
    from backend.app import launcher  # noqa: PLC0415

    monkeypatch.delenv(BOOT_GENERATION_VARIABLE, raising=False)
    previous = {sig: signal.getsignal(sig) for sig in (signal.SIGUSR1, signal.SIGTERM, signal.SIGINT)}
    started: list[int] = []
    try:
        assert launcher.main([], run=lambda _arguments: 0, start_again=started.append) == 0 and started == [], "no restart asked: no start again"
        assert launcher.main([], run=lambda _arguments: 3, start_again=started.append) == 3 and started == []

        def restarting(_arguments) -> int:
            # As uvicorn serves: its own SIGTERM handler installed, which the restart calls; then uvicorn puts the
            # launcher's back and raises again the SIGTERM it caught, which the launcher knows as its own.
            caught: list[int] = []
            mine = signal.signal(signal.SIGTERM, lambda sig, _frame: caught.append(sig))
            os.kill(os.getpid(), signal.SIGUSR1)
            signal.signal(signal.SIGTERM, mine)
            assert caught == [signal.SIGTERM], caught
            for sig in caught:
                signal.raise_signal(sig)
            return 0

        assert launcher.main([], run=restarting, start_again=started.append) == 0 and started == [0], started
        assert os.environ[LAUNCHER_PID_VARIABLE] == str(os.getpid())
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    print_success("main: start again only with a restart asked and an exit code 0")


def test_without_sigusr1_main_runs_the_server_once_and_names_no_launcher(monkeypatch):
    """Where there is no SIGUSR1 (Windows): the server runs as without the launcher, no handler installed and no launcher
    named, so a restore's restart stops it (``request_restart``'s SIGTERM) instead of signalling what does not exist."""
    from backend.app import launcher  # noqa: PLC0415

    monkeypatch.delattr(signal, "SIGUSR1")
    monkeypatch.delenv(LAUNCHER_PID_VARIABLE, raising=False)
    previous = {sig: signal.getsignal(sig) for sig in (signal.SIGTERM, signal.SIGINT)}
    started: list[int] = []
    ran: list[list[str]] = []
    assert launcher.main(["--port", "1"], run=lambda arguments: ran.append(list(arguments)) or 0, start_again=started.append) == 0
    assert ran == [["--port", "1"]] and started == [], (ran, started)
    assert LAUNCHER_PID_VARIABLE not in os.environ, "no launcher named: the restart stops the server"
    assert {sig: signal.getsignal(sig) for sig in previous} == previous, "no handler installed"
    print_success("no SIGUSR1: the server runs once, nothing installed")


# =============================================================================
# (b) request_restart
# =============================================================================


def test_request_restart_asks_the_launcher_in_place_and_anything_else_to_stop(monkeypatch):
    sent: list[tuple[int, int]] = []
    monkeypatch.setattr(restart, "send_signal", lambda pid, sig: sent.append((pid, sig)))
    monkeypatch.setattr(os, "kill", lambda *_args: pytest.fail("a real signal"))
    monkeypatch.setenv(LAUNCHER_PID_VARIABLE, str(os.getpid()))
    assert restart.request_restart() == os.getpid()
    assert restart.request_restart(pid=os.getpid() + 1) == os.getpid() + 1
    monkeypatch.delenv(LAUNCHER_PID_VARIABLE)
    assert restart.request_restart() == os.getpid()
    assert sent == [(os.getpid(), signal.SIGUSR1), (os.getpid() + 1, signal.SIGTERM), (os.getpid(), signal.SIGTERM)], sent
    print_success("the launcher → SIGUSR1; another pid, or no launcher → SIGTERM")


# =============================================================================
# (c) With --workers
# =============================================================================


@pytest.mark.parametrize("supervisor", ["workers", "reload"])
def test_with_workers_a_workers_restart_starts_the_server_again_in_place(tmp_path, supervisor):
    """A real uvicorn with two workers (or its reloader, as ``dev.py server --reload`` runs it) under the launcher; the
    first worker up calls ``request_restart`` as a restore's restart does. Red before the request file: the supervisor
    drops SIGUSR1 and nothing starts again."""
    process, starts = launch(tmp_path, workers=2 if supervisor == "workers" else 1, reload=supervisor == "reload", ask=True)
    deadline = time.monotonic() + DEADLINE_S
    found = wait_for_starts(process, starts, 1)
    while not any(generation == 1 for _pid, generation, _launcher in found):
        if time.monotonic() > deadline or process.poll() is not None:
            process.kill()
            pytest.fail(f"no start of generation 1 (ended: {process.poll()}): {found}; {process.stderr.read().decode(errors='replace')[-2000:] if process.poll() is not None else ''}")
        time.sleep(0.05)
        found = starts_of(starts)
    assert {generation for _pid, generation, _launcher in found} <= {0, 1}, f"one restart only: {found}"
    assert all(launcher == process.pid for _pid, _generation, launcher in found), f"every worker names the same launcher, started again in place: {found}"
    assert process.poll() is None, "the launcher still runs: the same process"
    assert not list(tmp_path.glob("librefolio-restart-*")), "the request is taken"
    process.send_signal(signal.SIGTERM)
    assert wait_for_exit(process) in (0, 128 + signal.SIGTERM), "a stop ends it"
    print_success(f"{supervisor}: a worker's restart → generation 1 in the same launcher")


def test_a_workers_request_is_a_file_and_a_stop_of_the_supervisor(monkeypatch, tmp_path):
    """(c) ``request_restart`` in a worker (the launcher is its parent, not itself): the request file the launcher named,
    then SIGTERM; a signal that cannot be sent leaves no request, which would start the server again at the next stop."""
    sent: list[tuple[int, int]] = []
    monkeypatch.setattr(restart, "send_signal", lambda pid, sig: sent.append((pid, sig)))
    master = os.getpid() + 1
    request = tmp_path / "request"
    monkeypatch.setenv(LAUNCHER_PID_VARIABLE, str(master))
    monkeypatch.setenv(RESTART_REQUEST_VARIABLE, str(request))
    monkeypatch.setattr(restart, "server_pid", lambda: master)
    assert restart.request_restart() == master
    assert sent == [(master, signal.SIGTERM)], sent
    assert request.is_file() and (request.stat().st_mode & 0o777) == 0o600, "the request, its owner's only"
    request.unlink()

    def refused(_pid, _sig):
        raise ProcessLookupError

    monkeypatch.setattr(restart, "send_signal", refused)
    with pytest.raises(ProcessLookupError):
        restart.request_restart()
    assert not request.exists(), "no request left behind"
    monkeypatch.delenv(RESTART_REQUEST_VARIABLE)
    monkeypatch.setattr(restart, "send_signal", lambda pid, sig: sent.append((pid, sig)))
    restart.request_restart()
    assert sent[-1] == (master, signal.SIGUSR1), "a launcher that names no request file is asked as before"
    print_success("a worker: the request file, then SIGTERM; none left when the signal fails")


def test_main_starts_again_on_a_request_and_ignores_one_left_before(monkeypatch, tmp_path):
    """(c) In process: a request found once uvicorn returned starts again; one left before the start does not."""
    from backend.app import launcher  # noqa: PLC0415

    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.setattr("tempfile.tempdir", None)
    monkeypatch.delenv(BOOT_GENERATION_VARIABLE, raising=False)
    monkeypatch.delenv(RESTART_REQUEST_VARIABLE, raising=False)
    previous = {sig: signal.getsignal(sig) for sig in (signal.SIGUSR1, signal.SIGTERM, signal.SIGINT)}
    started: list[int] = []
    owner = f"{os.geteuid()}-" if hasattr(os, "geteuid") else ""
    request = tmp_path / f"librefolio-restart-{owner}{os.getpid()}"
    try:
        request.write_text("left")
        assert launcher.main([], run=lambda _arguments: 0, start_again=started.append) == 0 and started == [], "a request left before the start is none"
        assert not request.exists()

        def asked(_arguments) -> int:
            request.write_text(str(os.getpid()))
            return 0

        assert launcher.main([], run=asked, start_again=started.append) == 0 and started == [0], started
        assert os.environ[RESTART_REQUEST_VARIABLE] == str(request), "the launcher names the request file for its workers"
        assert not request.exists(), "the request is taken"
        assert launcher.main([], run=lambda _arguments: (request.write_text("x"), 3)[1], start_again=started.append) == 3 and started == [0], "a failed run never starts again"
    finally:
        request.unlink(missing_ok=True)
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    print_success("main: a request after the run → start again; one before → none")


# =============================================================================
# (d) The command line's request
# =============================================================================


@pytest.fixture
def short_folder() -> Iterator[Path]:
    """A folder for a Unix socket, whose path holds about a hundred bytes: shorter than ``tmp_path``."""
    folder = Path(tempfile.mkdtemp(prefix="lf-la-", dir="/tmp"))
    yield folder
    shutil.rmtree(folder, ignore_errors=True)


@pytest.mark.parametrize("unix", [False, True], ids=["tcp", "unix-socket"])
@pytest.mark.parametrize("workers", [1, 2])
def test_the_command_lines_request_starts_the_server_again_in_place_once(tmp_path, short_folder, monkeypatch, workers, unix):
    monkeypatch.setenv("LIBREFOLIO_WORK_DIR", str(tmp_path / "work"))
    data = (tmp_path / "data").resolve()
    stage = "0123456789abcdef0123456789abcdef"
    database = paths.stage_data_dir(data, stage) / paths.DATABASE_ENTRY
    database.parent.mkdir(parents=True)
    database.write_bytes(b"a database")
    now = datetime.now(UTC)
    state = apply.RestoreState(status="pending", stage_id=stage, data_dir=str(data), confirmed_at=now, confirmed_by="cli", confirmed_via="cli", backup_created_at=now, backup_app_version="v1.4.0", action="same")
    paths.stage_dir(data, stage).mkdir(mode=0o700, parents=True)
    paths.restore_state_path(data).write_text(state.model_dump_json(), encoding="utf-8")
    process, starts = launch(tmp_path, workers=workers, watch=data, socket_path=short_folder / "s.sock" if unix else None)
    try:
        wait_for_starts(process, starts, workers)
        request = restart_request.ask(data, stage)
        found = wait_for_starts(process, starts, 2 * workers)
        answer = restart_request.answer_to(data, request)
        assert answer is not None and (answer.answer, answer.in_place) == ("restarting", True), answer
        assert [generation for _, generation, _ in found] == [0] * workers + [1] * workers, f"one restart, every worker again: {found}"
        assert process.poll() is None and not paths.restart_request_file(data).exists()
    finally:
        process.send_signal(signal.SIGTERM)
        ended = wait_for_exit(process)
    assert ended in (0, 128 + signal.SIGTERM), "a stop still ends it"
    assert len(starts_of(starts)) == 2 * workers, "started again once"
    print_success(f"{workers} worker(s): taken, answered, started again in place")
