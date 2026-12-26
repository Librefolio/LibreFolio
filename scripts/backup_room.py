"""What ``./dev.py backup`` says and asks about the kept backups a restore may delete to make room for its safety backup.

- ``restore``: the list, then the word ``delete`` typed at the terminal; a script answers with ``--allow-removing-backups``.
  Without that permission nothing is confirmed (``permission``).
- ``pending``: which of the cases a restore waiting for room is in, and what to do (``print_waiting``).
- ``pending --allow-removing-backups``: the permission for a restore that waits, then the restart, as the app's button does
  (``allow``). Never for a restore of a hosting panel.

The room is weighed in ``backend/app/services/platform/instance_backup/restore_room.py``; here are the words.
"""

from __future__ import annotations

import math
import sys
from collections.abc import Sequence
from pathlib import Path

ALLOW_COMMAND = "./dev.py backup pending --allow-removing-backups"
_MB = 1024 * 1024


def _to_free(size: int) -> str:
    """An amount to free, rounded up: freeing what the line says is always enough."""
    tenths = max(1, math.ceil(size * 10 / _MB))
    return f"{tenths / 10:.1f} MB" if tenths < 10_240 else f"{math.ceil(tenths / 1024) / 10:.1f} GB"


def _kept(data_dir: Path, job_ids: Sequence[str]) -> list:
    """The kept backups of ``job_ids``, the newest first; one gone meanwhile is left out."""
    from backend.app.services.platform.instance_backup.retention import list_kept  # noqa: PLC0415 — keep dev.py's start light

    return [item for item in list_kept(data_dir) if item.job.job_id in job_ids]


def _these(items: Sequence) -> str:
    return "this backup" if len(items) == 1 else f"these {len(items)} backups"


def _total(items: Sequence) -> str:
    from scripts.backup_cli import _human  # noqa: PLC0415 — it imports this module's functions

    return _human(sum(item.size for item in items))


def _order(items: Sequence) -> str:
    """The order in which the start deletes ``items`` (``restore_room._in_order``)."""
    from backend.app.services.platform.instance_backup.last_backup import DAMAGED  # noqa: PLC0415 — keep dev.py's start light

    return "those with a damaged database first, then the oldest" if any(DAMAGED in item.job.warnings for item in items) else "the oldest first"


def _print_list(data_dir: Path, items: Sequence, *, title: str = "In") -> None:
    """Every backup of the list, whole: the person is asked to approve it."""
    from datetime import UTC  # noqa: PLC0415

    from backend.app.services.platform.instance_backup.paths import backups_dir  # noqa: PLC0415
    from scripts.backup_cli import _human, _safe  # noqa: PLC0415

    sizes = [_human(item.size) for item in items]
    width = max(map(len, sizes))
    print(f"\n   {title} {backups_dir(data_dir)}:")
    for item, size in zip(items, sizes, strict=True):
        print(f"     • {item.job.created_at.astimezone(UTC):%Y-%m-%d %H:%M} UTC   {size:>{width}}   {_safe(item.folder.name)}")
    print()


# =============================================================================
# restore
# =============================================================================


#: When ``--yes`` confirms without the permission to delete (``room_missing`` of the report): the room only may lack, and the
#: restore waits if it does.
WITHOUT_PERMISSION: frozenset[str] = frozenset({"possible"})


def permission_missing(report, allowed: bool) -> bool:
    """Whether a script's restore cannot be confirmed: its safety backup surely needs the room of kept backups, and nobody
    allowed deleting them. The terminal asks in either case."""
    return bool(report.backups_to_allow) and not allowed and report.room_missing not in WITHOUT_PERMISSION


def permission(args, report, data_dir: Path) -> list[str] | None:
    """The backups the restore of ``report`` may delete, only those somebody allowed; ``None`` when it cannot go on to its
    confirmation. Asked for at the terminal when it is missing, refused in a script. The caller removes the checked copy."""
    if not report.backups_to_allow:
        return []
    items = _kept(data_dir, report.backups_to_allow)
    if args.allow_removing_backups:
        if items:
            count = "1 backup" if len(items) == 1 else f"{len(items)} backups"
            print(f"\n⚠️  {count} kept on this server may be deleted, as allowed\n   {_order(items).capitalize()}, and only as many as needed.\n")
        return list(report.backups_to_allow)
    if args.yes and not permission_missing(report, False):
        print("\n⚠️  There may be too little room for the safety backup")
        print("   --yes alone does not allow deleting backups. If the room is too little, the restore waits.")
        print(f"   With --allow-removing-backups it could use the room of {_these(items)} ({_total(items)}).\n")
        return []
    if args.yes:
        print(f"\n❌ Nothing restored: the safety backup needs the room of {_these(items)} ({_total(items)})")
        print("   --yes alone does not allow deleting them. No backup was deleted, and the checked copy was removed.")
        if items:
            _print_list(data_dir, items)
        print("👉 Copy the ones you need elsewhere, then run the same command with this option added:")
        print("      --allow-removing-backups")
        return None
    if not sys.stdin.isatty():
        return []  # the confirmation refuses: there is no terminal to ask on
    return list(report.backups_to_allow) if _asked(data_dir, items) else None


def _asked(data_dir: Path, items: Sequence) -> bool:
    print(f"\n⚠️  {_these(items).capitalize()} may be deleted ({_total(items)})")
    print("   Before it restores, LibreFolio makes a safety backup of the data of now: it may need their room.")
    if items:
        _print_list(data_dir, items)
    print("👉 Do you need any of them? Copy them elsewhere before you answer.\n")
    try:
        answer = input('   Type "delete" to allow it, or press Enter to stop here: ')
    except EOFError:
        answer = ""
    if answer.strip() == "delete":
        return True
    print("\nℹ️  Nothing restored, and no backup deleted")
    print("   The restore was not confirmed: its checked copy was removed.")
    return False


# =============================================================================
# pending
# =============================================================================


def for_machines(data_dir: Path, state) -> dict | None:
    """The field ``space`` of ``backup pending --json``: what a restore waiting for room needs, counted now; ``None`` when it
    waits for something else, or when a measure is missing."""
    from backend.app.services.platform.instance_backup.restore_room import waiting_room  # noqa: PLC0415 — keep dev.py's start light

    if state is None or state.status != "pending" or state.waiting != "no_space":
        return None
    room = waiting_room(data_dir, state)
    return None if room is None else {"remedy": room.remedy, "missing_bytes": room.missing_bytes, "backups": len(room.backups)}


def print_waiting(data_dir: Path, state) -> bool:
    """Say what a restore that waits for room needs now; ``False``, nothing said, when it cannot be told."""
    from backend.app.services.platform.instance_backup.restore_room import waiting_room  # noqa: PLC0415 — keep dev.py's start light

    room = waiting_room(data_dir, state)
    if room is None:
        return False
    items = _kept(data_dir, room.backups)
    print()
    if room.remedy == "allow_removing_backups":
        print(f"⚠️  No room for the safety backup, unless {_these(items)} {'is' if len(items) == 1 else 'are'} deleted (no_space)")
        _print_list(data_dir, items)
        print("👉 Copy the ones you need elsewhere, then allow it: LibreFolio restarts at once, for everybody")
        print(f"      {ALLOW_COMMAND}")
        print(f"   Or free {_to_free(room.missing_bytes)} some other way, then restart LibreFolio.")
    elif room.remedy == "free_space":
        _print_short(room.missing_bytes, given=state.allow_removing_backups is not None)
    elif items:
        print(f"⚠️  The next start may delete {_these(items)}, as allowed (no_space)")
        print(f"   {_order(items).capitalize()}, and only as many as the safety backup needs.")
        _print_list(data_dir, items)
        print("👉 Restart LibreFolio to apply the restore.")
    else:
        print("ℹ️  There is room for the safety backup now; at the last start there was not (no_space)")
        print("\n👉 Restart LibreFolio to apply the restore.")
    return True


def _print_short(missing: int, *, given: bool) -> None:
    if given:
        print(f"⚠️  The backups you allowed are no longer enough: {_to_free(missing)} are missing (no_space)")
        print("   If LibreFolio restarts now, the restore cancels itself.")
    else:
        print(f"⚠️  No room for the safety backup: {_to_free(missing)} are missing (no_space)")
    print(f"\n👉 Free at least {_to_free(missing)} on the data disk, then restart LibreFolio.")


def print_cancelled_itself(data_dir: Path, state, *, last: bool) -> None:
    """A restore the start rolled back because the backups it might delete were not enough. ``last``: said later, of the last
    restore, with its dates."""
    from scripts.backup_cli import _safe, _when  # noqa: PLC0415 — it imports this module's functions

    gone = state.removed_backups
    kept = "and no backup was deleted " if gone == 0 and not state.stuck_backups else ""
    print(f"⚠️  The {'last ' if last else ''}restore cancelled itself: the data is as it was{',' if kept else ''} {kept}({state.reason})")
    if last:
        print(f"   On {_when(state.finished_at)}; backup made by LibreFolio {_safe(state.backup_app_version)} on {_when(state.backup_created_at)}.")
    if state.stuck_backups:
        _print_stuck(data_dir, state)
        return
    if gone:
        print(f"   {gone} of the backups you allowed {'was' if gone == 1 else 'were'} deleted before the room proved too little.")
    if state.missing_bytes is None:
        print("   Even without the backups you allowed, the safety backup did not fit.")
        print("\n👉 Free some space on the data disk, then restore the archive again.")
        return
    print(f"   Even without the backups you allowed, the safety backup needed {_to_free(state.missing_bytes)} more.")
    print(f"\n👉 Free at least {_to_free(state.missing_bytes)} on the data disk, then restore the archive again.")


def _print_stuck(data_dir: Path, state) -> None:
    """Some of the backups the restore might delete could not be: which, and what to do."""
    lacked = "" if state.missing_bytes is None else f", so the safety backup lacked {_to_free(state.missing_bytes)}"
    print(f"   {len(state.stuck_backups)} of the backups you allowed could not be deleted{lacked}")
    if state.removed_backups:
        print(f"   {state.removed_backups} other {'backup you allowed was' if state.removed_backups == 1 else 'backups you allowed were'} deleted")
    items = _kept(data_dir, state.stuck_backups)
    if items:
        _print_list(data_dir, items, title="Not deleted, in")
    else:
        print()
    free = "free some space on the data disk" if state.missing_bytes is None else f"free at least {_to_free(state.missing_bytes)} on the data disk"
    print('👉 Read why in the log of that start: "A kept backup could not be removed"')
    print(f"   Delete {'that backup' if len(items) == 1 else 'those backups'} yourself, or {free}" if items else f"   {free[0].upper()}{free[1:]}")
    print("   Then restore the archive again")


# =============================================================================
# pending --allow-removing-backups
# =============================================================================


def allow(data_dir: Path) -> int:
    """Let the restore that waits delete the kept backups it needs, as listed now, and restart LibreFolio to apply it. No
    question: the option is the answer. 0 saved, already given or not needed, 1 refused with nothing saved; once LibreFolio
    restarts, the exit code of ``restore`` (``backup_restart``)."""
    from backend.app.services.platform.instance_backup import apply, restore_room  # noqa: PLC0415 — keep dev.py's start light
    from backend.app.services.platform.instance_backup.paths import BackupPathError  # noqa: PLC0415

    try:
        state = apply.read_restore(data_dir)
        refusal = _why_not(state)
        if refusal is not None:
            print(f"❌ {refusal}")
            return 1
        room = restore_room.waiting_room(data_dir, state, estimate=True)
        if room is None:
            print("❌ Nothing allowed: the room the restore needs cannot be measured. The server log has the cause")
            return 1
        if room.remedy == "free_space":
            print(f"❌ Not enough, even without the backups: {_to_free(room.missing_bytes)} are missing (no_space)")
            print(f"\n👉 Free at least {_to_free(room.missing_bytes)} on the data disk, then restart LibreFolio.")
            return 1
        if not room.backups:
            print("ℹ️  Nothing to allow: the safety backup fits without deleting these backups")
            print("\n👉 Restart LibreFolio to apply the restore.")
            return 0
        items = _kept(data_dir, room.backups)
        if room.remedy == "allow_removing_backups":
            state = apply.allow_removing_backups(room.backups, data_dir=data_dir)
            print(f"✅ Allowed: the next start may delete {_these(items)}")
        else:
            print(f"ℹ️  Already allowed: the next start may delete {_these(items)}")
    except apply.RestoreStateError as exc:
        print(f"❌ {exc} ({exc.code})")
        return 1
    except (OSError, BackupPathError) as exc:
        print(f"❌ Nothing allowed: the restore could not be changed ({getattr(exc, 'strerror', None) or type(exc).__name__})")
        return 1
    print(f"   {_order(items).capitalize()}, and only as many as the safety backup needs.")
    _print_list(data_dir, items)
    return _restart(data_dir, state.stage_id)


def _why_not(state) -> str | None:
    if state is None or state.status != "pending":
        return "No restore waits for the next start (restore_not_pending)"
    if state.confirmed_via == "panel":
        return "Nothing allowed: a restore confirmed by the hosting panel deletes no backup (backups_not_removable)"
    if state.waiting == "other_data_directory":
        return "Nothing allowed: the restore was confirmed for another data directory (other_data_directory)"
    return None


def _restart(data_dir: Path, stage_id: str) -> int:
    from backend.app.services.platform.instance_backup.apply import serving_now  # noqa: PLC0415 — keep dev.py's start light
    from scripts import backup_cli, backup_restart  # noqa: PLC0415

    serving = serving_now(data_dir)  # asked once: what follows must not find another answer
    if backup_cli._instance_blocked():
        print(backup_cli.INSTANCE_BLOCKED_LINE)
        return 0
    if serving == "free":
        print("👉 LibreFolio is not running: start it to apply the restore, within 24 hours of its confirmation.")
        return 0
    print("⏳ LibreFolio restarts now to apply the restore, and every session ends")
    return backup_restart.restart_and_follow(data_dir, stage_id, serving, waited=True)
