"""Starting the server again so that a confirmed restore is applied (lot B3; in place since CLD-3c).

A restore is applied at a start, never while the server serves (``apply.py``). ``POST /backup/restore/restart``, or the
request ``dev.py backup restore`` leaves (``restart_request.py``), asks the server to stop: SIGTERM to its root process — uvicorn's master when it runs workers (it stops them), otherwise the
server's own process — and the shutdown budget of workstream Z does the rest (``shutdown_budget.py``). What starts it
again is outside LibreFolio: Docker with ``restart: unless-stopped`` (both compose files), systemd with
``Restart=always``, a hosting provider. Without one, the server stays stopped until someone starts it, and the restore is
applied then.

Under the launcher (``python -m backend.app.launcher``, the image's command, CLD-3c), the root process is the launcher
itself: it gets SIGUSR1 and starts the server again in the same process, so the machine never stops and the work folder,
where the restored copy waits, survives. With ``--workers`` uvicorn's supervisor runs in the launcher's process and takes
SIGUSR1 for itself, dropping it: a worker then leaves a restart request for the launcher (``restart_request_path``) and
asks the supervisor to stop (SIGTERM); the launcher, once uvicorn returned, finds the request and starts again in place.
"""

from __future__ import annotations

import multiprocessing
import os
import signal
from collections.abc import Callable
from pathlib import Path

from backend.app.config.platform import launcher_pid, restart_request_path
from backend.app.logging_config import get_logger

logger = get_logger(__name__)

#: How the signal is sent, looked up at each call: the tests replace it, and never stop a real server.
send_signal: Callable[[int, int], None] = os.kill


def server_pid() -> int:
    """The server's root process: the parent that started this one through ``multiprocessing`` (uvicorn's master with
    ``--workers N``, or its reloader) while it is alive, otherwise this process. A worker whose master died is its own
    server: the pid its master had may since belong to another process."""
    parent = multiprocessing.parent_process()
    if parent is not None and parent.pid is not None and parent.is_alive():
        return parent.pid
    return os.getpid()


def restarts_in_place() -> bool:
    """Whether ``request_restart`` starts the server again in the same process (under the launcher); otherwise it stops it, and
    whatever supervises it starts it again."""
    return hasattr(signal, "SIGUSR1") and launcher_pid() == server_pid()


def _create_request(request: Path) -> None:
    """Create the empty request file, readable by its owner only, never through a link; one there already is the same
    request."""
    try:
        os.close(os.open(request, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600))
    except FileExistsError:
        return


def request_restart(*, pid: int | None = None) -> int:
    """Ask the server's root process (or ``pid``) to start again, and return the pid asked. Under the launcher
    (``backend/app/launcher.py``, CLD-3c), whose pid is the root process: SIGUSR1, a restart in place. Otherwise SIGTERM,
    and whatever supervises the server starts it again. Never SIGUSR1 to a process that is not the launcher: it would
    end without its shutdown."""
    target = server_pid() if pid is None else pid
    if hasattr(signal, "SIGUSR1") and launcher_pid() == target:
        logger.warning("Starting the server again in place to apply a restore", pid=target)
        request = restart_request_path()
        if target == os.getpid() or request is None:
            send_signal(target, signal.SIGUSR1)
            return target
        # A worker of uvicorn's supervisor, which runs in the launcher's process and drops SIGUSR1: the request, then
        # the stop the supervisor obeys; the launcher reads the request once uvicorn returned.
        _create_request(request)
        try:
            send_signal(target, signal.SIGTERM)
        except BaseException:
            request.unlink(missing_ok=True)  # never left behind: the next ordinary stop would start the server again
            raise
        return target
    logger.warning("Stopping the server to apply a restore: whatever supervises it starts it again", pid=target)
    send_signal(target, signal.SIGTERM)
    return target
