"""``entrypoint.sh`` gives the app's user the Fly Machines API socket, so that an idle machine can suspend itself.

The defect: with ``LIBREFOLIO_IDLE_SUSPEND_MODE=fly`` the app asks for its suspension on the Unix socket ``/.fly/api``.
Connecting to a Unix socket needs write permission on its file, and Fly creates that one ``root:root 0755`` at every boot,
while the entrypoint runs the app as an unprivileged user: every request failed with ``PermissionError`` and the machine
stayed on. The tests of ``FlySuspender`` use a fake transport, so they could not see it. The contract pinned here:

(a) Root, mode ``fly`` (any case, spaces around), a real socket: its owner becomes ``LIBREFOLIO_UID``, whatever the ids;
    group and permissions stay as they were. The command runs as ``LIBREFOLIO_UID:LIBREFOLIO_GID``, and its
    ``FlySuspender`` is accepted. Another user is still refused. The entrypoint writes nothing.
(b) Any other mode, unset and misspelt included: the socket is not touched, nothing is written, nothing waited for.
(c) Mode ``fly`` without the socket: at most ``MAX_WAITS`` waits of one second, one line on stderr, and the command runs.
    A socket that appears during the wait is given like one that was there.
(d) What is at that path but is not a socket (a link, to a socket too, a file, a folder) is left as it is: one line on
    stderr, no wait, and the command runs.
(e) A ``chown`` that fails never stops the boot: a line on stderr, and the command runs.
(f) An entrypoint already started as a non-root user has nothing to give: it writes nothing, and the suspension fails with
    the reason ``permission_denied``, never ``connection``.

How: root, a root-owned ``/.fly`` and a real change of user exist only in a container. Each test runs one, from a
LibreFolio image already on this machine: no build, no pull, no network. ``entrypoint.sh`` and ``backend/app`` of this
tree are mounted read-only over the image's, whose own version therefore does not matter; nothing of the host is writable.
Inside, ``DRIVER`` prepares ``/.fly/api`` with a small server behind it, runs the entrypoint, and prints what happened as
JSON; ``CLIENT``, the command the entrypoint starts, is the real ``FlySuspender``.

**Where Docker or a LibreFolio image is missing, every test here is SKIPPED, with the reason in the report**, and the runner
prints a warning, with ``--quiet`` too: such a run has not checked the entrypoint. The reason ``permission_denied`` is also checked without Docker,
in ``test_services/test_sleep_wake_suspend.py``.

Isolation: pure. No database, no server of the lane, no port. Every container has a name of its own and removes itself.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[3]
#: Where an image of LibreFolio may be found on this machine: built here, or pulled from the registry.
IMAGE_REPOSITORIES = ("librefolio", "ghcr.io/librefolio/librefolio")
CONTAINER_TIMEOUT_SECONDS = 90
#: The longest wait for a socket that is late, in waits of one second.
MAX_WAITS = 5
SOCKET = "/.fly/api"
ROOT_SOCKET = {"kind": "socket", "uid": 0, "gid": 0, "mode": "0755"}

#: The command the entrypoint starts: who it runs as, and what the real suspender gets.
CLIENT = r"""
import asyncio, json, os
from backend.app.services.platform.sleep_wake.suspend import FlySuspender, SuspendError
try:
    asyncio.run(FlySuspender().suspend())
    outcome, detail = "accepted", ""
except SuspendError as exc:
    outcome, detail = exc.reason, str(exc)
print(json.dumps({"uid": os.getuid(), "gid": os.getgid(), "outcome": outcome, "detail": detail}))
"""

#: Run as root in the container: argv is the scenario, the environment is the one the entrypoint gets.
DRIVER = r"""
import json, os, socketserver, stat, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler
from pathlib import Path

scenario = json.loads(sys.argv[1])
client = [sys.executable, "-c", sys.argv[2]]
api, tools, waits = Path("/.fly/api"), Path("/tools"), Path("/tmp/waits")
requests = []


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        requests.append(self.path)
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def address_string(self):
        return "unix"

    def log_message(self, *args):
        pass


def serve(path):
    server = socketserver.ThreadingUnixStreamServer(str(path), Handler)
    os.chmod(path, 0o755)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def look(path):
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    kinds = {stat.S_IFSOCK: "socket", stat.S_IFLNK: "link", stat.S_IFREG: "file", stat.S_IFDIR: "folder"}
    return {"kind": kinds[stat.S_IFMT(info.st_mode)], "uid": info.st_uid, "gid": info.st_gid, "mode": f"{stat.S_IMODE(info.st_mode):04o}"}


def serve_late():
    while not waits.exists():
        time.sleep(0.01)
    serve(Path("/.fly/new"))
    os.rename("/.fly/new", api)  # with its final permissions from the first moment


def stand_in(name, body):
    path = tools / name
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(0o755)


tools.mkdir()
Path("/.fly").mkdir(mode=0o755)
found = scenario["found"]
real = Path("/.fly/real")
if found == "socket":
    serve(api)
elif found == "late":
    threading.Thread(target=serve_late, daemon=True).start()
elif found == "link":
    serve(real)
    api.symlink_to(real)
elif found == "dangling":
    api.symlink_to(real)
elif found == "file":
    api.write_text("not a socket")
elif found == "folder":
    api.mkdir()
before = {"api": look(api), "real": look(real)}

# Each wait is recorded and costs nothing; in the "late" scenario it lasts until the socket is there.
until = "while [ ! -S /.fly/api ]; do /usr/bin/sleep 0.01; done\n" if found == "late" else ""
stand_in("sleep", 'echo "$*" >> /tmp/waits\n' + until)
if scenario["chown_fails"]:
    stand_in("chown", 'for last; do :; done\n[ "$last" = /.fly/api ] && { echo "chown: refused" >&2; exit 1; }\nexec /usr/bin/chown "$@"\n')
environment = {**os.environ, "PATH": f"{tools}:{os.environ['PATH']}"}

started_as = ["gosu", scenario["started_as"]] if scenario["started_as"] else []
done = subprocess.run([*started_as, "sh", "/entrypoint.sh", *client], capture_output=True, text=True, timeout=60, env=environment)
after = {"api": look(api), "real": look(real)}
served = list(requests)
outsider = subprocess.run(["gosu", "4242:4242", *client], capture_output=True, text=True, timeout=60) if scenario["outsider"] else None
print(json.dumps({
    "returncode": done.returncode,
    "client": json.loads(done.stdout) if done.stdout.strip() else None,
    "stderr": done.stderr,
    "waits": waits.read_text().split() if waits.exists() else [],
    "before": before,
    "after": after,
    "requests": served,
    "outsider": outsider and json.loads(outsider.stdout),
}))
"""


def _docker(*arguments: str, timeout: float = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["docker", *arguments], capture_output=True, text=True, timeout=timeout, check=False)


@lru_cache(maxsize=1)
def image_or_reason() -> tuple[str | None, str]:
    """The newest LibreFolio image of this machine, or None and why there is none to use. The test runner asks too."""
    if shutil.which("docker") is None:
        return None, "Docker is not installed"
    filters = [word for repository in IMAGE_REPOSITORIES for word in ("--filter", f"reference={repository}")]
    try:
        listed = _docker("image", "ls", "--quiet", "--no-trunc", *filters)
    except subprocess.TimeoutExpired:
        return None, "Docker does not answer"
    if listed.returncode != 0:
        return None, f"Docker cannot be used: {listed.stderr.strip()}"
    images = listed.stdout.split()
    if not images:
        return None, f"no image of {' or '.join(IMAGE_REPOSITORIES)} on this machine (./dev.py docker build makes one)"
    return images[0], ""


@pytest.fixture
def image() -> str:
    found, reason = image_or_reason()
    if found is None:
        pytest.skip(f"entrypoint.sh NOT CHECKED: {reason}")
    return found


def _boot(image: str, found: str, *, mode: str | None = "fly", ids: tuple[int, int] = (1000, 1000), started_as: str | None = None, chown_fails: bool = False, outsider: bool = False) -> dict[str, Any]:
    """Boot a container in which ``/.fly/api`` is ``found``; what ``DRIVER`` saw."""
    name = f"lf-entrypoint-test-{uuid4().hex[:12]}"
    environment = {
        "LIBREFOLIO_UID": str(ids[0]),
        "LIBREFOLIO_GID": str(ids[1]),
        "LIBREFOLIO_DATA_DIR": "/tmp/data",
        "FLY_APP_NAME": "my-app",
        "FLY_MACHINE_ID": "0123456789",
        "PYTHONPATH": "/app",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if mode is not None:
        environment["LIBREFOLIO_IDLE_SUSPEND_MODE"] = mode
    scenario = {"found": found, "started_as": started_as, "chown_fails": chown_fails, "outsider": outsider}
    # fmt: off
    arguments = [
        "run", "--rm", "--name", name, "--pull", "never", "--network", "none", "--user", "0:0", "--workdir", "/app",
        "--mount", f"type=bind,source={PROJECT_ROOT / 'entrypoint.sh'},target=/entrypoint.sh,readonly",
        "--mount", f"type=bind,source={PROJECT_ROOT / 'backend' / 'app'},target=/app/backend/app,readonly",
        *(word for key, value in environment.items() for word in ("--env", f"{key}={value}")),
        "--entrypoint", "python", image, "-c", DRIVER, json.dumps(scenario), CLIENT,
    ]
    # fmt: on
    try:
        done = _docker(*arguments, timeout=CONTAINER_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        _docker("rm", "--force", name)
        raise
    assert done.returncode == 0, f"the container's driver exited {done.returncode}:\n{done.stdout}\n{done.stderr}"
    return json.loads(done.stdout)


def _ran(seen: dict[str, Any], ids: tuple[int, int] = (1000, 1000)) -> str:
    """The command ran, as ``ids``: what its suspender got."""
    assert seen["returncode"] == 0 and seen["client"] is not None, f"the command did not run: {seen}"
    assert (seen["client"]["uid"], seen["client"]["gid"]) == ids
    return seen["client"]["outcome"]


@pytest.mark.parametrize(
    ("ids", "mode"),
    [pytest.param((1000, 1000), "fly", id="default-ids"), pytest.param((1234, 2345), "fly", id="other-ids"), pytest.param((501, 20), " FLY ", id="macos-ids-mode-any-case-with-spaces")],
)
def test_the_app_user_and_nobody_else_can_ask_for_the_suspension(image: str, ids: tuple[int, int], mode: str) -> None:
    """Contract (a)."""
    seen = _boot(image, "socket", ids=ids, mode=mode, outsider=True)

    assert seen["before"]["api"] == ROOT_SOCKET, "the socket starts as Fly makes it"
    assert _ran(seen, ids) == "accepted"
    assert seen["requests"] == ["/v1/apps/my-app/machines/0123456789/suspend"]
    assert seen["after"]["api"] == {**ROOT_SOCKET, "uid": ids[0]}
    assert seen["outsider"]["outcome"] == "permission_denied"
    assert (seen["stderr"], seen["waits"]) == ("", [])


@pytest.mark.parametrize("mode", [None, "", "  ", "none", "None", "flying", "fly fly"], ids=["unset", "empty", "blank", "none", "none-any-case", "misspelt", "two-words"])
def test_any_other_mode_leaves_the_socket_alone_and_writes_nothing(image: str, mode: str | None) -> None:
    """Contract (b)."""
    seen = _boot(image, "socket", mode=mode)

    assert _ran(seen) == "permission_denied"
    assert seen["after"]["api"] == ROOT_SOCKET
    assert (seen["stderr"], seen["waits"], seen["requests"]) == ("", [], [])


def test_mode_none_without_a_socket_neither_waits_nor_writes(image: str) -> None:
    """Contract (b)."""
    seen = _boot(image, "nothing", mode="none")

    assert _ran(seen) == "connection"
    assert (seen["stderr"], seen["waits"], seen["after"]["api"]) == ("", [], None)


def test_without_the_socket_the_boot_waits_a_little_says_so_and_goes_on(image: str) -> None:
    """Contract (c)."""
    seen = _boot(image, "nothing")

    assert _ran(seen) == "connection"
    assert seen["waits"] == ["1"] * MAX_WAITS
    assert len(seen["stderr"].splitlines()) == 1 and SOCKET in seen["stderr"]


def test_a_socket_that_comes_during_the_wait_is_given_too(image: str) -> None:
    """Contract (c)."""
    seen = _boot(image, "late")

    assert seen["before"]["api"] is None
    assert _ran(seen) == "accepted"
    assert seen["after"]["api"] == {**ROOT_SOCKET, "uid": 1000}
    assert (seen["stderr"], seen["waits"]) == ("", ["1"])


@pytest.mark.parametrize("found", ["link", "dangling", "file", "folder"])
def test_what_is_not_a_socket_is_left_as_it_is(image: str, found: str) -> None:
    """Contract (d): a link to a real socket is not followed either."""
    seen = _boot(image, found)

    _ran(seen)
    assert seen["before"]["api"] is not None and seen["after"] == seen["before"]
    assert seen["waits"] == []
    assert len(seen["stderr"].splitlines()) == 1 and SOCKET in seen["stderr"]


def test_a_chown_that_fails_does_not_stop_the_boot(image: str) -> None:
    """Contract (e)."""
    seen = _boot(image, "socket", chown_fails=True)

    assert _ran(seen) == "permission_denied"
    assert seen["after"]["api"] == ROOT_SOCKET
    assert SOCKET in seen["stderr"].splitlines()[-1]


def test_a_container_started_as_a_non_root_user_says_the_permission_is_missing(image: str) -> None:
    """Contract (f)."""
    seen = _boot(image, "socket", started_as="1000:1000")

    assert _ran(seen) == "permission_denied"
    assert "permission" in seen["client"]["detail"].lower() and SOCKET in seen["client"]["detail"]
    assert seen["after"]["api"] == ROOT_SOCKET
    assert (seen["stderr"], seen["waits"]) == ("", [])
