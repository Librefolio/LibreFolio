/**
 * Gallery, Settings › Backup, the restore card before anything happens (`settings/restore-card`) and the window of a checked
 * archive, «What this restore would do» (`settings/restore-report`): the archive, the database, the ledger totals, the
 * administrators of the backup, the word to type. `settings/restore-allow` is the same window when the safety backup lacks
 * room: the yellow box above the word lists two backups of galleryFilesBackups.ts, which the restore may delete.
 * `settings/restore-waiting` is the card of a confirmed restore the last start left waiting for that room: the same box, with
 * the restart off until it is ticked. `settings/restore-owner` is the window the confirmation opens on a managed instance, «Who
 * is the owner of this instance?»: the report alone says so (`owner_choice`), the lane's server is not a managed one.
 *
 * Nothing is uploaded, checked or restored for real: the lane holds no archive, and a check of its own would take minutes
 * and stay on the server. The card's reads are answered here — `GET /backup/restore/status` (no restore waiting) and the list
 * of checks waiting for a decision (`GET /backup/restore/stages`: none for the card, one finished for the report), then that
 * check (`GET /backup/restore/stage/{id}`, done, restorable). The report's bodies are the ones `settings/backup.spec.ts`
 * builds (`fakeTheCheck`), with invented, fixed figures, each typed with the generated client's Zod schema, so a contract that
 * moved fails here with Zod's own message. The backup's avatars are answered 404: the window draws the initials. Anything
 * else under `/stage` — a confirmation, a drop, a password check — is refused here and recorded in `problems`.
 *
 * Registered before the first navigation, the routes stay with the page for the whole test; the gallery's outer afterEach
 * drops them once the page has left.
 */
import {schemas} from '../../src/lib/api/generated';
import {GALLERY_BACKUP_LIST} from './galleryFilesBackups';
import type {Page} from './playwright';

const RESTORE_API = '/api/v1/backup/restore';
const RESTORE_STATUS = `${RESTORE_API}/status`;
const RESTORE_WAITING = `${RESTORE_API}/stages`;
const RESTORE_STAGE = `${RESTORE_API}/stage`;

/** The finished check the report shows: fixed, 32 lowercase hex digits (the card refuses any other id). */
export const GALLERY_RESTORE_CHECK_ID = '7a1c3e5f9b2d4c6e8f0a1b3c5d7e9f2a';
/** The backup's administrators, as the report lists them. */
export const GALLERY_RESTORE_ADMINS = ['anna.rossi', 'marco'] as const;

/** The kept backups the restore may delete (`allow`), the newest first, as the report lists them. */
export const GALLERY_RESTORE_TO_ALLOW = GALLERY_BACKUP_LIST.items.slice(1, 3).map((item) => item.job_id);

/** The backup's administrators in the `owner` scene, one of whom becomes the owner: none has the owner's address, so the choice is free. */
export const GALLERY_RESTORE_OWNERS = [...GALLERY_RESTORE_ADMINS, 'giulia'].map((username, index) => ({
    user_id: index + 1,
    username,
    email: `${username}@example.com`,
    owner_email: false,
    administrator: true,
    is_superuser: true,
    is_active: true,
    has_password: true,
}));

/** What the card is shown: no check waiting (`card`), one finished and restorable (`report`; `allow`: with backups to let go;
 * `owner`: with the owner to choose, read by the owner of now), or a confirmed restore that waits for room (`waiting`). */
export type GalleryRestoreScene = 'card' | 'report' | 'allow' | 'owner' | 'waiting';

/** What reached the routes that answer nothing: the test asserts it empty. */
export interface GalleryRestoreServer {
    problems: string[];
}

/** The fixed bodies, checked against the generated schemas. */
export function galleryRestoreBodies(scene: GalleryRestoreScene = 'report') {
    const createdAt = '2026-10-15T09:41:20Z';
    const finishedAt = '2026-10-15T09:41:31Z';
    return {
        status: schemas.RestoreStatus.parse(
            scene === 'waiting'
                ? {
                      state: 'pending',
                      stage_id: GALLERY_RESTORE_CHECK_ID,
                      confirmed_at: '2026-10-15T09:45:03Z',
                      confirmed_by: 'gallery_admin',
                      backup_created_at: '2026-10-15T09:38:02Z',
                      backup_app_version: '1.3.0',
                      action: 'same',
                      waiting: 'no_space',
                      space: {remedy: 'allow_removing_backups', missing_bytes: 31_457_280, allowed: false, backup_ids: GALLERY_RESTORE_TO_ALLOW},
                  }
                : {state: 'none'},
        ),
        waitingNone: schemas.RestoreWaitingList.parse({items: []}),
        waitingOne: schemas.RestoreWaitingList.parse({
            items: [{stage_id: GALLERY_RESTORE_CHECK_ID, status: 'done', created_at: createdAt, finished_at: finishedAt, expires_at: '2026-10-16T09:41:31Z', restorable: true}],
        }),
        check: schemas.RestoreStage.parse({
            stage_id: GALLERY_RESTORE_CHECK_ID,
            status: 'done',
            phase: null,
            done_bytes: 48_234_496,
            total_bytes: 48_234_496,
            created_at: createdAt,
            finished_at: finishedAt,
            error_code: null,
            report: {
                backup_created_at: '2026-10-15T09:38:02Z',
                backup_app_version: '1.3.0',
                app_version: '1.3.0',
                action: 'same',
                migrations: [],
                post_migration_fixes: [],
                tables: {users: {before: 4, after: 3}, brokers: {before: 6, after: 5}, transactions: {before: 1_874, after: 1_702}},
                files: 37,
                files_size: 31_457_280,
                uploads_size: 18_874_368,
                broker_reports_size: 9_437_184,
                database_size: 16_777_216,
                instance_key_included: true,
                encrypted: false,
                secrets_rekeyed: 0,
                secrets_unreadable: {system: 0, user: 0},
                administrators: scene === 'owner' ? GALLERY_RESTORE_OWNERS.map((owner) => owner.username) : [...GALLERY_RESTORE_ADMINS],
                warnings: [],
                blockers: [],
                control_totals: 'same',
                control_totals_differences: [],
                control_totals_differences_count: 0,
                restorable: true,
                expires_at: '2026-10-16T09:41:31Z',
                ...(scene === 'allow' ? {safety_backup_bytes: 48_234_496, backups_to_allow: GALLERY_RESTORE_TO_ALLOW, room_missing: 'certain'} : {}),
                ...(scene === 'owner' ? {owner_choice: {owner_email: 'owner@example.com', forced_user_id: null, may_use_password: true, candidates: GALLERY_RESTORE_OWNERS}} : {}),
            },
        }),
    };
}

/** Play the server's part for the restore card on `page` (see the file header). Call it before the first navigation. */
export async function serveGalleryRestoreScene(page: Page, scene: GalleryRestoreScene): Promise<GalleryRestoreServer> {
    const bodies = galleryRestoreBodies(scene);
    const server: GalleryRestoreServer = {problems: []};
    await page.route(
        (url) => url.pathname === RESTORE_STATUS,
        (route) => (route.request().method() === 'GET' ? route.fulfill({json: bodies.status}) : route.fallback()),
    );
    await page.route(
        (url) => url.pathname === RESTORE_WAITING,
        (route) => (route.request().method() === 'GET' ? route.fulfill({json: scene === 'card' || scene === 'waiting' ? bodies.waitingNone : bodies.waitingOne}) : route.fallback()),
    );
    await page.route(
        (url) => url.pathname === RESTORE_STAGE || url.pathname.startsWith(`${RESTORE_STAGE}/`),
        async (route) => {
            const request = route.request();
            const pathname = new URL(request.url()).pathname;
            const call = `${request.method()} ${pathname}`;
            if (scene !== 'card' && scene !== 'waiting' && call === `GET ${RESTORE_STAGE}/${GALLERY_RESTORE_CHECK_ID}`) return route.fulfill({json: bodies.check});
            // The backup's avatars: none in the archive, so the window draws the initials.
            if (request.method() === 'GET' && pathname.startsWith(`${RESTORE_STAGE}/${GALLERY_RESTORE_CHECK_ID}/avatar/`)) return route.fulfill({status: 404, json: {detail: {code: 'avatar_not_found'}}});
            server.problems.push(`${call}: the gallery never uploads, confirms or drops a restore; refused`);
            return route.fulfill({status: 404, json: {detail: {code: 'restore_stage_not_found', message: 'No check has this id'}}});
        },
    );
    return server;
}
