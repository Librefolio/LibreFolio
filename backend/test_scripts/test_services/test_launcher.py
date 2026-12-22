"""
The launcher of the server (lot CLD-3c): ``python -m backend.app.launcher <uvicorn's arguments>``, and how a restore asks
it to start the server again (``restart.request_restart``). Selector: ``services launcher``.

(a) Real signals, a real uvicorn in a child process, serving a tiny app that writes, at each start of its lifespan, its
    pid and ``LIBREFOLIO_BOOT_GENERATION`` in a file: SIGUSR1 starts it again in the same process, the generation one
    higher; SIGTERM and SIGINT end it (exit codes 143 and 130), never starting it again; a stop during the shutdown of a
    restart wins; a start that fails (uvicorn's exit code 3) is never started again.
(b) ``request_restart``: SIGUSR1 to the root process when it is the launcher (``LIBREFOLIO_LAUNCHER_PID``), SIGTERM
    otherwise, a pid that is not the launcher's included. No real signal: ``send_signal`` is replaced.
"""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from backend.app.config import PROJECT_ROOT
from backend.app.config.platform import BOOT_GENERATION_VARIABLE, LAUNCHER_PID_VARIABLE
from backend.app.services.platform.instance_backup import restart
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
                await send({"type": "lifespan.startup.complete"})
            elif message["type"] == "lifespan.shutdown":
                await send({"type": "lifespan.shutdown.complete"})
                return
    """)


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def launch(tmp_path: Path, *, fail: bool = False) -> tuple[subprocess.Popen, Path]:
    (tmp_path / "launcher_test_app.py").write_text(APP, encoding="utf-8")
    starts = tmp_path / "starts.txt"
    environment = {key: value for key, value in os.environ.items() if key not in (BOOT_GENERATION_VARIABLE, LAUNCHER_PID_VARIABLE)}
    environment.update(LAUNCHER_TEST_STARTS=str(starts), LAUNCHER_TEST_FAIL="1" if fail else "0", PYTHONPATH=str(PROJECT_ROOT))
    arguments = ["launcher_test_app:app", "--app-dir", str(tmp_path), "--host", "127.0.0.1", "--port", str(free_port()), "--lifespan", "on", "--log-level", "warning"]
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
