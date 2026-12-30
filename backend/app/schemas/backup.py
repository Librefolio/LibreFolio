"""Schemas of the instance backup: the state of a backup job (``/backup/instance``), and the restore (``/backup/restore``):
the upload of an archive, its check on a copy, the report of what the restore would do, and the restore confirmed for
the next start of the server."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from backend.app.schemas.auth import PasswordRuleRead
from backend.app.schemas.common import IconAddress

# Docstrings stay on one line; the detail lives in the comment above each model.


# The password of a secure backup (decisions 38, 39, P12): the rules of GET /backup/instance/options; the archive is
# then an .lfbk envelope that only this password opens, and it carries the instance key when LibreFolio generated it.
# Never stored, logged or sent back. No body, or a null password: a plain .zip, as before.
class InstanceBackupRequest(BaseModel):
    """What to back up: with a password, a secure backup."""

    model_config = ConfigDict(extra="forbid")

    password: SecretStr | None = Field(default=None, max_length=1024)


# The rules a secure backup's password must meet: those of the accounts (GET /system/instance), with a longer minimum.
class InstanceBackupOptions(BaseModel):
    """What the Backup tab needs to offer a secure backup."""

    model_config = ConfigDict(extra="forbid")

    password_rules: list[PasswordRuleRead]


# The job's fields: done_bytes of total_bytes measure the bytes read so far (while encrypting, of the archive);
# total_bytes is 0 until the database is copied. warnings are stable codes: database_integrity (the database failed
# its integrity check: the instance does not keep the backup, which can be downloaded for an hour),
# foreign_key_violations, files_skipped (files that changed or vanished during the backup, left out), instance_key_unusable (a secure backup left out the instance key, which cannot be used). encrypted: a secure
# backup, an .lfbk envelope. file_sha256: the SHA-256 of the archive the download serves, 64 lowercase hex digits, once
# done (L3: a hosting panel compares it with what it downloaded). instance_key_included: the archive carries the instance
# key (a secure backup, when LibreFolio generated the key; never a hosting panel's). error_code: backup_no_space,
# backup_database_damaged (SQLite cannot read the instance's database: no copy of it can be made; never for an error that may
# pass by itself), backup_failed (any other: the server log has the cause) or backup_interrupted (the server stopped during
# the backup). sealed:
# a hosting panel's sealed backup (L3): a .tar whose password only the private keys of sealed_recipients (age1…) open.
class InstanceBackupJob(BaseModel):
    """A backup of the whole instance, built in the background: poll it until its status is done or failed."""

    model_config = ConfigDict(extra="forbid")

    job_id: str
    status: Literal["running", "done", "failed"]
    phase: Literal["preparing", "database", "files", "finalizing", "encrypting", "sealing"] | None = None
    done_bytes: int = Field(ge=0)
    total_bytes: int = Field(ge=0)
    created_at: datetime = Field(
        description="When the job was created, in UTC, before the database is copied. A hosting panel's copy is fresh only if data_changed_at (GET /panel/status) is not later than this time",
    )
    finished_at: datetime | None = None
    file_name: str | None = None
    file_size: int | None = Field(default=None, ge=0)
    file_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    warnings: list[Literal["database_integrity", "foreign_key_violations", "files_skipped", "instance_key_unusable"]] = []
    error_code: Literal["backup_no_space", "backup_database_damaged", "backup_failed", "backup_interrupted"] | None = None
    encrypted: bool
    instance_key_included: bool = False
    sealed: bool = False
    sealed_recipients: list[str] = []


# A10 (T-10): the parts of what a kept backup holds once restored, not compressed; other_bytes is the rest of its files.
class InstanceBackupContentParts(BaseModel):
    """What a kept backup holds once restored, by part."""

    model_config = ConfigDict(extra="forbid")

    database_bytes: int = Field(ge=0)
    uploads_bytes: int = Field(ge=0)
    broker_reports_bytes: int = Field(ge=0)
    other_bytes: int = Field(ge=0)


# origin: who made the backup (the Backup tab, the command line, a hosting panel). The administrators' list of the kept
# backups (FB-24); the job a hosting panel reads (InstanceBackupJob) has no origin. content_bytes (A10, T-10): the space
# its contents take once restored, not compressed, with content_parts; null for a backup made before they were recorded.
class InstanceBackupEntry(InstanceBackupJob):
    """A backup the instance keeps: its job, where it came from, and the space it takes once restored."""

    origin: Literal["ui", "cli", "panel", "pre-restore"]
    content_bytes: int | None = Field(default=None, ge=0)
    content_parts: InstanceBackupContentParts | None = None


class InstanceBackupReminder(BaseModel):
    """How old the last sound backup is (lot L7)."""

    model_config = ConfigDict(extra="forbid")

    last_backup_at: datetime | None = Field(..., description="When the last sound backup was completed, kept or not; null: never since this instance started counting")
    days_ago: int | None = Field(..., description="Whole days since then; null without a backup")
    overdue: bool = Field(..., description="More than 30 days since that backup, or since the count started without one, or a restore left no sound backup")
    removed_by_restore: Literal["all", "unsound_left"] | None = Field(default=None, description="A restore removed the kept backups to make room for its safety backup (L10): all of them, or every sound one; null: none did since the last sound backup")


class InstanceBackupList(BaseModel):
    """The backups the instance keeps, the newest first (GET /backup/instance/jobs)."""

    model_config = ConfigDict(extra="forbid")

    items: list[InstanceBackupEntry]
    backup_reminder: InstanceBackupReminder | None = Field(default=None, description="Null while the date of the last backup cannot be read")


# The space the instance takes, in bytes (FB-29): the five parts of its data directory (they sum to data_bytes), the volume
# it lives on (null when it cannot be asked) and the limit in force. limit_mb null is no limit; limit_locked: its hosting
# provider sets it, the administrator cannot change it.
class InstanceStorage(BaseModel):
    """The space an instance takes, for the space bar of the Files page."""

    model_config = ConfigDict(extra="forbid")

    database_bytes: int = Field(ge=0)
    uploads_bytes: int = Field(ge=0)
    broker_reports_bytes: int = Field(ge=0)
    backups_bytes: int = Field(ge=0)
    other_bytes: int = Field(ge=0)
    data_bytes: int = Field(ge=0)
    volume_total_bytes: int | None = Field(default=None, ge=0)
    volume_used_bytes: int | None = Field(default=None, ge=0)
    volume_free_bytes: int | None = Field(default=None, ge=0)
    limit_mb: int | None = Field(default=None, ge=1)
    limit_locked: bool
    #: C9-7: a restore under way: the uploaded archive and its opened version, until the restore ends or is discarded.
    restore_bytes: int = Field(default=0, ge=0)


# kind: envelope for a secure backup (.lfbk), whose check needs its password; zip otherwise.
class RestoreUpload(BaseModel):
    """An archive received for a restore: kept for its check (POST /backup/restore/stage), then removed; a newer upload replaces it."""

    model_config = ConfigDict(extra="forbid")

    upload_id: str
    size: int = Field(ge=0)
    kind: Literal["zip", "envelope"]


# password: the password of a secure backup (an envelope), ignored for a zip. Checked at once: a wrong one keeps the
# upload, for another try. Never stored, logged or sent back.
class RestoreStageRequest(BaseModel):
    """Which uploaded archive to check, and the password of a secure one."""

    model_config = ConfigDict(extra="forbid")

    upload_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    password: SecretStr | None = Field(default=None, max_length=1024)


class RestoreFromBackupRequest(BaseModel):
    """A backup the server keeps, taken as the archive of a restore (C9-9): no download and no upload."""

    model_config = ConfigDict(extra="forbid")

    job_id: str = Field(pattern=r"^[0-9a-f]{32}$")


class RestoreVerifyPasswordRequest(BaseModel):
    """A password to try against an administrator of the checked backup (C9-8). Never stored, logged or sent back."""

    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=1, max_length=50)
    password: SecretStr = Field(max_length=1024)


class RestoreVerifyPasswordAnswer(BaseModel):
    """Whether the password is the one this administrator of the backup signs in with after the restore. ``reason`` says why
    it will not let them in: ``no_password``, the account signs in only from a provider (``matches`` false);
    ``password_login_off``, the right password (``matches`` true), but nobody will use one after the restore."""

    model_config = ConfigDict(extra="forbid")

    matches: bool
    reason: Literal["no_password", "password_login_off"] | None = None


# kind cash: the balance of a broker in a currency; kind quantity: the quantity of an asset at a broker. before is
# the backup's, after the copy's, in J's canonical decimal text; null where the line is absent, that is zero.
class RestoreTotalsDifference(BaseModel):
    """One line of the ledger's control totals that differs between the backup and its upgraded copy."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["cash", "quantity"]
    broker_id: int
    currency: str | None
    asset_id: int | None
    before: str | None
    after: str | None


class RestoreTableRows(BaseModel):
    """The rows of one table of the backup's database, before and after its upgrade; null where the table is absent."""

    model_config = ConfigDict(extra="forbid")

    before: int | None
    after: int | None


class RestoreMigration(BaseModel):
    """A migration the upgrade of the copy applied: its revision, and the first line of its description."""

    model_config = ConfigDict(extra="forbid")

    revision: str
    message: str


#: Why a check refused an archive, as stable codes (``services/platform/instance_backup/staging.py``), plus
#: ``restore_interrupted`` (the server stopped during the check) and ``restore_folder_unusable`` (``.restore`` is not a
#: plain folder). ``instance_key_invalid`` comes only from ``dev.py backup restore --instance-key-file`` (B-18): the API
#: gives a check no key, but the list stays the whole set ``stage_archive`` can raise.
RestoreErrorCode = Literal[
    "not_a_backup",
    "archive_unreadable",
    "archive_damaged",
    "manifest_newer_format",
    "manifest_invalid",
    "manifest_unreadable",
    "manifest_too_large",
    "too_many_entries",
    "unpacked_too_large",
    "duplicate_entry",
    "unexpected_entry",
    "not_a_file",
    "encrypted_entry",
    "unsupported_entry",
    "checksum_mismatch",
    "missing_entry",
    "no_space",
    "stage_failed",
    "database_damaged",
    "database_foreign_objects",
    "manifest_mismatch",
    "head_unknown",
    "revision_missing",
    "revision_unknown",
    "upgrade_failed",
    "post_migration_failed",
    "restore_interrupted",
    "restore_folder_unusable",
    "password_required",
    "envelope_damaged",
    "instance_key_invalid",
    "sealed_backup_needs_key",
]

#: Why the owner of a managed instance has no account after a committed restore, one word for a program (``owner_refusal`` of
#: ``backup pending --json`` and of the panel's status; ``apply.owner_refusal`` gives it). A closed list: whoever reads it takes a
#: word it does not know as a refusal without a known reason.
OwnerRefusal = Literal["email_taken", "user_not_found", "not_managed", "owner_email_not_set", "pending", "no_account", "unknown"]


class RestoreSecretCounts(BaseModel):
    """Saved plugin secrets, by scope: the instance's settings and the users' own."""

    model_config = ConfigDict(extra="forbid")

    system: int = Field(ge=0)
    user: int = Field(ge=0)


# action is same (the backup is at this LibreFolio's revision) or upgrade (its database was brought to it, on the copy,
# by migrations). administrators: after the restore one signs in with one of them, with the password of then. warnings
# let the restore go on: rows_changed, foreign_key_violations, foreign_key_violations_added, and non_iso_currencies
# (E-19b1: the copy holds currency values an earlier version saved that are not ISO 4217 codes, such as 978 or EURO; an
# edit that saves their rows is refused until they are corrected); credentials_from_backup, always, last of the check's
# own (after the restore one signs in with the backup's credentials, and every session open now ends); and
# confirming_account_not_in_backup, added for the administrator who reads the report when their username is not among
# administrators (after the restart they cannot sign in with it; L3). blockers forbid it:
# no_administrator, storage_limit (the data after the restore would pass the space limit, C8). The copy is kept until expires_at. encrypted: a secure backup. secrets_rekeyed: the plugin secrets
# re-encrypted with this instance's key (a secure backup carries its own); secrets_unreadable: those that stay
# unreadable, to enter again after the restore (another instance's, without its key).
# B5-1, a managed instance only: an account of the backup the owner may choose as theirs. owner_email: its address is
# the owner's (LIBREFOLIO_ADMIN_EMAIL); administrator: an active administrator of the backup; is_superuser and is_active
# as the backup holds them, labels only. has_password: false for one that signs in only from a provider.
class RestoreOwnerCandidate(BaseModel):
    """An account of the backup the owner may choose as theirs."""

    model_config = ConfigDict(extra="forbid")

    user_id: int
    username: str
    email: str | None
    owner_email: bool
    administrator: bool
    is_superuser: bool
    is_active: bool
    has_password: bool


# B5-1: the choice a restore from the app of a managed instance asks for. forced_user_id: the account that already holds
# the owner's address, the only one allowed then; null when the backup has none and any active administrator may be chosen.
# may_use_password: whether whoever reads it is the instance's owner now, the only one whose confirmation may carry the
# password of the account chosen (owner_password).
class RestoreOwnerChoice(BaseModel):
    """Which account of the backup becomes the owner's: mandatory before the confirmation."""

    model_config = ConfigDict(extra="forbid")

    required: bool | None = Field(default=None, exclude=True)  # CF-7b: off the wire, kept in the process
    owner_email: str
    forced_user_id: int | None
    may_use_password: bool
    candidates: list[RestoreOwnerCandidate]


class RestoreStageReport(BaseModel):
    """What a restore of the checked archive would do: what the confirmation shows."""

    model_config = ConfigDict(extra="forbid")

    backup_created_at: datetime
    backup_app_version: str
    # CF-7b: off the admin's wire, kept in the process for the hosting panel's view (`PanelRestoreStageReport.of`).
    backup_origin: Literal["ui", "cli", "panel", "pre-restore"] | None = Field(default=None, exclude=True)
    backup_revision: str | None = Field(default=None, exclude=True)
    app_version: str
    head_revision: str | None = Field(default=None, exclude=True)
    action: Literal["same", "upgrade"]
    migrations: list[RestoreMigration]
    post_migration_fixes: list[str]
    tables: dict[str, RestoreTableRows]
    # CF-7b: off the wire, the warnings `foreign_key_violations`/`_added` already say it.
    foreign_key_violations_before: int | None = Field(default=None, ge=0, exclude=True)
    foreign_key_violations_after: int | None = Field(default=None, ge=0, exclude=True)
    files: int = Field(ge=0)
    files_size: int = Field(ge=0)
    database_size: int = Field(ge=0)
    # C9-10: the files split for the bar of the report: the uploaded files and the broker reports.
    uploads_size: int = Field(default=0, ge=0)
    broker_reports_size: int = Field(default=0, ge=0)
    instance_key_included: bool
    encrypted: bool
    secrets_rekeyed: int = Field(ge=0)
    secrets_unreadable: RestoreSecretCounts
    administrators: list[str]
    # A10: the avatars of administrators set by an address on another site (http or https), by username; the page asks
    # the instance for them, as for any avatar set by address (PV-I3). An uploaded avatar is read from the copy
    # (GET .../avatar/{username}).
    administrator_avatar_addresses: dict[str, IconAddress] = {}
    warnings: list[
        Literal[
            "rows_changed",
            "foreign_key_violations",
            "foreign_key_violations_added",
            "control_totals_changed",
            "control_totals_unreadable",
            "non_iso_currencies",
            "credentials_from_backup",
            "confirming_account_not_in_backup",
            "users_over_limit",
        ]
    ]
    blockers: list[Literal["no_administrator", "storage_limit"]]
    # C8, the space limit: with the blocker storage_limit, the limit in force at the check (megabytes), whether its hosting
    # provider fixes it (then the administrator cannot raise it), the space the data would take after the restore (raise the
    # limit to at least that) and the room the disk is missing for it (free at least that, 0 when it has enough).
    storage_limit_mb: int | None = None
    storage_limit_locked: bool = False
    storage_required_bytes: int | None = Field(default=None, ge=0)
    storage_disk_missing_bytes: int = Field(default=0, ge=0)
    # CLD-3a: with the blocker storage_limit, why: the limit would be passed (``limit``), or only the disk would keep less free
    # than its reserve of 64 MiB (``disk``, ``storage_limit_mb`` then null when there is no limit); null without the blocker.
    storage_reason: Literal["limit", "disk"] | None = None
    # CLD-3c: about how large the safety backup of the data of now will be, made by the start that applies the restore
    # (what the archive carries as it is on disk at the check, and what the archive adds to files that do not compress: at
    # most that); 0 when there is nothing to protect.
    safety_backup_bytes: int = Field(default=0, ge=0)
    # L10: the ids of the kept backups that may have to go to make room for that safety backup, the newest first (the
    # list of GET /backup/instance/jobs says the rest of each): the restore removes them only when its confirmation names
    # them (allow_removing_backups). Empty: no yes is needed, or with the blocker storage_limit it would not be enough.
    backups_to_allow: list[str] = []
    # L10: with backups_to_allow, how sure it is that their room is needed: certain, the disk's check says so; possible, only
    # when the work folder and the data share one disk, which may lack it while the archive is built. Null without them.
    room_missing: Literal["certain", "possible"] | None = None
    control_totals: Literal["same", "changed", "absent", "other_version", "unreadable"]
    control_totals_differences: list[RestoreTotalsDifference]
    control_totals_differences_count: int = Field(ge=0)
    restorable: bool
    expires_at: datetime
    owner_choice: RestoreOwnerChoice | None = None
    # B5-1k2, information only (a restore refuses nothing for too many users): users_active: the accounts that will be
    # active after the restore (the owner's, activated, included); users_limit: LIBREFOLIO_MAX_USERS when checked (null: no
    # limit, or a value that is not valid); users_over_limit: how many accounts too many. The warning users_over_limit says
    # that the administrator chooses who keeps access at the first sign-in.
    users_active: int = Field(default=0, ge=0)
    users_limit: int | None = None
    users_over_limit: int = Field(default=0, ge=0)


# B5-1: the account of the backup the owner chose; required on a managed instance, refused elsewhere.
class RestoreConfirmRequest(BaseModel):
    """The confirmation of a restore: the owner's account, on a managed instance; the kept backups it may remove (L10)."""

    model_config = ConfigDict(extra="forbid")

    owner_user_id: int | None = None
    owner_password: SecretStr | None = Field(
        default=None,
        min_length=1,
        max_length=1024,
        description="The password of the account named by owner_user_id, as it is in the backup: when it is right the account keeps it. Only from the instance's owner. Without it the restore closes that password and emails the owner a link to choose a new one. Never stored, logged or sent back",
    )
    allow_removing_backups: list[str] | None = Field(
        default=None,
        max_length=10_000,
        description="The ids of the kept backups the administrator was shown (backups_to_allow) and lets the next start remove, if the safety backup needs their room. Without them the restore waits when the room is missing; with them, it is rolled back when they are not enough",
    )


# done_bytes of total_bytes measure the unpacking; report comes with done, error_code with failed.
class RestoreStage(BaseModel):
    """The check of an uploaded archive on a copy, run in the background: poll it until its status is done or failed."""

    model_config = ConfigDict(extra="forbid")

    stage_id: str
    status: Literal["running", "done", "failed"]
    phase: Literal["decrypting", "checking", "unpacking", "upgrading", "verifying"] | None = None
    done_bytes: int = Field(ge=0)
    total_bytes: int = Field(ge=0)
    created_at: datetime
    finished_at: datetime | None = None
    error_code: RestoreErrorCode | None = None
    #: CLD-3d: with ``no_space``, the room the work folder lacked to decrypt or unpack the archive, measured before a
    #: byte was written; null when the disk filled up while writing.
    missing_bytes: int | None = Field(None, ge=0)
    report: RestoreStageReport | None = None


class RestoreWaitingCheck(BaseModel):
    """A check of an archive started from the app that waits for a decision (C9-6): running, or done and its archive still
    kept. ``expires_at`` and ``restorable`` are null while it runs."""

    model_config = ConfigDict(extra="forbid")

    stage_id: str
    status: Literal["running", "done"]
    created_at: datetime
    finished_at: datetime | None = None
    expires_at: datetime | None = None
    restorable: bool | None = None


class RestoreWaitingList(BaseModel):
    """The checks waiting for a decision, the newest first."""

    model_config = ConfigDict(extra="forbid")

    items: list[RestoreWaitingCheck]


# state: pending (confirmed, waiting for the next start of the server), in_progress (being applied by a start), or the
# last one that ended: committed (the restored data is the instance's, every session ended) or rolled_back (the data
# is as it was before; reason: first_start_failed, the first start after it did not complete; swap_interrupted, the
# start that applied it was interrupted; swap_failed, its safety backup could not be made or its folders could not be put in place; stage_missing, its
# checked copy was gone; stage_expired, no start applied it within 24 hours of its confirmation, and the data was not
# touched; allowed_backups_not_enough, the kept backups the administrator let it remove were not enough to make room for
# its safety backup (L10), and the data was not touched). none: there was none.
# What a restore that waits for the room of its safety backup needs now (L10), as waiting_room of restore_room.py counts it.
class RestoreSpaceNeeded(BaseModel):
    """What to do for a restore that waits for room, and how much room it needs: what is told without a session."""

    model_config = ConfigDict(extra="forbid")

    remedy: Literal["restart", "allow_removing_backups", "free_space"] = Field(description="restart: the next start has the room, or may make it; allow_removing_backups: it fits only if the administrator lets the kept backups listed go; free_space: room must be freed")
    missing_bytes: int = Field(ge=0, description="How much to free for the next start to apply the restore without another permission; 0 with restart")


class RestoreSpace(RestoreSpaceNeeded):
    """The same for an administrator: whether the permission was given, and for which kept backups."""

    allowed: bool = Field(description="An administrator already let the next start delete kept backups: short of room, it cancels the restore")
    backup_ids: list[str] = Field(description="The kept backups a permission would let go, or the one given lets go, the newest first")


# waiting, on a pending restore that a start did not apply: backup_running (a backup was running: the next start
# applies it), other_data_directory (it was confirmed for another data directory, of which this one is a copy),
# server_running (a server process was serving the data directory: a worker started again under its running siblings,
# or a second server; a start of the whole server applies it) or instance_blocked (the hosting provider blocked the
# instance: the first start after the unblock applies it) or no_space (the data directory has no room for the safety
# backup made before the data is replaced: once space is freed, the next start applies it). safety_backup_restored, on a
# restore rolled back: the data of before was put back from that safety backup. confirmed_by: the administrator's
# username, or cli.
# upload_limit_mb: the largest archive PUT /backup/restore/upload accepts now, in megabytes (0: no limit), so that a
# file too large is refused before it is sent; null when the limit cannot be read (the upload then answers 503).
class RestoreStatus(BaseModel):
    """The restore of the instance: waiting for the next start of the server, being applied, or the last one that ended."""

    model_config = ConfigDict(extra="forbid")

    state: Literal["none", "pending", "in_progress", "committed", "rolled_back"]
    stage_id: str | None = None
    confirmed_at: datetime | None = None
    confirmed_by: str | None = None
    confirmed_via: Literal["admin", "cli", "panel"] | None = Field(default=None, exclude=True)  # CF-7b: the panel's own status carries it
    backup_created_at: datetime | None = None
    backup_app_version: str | None = None
    action: Literal["same", "upgrade"] | None = None
    finished_at: datetime | None = None
    reason: Literal["first_start_failed", "swap_interrupted", "swap_failed", "stage_missing", "stage_expired", "allowed_backups_not_enough"] | None = None
    waiting: Literal["backup_running", "other_data_directory", "server_running", "instance_blocked", "no_space"] | None = None
    safety_backup_restored: bool = False
    upload_limit_mb: int | None = Field(default=None, ge=0)
    # L10: ``GET /backup/restore/status`` only, of a restore that ended ``allowed_backups_not_enough`` with no backup
    # removed: the room it still lacked without the allowed ones. Off the answer when there is none.
    missing_bytes: int | None = Field(default=None, ge=1, exclude_if=lambda value: value is None)
    # L10: the same, when some backups went before the room proved too little: how many. Never both.
    removed_backups: int | None = Field(default=None, ge=1, exclude_if=lambda value: value is None)
    # The same restore, beside either: how many of the allowed backups could not be deleted (the server log says why).
    stuck_backups: int | None = Field(default=None, ge=1, exclude_if=lambda value: value is None)
    # The same route, of a restore that waits for room (waiting no_space): off the answer when it cannot be measured.
    space: RestoreSpace | None = Field(default=None, exclude_if=lambda value: value is None)


class RestoreRestartRequest(BaseModel):
    """The restart that applies a restore: the kept backups it may remove, for one that waits for their room (L10)."""

    model_config = ConfigDict(extra="forbid")

    allow_removing_backups: list[str] | None = Field(
        default=None,
        max_length=10_000,
        description="The ids of the kept backups the administrator was shown (space.backup_ids) and lets the next start remove, if the safety backup needs their room. With them, the restore is rolled back when they are not enough",
    )


# The restart accepted (POST /backup/restore/restart, lot B5c): the status, and the one-time ticket with which the page
# reads the outcome once the server is back (GET /backup/restore/outcome), without a session: a restore ends every
# session, and without JWT_SECRET every start does. Valid one hour, one per restart (decision N53), in this answer only.
class RestoreRestartAccepted(RestoreStatus):
    """The restore waiting, and the one-time ticket of its outcome."""

    outcome_ticket: str


# What became of a restore, for the holder of its one-time ticket: only what the restart's page shows, nothing about
# the backup or who confirmed it, nor which kept backups may go. state: pending (a start left it waiting: waiting says why; or the server is not
# back yet), in_progress, committed, rolled_back (reason says why).
class RestoreOutcome(BaseModel):
    """The outcome of a restore, read with the ticket its restart gave."""

    model_config = ConfigDict(extra="forbid")

    state: Literal["pending", "in_progress", "committed", "rolled_back"]
    reason: Literal["first_start_failed", "swap_interrupted", "swap_failed", "stage_missing", "stage_expired", "allowed_backups_not_enough"] | None = None
    waiting: Literal["backup_running", "other_data_directory", "server_running", "instance_blocked", "no_space"] | None = None
    safety_backup_restored: bool = False
    # L10, as in RestoreStatus: what a restore that waits for room needs, and the numbers of one that cancelled itself.
    space: RestoreSpaceNeeded | None = Field(default=None, exclude_if=lambda value: value is None)
    missing_bytes: int | None = Field(default=None, ge=1, exclude_if=lambda value: value is None)
    removed_backups: int | None = Field(default=None, ge=1, exclude_if=lambda value: value is None)
    stuck_backups: int | None = Field(default=None, ge=1, exclude_if=lambda value: value is None)
