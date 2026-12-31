/**
 * The restore's codes, as whole i18n keys (lot B5b): every key written out, so that the completeness test of the four
 * catalogues reads them all, and an unknown code falls back to a generic sentence instead of showing a key.
 */
import {DEMO_READ_ONLY, DEMO_READ_ONLY_KEY, type RestoreSpace} from './backupApi';

/** The rollback reasons of a restore (`RestoreStatus.reason`). */
export const REASON_KEYS: Record<string, string> = {
    first_start_failed: 'backup.restore.reason.first_start_failed',
    swap_interrupted: 'backup.restore.reason.swap_interrupted',
    swap_failed: 'backup.restore.reason.swap_failed',
    stage_missing: 'backup.restore.reason.stage_missing',
    stage_expired: 'backup.restore.reason.stage_expired',
    allowed_backups_not_enough: 'backup.restore.reason.allowed_backups_not_enough',
};

/** Why a start left a pending restore waiting (`RestoreStatus.waiting`). */
export const WAITING_KEYS: Record<string, string> = {
    backup_running: 'backup.restore.waiting.backup_running',
    other_data_directory: 'backup.restore.waiting.other_data_directory',
    server_running: 'backup.restore.waiting.server_running',
    instance_blocked: 'backup.restore.waiting.instance_blocked',
    no_space: 'backup.restore.waiting.no_space',
};

/** The warnings of a check's report, which let the restore go on. */
export const WARNING_KEYS: Record<string, string> = {
    rows_changed: 'backup.restore.report.warning.rows_changed',
    foreign_key_violations: 'backup.restore.report.warning.foreign_key_violations',
    foreign_key_violations_added: 'backup.restore.report.warning.foreign_key_violations_added',
    control_totals_changed: 'backup.restore.report.warning.control_totals_changed',
    control_totals_unreadable: 'backup.restore.report.warning.control_totals_unreadable',
    non_iso_currencies: 'backup.restore.report.warning.non_iso_currencies',
    // L3: neither is a line of the warnings box. The first is the sentence under the administrators, the second a red
    // notice of its own (RestoreReportModal).
    credentials_from_backup: 'backup.restore.report.signInAgain',
    confirming_account_not_in_backup: 'backup.restore.report.ownAccountMissing',
    // B5-1k2: a notice of its own, with the numbers (RestoreReportModal)
    users_over_limit: 'backup.restore.report.usersOverLimit',
};

/** The warnings the report shows apart, never as a line of its warnings box. */
export const WARNINGS_SHOWN_APART: ReadonlySet<string> = new Set(['credentials_from_backup', 'confirming_account_not_in_backup', 'users_over_limit']);

/** How the ledger's control totals compare (lot B-13). */
export const TOTALS_KEYS: Record<string, string> = {
    same: 'backup.restore.report.totals.same',
    changed: 'backup.restore.report.totals.changed',
    absent: 'backup.restore.report.totals.absent',
    other_version: 'backup.restore.report.totals.other_version',
    unreadable: 'backup.restore.report.totals.unreadable',
};

/** Every refusal of the upload, the check, the confirmation, the cancellation and the restart, and the check's codes. */
export const ERROR_KEYS: Record<string, string> = {
    // The upload
    backup_upload_empty: 'backup.restore.errors.backup_upload_empty',
    backup_upload_incomplete: 'backup.restore.errors.backup_upload_incomplete',
    backup_too_large: 'backup.restore.errors.backup_too_large',
    proxy_too_large: 'backup.restore.errors.proxy_too_large',
    backup_no_space: 'backup.restore.errors.backup_no_space',
    backup_upload_unavailable: 'backup.restore.errors.backup_upload_unavailable',
    backup_restore_unavailable: 'backup.restore.errors.backup_restore_unavailable',
    backup_upload_failed: 'backup.restore.errors.backup_upload_failed',
    backup_upload_not_found: 'backup.restore.errors.backup_upload_not_found',
    restore_folder_unusable: 'backup.restore.errors.restore_folder_unusable',
    // The check
    restore_busy: 'backup.restore.errors.restore_busy',
    restore_stage_running: 'backup.restore.errors.restore_stage_running',
    restore_stage_not_found: 'backup.restore.errors.restore_stage_not_found',
    not_a_backup: 'backup.restore.errors.not_a_backup',
    archive_unreadable: 'backup.restore.errors.archive_unreadable',
    archive_damaged: 'backup.restore.errors.archive_damaged',
    manifest_newer_format: 'backup.restore.errors.manifest_newer_format',
    manifest_invalid: 'backup.restore.errors.manifest_invalid',
    manifest_unreadable: 'backup.restore.errors.manifest_unreadable',
    manifest_too_large: 'backup.restore.errors.manifest_too_large',
    too_many_entries: 'backup.restore.errors.too_many_entries',
    unpacked_too_large: 'backup.restore.errors.unpacked_too_large',
    duplicate_entry: 'backup.restore.errors.duplicate_entry',
    unexpected_entry: 'backup.restore.errors.unexpected_entry',
    not_a_file: 'backup.restore.errors.not_a_file',
    encrypted_entry: 'backup.restore.errors.encrypted_entry',
    unsupported_entry: 'backup.restore.errors.unsupported_entry',
    checksum_mismatch: 'backup.restore.errors.checksum_mismatch',
    missing_entry: 'backup.restore.errors.missing_entry',
    no_space: 'backup.restore.errors.no_space',
    stage_failed: 'backup.restore.errors.stage_failed',
    database_damaged: 'backup.restore.errors.database_damaged',
    database_foreign_objects: 'backup.restore.errors.database_foreign_objects',
    manifest_mismatch: 'backup.restore.errors.manifest_mismatch',
    head_unknown: 'backup.restore.errors.head_unknown',
    revision_missing: 'backup.restore.errors.revision_missing',
    revision_unknown: 'backup.restore.errors.revision_unknown',
    upgrade_failed: 'backup.restore.errors.upgrade_failed',
    post_migration_failed: 'backup.restore.errors.post_migration_failed',
    restore_interrupted: 'backup.restore.errors.restore_interrupted',
    // A secure backup (lot B4): its password, or an envelope that cannot be opened
    wrong_password: 'backup.restore.errors.wrong_password',
    password_required: 'backup.restore.errors.password_required',
    envelope_damaged: 'backup.restore.errors.envelope_damaged',
    envelope_unsupported: 'backup.restore.errors.envelope_unsupported',
    // A sealed nightly backup of a hosting panel (L3): its password is encrypted for the provider's key
    sealed_backup_needs_key: 'backup.restore.errors.sealed_backup_needs_key',
    // The confirmation, the cancellation, the restart
    restore_stage_expired: 'backup.restore.errors.restore_stage_expired',
    restore_stage_outdated: 'backup.restore.errors.restore_stage_outdated',
    restore_not_restorable: 'backup.restore.errors.restore_not_restorable',
    // L10: a backup the administrator let go is no longer one the restore may delete: nothing confirmed
    backups_not_removable: 'backup.restore.errors.backups_not_removable',
    restore_already_pending: 'backup.restore.errors.restore_already_pending',
    restore_not_pending: 'backup.restore.errors.restore_not_pending',
    restore_pending: 'backup.restore.errors.restore_pending',
    restore_confirm_failed: 'backup.restore.errors.restore_confirm_failed',
    restore_cancel_failed: 'backup.restore.errors.restore_cancel_failed',
    restore_restart_failed: 'backup.restore.errors.restore_restart_failed',
    restore_state_unreadable: 'backup.restore.errors.restore_state_unreadable',
    // The owner's account of a managed instance (B5-1)
    owner_choice_required: 'backup.restore.errors.owner_choice_required',
    owner_choice_invalid: 'backup.restore.errors.owner_choice_invalid',
    owner_email_not_set: 'backup.restore.errors.owner_email_not_set',
    owner_conflict: 'backup.restore.errors.owner_conflict',
    // The public demo, which restores nothing
    [DEMO_READ_ONLY]: DEMO_READ_ONLY_KEY,
    // No usable answer
    network: 'backup.restore.errors.network',
    unexpected: 'backup.restore.errors.unexpected',
};

/**
 * The refusals of a confirmation that carries the owner's password and that are about that password alone. Nothing was
 * confirmed and the check still stands: the owner's window stays open and says them, the card never does. `{username}`: the
 * account chosen.
 */
export const OWNER_PASSWORD_KEYS: Record<string, string> = {
    owner_password_wrong: 'backup.ownerChoice.wrongPassword',
    TOO_MANY_ATTEMPTS: 'settings.tooManyPasswordAttempts',
    // Both only when something changed after the check: the account's sign-in, or who owns the instance.
    owner_no_password: 'backup.ownerChoice.withoutPassword',
    owner_password_not_owner: 'backup.restore.errors.owner_password_not_owner',
};

function keyFor(keys: Record<string, string>, code: string | null | undefined, fallback: string): string {
    return code !== null && code !== undefined && Object.hasOwn(keys, code) ? keys[code] : fallback;
}

export function restoreErrorKey(code: string | null | undefined): string {
    return keyFor(ERROR_KEYS, code, ERROR_KEYS.unexpected);
}

/** The text of a failure, with the room the work folder lacked when a check ended `no_space` and measured it (`{missing}`).
 * `what` failed: a yes refused at a restart left the restore confirmed (L10), one refused at the confirmation did not. */
export function restoreFailureKey(code: string | null | undefined, missingBytes: number | null | undefined, what?: string | null): string {
    if (code === 'backups_not_removable' && what === 'restart') return 'backup.restore.errors.backups_not_removable_restart';
    return code === 'no_space' && typeof missingBytes === 'number' ? 'backup.restore.errors.no_space_missing' : restoreErrorKey(code);
}

/** Why a restore was rolled back. L10: with `stuckBackups`, how many could not be deleted (`{stuck}`); with `removedBackups`, how many backups went for nothing (`{removed}`); with
 * `missingBytes`, how much room it still lacked, and that none went (`{missing}`). */
export function restoreReasonKey(reason: string | null | undefined, missingBytes?: number | null, removedBackups?: number | null, stuckBackups?: number | null): string {
    if (reason === 'allowed_backups_not_enough' && stuckBackups) return 'backup.restore.reason.allowed_backups_not_enough_stuck';
    if (reason === 'allowed_backups_not_enough' && removedBackups) return 'backup.restore.reason.allowed_backups_not_enough_removed';
    if (reason === 'allowed_backups_not_enough' && typeof missingBytes === 'number') return 'backup.restore.reason.allowed_backups_not_enough_missing';
    return keyFor(REASON_KEYS, reason, 'backup.restore.reason.unknown');
}

export function restoreWaitingKey(waiting: string | null | undefined): string {
    return keyFor(WAITING_KEYS, waiting, 'backup.restore.waiting.unknown');
}

/**
 * What a restore that waits for the room of its safety backup needs (L10), `{missing}` being the room to free; today's
 * sentence when it could not be measured. On the card the kept backups are listed under the sentence; after a restart they
 * are not, nor does the screen know of a yes: it sends back to the card.
 */
export function restoreSpaceKey(space: RestoreSpace | null | undefined, where: 'card' | 'overlay'): string {
    if (!space) return restoreWaitingKey('no_space');
    if (space.remedy === 'allow_removing_backups') return where === 'card' ? 'backup.restore.space.askYes' : 'backup.restore.space.goBack';
    if (space.remedy === 'free_space') return space.allowed ? 'backup.restore.space.allowedShort' : 'backup.restore.space.free';
    return where === 'card' && space.allowed && space.backup_ids?.length ? 'backup.restore.space.allowed' : 'backup.restore.space.now';
}

export function restoreWarningKey(warning: string): string {
    return keyFor(WARNING_KEYS, warning, 'backup.restore.report.warning.unknown');
}

export function restoreTotalsKey(status: string | null | undefined): string {
    return keyFor(TOTALS_KEYS, status, TOTALS_KEYS.absent);
}
