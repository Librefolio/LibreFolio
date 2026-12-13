/**
 * Gallery, Settings › Backup, the restore card before anything happens (`settings/restore-card`) and the window of a checked
 * archive, «What this restore would do» (`settings/restore-report`): the archive, the database, the ledger totals, the
 * administrators of the backup, the word to type.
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
import type {Page} from './playwright';

const RESTORE_API = '/api/v1/backup/restore';
const RESTORE_STATUS = `${RESTORE_API}/status`;
const RESTORE_WAITING = `${RESTORE_API}/stages`;
const RESTORE_STAGE = `${RESTORE_API}/stage`;

/** The finished check the report shows: fixed, 32 lowercase hex digits (the card refuses any other id). */
export const GALLERY_RESTORE_CHECK_ID = '7a1c3e5f9b2d4c6e8f0a1b3c5d7e9f2a';
/** The backup's administrators, as the report lists them. */
export const GALLERY_RESTORE_ADMINS = ['anna.rossi', 'marco'] as const;

/** What the card is shown: no check waiting (`card`), or one finished and restorable (`report`). */
export type GalleryRestoreScene = 'card' | 'report';

/** What reached the routes that answer nothing: the test asserts it empty. */
export interface GalleryRestoreServer {
    problems: string[];
}

/** The fixed bodies, checked against the generated schemas. */
export function galleryRestoreBodies() {
    const createdAt = '2026-10-15T09:41:20Z';
    const finishedAt = '2026-10-15T09:41:31Z';
    return {
        status: schemas.RestoreStatus.parse({state: 'none'}),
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
                backup_origin: 'ui',
                backup_revision: '005_release_1_3_0',
                app_version: '1.3.0',
                head_revision: '005_release_1_3_0',
                action: 'same',
                migrations: [],
                post_migration_fixes: [],
                tables: {users: {before: 4, after: 3}, brokers: {before: 6, after: 5}, transactions: {before: 1_874, after: 1_702}},
                foreign_key_violations_before: 0,
                foreign_key_violations_after: 0,
                files: 37,
                files_size: 31_457_280,
                uploads_size: 18_874_368,
                broker_reports_size: 9_437_184,
                database_size: 16_777_216,
                instance_key_included: true,
                encrypted: false,
                secrets_rekeyed: 0,
                secrets_unreadable: {system: 0, user: 0},
                administrators: [...GALLERY_RESTORE_ADMINS],
                warnings: [],
                blockers: [],
                control_totals: 'same',
                control_totals_differences: [],
                control_totals_differences_count: 0,
                restorable: true,
                expires_at: '2026-10-16T09:41:31Z',
            },
        }),
    };
}

/** Play the server's part for the restore card on `page` (see the file header). Call it before the first navigation. */
export async function serveGalleryRestoreScene(page: Page, scene: GalleryRestoreScene): Promise<GalleryRestoreServer> {
    const bodies = galleryRestoreBodies();
    const server: GalleryRestoreServer = {problems: []};
    await page.route(
        (url) => url.pathname === RESTORE_STATUS,
        (route) => (route.request().method() === 'GET' ? route.fulfill({json: bodies.status}) : route.fallback()),
    );
    await page.route(
        (url) => url.pathname === RESTORE_WAITING,
        (route) => (route.request().method() === 'GET' ? route.fulfill({json: scene === 'report' ? bodies.waitingOne : bodies.waitingNone}) : route.fallback()),
    );
    await page.route(
        (url) => url.pathname === RESTORE_STAGE || url.pathname.startsWith(`${RESTORE_STAGE}/`),
        async (route) => {
            const request = route.request();
            const pathname = new URL(request.url()).pathname;
            const call = `${request.method()} ${pathname}`;
            if (scene === 'report' && call === `GET ${RESTORE_STAGE}/${GALLERY_RESTORE_CHECK_ID}`) return route.fulfill({json: bodies.check});
            // The backup's avatars: none in the archive, so the window draws the initials.
            if (request.method() === 'GET' && pathname.startsWith(`${RESTORE_STAGE}/${GALLERY_RESTORE_CHECK_ID}/avatar/`)) return route.fulfill({status: 404, json: {detail: {code: 'avatar_not_found'}}});
            server.problems.push(`${call}: the gallery never uploads, confirms or drops a restore; refused`);
            return route.fulfill({status: 404, json: {detail: {code: 'restore_stage_not_found', message: 'No check has this id'}}});
        },
    );
    return server;
}
