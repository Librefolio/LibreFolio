"""What the copy a check opened can tell before a restore (release 1.3, lot C9-8 and C9-10).

A check leaves the archive's data opened in ``.restore/stage/<stage id>/data``: a data directory as the restore would put
it in place. Two things an administrator may ask of it before confirming:

- ``verify_admin_password``: whether a password is the one an administrator of the backup signs in with after the
  restore, and why nobody will sign in with it: the account has none, or passwords will be off. The hash is read from the
  copy's database and compared with bcrypt, never logged, kept or sent back.
- ``account_hash``: the same hash for the confirmation of a restore, of an account chosen by its id whatever its role.
- ``admin_avatar``: the avatar picture of an administrator of the backup, read from the copy's uploaded files.
- ``admin_avatar_addresses``: the avatars of the backup's administrators set by an address on another site (A10).
  Nothing is fetched here: the report's JSON signs them, and the instance gets a picture only when the page asks for it,
  through the guard of ``services/icons`` (PV-I3).

All read the copy only, never the live data, and never through a link. The database is opened read-only and immutable:
nothing is written beside it. A copy that is gone (dropped, expired, or given back because of the space limit) is
``StageCopyGoneError``.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from backend.app.logging_config import get_logger
from backend.app.schemas.settings import GLOBAL_SETTINGS_DEFAULTS, SETTINGS_REGISTRY
from backend.app.services.accounts import password_login
from backend.app.services.accounts.auth_service import has_password, verify_password_or_dummy
from backend.app.services.platform.instance_backup.paths import DATABASE_ENTRY, is_job_id, is_plain_dir, stage_data_dir

logger = get_logger(__name__)

#: A file id of the uploads (a UUID), as the avatar URL of an account names it: ``/api/v1/uploads/file/<id>``.
_UPLOAD_URL = re.compile(r"^/api/v1/uploads/(?:file/)?([0-9a-fA-F-]{8,64})(?:[/?].*)?$")
_EXTENSION = re.compile(r"^\.[A-Za-z0-9]{1,8}$")
#: An avatar set by address (A10): a web address on another site, given as the copy holds it, never fetched here.
_ADDRESS = re.compile(r"^https?://[^\s\"'<>\\]+$", re.IGNORECASE)


class StageCopyGoneError(Exception):
    """The check has no opened copy any more."""


class StageAdminNotFoundError(Exception):
    """The backup has no active administrator with this username."""


@dataclass(frozen=True)
class PasswordCheck:
    """Whether a password is an administrator's, and the ``reason`` why it will not let them in after the restore."""

    matches: bool
    reason: Literal["no_password", "password_login_off"] | None = None


def _copy(data_dir: Path, stage_id: str) -> Path:
    if not is_job_id(stage_id):
        raise StageCopyGoneError("No check has this id")
    root = stage_data_dir(data_dir, stage_id)
    if not is_plain_dir(root) or not (root / DATABASE_ENTRY).is_file() or (root / DATABASE_ENTRY).is_symlink():
        raise StageCopyGoneError("The opened copy of this check is gone")
    return root


def _admin_row(root: Path, username: str) -> tuple[str, str | None]:
    """``(hashed_password, avatar_url)`` of the active administrator ``username`` of the copy."""
    database = (root / DATABASE_ENTRY).resolve()
    with closing(sqlite3.connect(f"{database.as_uri()}?immutable=1", uri=True)) as conn:
        # The avatar is a setting of the account (``user_settings``), which an account may not have yet.
        row = conn.execute(
            "SELECT u.hashed_password, s.avatar_url FROM users AS u LEFT JOIN user_settings AS s ON s.user_id = u.id WHERE u.username = ? AND u.is_superuser = 1 AND u.is_active = 1",
            (username,),
        ).fetchone()
    if row is None:
        raise StageAdminNotFoundError("The backup has no active administrator with this username")
    return str(row[0]), (str(row[1]) if row[1] is not None else None)


def _saved_password_login(root: Path) -> str:
    """The ``password_login`` setting of the copy, its default where no administrator saved one."""
    key = SETTINGS_REGISTRY.global_.PASSWORD_LOGIN.key
    with closing(sqlite3.connect(f"{(root / DATABASE_ENTRY).resolve().as_uri()}?immutable=1", uri=True)) as conn:
        row = conn.execute("SELECT value FROM global_settings WHERE key = ?", (key,)).fetchone()
    return str(row[0]) if row is not None else str(GLOBAL_SETTINGS_DEFAULTS[key]["value"])


def account_hash(data_dir: Path, stage_id: str, user_id: int) -> str | None:
    """What the account ``user_id`` of the copy holds as its password's hash; ``None`` when the copy has no such account.
    ``StageCopyGoneError``."""
    database = (_copy(data_dir, stage_id) / DATABASE_ENTRY).resolve()
    with closing(sqlite3.connect(f"{database.as_uri()}?immutable=1", uri=True)) as conn:
        row = conn.execute("SELECT hashed_password FROM users WHERE id = ?", (user_id,)).fetchone()
    return str(row[0]) if row is not None else None


def verify_admin_password(data_dir: Path, stage_id: str, username: str, password: str, *, counted: Callable[[Callable[[], bool]], bool] | None = None) -> PasswordCheck:
    """Whether ``password`` is the one the administrator ``username`` of the backup signs in with after the restore.
    ``counted`` runs the comparison under a limit on guessing (``login_throttle``), whose refusal goes out as it is.

    ``no_password``: the account signs in only from a provider. ``password_login_off``: it is the right one, but this
    instance's variable and provider with the setting of the copy will let nobody use a password. ``StageCopyGoneError``,
    ``StageAdminNotFoundError``. Synchronous: bcrypt is slow on purpose, run it in a thread."""
    root = _copy(data_dir, stage_id)
    hashed, _avatar = _admin_row(root, username)
    if not has_password(hashed):
        return PasswordCheck(matches=False, reason="no_password")

    def right() -> bool:
        return verify_password_or_dummy(password, hashed)

    if not (counted(right) if counted is not None else right()):
        return PasswordCheck(matches=False)
    off = password_login.state_with(_saved_password_login(root)).mode == "off"
    return PasswordCheck(matches=True, reason="password_login_off" if off else None)


def admin_avatar(data_dir: Path, stage_id: str, username: str) -> Path | None:
    """The avatar picture of the administrator ``username`` of the backup, inside the copy; ``None`` when the account has
    none, or it is not an upload of the copy (a picture elsewhere is never fetched). ``StageCopyGoneError``,
    ``StageAdminNotFoundError``."""
    root = _copy(data_dir, stage_id)
    _hashed, avatar_url = _admin_row(root, username)
    match = _UPLOAD_URL.match(avatar_url or "")
    if match is None:
        return None
    uploads = root / "custom-uploads"
    if not is_plain_dir(uploads):
        return None
    file_id = match.group(1)
    for candidate in uploads.iterdir():
        if candidate.stem == file_id and candidate.suffix != ".json" and _EXTENSION.match(candidate.suffix) and candidate.is_file() and not candidate.is_symlink():
            return candidate
    return None


def admin_avatar_addresses(data_dir: Path, stage_id: str) -> dict[str, str]:
    """The avatars of the backup's active administrators that are an address on another site (``http(s)://``), by
    username, as the copy holds them (A10, T-16): the page shows them as the app shows any avatar set by address, served
    by the instance. An uploaded avatar is served by ``admin_avatar``. ``{}`` for a check without its copy, or one whose
    database cannot be read: the report then shows the initials, as for an account without an avatar."""
    try:
        database = (_copy(data_dir, stage_id) / DATABASE_ENTRY).resolve()
        with closing(sqlite3.connect(f"{database.as_uri()}?immutable=1", uri=True)) as conn:
            rows = conn.execute("SELECT u.username, s.avatar_url FROM users AS u JOIN user_settings AS s ON s.user_id = u.id WHERE u.is_superuser = 1 AND u.is_active = 1 AND s.avatar_url IS NOT NULL").fetchall()
    except StageCopyGoneError:
        return {}
    except sqlite3.DatabaseError as exc:
        # The report is shown anyway: a copy whose settings cannot be read only loses the pictures (initials instead).
        logger.warning("The avatars of a backup's administrators could not be read on its copy", stage_id=stage_id, error=type(exc).__name__)
        return {}
    return {str(username): str(url) for username, url in rows if _ADDRESS.match(str(url))}
