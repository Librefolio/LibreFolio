"""No process of a shared calculation outlives its server: stopped, or killed at once (``_calculation_server.py``).

Each test starts one server on a Unix socket, has it share out a calculation whose tasks wait, ends it, and looks for
the processes it had. The default shutdown budget, 8 s. The last test has no socket: a small server in a
container, with the helpers that end after their chief.

PURE: no lane port, no database. The socket is in a short folder of its own (an AF_UNIX path holds about 100 bytes); the
data directory, the files and the log are in ``tmp_path``. At teardown whatever is left is killed, if it is still the same
process. A server, its chief and two helpers: four processes. 3 to 6 s per test.
"""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx
import psutil
import pytest

from backend.app.config.sleep_wake import uvicorn_drain_env

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="the calculation is shared out on Linux only")

REPO_ROOT = Path(__file__).resolve().parents[3]
APP = "backend.test_scripts.test_services._calculation_server:app"
BUDGET_SECONDS = 8
#: How soon the processes must be gone once the server was killed.
GONE_SECONDS = 5.0
STARTUP_SECONDS = 30.0


def _until(condition: Callable[[], bool], what: str, seconds: float = STARTUP_SECONDS) -> None:
    deadline = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < deadline, f"never happened: {what}"
        time.sleep(0.02)


def _alive(process: psutil.Process) -> bool:
    try:
        return process.is_running() and process.status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


class Server:
    def __init__(self, root: Path, socket: Path) -> None:
        self.folder = root / "signed"
        self.folder.mkdir()
        (root / "data").mkdir()
        self.log = root / "server.log"
        env = {
            "PATH": os.environ.get("PATH", os.defpath),
            "HOME": os.environ.get("HOME", str(root)),
            "PYTHONPATH": os.pathsep.join([str(REPO_ROOT), *(part for part in os.environ.get("PYTHONPATH", "").split(os.pathsep) if part)]),
            "PYTHONDONTWRITEBYTECODE": "1",
            "LIBREFOLIO_DATA_DIR": str(root / "data"),
            "LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS": str(BUDGET_SECONDS),
            **{name: os.environ[name] for name in ("COVERAGE_PROCESS_START", "COVERAGE_FILE") if name in os.environ},
        }
        env.update(uvicorn_drain_env(env))
        with self.log.open("wb") as log:
            self.process = subprocess.Popen([sys.executable, "-m", "uvicorn", APP, "--uds", str(socket), "--lifespan", "on"], cwd=REPO_ROOT, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        self.client = httpx.Client(transport=httpx.HTTPTransport(uds=str(socket)), base_url="http://calculation", timeout=60)
        self.family: list[psutil.Process] = []
        self._call: threading.Thread | None = None
        _until(self._serves, "the server serving")

    def _serves(self) -> bool:
        assert self.process.poll() is None, self.log.read_text()
        with contextlib.suppress(httpx.TransportError):
            return self.client.get("/ping").json()["pid"] == self.process.pid
        return False

    def calculate(self, tasks: list, *, processes: int) -> list[dict]:
        answers = self.client.post("/calculate", json={"processes": processes, "tasks": tasks}).json()
        self.family = [psutil.Process(pid) for pid in self.client.get("/ping").json()["chief"]]
        return answers

    def begin(self, tasks: list, *, processes: int, signed: int) -> None:
        """Ask and do not wait: the calculation is at work once so many processes signed a task."""

        def ask() -> None:
            with contextlib.suppress(httpx.HTTPError):
                self.client.post("/calculate", json={"processes": processes, "tasks": tasks})

        self._call = threading.Thread(target=ask, daemon=True)
        self._call.start()
        _until(lambda: len(list(self.folder.glob("*.json"))) == signed, f"{signed} processes at work")
        told = [json.loads(path.read_text()) for path in self.folder.glob("*.json")]
        pids = {each["pid"] for each in told} | {each["parent"] for each in told if each["parent"] != self.process.pid}
        self.family = [psutil.Process(pid) for pid in pids]
        assert all(_alive(process) for process in self.family), "barrier: the calculation was at work"

    def end(self) -> None:
        with contextlib.suppress(ProcessLookupError):
            self.process.kill()
        self.process.wait(timeout=10)
        for process in self.family:
            if _alive(process):
                process.kill()
        if self._call is not None:
            self._call.join(timeout=10)
        self.client.close()


@pytest.fixture
def server(tmp_path: Path) -> Iterator[Server]:
    short = Path(tempfile.mkdtemp(prefix="lf-calc-", dir="/tmp" if os.path.isdir("/tmp") else None))
    started = Server(tmp_path, short / "s")
    try:
        yield started
    finally:
        started.end()
        shutil.rmtree(short, ignore_errors=True)


def test_a_server_stopped_while_a_calculation_runs_leaves_no_process(server: Server) -> None:
    server.begin([[name, "hold", {"folder": str(server.folder)}] for name in "abc"], processes=3, signed=2)
    asked = time.monotonic()
    server.process.send_signal(signal.SIGTERM)
    server.process.wait(timeout=BUDGET_SECONDS + 5)
    log = server.log.read_text()
    assert time.monotonic() - asked < BUDGET_SECONDS, log
    assert not any(_alive(process) for process in server.family), log
    assert server.process.returncode == -signal.SIGTERM, f"the watchdog had to end it\n{log}"
    assert "Shutdown step cut by the deadline" not in log


def test_a_server_killed_while_helpers_work_leaves_no_process(server: Server) -> None:
    server.begin([[name, "hold", {"folder": str(server.folder)}] for name in "abc"], processes=3, signed=2)
    assert len(server.family) == 3, "barrier: a chief and two helpers"
    server.process.kill()
    _until(lambda: not any(_alive(process) for process in server.family), "the chief and its helpers gone", GONE_SECONDS)


def test_a_server_killed_while_the_chief_works_alone_leaves_no_process(server: Server) -> None:
    tasks = [["first", "meet", {"folder": str(server.folder), "count": 1}], *([f"task-{place}", "sleep", {"seconds": 0.2}] for place in range(100))]
    server.begin(tasks, processes=2, signed=1)
    assert len(server.family) == 1, "barrier: the chief alone"
    server.process.kill()
    _until(lambda: not any(_alive(process) for process in server.family), "the chief gone", GONE_SECONDS)


def test_a_server_killed_while_its_chief_is_idle_leaves_no_process(server: Server) -> None:
    answers = server.calculate([["a", "tell", {}], ["b", "tell", {}]], processes=3)
    assert [answer["name"] for answer in answers] == ["a", "b"]
    assert len(server.family) == 1 and _alive(server.family[0]), "barrier: the chief stays ready"
    server.process.kill()
    _until(lambda: not any(_alive(process) for process in server.family), "the idle chief gone", GONE_SECONDS)


BECOME_PROCESS_ONE = """
import ctypes
# As process 1 of a container: whoever loses its parent becomes this process's child, and nobody else collects it
assert ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0) == 0
"""

CALCULATE = """
import asyncio, json, os, signal, sys
from pathlib import Path
import psutil
from backend.app.services.platform import calculation_pool as shared
from backend.test_scripts.test_services._calculation_jobs import WORK, task

shared.cpu_count_usable = lambda: 4
shared.memory_free_bytes = lambda: 1 << 34
shared.RESERVE_BYTES, shared.CHIEF_BYTES, shared.HELPER_BYTES = 0, 0, 1 << 20

async def main():
    folder, how = Path(sys.argv[1]), sys.argv[2]
    job = asyncio.create_task(shared.run_tasks(WORK, [task(name, "hold", folder=str(folder)) for name in "abc"], max_processes=3))
    while len(list(folder.glob("*.json"))) < 2:
        await asyncio.sleep(0.01)
    pids = [int(path.stem) for path in folder.glob("*.json")] + list(shared._pool.process_ids)
    job.cancel() if how == "cancelled" else os.kill(shared._pool.process_ids[0], signal.SIGKILL)
    await asyncio.wait({job})
    left = [psutil.Process(pid).status() for pid in pids if psutil.pid_exists(pid)]
    next_call = [json.loads(answer)["pid"] for answer in await shared.run_tasks(WORK, [task(name) for name in "abc"], max_processes=3)]
    print(json.dumps({"ended": job.cancelled() or len(job.result()), "left": left, "next_by_server": next_call.count(os.getpid())}), flush=True)
    await shared.shutdown_calculation_pool()

asyncio.run(main())
"""

#: Process 1 is something else, and waits for the server alone: a supervisor of several servers, a script.
UNDER_A_PROCESS_ONE = BECOME_PROCESS_ONE + """
import subprocess, sys
sys.exit(subprocess.run([sys.executable, "-c", *sys.argv[1:]]).returncode)
"""


@pytest.mark.parametrize(("how", "ended"), [("chief-killed", 3), ("cancelled", True)])
@pytest.mark.parametrize("process_one", ["the-server", "another"])
def test_in_a_container_the_next_call_has_a_chief_whoever_is_process_1(tmp_path: Path, process_one: str, how: str, ended: int | bool) -> None:
    """The helpers that end after their chief become children of process 1. A server that is process 1 collects them; under
    another that does not, they stay as ended processes, which must not hold the chief's place."""
    script = [BECOME_PROCESS_ONE + CALCULATE] if process_one == "the-server" else [UNDER_A_PROCESS_ONE, CALCULATE]
    server = subprocess.run([sys.executable, "-c", *script, str(tmp_path), how], cwd=REPO_ROOT, capture_output=True, text=True, timeout=STARTUP_SECONDS)
    assert server.returncode == 0, server.stderr
    said = json.loads(next(line for line in server.stdout.splitlines() if line.startswith("{")))
    assert said == {"ended": ended, "left": [] if process_one == "the-server" else [psutil.STATUS_ZOMBIE] * 2, "next_by_server": 0}, server.stdout
