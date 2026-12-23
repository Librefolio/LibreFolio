"""
``backup restore ARCHIVE --yes`` against a server that runs: the real server restarts itself, applies the restore, and the
command says how it ended. Selector: ``e2e backup-restore-restarts``.

``python -m backend.app.launcher backend.app.main:app``, as the image starts it, with one worker and with two, on a Unix socket
and a data directory of the test; the command line in a process of its own, as ``docker exec`` runs it. In both cases: exit 0
and «The restore was applied»; the launcher is still the same process, the server in it one generation higher; the server
answers again and holds the archive's accounts, brokers and files; neither a request nor a pending restore is left.

Pure: as ``test_backup_restore_interrupted.py``, whose target and environment it uses; the server listens on a Unix socket in a
short folder of its own (never a TCP port) and is killed with its whole group at the end. POSIX only.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

from backend.app.services.platform.instance_backup.paths import restart_request_file
from backend.test_scripts.test_e2e import test_backup_restore_interrupted as interrupted
from backend.test_scripts.test_e2e import test_backup_roundtrip as roundtrip
from backend.test_scripts.test_utils import print_section, print_success

databases = roundtrip.databases
configured_data_dir = roundtrip.configured_data_dir
source = roundtrip.source
empty_instance = roundtrip.empty_instance
target = interrupted.target

pytestmark = roundtrip.pytestmark

HEALTH = "http://librefolio.test/api/v1/system/health"
#: Seconds a start may take on a loaded machine.
START_SECONDS = 300.0
#: An AF_UNIX path holds about a hundred bytes: a folder of the test, short.
SOCKET_BASE = "/tmp"


def answers(socket: Path) -> bool:
    if not socket.exists():
        return False
    with contextlib.suppress(httpx.HTTPError), httpx.Client(transport=httpx.HTTPTransport(uds=str(socket)), timeout=10.0) as client:
        return client.get(HEALTH).status_code == 200
    return False


def wait_until_it_answers(server: subprocess.Popen, socket: Path, log: Path) -> None:
    deadline = time.monotonic() + START_SECONDS
    while not answers(socket):
        if server.poll() is not None or time.monotonic() > deadline:
            pytest.fail(f"the server does not answer (exit {server.returncode}):\n{log.read_text(errors='replace')[-6000:]}")
        time.sleep(0.2)


@pytest.fixture
def socket() -> Iterator[Path]:
    folder = Path(tempfile.mkdtemp(prefix="lf-rr-", dir=SOCKET_BASE))
    yield folder / "s.sock"
    shutil.rmtree(folder, ignore_errors=True)


@pytest.mark.parametrize("workers", [1, 2])
def test_the_command_restarts_the_running_server_which_applies_the_restore(source, target, tmp_path, socket, workers):
    print_section(f"restore --yes on a running server, {workers} worker(s)")
    interrupted.own_data(target, source)
    log = tmp_path / "server.log"
    command = [sys.executable, "-m", "backend.app.launcher", "backend.app.main:app", "--uds", str(socket), "--lifespan", "on", "--log-level", "info"]
    if workers > 1:
        command += ["--workers", str(workers)]
    with log.open("wb") as output:
        env = {**interrupted.env_of(target), "LIBREFOLIO_NO_SCHEDULER": "1"}
        server = subprocess.Popen(command, cwd=roundtrip.PROJECT_ROOT, env=env, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        wait_until_it_answers(server, socket, log)
        done = interrupted.run([sys.executable, str(roundtrip.SCRIPT), "--test-db", "restore", str(source.archive), "--yes"], target, "backup restore --yes")
        said = f"{roundtrip.shown(done)}\n--- server\n{log.read_text(errors='replace')[-6000:]}"
        assert done.returncode == 0 and "The restore was applied" in done.stdout, said
        assert server.poll() is None, f"the launcher starts the server again in its own process: {said}"
        wait_until_it_answers(server, socket, log)
        state = roundtrip.restore_state(target)
        assert state is not None and (state["status"], state["confirmed_via"]) == ("committed", "cli"), f"committed: {state}"
        assert state["boot"]["generation"] == 1, f"one restart, in place: {state['boot']}"
        assert not os.path.lexists(restart_request_file(target)), "the request was taken"
        found, archived = interrupted.data_of(target), interrupted.archive_data(source)
        assert (found["users"], found["brokers"]) == (archived["users"], archived["brokers"]), "the archive's accounts and brokers"
        assert {path: found["files"].get(path) for path in archived["files"]} == archived["files"], "the archive's files"
        server.send_signal(signal.SIGTERM)
        assert server.wait(timeout=120) in (0, 128 + signal.SIGTERM), "a stop still ends the launcher"
    finally:
        if server.poll() is None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(server.pid, signal.SIGKILL)
            server.wait(timeout=60)
    print_success(f"{workers} worker(s): restarted in place, committed, exit 0")
