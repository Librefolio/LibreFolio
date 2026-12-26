// @vitest-environment jsdom
/**
 * A restore that waits for the room of its safety backup (lot L10): the card, and the screen after the restart.
 *
 *   - what the card says follows the status's `space`: a yes to give (the box of the confirmation, with the backups the
 *     server names; the restart waits for the tick and carries their ids), room to free, room there now, a yes already
 *     given (the same list, nothing to tick) or no longer enough; without `space`, today's sentence;
 *   - a refused yes brings the list of now, unticked, and says LibreFolio did not restart;
 *   - after the restart, a restore still waiting has a title of its own and never a tick; one that cancelled itself says how
 *     much room it lacked.
 *
 * The seams: `$lib/i18n` renders each key with its values, `backupApi`'s requests are stubs. Never a wording.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {readable, writable} from 'svelte/store';
import {cleanup, fireEvent, render, screen, waitFor, within} from '$test/component';
import RestartOverlay from './RestartOverlay.svelte';
import RestoreCard from './RestoreCard.svelte';
import {getRestoreStatus, listInstanceBackups, requestRestart, type InstanceBackupEntry, type RestoreSpace, type RestoreStatus} from './backupApi';

vi.mock('$lib/i18n', () => {
    const translator = readable((key: string, options?: {values?: Record<string, unknown>}) => (options?.values ? `${key} ${JSON.stringify(options.values)}` : key));
    const plain = readable((value: unknown) => String(value));
    return {_: translator, t: translator, locale: writable('en'), date: plain, time: plain, number: plain, i18nLoading: readable(false), SUPPORTED_LOCALES: ['en'], DEFAULT_LOCALE: 'en'};
});
vi.mock('$lib/api', () => ({zodiosApi: {}, schemas: {}, axiosInstance: {}, ApiError: class ApiError extends Error {}}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
vi.mock('./backupApi', async () => ({
    ...(await vi.importActual<typeof import('./backupApi')>('./backupApi')),
    getRestoreStatus: vi.fn(),
    listInstanceBackups: vi.fn(),
    listWaitingRestoreChecks: vi.fn(() => Promise.resolve([])),
    requestRestart: vi.fn(),
    probeServer: vi.fn(() => Promise.resolve('down')),
}));

const NEWEST = 'a'.repeat(32);
const OLDEST = 'b'.repeat(32);
const LATER = 'c'.repeat(32);
const MISSING = 3 * 1024 * 1024;

const entry = (job_id: string, created_at: string) => ({job_id, created_at, file_size: 2_000, file_name: `librefolio-${job_id.slice(0, 4)}.zip`, origin: 'ui', status: 'done', warnings: []}) as unknown as InstanceBackupEntry;
const KEPT = [entry(NEWEST, '2026-10-15T09:41:00Z'), entry(OLDEST, '2026-10-08T22:00:00Z'), entry(LATER, '2026-10-01T22:00:00Z')];

const space = (fields: Partial<RestoreSpace> = {}): RestoreSpace => ({remedy: 'allow_removing_backups', missing_bytes: MISSING, allowed: false, backup_ids: [NEWEST, OLDEST], ...fields});

function pending(room: RestoreSpace | undefined, fields: Partial<RestoreStatus> = {}): RestoreStatus {
    return {
        state: 'pending',
        stage_id: 'f'.repeat(32),
        confirmed_at: '2026-10-16T11:41:00Z',
        confirmed_by: 'anna.rossi',
        backup_created_at: '2026-09-30T16:12:00Z',
        backup_app_version: '1.4.0',
        action: 'same',
        waiting: 'no_space',
        safety_backup_restored: false,
        ...(room ? {space: room} : {}),
        ...fields,
    } as RestoreStatus;
}

async function card(status: RestoreStatus) {
    vi.mocked(getRestoreStatus).mockResolvedValueOnce(status);
    render(RestoreCard);
    return waitFor(() => screen.getByTestId('restore-pending'));
}

const restart = () => screen.getByTestId('restore-restart');
const tick = () => fireEvent.click(screen.getByTestId('restore-allow-check'));
const listed = (state = 'ready') => waitFor(() => expect(screen.getByTestId('restore-allow')).toHaveAttribute('data-state', state));
const shownIds = () => screen.getAllByTestId('restore-allow-row').map((row) => row.getAttribute('data-job-id'));
const refusal = (status: number, code: string) => Object.assign(new Error(code), {isAxiosError: true, response: {status, data: {detail: {code}}}});

beforeEach(() => {
    vi.mocked(getRestoreStatus).mockReset();
    vi.mocked(requestRestart).mockReset();
    vi.mocked(listInstanceBackups).mockReset().mockResolvedValue(KEPT);
});

afterEach(cleanup);

describe('L10 — the card of a restore that waits for room', () => {
    it.each<[string, RestoreSpace, string]>([
        ['room to free', space({remedy: 'free_space', backup_ids: []}), 'backup.restore.space.free'],
        ['room there now', space({remedy: 'restart', missing_bytes: 0, backup_ids: []}), 'backup.restore.space.now'],
        ['the backups allowed no longer enough', space({remedy: 'free_space', allowed: true}), 'backup.restore.space.allowedShort'],
        ['the backups allowed gone, and room to free', space({remedy: 'free_space', allowed: true, backup_ids: []}), 'backup.restore.space.allowedShort'],
    ])('%s: one sentence, no box, the restart ready and without ids', async (_case, room, key) => {
        const block = await card(pending(room));

        expect(block).toHaveAttribute('data-remedy', room.remedy);
        expect(within(block).getByTestId('restore-waiting')).toHaveTextContent(key);
        expect(screen.queryByTestId('restore-allow')).toBeNull();
        vi.mocked(requestRestart).mockResolvedValueOnce({...pending(room), outcome_ticket: 't'});
        await fireEvent.click(restart());
        expect(vi.mocked(requestRestart).mock.calls).toEqual([[]]);
    });

    it('what lacks is written in the sentence', async () => {
        const block = await card(pending(space({remedy: 'free_space', backup_ids: []})));
        expect(within(block).getByTestId('restore-waiting').textContent).toMatch(/"missing":"[^"]*3[^"]*"/);
    });

    it.each([
        ['no measure', undefined, 'no_space'],
        ['waiting for something else', undefined, 'backup_running'],
    ] as const)('%s: the sentence of the reason, as before', async (_case, room, waiting) => {
        const block = await card(pending(room, {waiting}));

        expect(within(block).getByTestId('restore-waiting')).toHaveTextContent(`backup.restore.waiting.${waiting}`);
        expect(block).toHaveAttribute('data-remedy', '');
        expect(restart()).toBeEnabled();
    });

    it('a yes to give: the backups the server names, the restart after the tick only, with their ids', async () => {
        const block = await card(pending(space()));
        expect(restart(), 'not before the list is read').toBeDisabled();
        await listed();

        expect(shownIds()).toEqual([NEWEST, OLDEST]);
        expect(within(block).getByTestId('restore-allow-notice')).toHaveTextContent('backup.restore.space.askYes');
        expect(within(block).queryByTestId('restore-waiting'), 'said once, in the box').toBeNull();
        expect(restart()).toBeDisabled();
        expect(screen.getByTestId('restore-cancel-pending')).toBeEnabled();

        await tick();
        expect(restart()).toBeEnabled();
        vi.mocked(requestRestart).mockResolvedValueOnce({...pending(space()), outcome_ticket: 't'});
        await fireEvent.click(restart());

        expect(vi.mocked(requestRestart).mock.calls).toEqual([[[NEWEST, OLDEST]]]);
    });

    it('a yes already given: the same list, nothing to tick, the restart ready and without ids', async () => {
        const block = await card(pending(space({remedy: 'restart', missing_bytes: 0, allowed: true})));
        await listed();

        expect(shownIds()).toEqual([NEWEST, OLDEST]);
        expect(within(block).getByTestId('restore-allow-notice')).toHaveTextContent('backup.restore.space.allowed');
        expect(screen.queryByTestId('restore-allow-check')).toBeNull();
        vi.mocked(requestRestart).mockResolvedValueOnce({...pending(space()), outcome_ticket: 't'});
        await fireEvent.click(restart());
        expect(vi.mocked(requestRestart).mock.calls).toEqual([[]]);
    });

    it('none of the backups named is kept any more: the plain sentence, and the restart ready', async () => {
        vi.mocked(listInstanceBackups).mockResolvedValue([]);
        const block = await card(pending(space()));

        await waitFor(() => expect(within(block).getByTestId('restore-waiting')).toHaveTextContent('backup.restore.waiting.no_space'));
        expect(screen.queryByTestId('restore-allow')).toBeNull();
        expect(restart()).toBeEnabled();
    });

    it('a refused yes: the list of now, to read and tick again; the error says LibreFolio did not restart', async () => {
        await card(pending(space()));
        await listed();
        await tick();
        vi.mocked(requestRestart).mockRejectedValueOnce(refusal(409, 'backups_not_removable'));
        vi.mocked(getRestoreStatus).mockResolvedValueOnce(pending(space({backup_ids: [NEWEST, OLDEST, LATER]})));

        await fireEvent.click(restart());

        await waitFor(() => expect(shownIds()).toEqual([NEWEST, OLDEST, LATER]));
        expect(screen.getByTestId('restore-allow-check')).not.toBeChecked();
        expect(restart()).toBeDisabled();
        expect(screen.getByTestId('restore-error')).toHaveTextContent('backup.restore.errors.backups_not_removable_restart');
    });
});

describe('L10 — the screen after the restart', () => {
    const overlay = (status: RestoreStatus, outcome: 'still_pending' | 'rolled_back' = 'still_pending') => render(RestartOverlay, {props: {outcome, status, onBack: vi.fn()}});
    const detail = () => screen.getByTestId('restart-detail').textContent ?? '';
    const title = () => screen.getByRole('heading').textContent ?? '';

    it.each<[string, RestoreSpace | undefined, string]>([
        ['a yes to give', {remedy: 'allow_removing_backups', missing_bytes: MISSING}, 'backup.restore.space.goBack'],
        ['room to free', {remedy: 'free_space', missing_bytes: MISSING}, 'backup.restore.space.free'],
        ['room there now', {remedy: 'restart', missing_bytes: 0}, 'backup.restore.space.now'],
        ['no measure', undefined, 'backup.restore.waiting.no_space'],
    ])('still waiting, %s: its own title, its sentence, no list and no tick', (_case, room, key) => {
        overlay(pending(room));

        expect(title()).toContain('backup.restore.restart.stillWaitingTitle');
        expect(detail()).toContain(key);
        expect(screen.getByTestId('restart-overlay')).toHaveAttribute('data-remedy', room?.remedy ?? '');
        expect(screen.queryByTestId('restore-allow')).toBeNull();
        expect(screen.getByTestId('restart-back')).toBeEnabled();
    });

    it.each<[string, Partial<RestoreStatus>, string]>([
        ['none deleted', {missing_bytes: MISSING}, 'backup.restore.reason.allowed_backups_not_enough_missing'],
        ['some deleted', {removed_backups: 2}, 'backup.restore.reason.allowed_backups_not_enough_removed'],
        ['one that could not be', {missing_bytes: MISSING, stuck_backups: 1}, 'backup.restore.reason.allowed_backups_not_enough_stuck'],
    ])('cancelled itself, %s: the title of a restore that did not go through, and the numbers', (_case, numbers, key) => {
        overlay({state: 'rolled_back', reason: 'allowed_backups_not_enough', waiting: null, safety_backup_restored: false, ...numbers} as RestoreStatus, 'rolled_back');

        expect(title()).toContain('backup.restore.restart.failedTitle');
        expect(detail()).toContain(key);
    });
});
