"""The restart after ``./dev.py backup restore`` and ``./dev.py backup pending --allow-removing-backups``: ask LibreFolio to restart, then follow the restore to its outcome.

The server restarts itself: the command leaves a request in ``.restore/`` and reads the answer there
(``backend/app/services/platform/instance_backup/restart_request.py``). Then it reads the state of the restore, which every
phase of the next start writes, until it is settled, five minutes at most from the first look. Every other form of
``./dev.py backup pending`` never comes here: it restarts nothing.

Exit codes: 0 the restore was applied, or the instance is blocked and the restore waits for the unblock; 1 it was rolled
back, cancelled or refused; ``EXIT_NOT_APPLIED_YET`` it is confirmed and not applied yet; 130 Ctrl+C, which undoes nothing.
"""

from __future__ import annotations

from pathlib import Path
from time import monotonic, sleep

#: The restore is confirmed, LibreFolio was to restart for it, and it is not applied yet: the start left it waiting, nobody
#: started the server again, the server did not answer, or the time ran out (developer decision, 24/12/2026). Its own code:
#: 1 is a restore that failed, 2 to 5 are taken by ``backup pending``.
EXIT_NOT_APPLIED_YET = 6
#: How long the server has to answer: it looks for a request every two seconds.
ANSWER_SECONDS = 10.0
#: How long the command waits for the outcome, all its waits together (developer decision, 23/12/2026).
OUTCOME_SECONDS = 300.0
#: How long nothing serves the data directory before the command says that nobody started LibreFolio again: longer than a
#: supervisor's pause and the first seconds of a start on a slow machine.
UNSERVED_SECONDS = 90.0
#: The wait between two looks.
_LOOK_SECONDS = 0.5
#: How long the first start has, once the restore is kept, to record what it did with the owner's account.
_OWNER_SECONDS = 20.0

_TO_SEE = "👉 To see how it ended:\n      ./dev.py backup pending"


def _say(line: str) -> None:
    """A line out at once: where the server was started by hand in the container, its stop ends this command too."""
    print(line, flush=True)


def _not_restarted(what: str) -> int:
    """The server does not restart by itself, and the restore stays confirmed: said, with what to do; the exit code."""
    _say(f"⚠️  {what}\n   The restore stays confirmed.\n\n👉 Restart LibreFolio within 24 hours to apply the restore")
    return EXIT_NOT_APPLIED_YET


def _mark(data_dir: Path) -> tuple[int, int] | None:
    """What tells one writing of the restore's state from the next."""
    from backend.app.services.platform.instance_backup.paths import restore_state_path  # noqa: PLC0415 — keep dev.py's start light

    try:
        found = restore_state_path(data_dir).lstat()
    except OSError:
        return None
    return found.st_ino, found.st_mtime_ns


def restart_and_follow(data_dir: Path, stage_id: str, serving: str, *, waited: bool = False) -> int:
    """Restart the server to apply the restore of ``stage_id``, and say how it ended; the exit code. ``serving``: what
    ``apply.serving_now`` found; a start already at work applies the restore, and nothing is asked. ``waited``: an earlier
    start left it waiting; its reason, still in the state, is no outcome of this restart until a start writes the state again."""
    from backend.app.services.platform.instance_backup import restart_request  # noqa: PLC0415 — keep dev.py's start light

    until = monotonic() + OUTCOME_SECONDS
    old = _mark(data_dir) if waited else None
    try:
        code = None
        if serving != "starting" or _start_left_it(data_dir, stage_id, until, old):
            code = _ask_the_server(data_dir, stage_id)
        return _follow(data_dir, stage_id, until, old) if code is None else code
    except KeyboardInterrupt:
        if restart_request.withdraw(data_dir):  # not taken yet: a server must not restart once nobody waits
            _say("\n⚠️  Nothing restarts, and the restore stays confirmed")
            _say("\n👉 Restart LibreFolio within 24 hours to apply the restore, or drop it:\n      ./dev.py backup pending --cancel")
            return 130
        _say(f"\n⏳ The restore goes on without this command\n\n{_TO_SEE}")
        return 130


def _start_left_it(data_dir: Path, stage_id: str, until: float, old: tuple[int, int] | None) -> bool:
    """A start is at work: wait for it. Whether the restore still waits after it: it had looked for one before the
    confirmation, and the server must be asked as any other."""
    from backend.app.services.platform.instance_backup import apply  # noqa: PLC0415 — keep dev.py's start light

    _say("   … the server is starting now")
    while apply.serving_now(data_dir) == "starting":
        if monotonic() >= until:  # _follow says it
            return False
        sleep(_LOOK_SECONDS)
    try:
        state = apply.read_restore(data_dir)
    except apply.RestoreStateUnreadableError:  # _follow says it
        return False
    return state is not None and state.stage_id == stage_id and state.status == "pending" and (state.waiting is None or _mark(data_dir) == old)


def _ask_the_server(data_dir: Path, stage_id: str) -> int | None:
    """Ask the restart; ``None`` once the server restarts, the exit code when it does not."""
    from backend.app.services.platform.instance_backup import restart_request  # noqa: PLC0415 — keep dev.py's start light
    from backend.app.services.platform.instance_backup.paths import BackupPathError  # noqa: PLC0415

    try:
        request = restart_request.ask(data_dir, stage_id)
    except (OSError, BackupPathError) as exc:
        return _not_restarted(f"The server could not be asked to restart: {getattr(exc, 'strerror', None) or type(exc).__name__}")
    answer = _answer(data_dir, request, ANSWER_SECONDS)
    if answer is None:
        if restart_request.withdraw(data_dir):
            return _not_restarted("The server did not answer")
        answer = _answer(data_dir, request, ANSWER_SECONDS)  # it took the request at the last moment
    restart_request.forget_answer(data_dir)
    if answer is None:  # taken and dropped: out of its minute, or an answer that could not be written. Nothing restarts
        return _not_restarted("The server did not answer")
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
    done = "   The restore was dropped.\n\n👉 Run this command again where the server runs"
    try:
        cancel_restore(data_dir=data_dir, drop_copy=True)
    except (OSError, RestoreStateError):
        done = "\n👉 Drop the restore:\n      ./dev.py backup pending --cancel\n   Then run this command again where the server runs"
    what = "does not see the checked copy" if why == "copy_missing" else "knows this data directory by another path"
    _say(f"❌ Nothing restarted: the server {what} ({why})\n{done}")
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


def _follow(data_dir: Path, stage_id: str, until: float, old: tuple[int, int] | None) -> int:
    """Read the state of the restore until it is settled, or ``until``. ``old``: the state as an earlier start left it."""
    from backend.app.services.platform.instance_backup import apply  # noqa: PLC0415

    unserved, outrun, owner = _Lasting(UNSERVED_SECONDS), _Lasting(UNSERVED_SECONDS), _Lasting(_OWNER_SECONDS)
    applying = False
    while True:
        written = _mark(data_dir)  # before the state is read: one written in between is read again
        try:
            state = apply.read_restore(data_dir)
        except apply.RestoreStateUnreadableError as exc:
            _say(f"❌ {exc} ({exc.code})")
            return 1
        state = state.latest if state is not None else None  # undone, it may have given back the restore it was confirmed over
        if state is None or state.stage_id != stage_id:
            _say("⚠️  The restore was cancelled meanwhile: the data stays as it is")
            return 1
        if (old is None or written != old) and _is_settled(state, outrun, owner):
            return _settled(data_dir, state)
        if state.status in ("applying", "applied") and not applying:
            applying = True
            _say("   … the server is starting again")
        # Asked at every look: a start at work holds the lock of the restore, and is never taken for a dead one.
        if state.status != "committed" and unserved.holds(apply.serving_now(data_dir) == "free"):
            return _nobody_started_it(state)
        if monotonic() >= until:
            break
        sleep(_LOOK_SECONDS)
    _say(f"⏳ {'Not applied yet' if state.status == 'pending' else 'Still being applied'}: this command stops waiting\n\n{_TO_SEE}")
    return EXIT_NOT_APPLIED_YET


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
        _say("⚠️  The server stopped and nothing started it again\n   The restore stays confirmed.\n\n👉 Start LibreFolio within 24 hours to apply the restore")
        return EXIT_NOT_APPLIED_YET
    _say("❌ The start that applied the restore did not complete, and nothing started LibreFolio again")
    _say("\n👉 Start LibreFolio: that start puts the data of before back")
    return 1


def _settled(data_dir: Path, state) -> int:
    """Say how the restore ended, or why the start left it waiting."""
    from scripts import backup_cli, backup_room  # noqa: PLC0415 — they import this module

    if state.status == "committed":
        _say("✅ The restore was applied\n   Sign in with an administrator of the backup.")
        backup_cli._print_owner_outcome(state, data_dir)
        return 0
    if state.status == "rolled_back":
        if state.reason == "allowed_backups_not_enough":
            backup_room.print_cancelled_itself(data_dir, state, last=False)
            return 1
        _say(f"⚠️  The restore was rolled back, the data is as it was before ({state.reason})\n   Why: {backup_cli.rollback_words(state)}.")
        return 1
    backup_cli._print_restore_state(data_dir, state)
    return 0 if state.waiting == "instance_blocked" else EXIT_NOT_APPLIED_YET
