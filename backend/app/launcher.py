"""The launcher of the server: ``python -m backend.app.launcher <uvicorn's arguments>`` (CLD-3c).

It runs uvicorn in its own process, and can start it again in place: a restore asks for it (``restart.request_restart``)
so that the machine keeps running and the work folder, where the restored copy waits, survives. On a hosting provider
that rebuilds the machine's disk at every restart, a restart of the machine would lose it.

- **SIGUSR1**: a restart in place. The launcher calls uvicorn's own SIGTERM handler, so uvicorn shuts down as it does
  for any stop
  (its shutdown budget included); once uvicorn returned, the launcher replaces itself with a new copy of itself
  (``os.execve``): the same pid (PID 1 stays PID 1 in a container), the same temporary folder, a new process image, as
  at a real start. ``LIBREFOLIO_BOOT_GENERATION`` grows by one, so the restore tells this start from the one before.
- **SIGTERM, SIGINT** (Docker's and Fly's stop): uvicorn shuts down, and the launcher exits with the code of a
  process this signal ended (143, 130). A stop that arrives during the shutdown of a restart wins: the launcher exits.
  With ``--workers``, uvicorn's supervisor keeps the stop signals for itself: a stop during a restart's shutdown then
  starts the server again, and the supervisor of the container stops it once more.
- A start that fails (uvicorn's ``SystemExit`` with a code that is not 0) is never started again: the launcher exits
  with that code, and whatever supervises the server decides.

uvicorn restores the signal handlers it found once it served, then raises again each signal it caught, so the
launcher's handlers are installed before uvicorn runs, and see those signals. ``LIBREFOLIO_LAUNCHER_PID`` tells the
server, and its workers, which process to ask.
"""

from __future__ import annotations

import logging
import os
import signal
import sys
from collections.abc import Callable, Sequence
from types import FrameType

from backend.app.config.platform import BOOT_GENERATION_VARIABLE, LAUNCHER_PID_VARIABLE, boot_generation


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


def _start_again(generation: int) -> None:
    """Replace this process with a new launcher of the same command line, its generation one higher."""
    sys.stdout.flush()
    sys.stderr.flush()
    logging.shutdown()
    environment = {**os.environ, BOOT_GENERATION_VARIABLE: str(generation + 1)}
    os.execve(sys.executable, list(sys.orig_argv), environment)


def main(arguments: Sequence[str] | None = None, *, run: Callable[[Sequence[str]], int] = _run_uvicorn, start_again: Callable[[int], None] = _start_again) -> int:
    """Run the server, start it again in place after a SIGUSR1, exit after a SIGTERM or a SIGINT; the exit code."""
    arguments = sys.argv[1:] if arguments is None else arguments
    if not hasattr(signal, "SIGUSR1"):
        # No SIGUSR1 (Windows): no restart in place. The server runs as it would without the launcher, which it does not
        # name as its root process, so a restore's restart stops it and whatever supervises it starts it again.
        return run(arguments)
    os.environ[LAUNCHER_PID_VARIABLE] = str(os.getpid())
    launcher = _Launcher()
    launcher.install()
    code = run(arguments)
    if launcher.restarts and code == 0:
        start_again(boot_generation())
    return code


if __name__ == "__main__":  # pragma: no cover - the process entry point
    sys.exit(main())
