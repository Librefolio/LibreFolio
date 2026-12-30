"""Schemas of the hosting panel's own routes (lots H-61 and H-62): what an instance tells the panel that runs it.

The panel never reads a customer's portfolio nor personal data (contract L3, R1): its views of a restore are closed
lists of fields (``extra="forbid"``), with codes, verdicts and counts only — no username, no amount, no table sizes.
"""

from datetime import datetime
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.backup import OwnerRefusal, RestoreMigration, RestoreSecretCounts, RestoreStage, RestoreStageReport, RestoreStatus
from backend.app.schemas.system import InstanceMode

# The field types of the administrator's views (workstream B), reused as they are: a code B adds to a report, a phase or
# a state reaches the panel's views with it, instead of a validation error. Only the choice of fields is the panel's.
_REPORT = RestoreStageReport.model_fields
_STAGE = RestoreStage.model_fields
_STATUS = RestoreStatus.model_fields
_ReportAction = _REPORT["action"].annotation
# CF-7a-bis: off the admin's wire the origin is optional (`… | None`, so the admin's report reads back what it writes);
# the panel's view publishes it, always set: the type without its None.
(_ReportBackupOrigin,) = [arg for arg in get_args(_REPORT["backup_origin"].annotation) if arg is not type(None)]
_ReportBlockers = _REPORT["blockers"].annotation
_ReportControlTotals = _REPORT["control_totals"].annotation
_ReportStorageReason = _REPORT["storage_reason"].annotation
_ReportWarnings = _REPORT["warnings"].annotation
_StageErrorCode = _STAGE["error_code"].annotation
_StagePhase = _STAGE["phase"].annotation
_StageStatus = _STAGE["status"].annotation
_StatusAction = _STATUS["action"].annotation
_StatusConfirmedVia = _STATUS["confirmed_via"].annotation
_StatusReason = _STATUS["reason"].annotation
_StatusState = _STATUS["state"].annotation
_StatusWaiting = _STATUS["waiting"].annotation


class PanelRestoreSummary(BaseModel):
    """The restore of the instance, in ``GET /panel/status``: its state and why it waits, without who confirmed it.
    ``unreadable`` (D7): the state of the restore cannot be read, ``reason`` then says why (``io``, ``not_a_file``,
    ``invalid``), and the instance serves no data until its administrator recovers it. ``committed`` with the reason
    ``owner_assignment`` (CL-6): the restore is done, but the owner of the restored data has no account yet, and the
    instance serves no data until it has one; ``owner_refusal`` says why, in one word."""

    model_config = ConfigDict(extra="forbid")

    state: _StatusState | Literal["unreadable"]
    reason: _StatusReason | Literal["io", "not_a_file", "invalid", "owner_assignment"] = None
    waiting: _StatusWaiting = None
    backup_created_at: datetime | None = None
    stage_id: str | None = None
    owner_refusal: OwnerRefusal | None = Field(
        None,
        description="Why the owner of a managed instance has no account after a committed restore. The instance serves no data with: email_taken, another account holds the address of LIBREFOLIO_ADMIN_EMAIL; user_not_found, the chosen account no longer exists; not_managed or owner_email_not_set, the instance lost its profile or that variable; pending, the next start gives the account; unknown, a refusal this version cannot name. It serves with no_account: nobody is recorded as its owner now. null, nothing keeps the owner out. Never a name, an address or an id",
    )


class PanelSpaceNeeded(BaseModel):
    """How much room each disk must gain for the jobs stopped for want of space to finish (CLD-3d)."""

    model_config = ConfigDict(extra="forbid")

    volume_bytes: int = Field(..., ge=0, description="The bytes the volume of the customer's data must gain: 0 when it lacks none")
    work_dir_bytes: int = Field(..., ge=0, description="The bytes the work folder (LIBREFOLIO_WORK_DIR) must gain: 0 when it lacks none")
    measured_at: datetime = Field(..., description="When the latest of these needs was measured, in UTC")


class PanelOwnerLink(BaseModel):
    """The link the instance's owner is expected to open: whether its email went, and whether it still works (CLD-6). Never
    the link nor an address."""

    model_config = ConfigDict(extra="forbid")

    purpose: Literal["email_change", "reset"] = Field(..., description="email_change: it confirms the new address of LIBREFOLIO_ADMIN_EMAIL; reset: it lets the owner choose a password after a restore")
    sent: bool = Field(
        ...,
        description="True when the mail server accepted the email with the link; false when the email did not go, or has not gone yet (just after a start it is sent in the background). A link created before LibreFolio 1.5 stays false even if its email went, until it is used or replaced: nothing recorded it then",
    )
    expires_at: datetime = Field(..., description="When the link stops working, in UTC")
    expired: bool = Field(..., description="True when the link no longer works, by the instance's own clock: past expires_at, or withdrawn while the owner still needs one")


class PanelStatusResponse(BaseModel):
    """``GET /api/v1/panel/status``: the state of the initial administrator's setup, the instance's mode and restore, how
    many places its users take, where a change of the owner's address stands, and when the data last changed.

    No email, no username: the panel learns whether the customer has activated the instance, until when the setup link
    works, two counts (``users_used``, ``users_limit``) and whether the owner's new address waits for its confirmation
    (``owner_email_change``), whether the owner proved that they read its mailbox (``owner_email_confirmed``) and whether the owner's link was emailed and still works (``owner_link``), and whether the instance key is the one its data was written with (``instance_key``) and whether the active accounts outnumber the limit (``users_over_limit``), never who the users
    are, an address nor the key's check value.
    """

    model_config = ConfigDict(extra="forbid")

    admin_setup: Literal["none", "pending", "done", "expired"] = Field(
        ...,
        description="none: no setup link was ever issued, or its account no longer exists; pending: a link works; done: the setup was completed, or the account was activated another way; expired: the link expired after 72 hours, or was withdrawn",
    )
    setup_expires_at: datetime | None = Field(None, description="When the pending link stops working, in UTC; null in every other state")
    mode: InstanceMode = Field("normal", description="normal, or awaiting_restore while the instance waits for the panel to restore its data (H-62)")
    restore: PanelRestoreSummary | None = Field(None, description="The restore of the instance: waiting, being applied, or the last one that ended; null when none was ever recorded")
    users_used: int = Field(..., ge=0, description="The places the users take: active accounts, live invitations and the inactive accounts that wait for their email verification or their setup, each counted once. A count, never who")
    users_limit: int | None = Field(None, ge=1, description="How many places the instance may hold (`LIBREFOLIO_MAX_USERS`); null when there is no limit")
    owner_email_change: Literal["pending", "blocked"] | None = Field(
        None,
        description="The change of the paying administrator's email address that the hosting provider started by changing LIBREFOLIO_ADMIN_EMAIL: pending, the new address was sent a confirmation link and the account keeps the old one until it is clicked; blocked, another account already holds the new address, so nothing changes (change the variable again to a free address); null, no change is waiting, or the instance is not managed, or its initial administrator has not set up yet. Never the address",
    )
    instance_key: Literal["ok", "mismatch"] = Field(
        ...,
        description="ok: the instance key is the one this instance's data was written with, or nothing can tell (no key yet, a check file that cannot be read); mismatch: it is another key, so the panel's backup jobs (409 backup_instance_key_mismatch) and wake-sync are stopped while the instance keeps serving. Recomputed at every request: the right key put back is ok at the next one. Never the key nor its check value (H5-7)",
    )
    users_over_limit: bool = Field(
        ...,
        description="True while the active accounts outnumber the valid limit (LIBREFOLIO_MAX_USERS), for example after the move to a smaller plan: ordinary users are refused until an administrator chooses who keeps access. Invitations and accounts waiting for their verification take places (users_used) but never make it true; false without a limit. A yes or no, never who (H5-8)",
    )
    owner_language: Literal["en", "it", "fr", "es"] | None = Field(
        None,
        description="The language the instance's owner (the paying administrator) chose in their account settings, for the hosting provider's own messages to them; null when the instance has no owner, the owner has not chosen one yet, or it is not one of the four. Never anything else of the account (CL-9)",
    )
    data_changed_at: datetime | None = Field(
        None,
        description="When the instance's data last changed in a way a backup would lose, in UTC; every start of the instance counts too. A copy is fresh only if this is not later than the created_at of its backup job; null when the time cannot be read: take a new copy (CLD-14)",
    )
    space_needed: PanelSpaceNeeded | None = Field(
        None,
        description="How much room each disk must gain for the jobs stopped for want of space to finish: a backup that ended backup_no_space, a check of an archive that ended no_space or that the room of the volume refused, a restore that waits with waiting no_space. The jobs run one at a time, so each disk's figure is the largest of its needs, never their sum. A job of the same kind that succeeds removes its need. Each figure is what the disk still lacks: what it lacked, less the room it gained since, never more. Null when no job still lacks room. The space limit of the plan is never counted here: its 507 says what it should be; nor a request refused at once with a 507 (CLD-3d)",
    )
    owner_link: PanelOwnerLink | None = Field(
        None,
        description="The link the owner is expected to open: the confirmation of the new address (first, when both wait) or the password link of a restore; not a link the owner asked for with «Forgot password». When it was not sent or has expired, `./dev.py user owner-link` sends a new one. Null when no link waits: the command would answer no_pending_link, not_managed or no_owner. After a restore, null does not say that the owner chose a password: a «Forgot password» request, from anyone who knows the address, also withdraws the restore's link, and its own link is never shown here. Never the link nor an address (CLD-6)",
    )
    owner_email_confirmed: bool | None = Field(
        None,
        description="Whether the owner proved that they read the mailbox LIBREFOLIO_ADMIN_EMAIL names now. true: a link the instance emailed them for that address was used (the confirmation of a new address, the password link of a restore, or one they asked for with «Forgot password»), and nobody wrote the address after. false: the address is asked for, or is already theirs, and no such link was used. null: nothing can be said, for example the address never changed and no such link was used, it was confirmed before LibreFolio 1.5, there is no owner, or the restored data still waits for its owner. A link printed on the command line or created by an administrator never counts, nor does a «Forgot password» nobody used. Never the address",
    )


class PanelConfigWarning(BaseModel):
    """One check of the Security tab that is not ``ok``: its id and how serious it is, never its detail (CL-M1)."""

    model_config = ConfigDict(extra="forbid")

    check_id: str = Field(..., description="The check's id, as `GET /security/checks` lists it (`platform.jwt_secret`)")
    severity: Literal["info", "warning", "error"] = Field(..., description="How serious the check found it; an `ok` check is not listed")


class PanelMetricsResponse(BaseModel):
    """``GET /api/v1/panel/metrics``: read-only figures of the instance for the hosting provider (CL-M1).

    Figures, never who or what: no email, user or broker name, path or secret. Every key is always present; a figure
    that could not be measured is ``null`` (and logged), never an error, and each measure fails alone. Sizes are in MiB
    (1024 * 1024), to a tenth; ``data_bytes`` alone is in bytes, exact.
    """

    model_config = ConfigDict(extra="forbid")

    started_at: datetime | None = Field(..., description="When this server process started, in UTC (a restart of the instance moves it)")
    storage_used_mb: float | None = Field(..., description="Space used on the volume that holds the instance's data directory, in MiB: everything on it, not only LibreFolio's files")
    storage_limit_mb: float | None = Field(..., description="Size of that volume, in MiB: the room the plan gives the instance")
    database_mb: float | None = Field(..., description="Size of the SQLite database file with its write-ahead log, in MiB")
    uploads_mb: float | None = Field(..., description="Size of the uploaded files (the `custom-uploads` folder, symbolic links not followed), in MiB")
    backups_mb: float | None = Field(..., description="Size of the backups the instance keeps (the `backups` folder without the work files of the backup jobs, symbolic links not followed), in MiB")
    data_bytes: int | None = Field(..., ge=0, description="Everything the instance's data directory holds, in bytes and exact, not MiB: the used space the storage limit counts (a write that would pass the limit is refused with HTTP 507). More than the parts listed here")
    config_warnings: list[PanelConfigWarning] | None = Field(..., description="The Security tab's checks that are not ok, as `check_id` and `severity` only: no detail, no message, no value; in the tab's order")
    price_refresh_last_ok_at: datetime | None = Field(..., description="When a price refresh of the scheduler (current prices or history sync) last ended ok, from the job log; null when none is in the log")
    price_refresh_errors_24h: int | None = Field(..., ge=0, description="Items the scheduler's price refreshes failed on in the last 24 hours, in total (current prices: the failed items; history sync: the failed assets and rates), from the job log")
    jobs_failed_24h: int | None = Field(
        ...,
        ge=0,
        description="Scheduler runs, of any job, that ended in error in the last 24 hours. Counted from the job log, which keeps the last 500 entries only: on a busy instance it can reach back less than 24 hours",
    )
    brokers_count: int | None = Field(..., ge=0, description="How many brokers the instance holds (there is no portfolio table)")
    transactions_count: int | None = Field(..., ge=0, description="How many transactions the instance holds")
    assets_count: int | None = Field(..., ge=0, description="How many assets the instance holds")
    plugins_enabled: list[str] | None = Field(..., description="The price providers in use: the sorted codes of the providers some asset is assigned to")
    market_data_credits_used: int | None = Field(..., description="Always null today: no price provider has credits")
    market_data_credits_limit: int | None = Field(..., description="Always null today: no price provider has credits")


class PanelRestoreStageReport(BaseModel):
    """What a restore of the checked archive would do, as the panel sees it (contract L3 §5, R1): the admin's report
    without its personal or portfolio data — the administrators become their count, the totals their verdict and the
    number of differences, and the tables, files and sizes are left out.

    Release 1.5, asked by the cloud: with the blocker ``storage_limit``, the report also says why and how much room is
    missing, as the administrator's does, so the panel tells a full disk from a limit passed. The only size among its
    fields is ``storage_required_bytes``, and only with that blocker."""

    model_config = ConfigDict(extra="forbid")

    backup_created_at: datetime
    backup_app_version: str
    backup_origin: _ReportBackupOrigin
    backup_revision: str
    app_version: str
    head_revision: str
    action: _ReportAction
    migrations: list[RestoreMigration]
    post_migration_fixes: list[str]
    instance_key_included: bool
    encrypted: bool
    secrets_rekeyed: int = Field(ge=0)
    secrets_unreadable: RestoreSecretCounts
    warnings: _ReportWarnings
    blockers: _ReportBlockers
    storage_reason: _ReportStorageReason = Field(None, description="With the blocker storage_limit, why: limit (the space limit would be passed) or disk (the disk would keep too little free); null without it")
    storage_required_bytes: int | None = Field(None, ge=0, description="With the blocker storage_limit: the space the data would take after the restore; null without it")
    storage_disk_missing_bytes: int = Field(0, ge=0, description="With the blocker storage_limit: the bytes the data volume lacks for the restore, 0 when it has enough")
    control_totals: _ReportControlTotals
    control_totals_differences_count: int = Field(ge=0)
    restorable: bool
    expires_at: datetime
    administrators_count: int = Field(ge=0, description="How many administrators the backup holds: never their names")

    @classmethod
    def of(cls, report: RestoreStageReport) -> "PanelRestoreStageReport":
        """The panel's view of an administrator's report: the closed list of fields, the names counted.

        CF-7b: the backup's origin and revisions are off the administrator's wire (``exclude=True``), so its dump no
        longer holds them; the panel still shows them, so they are read from the report itself.
        """
        fields = set(cls.model_fields) - {"administrators_count"}
        kept = report.model_dump(include=fields)
        kept.update({name: getattr(report, name) for name in fields - kept.keys()})
        return cls(**kept, administrators_count=len(report.administrators))


class PanelRestoreStage(BaseModel):
    """The check of the panel's upload on a copy, run in the background: poll it until its status is done or failed."""

    model_config = ConfigDict(extra="forbid")

    stage_id: str
    status: _StageStatus
    phase: _StagePhase = None
    done_bytes: int = Field(ge=0)
    total_bytes: int = Field(ge=0)
    created_at: datetime
    finished_at: datetime | None = None
    error_code: _StageErrorCode = None
    missing_bytes: int | None = Field(None, ge=0, description="With error_code no_space: the bytes the work folder lacked to check the archive, measured before writing; null when the disk filled up while writing (CLD-3d)")
    report: PanelRestoreStageReport | None = None


class PanelRestoreStatus(BaseModel):
    """The restore of the instance, as the panel sees it: the administrator's status with ``confirmed_via`` instead of
    the username of who confirmed it."""

    model_config = ConfigDict(extra="forbid")

    state: _StatusState
    stage_id: str | None = None
    confirmed_at: datetime | None = None
    confirmed_via: _StatusConfirmedVia = None
    backup_created_at: datetime | None = None
    backup_app_version: str | None = None
    action: _StatusAction = None
    finished_at: datetime | None = None
    reason: _StatusReason = None
    waiting: _StatusWaiting = None
    # CLD-3c: with ``rolled_back``, the data was put back from the safety backup the start made (approved by the cloud,
    # 21/12/2026); false otherwise.
    safety_backup_restored: bool = False
    upload_limit_mb: int | None = Field(default=None, ge=0)

    @classmethod
    def of(cls, status: RestoreStatus) -> "PanelRestoreStatus":
        """The panel's view of an administrator's status: everything but the username.

        CF-7b: ``confirmed_via`` is off the administrator's wire (``exclude=True``), so it is read from the status itself.
        """
        return cls(**status.model_dump(exclude={"confirmed_by"}), confirmed_via=status.confirmed_via)
