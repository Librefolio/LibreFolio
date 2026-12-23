"""The restart after ``./dev.py backup restore``: ask LibreFolio to restart, then follow the restore to its outcome.

The server restarts itself: the command leaves a request in ``.restore/`` and reads the answer there
(``backend/app/services/platform/instance_backup/restart_request.py``). Then it reads the state of the restore, which every
phase of the next start writes, until it is settled, five minutes at most. ``./dev.py backup pending`` never comes here: it
restarts nothing.

Exit codes: 0 the restore was applied, or it is confirmed and still to be applied; 1 it was rolled back, cancelled or
refused; 130 Ctrl+C, which undoes nothing.
"""

from __future__ import annotations

from pathlib import Path
from time import monotonic, sleep

#: How long the server has to answer: it looks for a request every two seconds.
ANSWER_SECONDS = 10.0
#: How long the command waits for the outcome (developer decision, 23/12/2026).
OUTCOME_SECONDS = 300.0
#: How long nothing serves the data directory before the command says that nobody started LibreFolio again: longer than a
#: supervisor's pause and the first seconds of a start on a slow machine.
UNSERVED_SECONDS = 90.0
#: The wait between two looks.
_LOOK_SECONDS = 0.5
#: How long the first start has, once the restore is kept, to record what it did with the owner's account.
_OWNER_SECONDS = 20.0

_BY_HAND = "restart it within 24 hours to apply the restore"


def _say(line: str) -> None:
    """A line out at once: where the server was started by hand in the container, its stop ends this command too."""
    print(line, flush=True)


def restart_and_follow(data_dir: Path, stage_id: str, serving: str) -> int:
    """Restart the server to apply the restore of ``stage_id``, confirmed just now, and say how it ended; the exit code.
    ``serving``: what ``apply.serving_now`` found; a start already at work applies the restore, and nothing is asked."""
    from backend.app.services.platform.instance_backup import restart_request  # noqa: PLC0415 — keep dev.py's start light

    try:
        code = None
        if serving != "starting" or _start_left_it(data_dir, stage_id):
            code = _ask_the_server(data_dir, stage_id)
        return _follow(data_dir, stage_id) if code is None else code
    except KeyboardInterrupt:
        if restart_request.withdraw(data_dir):  # not taken yet: a server must not restart once nobody waits
            _say(f"\nNothing restarts, and the restore stays confirmed: {_BY_HAND}, or drop it with ./dev.py backup pending --cancel")
            return 130
        _say("\nThe restore goes on without this command: ./dev.py backup pending says how it ended")
        return 130


def _start_left_it(data_dir: Path, stage_id: str) -> bool:
    """A start is at work: wait for it. Whether the restore still waits after it: it had looked for one before the
    confirmation, and the server must be asked as any other."""
    from backend.app.services.platform.instance_backup import apply  # noqa: PLC0415 — keep dev.py's start light

    _say("   … the server is starting now")
    until = monotonic() + OUTCOME_SECONDS
    while apply.serving_now(data_dir) == "starting" and monotonic() < until:
        sleep(_LOOK_SECONDS)
    try:
        state = apply.read_restore(data_dir)
    except apply.RestoreStateUnreadableError:  # _follow says it
        return False
    return state is not None and state.stage_id == stage_id and state.status == "pending" and state.waiting is None


def _ask_the_server(data_dir: Path, stage_id: str) -> int | None:
    """Ask the restart; ``None`` once the server restarts, the exit code when it does not."""
    from backend.app.services.platform.instance_backup import restart_request  # noqa: PLC0415 — keep dev.py's start light
    from backend.app.services.platform.instance_backup.paths import BackupPathError  # noqa: PLC0415

    try:
        request = restart_request.ask(data_dir, stage_id)
    except (OSError, BackupPathError) as exc:
        _say(f"⚠️  The server could not be asked to restart ({getattr(exc, 'strerror', None) or type(exc).__name__}): {_BY_HAND}")
        return 0
    answer = _answer(data_dir, request, ANSWER_SECONDS)
    if answer is None:
        if restart_request.withdraw(data_dir):
            _say(f"⚠️  The server did not answer: {_BY_HAND}")
            return 0
        answer = _answer(data_dir, request, ANSWER_SECONDS)  # it took the request at the last moment
    restart_request.forget_answer(data_dir)
    if answer is None:  # taken and dropped: out of its minute, or an answer that could not be written. Nothing restarts
        _say(f"⚠️  The server did not answer: {_BY_HAND}")
        return 0
    if answer.answer == "restarting":
        _say("   … waiting for the server to stop" + ("" if answer.in_place else ": whatever supervises it starts it again"))
        return None
    if answer.answer == "not_applicable":  # a start came first, or somebody cancelled it: the state says which
        return None
    return _refused(data_dir, answer.answer)


def _answer(data_dir: Path, request, seconds: float):
    from backend.app.services.platform.instance_backup import restart_request  # noqa: PLC0415

    until = monotonic() + seconds
    while (answer := restart_request.answer_to(data_dir, request)) is None and monotonic() < until:
        sleep(_LOOK_SECONDS)
    return answer


def _refused(data_dir: Path, why: str) -> int:
    """The server does not restart: say why. A restore it could never apply is dropped, so that another can be confirmed."""
    from backend.app.services.platform.instance_backup.apply import RestoreStateError, cancel_restore  # noqa: PLC0415
    from scripts.backup_cli import INSTANCE_BLOCKED_LINE  # noqa: PLC0415

    if why == "instance_blocked":
        _say(INSTANCE_BLOCKED_LINE)
        return 0
    dropped = "The restore was dropped"
    try:
        cancel_restore(data_dir=data_dir, drop_copy=True)
    except (OSError, RestoreStateError):
        dropped = "Drop the restore with ./dev.py backup pending --cancel"
    what = "does not see the checked copy" if why == "copy_missing" else "knows this data directory by another path"
    _say(f"❌ The server {what}: run this command where the server runs. Nothing restarted. {dropped} ({why})")
    return 1


class _Lasting:
    """Whether something holds without a break for some time, asked at each look."""

    def __init__(self, seconds: float) -> None:
        self._seconds = seconds
        self._since: float | None = None

    def holds(self, now_true: bool) -> bool:
        if not now_true:
            self._since = None
            return False
        self._since = monotonic() if self._since is None else self._since
        return monotonic() - self._since >= self._seconds


def _follow(data_dir: Path, stage_id: str) -> int:
    """Read the state of the restore until it is settled, or ``OUTCOME_SECONDS``."""
    from backend.app.services.platform.instance_backup import apply  # noqa: PLC0415

    until = monotonic() + OUTCOME_SECONDS
    unserved, outrun, owner = _Lasting(UNSERVED_SECONDS), _Lasting(UNSERVED_SECONDS), _Lasting(_OWNER_SECONDS)
    applying = False
    while monotonic() < until:
        try:
            state = apply.read_restore(data_dir)
        except apply.RestoreStateUnreadableError as exc:
            _say(f"❌ {exc} ({exc.code})")
            return 1
        if state is None or state.stage_id != stage_id:
            _say("⚠️  The restore was cancelled meanwhile: the data stays as it is")
            return 1
        if _is_settled(state, outrun, owner):
            return _settled(state)
        if state.status in ("applying", "applied") and not applying:
            applying = True
            _say("   … the server is starting again")
        # Asked at every look: a start at work holds the lock of the restore, and is never taken for a dead one.
        if state.status != "committed" and unserved.holds(apply.serving_now(data_dir) == "free"):
            return _nobody_started_it(state)
        sleep(_LOOK_SECONDS)
    _say("⚠️  Still being applied: ./dev.py backup pending says how it ended")
    return 0


def _is_settled(state, outrun: _Lasting, owner: _Lasting) -> bool:
    """Whether ``state`` is the outcome. Two states may still change, and count only once they last: a restore kept whose
    start has not recorded yet what it did with the owner's account; and ``server_running``, which a worker started again
    under its siblings writes, also before the restart asked here, which settles it."""
    if state.status == "committed":
        return owner.holds(True) or state.owner_user_id is None or state.owner_outcome is not None
    if state.waiting == "server_running":
        return outrun.holds(True)
    return state.status == "rolled_back" or state.waiting is not None


def _nobody_started_it(state) -> int:
    if state.status == "pending":
        _say("⚠️  The server stopped and nothing started it again: start it within 24 hours to apply the restore")
        return 0
    _say("❌ The start that applied the restore did not complete, and nothing started LibreFolio again: start it, and that start puts the data of before back")
    return 1


def _settled(state) -> int:
    """Say how the restore ended, or why the start left it waiting."""
    from scripts import backup_cli  # noqa: PLC0415 — it imports this module's callers

    if state.status == "committed":
        _say("✅ The restore was applied. Sign in with an administrator of the backup.")
        backup_cli._print_owner_outcome(state)
        return 0
    if state.status == "rolled_back":
        _say(f"⚠️  The restore was rolled back, the data is as it was before: {backup_cli.rollback_reason(state)}")
        return 1
    backup_cli._print_restore_state(state)
    return 0
