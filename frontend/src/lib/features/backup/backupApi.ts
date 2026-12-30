/**
 * The instance backup endpoints, for the Backup tab of Settings (administrators only).
 *
 * A backup runs on the server in the background: `startInstanceBackup` returns its job, `getInstanceBackupJob` reads its
 * progress, and once the job is done the archive downloads from `instanceBackupFileUrl` through a plain link. The browser
 * then streams it to disk: an archive of several hundred megabytes never sits in the page's memory, unlike the
 * Blob download of `lib/api/backupDownload.ts`, which suits the small per-asset exports.
 */
import {isAxiosError} from 'axios';
import type {z} from 'zod';
import {schemas, zodiosApi} from '$lib/api';
import type {PasswordRule} from '$lib/features/auth/passwordRules';

export type InstanceBackupJob = z.infer<typeof schemas.InstanceBackupJob>;
export type BackupPhase = NonNullable<InstanceBackupJob['phase']>;
export type BackupWarning = InstanceBackupJob['warnings'][number];

/** Start a backup; with `password`, a secure one (an `.lfbk` envelope, lot B4). The password goes in this request only. */
export function startInstanceBackup(password?: string): Promise<InstanceBackupJob> {
    // No body (`null`, as the generated client types an optional body): a clear backup, the request of before.
    return zodiosApi.start_instance_backup_api_v1_backup_instance_post(password === undefined ? null : {password});
}

export interface InstanceBackupOptions {
    /** The rules of a secure backup's password: the accounts' rules, with a longer minimum (P12). */
    password_rules: PasswordRule[];
}

/** What a secure backup asks of its password (`GET /backup/instance/options`): the server's rules, drawn as they come. */
export function getInstanceBackupOptions(): Promise<InstanceBackupOptions> {
    // The client's explicit type widens `value` to `number | null | Array<…>`, a branch its zod schema never lets through:
    // the answer, once checked, is cast as it is (see `Unwidened` below).
    return zodiosApi.get_instance_backup_options_api_v1_backup_instance_options_get() as Promise<InstanceBackupOptions>;
}

export function getInstanceBackupJob(jobId: string): Promise<InstanceBackupJob> {
    return zodiosApi.get_instance_backup_job_api_v1_backup_instance_jobs__job_id__get({params: {job_id: jobId}});
}

export async function deleteInstanceBackupJob(jobId: string): Promise<void> {
    await zodiosApi.delete_instance_backup_job_api_v1_backup_instance_jobs__job_id__delete(undefined, {params: {job_id: jobId}});
}

// =============================================================================
// The backups the instance keeps (lot FB-24): the list, and the clean-up that bounds them
// =============================================================================

/** What a kept backup holds once restored, by part (A10, T-10). */
export type InstanceBackupContentParts = z.infer<typeof schemas.InstanceBackupContentParts>;

/** A backup the instance keeps: its job, where it came from, and the space it takes once restored (`null`: made before it
 * was recorded). (Built from the job's own type: the client's explicit type of the entry widens every nullable field, a
 * branch its schema never lets through.) */
export type InstanceBackupEntry = InstanceBackupJob & {origin: 'ui' | 'cli' | 'panel' | 'pre-restore'; content_bytes?: number | null; content_parts?: InstanceBackupContentParts | null};
export type BackupKind = 'clear' | 'password' | 'sealed';

/** The backups the instance keeps, the newest first as the server sends them (`GET /backup/instance/jobs`). */
export async function listInstanceBackups(): Promise<InstanceBackupEntry[]> {
    const answer = await zodiosApi.list_instance_backups_api_v1_backup_instance_jobs_get();
    return answer.items as unknown as InstanceBackupEntry[];
}

/** How old the last sound backup is (L7), one no longer kept included: the server's days and verdict. */
export type BackupReminder = {last_backup_at: string | null; days_ago: number | null; overdue: boolean; removed_by_restore?: 'all' | 'unsound_left' | null};

/** `null` while the server cannot read the date of the last backup. */
export async function getBackupReminder(): Promise<BackupReminder | null> {
    const answer = await zodiosApi.list_instance_backups_api_v1_backup_instance_jobs_get();
    return (answer.backup_reminder ?? null) as BackupReminder | null;
}

/** How a backup is protected: sealed for a hosting panel, with its maker's password, or not at all. */
export function backupKind(entry: {encrypted?: boolean; sealed?: boolean}): BackupKind {
    if (entry.sealed) return 'sealed';
    return entry.encrypted ? 'password' : 'clear';
}

/** The two rules of the clean-up of the kept backups; 0 switches a rule off. */
export interface CleanupSettings {
    maxMb: number;
    maxDays: number;
}

const CLEANUP_MAX_MB_KEY = 'backup_cleanup_max_mb';
const CLEANUP_MAX_DAYS_KEY = 'backup_cleanup_max_days';

/** A setting's value as a whole number of 0 or more; 0 for anything else (a rule that cannot be read is off). */
function wholeNumber(value: unknown): number {
    return typeof value === 'string' && /^\d+$/.test(value.trim()) ? Number.parseInt(value.trim(), 10) : 0;
}

/** The clean-up rules, as the global settings hold them (`GET /settings/global`). */
export async function getCleanupSettings(): Promise<CleanupSettings> {
    const answer = await zodiosApi.list_global_settings_api_v1_settings_global_get();
    const items: Array<{key: string; value: unknown}> = answer?.items ?? [];
    const valueOf = (key: string) => items.find((item) => item.key === key)?.value;
    return {maxMb: wholeNumber(valueOf(CLEANUP_MAX_MB_KEY)), maxDays: wholeNumber(valueOf(CLEANUP_MAX_DAYS_KEY))};
}

/** Save both rules in one request: all or nothing. A refusal goes through as it came (`cleanupSaveCode` reads it). */
export async function saveCleanupSettings(settings: CleanupSettings): Promise<void> {
    await zodiosApi.bulk_update_global_settings_api_v1_settings_global_bulk_patch({
        items: [
            {key: CLEANUP_MAX_MB_KEY, value: String(settings.maxMb)},
            {key: CLEANUP_MAX_DAYS_KEY, value: String(settings.maxDays)},
        ],
    });
}

/** The code with which the public demo refuses a write (`features/demo/demoBackend.ts`; the real server never sends it),
 * and the sentence that says it, in the place of a server's error. */
export const DEMO_READ_ONLY = 'demo_read_only';
export const DEMO_READ_ONLY_KEY = 'demoBar.notice.readOnly.title';

/** Why a save of the clean-up rules failed: a 422 (a value the server refuses), a 403, no answer, the public demo,
 * anything else. */
export function cleanupSaveCode(error: unknown): 'invalid' | 'forbidden' | 'network' | 'unexpected' | typeof DEMO_READ_ONLY {
    if (!isAxiosError(error)) return 'unexpected';
    if (!error.response) return 'network';
    if (backupErrorCode(error) === DEMO_READ_ONLY) return DEMO_READ_ONLY;
    if (error.response.status === 422) return 'invalid';
    return error.response.status === 403 ? 'forbidden' : 'unexpected';
}

// =============================================================================
// The space the instance takes (lot FB-29)
// =============================================================================

/**
 * The space the instance takes, in bytes: the five parts of its data directory (they sum to `data_bytes`), the volume it
 * lives on (null when it cannot be asked) and the limit in force (`limit_mb` null: none; `limit_locked`: its hosting
 * provider sets it). Written by hand: the client's explicit type widens every nullable field.
 */
export interface InstanceStorage {
    database_bytes: number;
    uploads_bytes: number;
    broker_reports_bytes: number;
    backups_bytes: number;
    other_bytes: number;
    data_bytes: number;
    volume_total_bytes: number | null;
    volume_used_bytes: number | null;
    volume_free_bytes: number | null;
    limit_mb: number | null;
    limit_locked: boolean;
    /** C9-7: a restore under way: the uploaded archive and its opened version (0 when there is none). */
    restore_bytes?: number;
}

/** The space the instance takes (`GET /backup/instance/storage`, administrators only). */
export function getInstanceStorage(): Promise<InstanceStorage> {
    return zodiosApi.get_instance_storage_api_v1_backup_instance_storage_get() as Promise<InstanceStorage>;
}

/** Save the space limit, in megabytes (0: no limit): the global setting `storage_limit_mb`. A refusal goes through as it came. */
export async function saveStorageLimit(limitMb: number): Promise<void> {
    await zodiosApi.bulk_update_global_settings_api_v1_settings_global_bulk_patch({items: [{key: 'storage_limit_mb', value: String(limitMb)}]});
}

/** Why a save of the space limit failed: as `cleanupSaveCode`, and a 409 `SETTING_LOCKED_BY_ENV` (its hosting provider sets it) is `locked`. */
export function storageLimitSaveCode(error: unknown): ReturnType<typeof cleanupSaveCode> | 'locked' {
    if (isAxiosError(error) && error.response?.status === 409) {
        const detail: unknown = error.response.data?.detail;
        const code = detail !== null && typeof detail === 'object' ? (detail as {error_code?: unknown}).error_code : undefined;
        return code === 'SETTING_LOCKED_BY_ENV' ? 'locked' : 'unexpected';
    }
    return cleanupSaveCode(error);
}

/** Where the archive of a finished job downloads from: same origin, so the session cookie goes with the link. */
export function instanceBackupFileUrl(jobId: string): string {
    return `/api/v1/backup/instance/jobs/${encodeURIComponent(jobId)}/file`;
}

/**
 * The stable `detail.code` of a refused request (`backup_busy`, `backup_job_not_found`, …).
 *
 * `null` when there is none: a network failure, a proxy page, or a response that is not the backend's.
 */
export function backupErrorCode(error: unknown): string | null {
    if (!isAxiosError(error)) return null;
    const detail: unknown = error.response?.data?.detail;
    if (detail === null || typeof detail !== 'object') return null;
    const code = (detail as {code?: unknown}).code;
    return typeof code === 'string' && code !== '' ? code : null;
}

/** What to tell about a failed request: its `detail.code`; `network` when no answer came; `unexpected` otherwise. */
export function backupFailureCode(error: unknown): string {
    const code = backupErrorCode(error);
    if (code !== null) return code;
    return isAxiosError(error) && !error.response ? 'network' : 'unexpected';
}

/**
 * What to tell about a failed upload of an archive (B-15): as `backupFailureCode`, and a 413 that is not LibreFolio's —
 * no `detail.code`, so a proxy in front of it refused the body (nginx's `client_max_body_size`, a hosting proxy, a CDN)
 * — is `proxy_too_large`: the server's log knows nothing of it. LibreFolio's own 413 keeps its code (`backup_too_large`).
 */
export function uploadFailureCode(error: unknown): string {
    const code = backupFailureCode(error);
    return code === 'unexpected' && isAxiosError(error) && error.response?.status === 413 ? 'proxy_too_large' : code;
}

/** The running backup a `backup_busy` refusal names (B-8): its job id and where it was started; `null` without one. */
export function backupBusyJob(error: unknown): {jobId: string; origin: string} | null {
    if (backupErrorCode(error) !== 'backup_busy' || !isAxiosError(error)) return null;
    const detail = error.response?.data?.detail as {job_id?: unknown; origin?: unknown};
    const {job_id: jobId, origin} = detail;
    return typeof jobId === 'string' && /^[0-9a-f]{32}$/.test(jobId) && typeof origin === 'string' && origin !== '' ? {jobId, origin} : null;
}

// =============================================================================
// The restore (lot B5b): upload an archive, check it on a copy, confirm, restart
// =============================================================================

/**
 * The client's explicit types of a check (`RestoreStage`, which embeds `RestoreStageReport`) and of a restore
 * (`RestoreStatus`, which embeds `RestoreSpace`) widen every nullable field
 * to `T | null | (T | null)[]`, a branch their zod schemas never let through (the quirk `safeScalar` of
 * `$lib/types/common` unwraps at run time elsewhere). These types drop it, so the card reads each field as the server
 * sends it; the functions that return one cast once, after the schema has checked the answer. A field that is
 * only an array, optional or not, stays one: no field of either schema is an array that may also be null.
 */
type WithoutArrayBranch<T> = [Exclude<T, readonly unknown[] | undefined>] extends [never] ? T : Exclude<T, readonly unknown[]>;
type Unwidened<T> = T extends readonly (infer E)[] ? Unwidened<E>[] : T extends object ? {[K in keyof T]: Unwidened<WithoutArrayBranch<T[K]>>} : T;

/**
 * What a restore that waits for the room of its safety backup needs now (L10). The outcome of a restart, read without a
 * session, has neither whether the yes was given (`allowed`) nor for which backups (`backup_ids`).
 */
export type RestoreSpace = Pick<z.infer<typeof schemas.RestoreSpace>, 'remedy' | 'missing_bytes'> & {allowed?: boolean; backup_ids?: string[]};
export type RestoreStatus = Omit<Unwidened<z.infer<typeof schemas.RestoreStatus>>, 'space'> & {space?: RestoreSpace | null};

/** The rows of one table before and after the check's update. */
type RestoreTableRows = Unwidened<z.infer<typeof schemas.RestoreTableRows>>;
/** `tables` is a record of rows per table (`z.record`), which the explicit type writes as `{}`. */
export type RestoreStageReport = Omit<Unwidened<z.infer<typeof schemas.RestoreStageReport>>, 'tables'> & {tables: Record<string, RestoreTableRows>};
export type RestoreStage = Omit<Unwidened<z.infer<typeof schemas.RestoreStage>>, 'report'> & {report?: RestoreStageReport | null};
export type RestoreUpload = z.infer<typeof schemas.RestoreUpload>;
/** The restart accepted: the restore waiting, and the one-time ticket of its outcome (lot B5c). */
export type RestoreRestartAccepted = RestoreStatus & {outcome_ticket: string};
export type RestorePhase = NonNullable<RestoreStage['phase']>;

export function getRestoreStatus(): Promise<RestoreStatus> {
    return zodiosApi.get_restore_status_api_v1_backup_restore_status_get() as Promise<RestoreStatus>;
}

export interface RestoreUploadOptions {
    /** Bytes sent so far, of the file's size. */
    onProgress?: (loaded: number, total: number) => void;
    signal?: AbortSignal;
}

/** Send an archive as the raw request body: the browser streams the file from disk, never into the page's memory. */
export function uploadRestoreArchive(file: File, options: RestoreUploadOptions = {}): Promise<RestoreUpload> {
    return zodiosApi.upload_restore_archive_api_v1_backup_restore_upload_put(file, {
        headers: {'Content-Type': 'application/octet-stream'},
        signal: options.signal,
        onUploadProgress: (event) => options.onProgress?.(event.loaded, event.total ?? file.size),
    });
}

/** Check an upload on a copy; a secure backup with its `password`, which the server checks at once (lot B4). */
export function startRestoreCheck(uploadId: string, password?: string): Promise<RestoreStage> {
    const body = password === undefined ? {upload_id: uploadId} : {upload_id: uploadId, password};
    return zodiosApi.start_restore_check_api_v1_backup_restore_stage_post(body) as Promise<RestoreStage>;
}

/** The first bytes of a secure backup (an `.lfbk` envelope): «LFBK». */
const ENVELOPE_MAGIC = [0x4c, 0x46, 0x42, 0x4b];

/** Whether `file` is a secure backup, by its first four bytes, whatever its name. */
export async function isEnvelopeFile(file: Blob): Promise<boolean> {
    const head = new Uint8Array(await file.slice(0, ENVELOPE_MAGIC.length).arrayBuffer());
    return head.length === ENVELOPE_MAGIC.length && ENVELOPE_MAGIC.every((byte, index) => head[index] === byte);
}

/** Take a backup the server keeps as the archive of a restore (C9-9): no download, no upload; check it as any upload. */
export function restoreFromKeptBackup(jobId: string): Promise<RestoreUpload> {
    return zodiosApi.restore_from_kept_backup_api_v1_backup_restore_upload_from_backup_post({job_id: jobId});
}

/** Whether a password is an administrator's, and the `reason` why it will not let them in after the restore. */
export type RestorePasswordCheck = z.infer<typeof schemas.RestoreVerifyPasswordAnswer>;

/** Whether `password` is the one the administrator `username` of the checked backup signs in with after it (C9-8). */
export function verifyRestorePassword(stageId: string, username: string, password: string): Promise<RestorePasswordCheck> {
    return zodiosApi.verify_restore_password_api_v1_backup_restore_stage__stage_id__verify_password_post({username, password}, {params: {stage_id: stageId}});
}

/** The URL of the avatar of an administrator of the checked backup, read from its opened copy (C9-10). */
export function restoreAdminAvatarUrl(stageId: string, username: string): string {
    return `/api/v1/backup/restore/stage/${encodeURIComponent(stageId)}/avatar/${encodeURIComponent(username)}`;
}

/** A check started from the app that waits for a decision (C9-6): running, or done and its archive still kept. */
export type RestoreWaitingCheck = z.infer<typeof schemas.RestoreWaitingCheck>;

/** The checks waiting for a decision, the newest first: any tab or device of an administrator resumes one. */
export async function listWaitingRestoreChecks(): Promise<RestoreWaitingCheck[]> {
    return (await zodiosApi.list_waiting_restore_checks_api_v1_backup_restore_stages_get()).items;
}

export function getRestoreCheck(stageId: string): Promise<RestoreStage> {
    return zodiosApi.get_restore_check_api_v1_backup_restore_stage__stage_id__get({params: {stage_id: stageId}}) as Promise<RestoreStage>;
}

export async function deleteRestoreCheck(stageId: string): Promise<void> {
    await zodiosApi.delete_restore_check_api_v1_backup_restore_stage__stage_id__delete(undefined, {params: {stage_id: stageId}});
}

/**
 * `ownerUserId`: the account of the backup that becomes the owner's, required on a managed instance (B5-1).
 * `removableBackups`: the kept backups the administrator lets the restore delete to make room (L10), those they saw listed.
 * `ownerPassword`: that account's password in the backup, which it then keeps; without it, the owner chooses a new one from
 * the link sent by email.
 */
export function confirmRestore(stageId: string, ownerUserId: number | null = null, removableBackups: string[] = [], ownerPassword: string | null = null): Promise<RestoreStatus> {
    const body = {owner_user_id: ownerUserId, ...(ownerPassword !== null ? {owner_password: ownerPassword} : {}), ...(removableBackups.length > 0 ? {allow_removing_backups: removableBackups} : {})};
    return zodiosApi.confirm_restore_check_api_v1_backup_restore_stage__stage_id__confirm_post(body, {params: {stage_id: stageId}}) as Promise<RestoreStatus>;
}

export async function cancelPendingRestore(): Promise<void> {
    await zodiosApi.cancel_pending_restore_api_v1_backup_restore_pending_delete(undefined);
}

/** `removableBackups`: the kept backups the administrator lets a restore that waits for room delete (L10), those they saw listed. */
export function requestRestart(removableBackups: string[] = []): Promise<RestoreRestartAccepted> {
    // No body (`null`, as the generated client types an optional body): a restart as ever.
    const body = removableBackups.length > 0 ? {allow_removing_backups: removableBackups} : null;
    return zodiosApi.restart_for_restore_api_v1_backup_restore_restart_post(body) as Promise<RestoreRestartAccepted>;
}

/** The limit a `backup_too_large` refusal carries (`detail.limit_mb`), in megabytes; `null` without one. */
export function backupErrorLimitMb(error: unknown): number | null {
    if (!isAxiosError(error)) return null;
    const detail: unknown = error.response?.data?.detail;
    if (detail === null || typeof detail !== 'object') return null;
    const limit = (detail as {limit_mb?: unknown}).limit_mb;
    return typeof limit === 'number' && Number.isFinite(limit) ? limit : null;
}

/**
 * Whether the server answers and is ready, while it restarts for a restore. Through `fetch`, never the API client: the
 * client's interceptor turns a 401 into a navigation to the login, and the restore ends every session.
 */
export async function probeServer(): Promise<'up' | 'down'> {
    try {
        const response = await fetch('/api/v1/system/ready', {credentials: 'same-origin', cache: 'no-store'});
        return response.status === 200 ? 'up' : 'down';
    } catch {
        return 'down';
    }
}

/**
 * What the restarted server says of the restore: `signed_out` when the session ended (the restore was kept); `blocked`
 * when its hosting provider blocked the instance, whose restore routes then answer 423 `instance_blocked`: the restore
 * waits for the unblock (developer decision P7).
 */
export type RestoreOutcomeRead = {kind: 'signed_out'} | {kind: 'blocked'} | {kind: 'unreadable'; reason: string | null} | {kind: 'status'; status: RestoreStatus} | {kind: 'down'};

/**
 * The reason of a 500 `restore_state_unreadable` (B-33: `io`, `not_a_file`, `invalid`; null when not given), or
 * `undefined` for any other answer: a server that cannot read the state of the restore is up, and polling it again
 * would never end.
 */
async function unreadableState(response: Response): Promise<string | null | undefined> {
    try {
        const body: unknown = await response.json();
        const detail = body !== null && typeof body === 'object' ? (body as {detail?: unknown}).detail : null;
        if (detail === null || typeof detail !== 'object' || (detail as {code?: unknown}).code !== 'restore_state_unreadable') return undefined;
        const reason = (detail as {reason?: unknown}).reason;
        return typeof reason === 'string' ? reason : null;
    } catch {
        return undefined;
    }
}

/** Whether a 423 is the instance block (`detail.code` `instance_blocked`), and not another lock. */
async function refusedForTheBlock(response: Response): Promise<boolean> {
    try {
        const body: unknown = await response.json();
        const detail = body !== null && typeof body === 'object' ? (body as {detail?: unknown}).detail : null;
        return detail !== null && typeof detail === 'object' && (detail as {code?: unknown}).code === 'instance_blocked';
    } catch {
        return false;
    }
}

/** The header that carries the restart's one-time ticket to `GET /backup/restore/outcome`: never the URL, which access logs keep. */
export const RESTORE_TICKET_HEADER = 'X-Restore-Ticket';

/**
 * What the restarted server says of the restore. With the restart's one-time ticket (lot B5c) the outcome route
 * answers without a session, which a restore ends, and without `JWT_SECRET` every start too. A 404 there (a ticket
 * expired or used up), or a 401 or a 423 (the route out of reach for this caller), falls back to the status read with
 * the session, where a 401 means the session ended. Any other answer is the server still on its way: `down`.
 */
export async function restoreOutcome(ticket: string | null = null): Promise<RestoreOutcomeRead> {
    if (ticket !== null) {
        try {
            const response = await fetch('/api/v1/backup/restore/outcome', {
                credentials: 'same-origin',
                cache: 'no-store',
                headers: {Accept: 'application/json', [RESTORE_TICKET_HEADER]: ticket},
            });
            if (response.status === 200) {
                const parsed = schemas.RestoreOutcome.safeParse(await response.json());
                if (!parsed.success) return {kind: 'down'};
                // `room`: what the safety backup's room needs, or the numbers of a restore that cancelled itself (L10).
                const {state, reason, waiting, safety_backup_restored, ...room} = parsed.data as RestoreStatus;
                return {kind: 'status', status: {state, reason: reason ?? null, waiting: waiting ?? null, safety_backup_restored: safety_backup_restored ?? false, ...room}};
            }
            if (response.status !== 404 && response.status !== 401 && response.status !== 423) return {kind: 'down'};
        } catch {
            return {kind: 'down'};
        }
    }
    return readStatusWithSession();
}

/** The status read with the session: 401 when it ended (the restore was kept, or LibreFolio runs without `JWT_SECRET`). */
async function readStatusWithSession(): Promise<RestoreOutcomeRead> {
    try {
        const response = await fetch('/api/v1/backup/restore/status', {credentials: 'same-origin', cache: 'no-store', headers: {Accept: 'application/json'}});
        if (response.status === 401) return {kind: 'signed_out'};
        if (response.status === 423) return (await refusedForTheBlock(response)) ? {kind: 'blocked'} : {kind: 'down'};
        if (response.status === 500) {
            const reason = await unreadableState(response);
            return reason === undefined ? {kind: 'down'} : {kind: 'unreadable', reason};
        }
        if (response.status !== 200) return {kind: 'down'};
        const parsed = schemas.RestoreStatus.safeParse(await response.json());
        return parsed.success ? {kind: 'status', status: parsed.data as RestoreStatus} : {kind: 'down'};
    } catch {
        return {kind: 'down'};
    }
}
