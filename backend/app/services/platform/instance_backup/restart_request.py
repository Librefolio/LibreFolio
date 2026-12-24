"""The restart the command line asks of the running server, for a restore.

``dev.py backup restore`` applies the restore at once, as **Restore and restart** does in the app. The command runs in a
process of its own, sometimes in another container, and only the server knows which process is its root
(``restart.server_pid``). So the command signals nothing: it leaves a request, ``.restore/restart-request.json``, and every
process of the server looks for one each ``CHECK_SECONDS``. The one that removes it has taken it: it leaves its answer in
``.restore/restart-answer.json``, then restarts the server as the app does (``restart.request_restart``).

- **Only for a restore of the command line** (``apply.restart_refusal``), or one of the app whose backups the command line
  let go (``backup pending --allow-removing-backups``). A restore confirmed by the hosting panel has its own restart: a request
  about it is refused. So is one about a restore that a start left waiting and nobody helped since, one whose checked copy
  this server does not see, and any on a blocked instance.
- **Never an old one.** A request is valid ``REQUEST_LIFETIME``: one left behind restarts nothing.
- **No new power.** Whoever writes in ``.restore/`` (0700, the server's user) can confirm a restore already.

The command's side is ``ask``, ``answer_to``, ``withdraw`` and ``forget_answer`` (``scripts/backup_restart.py``).
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError

from backend.app.config import get_data_dir
from backend.app.logging_config import get_logger
from backend.app.services.platform.instance_backup import apply, restart
from backend.app.services.platform.instance_backup.paths import BackupPathError, is_plain_dir, read_regular_file, restart_answer_file, restart_request_file, restore_dir
from backend.app.utils.runtime.durable_files import write_private_atomic

logger = get_logger(__name__)

#: How often a process of the server looks for a request.
CHECK_SECONDS = 2.0
#: How long a request is valid, either way of its time (two containers may read two clocks).
REQUEST_LIFETIME = timedelta(minutes=1)
#: Both files are a few hundred bytes: a larger one is not ours.
_MAX_BYTES = 4096
_HEX_ID = r"^[0-9a-f]{32}$"


class RestartRequest(BaseModel):
    """What ``.restore/restart-request.json`` holds: which restore, and an id its answer names."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    format: Literal[1] = 1
    id: str = Field(pattern=_HEX_ID)
    stage_id: str = Field(pattern=_HEX_ID)
    asked_at: AwareDatetime


class RestartAnswer(BaseModel):
    """What ``.restore/restart-answer.json`` holds: ``restarting``, or why the server does not restart. ``in_place``: it starts
    again by itself in the same process; otherwise it stops, and whatever supervises it starts it again."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    format: Literal[1] = 1
    id: str = Field(pattern=_HEX_ID)
    answer: Literal["restarting"] | apply.RestartRefusal
    in_place: bool = False


# =============================================================================
# The command's side
# =============================================================================


def ask(data_dir: Path, stage_id: str, *, now: datetime | None = None) -> RestartRequest:
    """Leave the server a request to restart for the restore of ``stage_id``. ``BackupPathError`` when ``.restore`` is a link or
    a file, an ``OSError`` when the request cannot be written."""
    if not is_plain_dir(restore_dir(data_dir)):
        raise BackupPathError(restore_dir(data_dir))
    request = RestartRequest(id=secrets.token_hex(16), stage_id=stage_id, asked_at=now or datetime.now(UTC))
    write_private_atomic(restart_request_file(data_dir), request.model_dump_json() + "\n")
    return request


def answer_to(data_dir: Path, request: RestartRequest) -> RestartAnswer | None:
    """The server's answer to ``request``; ``None`` while there is none."""
    try:
        answer = RestartAnswer.model_validate_json(read_regular_file(restart_answer_file(data_dir), limit=_MAX_BYTES))
    except (OSError, ValidationError):  # none yet, or the one of another request: asked again at the next look
        return None
    return answer if answer.id == request.id else None


def forget_answer(data_dir: Path) -> None:
    """Remove the answer once it was read. One that stays harms nobody: it names its own request."""
    with contextlib.suppress(OSError):
        restart_answer_file(data_dir).unlink()


def withdraw(data_dir: Path) -> bool:
    """Take the request back; whether the server had not taken it."""
    try:
        restart_request_file(data_dir).unlink()
    except FileNotFoundError:
        return False
    return True


# =============================================================================
# The server's side
# =============================================================================


def request_waiting(data_dir: Path) -> bool:
    """Whether a request waits to be taken: the machine is not suspended meanwhile (``idle_monitor.py``)."""
    return is_plain_dir(restore_dir(data_dir)) and os.path.lexists(restart_request_file(data_dir))


def attend(data_dir: Path, *, now: datetime | None = None) -> str | None:
    """Take the request left in ``data_dir``, answer it, and restart the server when it may; the answer, ``None`` when there
    was no request to answer. Of the processes of one server, the one that removes the file takes it."""
    if not request_waiting(data_dir):
        return None
    now = now or datetime.now(UTC)
    request = _take(data_dir)
    if request is None:
        return None
    if abs(now - request.asked_at) > REQUEST_LIFETIME:
        logger.warning("A request to restart for a restore is out of its time: nothing restarts", stage_id=request.stage_id)
        return None
    refusal = apply.restart_refusal(data_dir, request.stage_id, now=now)
    answer = RestartAnswer(id=request.id, answer=refusal or "restarting", in_place=refusal is None and restart.restarts_in_place())
    try:
        write_private_atomic(restart_answer_file(data_dir), answer.model_dump_json() + "\n")
    except OSError as exc:
        # The command says to restart by hand when nobody answers: a restart now would contradict it.
        logger.error("The answer to a request to restart could not be written: nothing restarts", stage_id=request.stage_id, exc_info=exc)
        return None
    if refusal is not None:
        logger.warning("The command line asked for a restart, refused", stage_id=request.stage_id, why=refusal)
        return refusal
    logger.warning("The command line asked for a restart to apply a restore", stage_id=request.stage_id)
    restart.request_restart()
    return answer.answer


def _take(data_dir: Path) -> RestartRequest | None:
    """The request, once this process removed its file; ``None`` when another one did, or when it is no request."""
    path = restart_request_file(data_dir)
    raw = b""
    with contextlib.suppress(OSError):  # a link, a folder, gone meanwhile: no request, and its removal says the rest
        raw = read_regular_file(path, limit=_MAX_BYTES)
    try:
        path.unlink()
    except FileNotFoundError:
        return None
    try:
        return RestartRequest.model_validate_json(raw)
    except ValidationError:
        logger.warning("What was left as a request to restart is not one: removed")
        return None


async def _watch(data_dir: Path, stop: asyncio.Event) -> None:
    said: str | None = None
    while not stop.is_set():
        try:
            await asyncio.to_thread(attend, data_dir)
            said = None
        except Exception as exc:  # noqa: BLE001 — isolation boundary: a look that fails never ends the watcher
            if type(exc).__name__ != said:  # once while it lasts, not every two seconds
                logger.warning("A request to restart could not be looked for", exc_info=exc)
            said = type(exc).__name__
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), CHECK_SECONDS)


_watching: tuple[asyncio.Event, asyncio.Task[None]] | None = None


def start_watching(data_dir: Path | None = None) -> None:
    """The startup step ``restart-requests``: look for a request until the shutdown. Returns ``None``: a startup step must not
    hand back a task that never ends (``lifecycle.run_startup_steps``)."""
    global _watching
    stop = asyncio.Event()
    _watching = (stop, asyncio.create_task(_watch(data_dir or get_data_dir(), stop), name="restart-requests"))


def stop_watching() -> asyncio.Task[None] | None:
    """The shutdown step: the watcher asked to stop; its task, for the runner to await."""
    global _watching
    if _watching is None:
        return None
    (stop, task), _watching = _watching, None
    stop.set()
    return task
