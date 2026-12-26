"""The launcher of the server: ``python -m backend.app.launcher <uvicorn's arguments>`` (CLD-3c).

It runs uvicorn in its own process, and can start it again in place: a restore asks for it (``restart.request_restart``)
so that the machine keeps running and the work folder, where the restored copy waits, survives. On a hosting provider
that rebuilds the machine's disk at every restart, a restart of the machine would lose it.

- **SIGUSR1**: a restart in place. The launcher calls uvicorn's own SIGTERM handler, so uvicorn shuts down as it does
  for any stop
  (its shutdown budget included); once uvicorn returned, the launcher replaces itself with a new copy of itself
  (``os.execv``): the same pid (PID 1 stays PID 1 in a container), the same temporary folder, a new process image, as
  at a real start. ``LIBREFOLIO_BOOT_GENERATION`` grows by one, so the restore tells this start from the one before.
- **SIGTERM, SIGINT** (Docker's and Fly's stop): uvicorn shuts down, and the launcher exits with the code of a
  process this signal ended (143, 130). A stop that arrives during the shutdown of a restart wins: the launcher exits.
  With ``--workers``, uvicorn's supervisor keeps the stop signals for itself: a stop during a restart's shutdown then
  starts the server again, and the supervisor of the container stops it once more.
- **With ``--workers``** (and ``--reload``) uvicorn's supervisor runs in this process and takes SIGUSR1 for itself,
  dropping it: a worker asks a restart by creating the request file the launcher names (``LIBREFOLIO_RESTART_REQUEST``,
  in the temporary folder, the user id and the pid in its name) and stopping the supervisor with SIGTERM. Once uvicorn
  returned, the launcher finds the request, removes it and starts again in place; a request left by an earlier run is
  removed at the start. A stop that arrives with the request starts the server again, as above.
- Before it starts again, the launcher closes the inheritable sockets opened since it started: uvicorn's listening
  socket with ``--workers``, which would hold the port. A descriptor it was started with (``--fd``) stays.
- A start that fails (uvicorn's ``SystemExit`` with a code that is not 0) is never started again: the launcher exits
  with that code, and whatever supervises the server decides.
- **A restore an earlier version left half way** (``instance_backup/earlier_restore.py``): before uvicorn, so before
  anything of the data directory is touched and without opening the port, the launcher prints what to do on the standard
  error and exits with 78 (``earlier_restore.EXIT_STATUS``). With ``--workers`` too.
- A shutdown that outlasts its budget, a stop's or a restart's, ends this process from uvicorn's side with status 75
  (``shutdown_budget.ShutdownWatchdog``): nothing starts again. With ``--workers`` it ends the worker alone, and the
  launcher goes on as above.

uvicorn restores the signal handlers it found once it served, then raises again each signal it caught, so the
launcher's handlers are installed before uvicorn runs, and see those signals. ``LIBREFOLIO_LAUNCHER_PID`` tells the
server, and its workers, which process to ask.
"""

from __future__ import annotations

import logging
import os
import signal
import stat
import sys
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path
from types import FrameType

from backend.app.config.platform import BOOT_GENERATION_VARIABLE, LAUNCHER_PID_VARIABLE, RESTART_REQUEST_VARIABLE, boot_generation, restart_request_path
from backend.app.services.platform.instance_backup import earlier_restore


class _Launcher:
    """The launcher's state, which its signal handlers change: a restart asked, a stop asked, and how many of the
    SIGTERM it will see again are its own (uvicorn raises again each one it caught)."""

    def __init__(self) -> None:
        self.restart = False
        self.stop = False
        self.own_terms = 0

    def on_restart(self, _signum: int, frame: FrameType | None) -> None:
        if self.restart or self.stop:
            return
        self.restart = True
        # The stop uvicorn listens to now, called as if a SIGTERM had arrived. Never a real SIGTERM sent to itself: the
        # system merges two signals of one kind that arrive before Python runs their handler, and a real stop arriving
        # with it would be taken for the launcher's own.
        handler = signal.getsignal(signal.SIGTERM)
        if callable(handler) and handler != self.on_stop:
            self.own_terms += 1
            handler(signal.SIGTERM, frame)

    def on_stop(self, signum: int, _frame: FrameType | None) -> None:
        if signum == signal.SIGTERM and self.own_terms > 0:
            self.own_terms -= 1
            return
        self.stop = True
        # Before uvicorn listens to signals, or once it raised again the one it caught: the stop ends the process now,
        # with the code a process ended by this signal has.
        raise SystemExit(128 + signum)

    def install(self) -> None:
        signal.signal(signal.SIGUSR1, self.on_restart)
        signal.signal(signal.SIGTERM, self.on_stop)
        signal.signal(signal.SIGINT, self.on_stop)

    @property
    def restarts(self) -> bool:
        return self.restart and not self.stop


def _run_uvicorn(arguments: Sequence[str]) -> int:
    """Run uvicorn's command line with ``arguments`` in this process; its exit code (0 when it returned)."""
    from uvicorn.main import main as uvicorn_main  # noqa: PLC0415 — after the handlers, as late as possible

    try:
        uvicorn_main.main(args=list(arguments), standalone_mode=False)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    return 0


def _left_half_way() -> str | None:
    """What to say when an earlier version left a restore half way on the data directory (``earlier_restore.find``): this
    start must stop. ``None`` otherwise, or when the check itself fails: the start then finds by itself what is wrong, and
    its step ``pending-restore`` asks again."""
    from backend.app.config import get_data_dir  # noqa: PLC0415 — imports no sqlite3
    from backend.app.config.work_dir import point_sqlite_tmp_dir  # noqa: PLC0415

    try:
        data_dir = get_data_dir()
        point_sqlite_tmp_dir(data_dir)  # as main.py: before anything loads sqlite3, which the check may
        found = earlier_restore.find(data_dir)
    except Exception as exc:  # noqa: BLE001 — isolation boundary: a check that fails never keeps the server from starting
        print(f"The launcher could not look for a restore of an earlier version: {type(exc).__name__}", file=sys.stderr, flush=True)
        return None
    return found.message if found is not None else None


def _start_again(generation: int) -> None:
    """Replace this process with a new launcher of the same command line, its generation one higher."""
    sys.stdout.flush()
    sys.stderr.flush()
    logging.shutdown()
    os.environ[BOOT_GENERATION_VARIABLE] = str(generation + 1)
    _close_inherited_descriptors()
    os.execv(sys.executable, list(sys.orig_argv))  # the new launcher inherits this process's environment


#: The descriptors this launcher was started with (``--fd``, a socket handed down): kept through a restart in place.
_STARTED_WITH: set[int] = set()


def _close_inherited_descriptors() -> None:
    """Close the inheritable sockets opened since this launcher started. uvicorn makes its listening socket inheritable
    when it runs workers (its children share it): kept through ``execve`` it would hold the port, and the new uvicorn's
    bind would fail with «address already in use». A descriptor the launcher was started with stays: the same command
    line names it again."""
    for descriptor in _open_descriptors():
        if descriptor <= 2 or descriptor in _STARTED_WITH:
            continue
        try:
            if os.get_inheritable(descriptor) and stat.S_ISSOCK(os.fstat(descriptor).st_mode):
                os.close(descriptor)
        except OSError:  # closed meanwhile: nothing to close
            continue


def _open_descriptors() -> list[int]:
    """The descriptors open now: never the listing's own, closed once it is read (a socket opened later may take its
    number)."""
    try:
        listed = sorted(int(name) for name in os.listdir("/proc/self/fd"))
    except OSError:  # no /proc (macOS): the descriptors below the soft limit
        import resource  # noqa: PLC0415 — POSIX only, as the restart in place

        listed = list(range(3, min(resource.getrlimit(resource.RLIMIT_NOFILE)[0], 65536)))
    return [descriptor for descriptor in listed if _is_open(descriptor)]


def _is_open(descriptor: int) -> bool:
    try:
        os.fstat(descriptor)
    except OSError:
        return False
    return True


def main(arguments: Sequence[str] | None = None, *, run: Callable[[Sequence[str]], int] = _run_uvicorn, start_again: Callable[[int], None] = _start_again) -> int:
    """Run the server, start it again in place after a SIGUSR1, exit after a SIGTERM or a SIGINT; the exit code."""
    arguments = sys.argv[1:] if arguments is None else arguments
    stop = _left_half_way()
    if stop is not None:
        print(f"❌ {stop}", file=sys.stderr, flush=True)
        return earlier_restore.EXIT_STATUS
    if not hasattr(signal, "SIGUSR1"):
        # No SIGUSR1 (Windows): no restart in place. The server runs as it would without the launcher, which it does not
        # name as its root process, so a restore's restart stops it and whatever supervises it starts it again.
        return run(arguments)
    _STARTED_WITH.update(_open_descriptors())
    os.environ[LAUNCHER_PID_VARIABLE] = str(os.getpid())
    owner = f"{os.geteuid()}-" if hasattr(os, "geteuid") else ""
    os.environ[RESTART_REQUEST_VARIABLE] = str(Path(tempfile.gettempdir()) / f"librefolio-restart-{owner}{os.getpid()}")
    _take_restart_request()  # one an earlier run of this pid left is no request of this one
    launcher = _Launcher()
    launcher.install()
    code = run(arguments)
    requested = _take_restart_request()
    if (launcher.restarts or (requested and not launcher.stop)) and code == 0:
        start_again(boot_generation())
    return code


def _take_restart_request() -> bool:
    """Whether a worker asked a restart in place (``--workers``, see the module), the request removed."""
    request = restart_request_path()
    if request is None:
        return False
    try:
        request.unlink()
    except OSError:  # none there (FileNotFoundError), or none this process may remove: no request
        return False
    return True


if __name__ == "__main__":  # pragma: no cover - the process entry point
    sys.exit(main())
