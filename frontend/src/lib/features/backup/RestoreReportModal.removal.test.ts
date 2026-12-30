// @vitest-environment jsdom
/**
 * RestoreReportModal — the kept backups a restore may delete, and the yes to them (lot L10; component test, Vitest + jsdom).
 *
 * The contract under test, with the real box (`BackupsToRemoveBox`) and the list of the kept backups as the only request:
 *   - `report.backups_to_allow` empty or absent: neither `restore-allow` nor its check, and no request: the window as it was;
 *   - with ids: `restore-allow` lists them in the report's order, `restore-allow-row[data-job-id]`, with their number and size
 *     (`restore-allow-total`, `data-count`, `data-bytes`); a kept backup the report does not name is not listed;
 *   - `restore-confirm` needs both the word and `restore-allow-check`, in either order, and goes off again when the check is
 *     taken away; Enter in the word's field follows the same rule;
 *   - with `room_missing: 'possible'` the check is optional, and `restore-allow-optional` says so: the word alone confirms and
 *     sends no yes, even while the list loads or cannot be read; with the check, the ids are sent as above;
 *   - one download for each row, which hands the browser that backup and changes neither the word, nor the check, nor the
 *     report on screen;
 *   - `onConfirm(ownerUserId, ids)`: the ids of the rows on screen, read once, also through the owner's choice; one of the
 *     report no longer kept is neither listed nor sent, and with none left there is nothing to ask nor to send;
 *   - a list that cannot be read: `data-state="error"`, no check, so no confirmation, and a retry that reads it again.
 *
 * `$lib/i18n` is an identity translator: a case names keys, never a sentence.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {readable, writable} from 'svelte/store';
import {cleanup, fireEvent, render, screen, waitFor, within} from '$test/component';
import {listInstanceBackups, type InstanceBackupEntry, type RestoreStageReport} from './backupApi';
import {notify} from '$lib/stores/app/notify.svelte';
import RestoreReportModal from './RestoreReportModal.svelte';

const WORD = 'violet';

vi.mock('$lib/i18n', () => {
    const translator = readable((key: string) => (key === 'backup.restore.confirm.words' ? 'violet' : key));
    const plain = readable((value: unknown) => String(value));
    return {_: translator, t: translator, locale: writable('en'), date: plain, time: plain, number: plain, i18nLoading: readable(false), SUPPORTED_LOCALES: ['en'], DEFAULT_LOCALE: 'en'};
});

vi.mock('$lib/api', () => ({zodiosApi: {}, schemas: {}, axiosInstance: {}, ApiError: class ApiError extends Error {}}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
vi.mock('./backupApi', async () => ({...(await vi.importActual<typeof import('./backupApi')>('./backupApi')), listInstanceBackups: vi.fn()}));

const NEWEST = 'a'.repeat(32);
const MIDDLE = 'b'.repeat(32);
const OLDEST = 'c'.repeat(32);
const OTHER = 'd'.repeat(32);

function entry(job_id: string, created_at: string, file_size: number, extra: Partial<InstanceBackupEntry> = {}): InstanceBackupEntry {
    return {job_id, created_at, file_size, file_name: `librefolio-${job_id.slice(0, 4)}.zip`, origin: 'ui', status: 'done', warnings: [], ...extra} as unknown as InstanceBackupEntry;
}

/** What the server keeps, in an order that is not the report's, with one backup the report does not name. */
const KEPT = [entry(OTHER, '2026-12-20T08:00:00Z', 5_000), entry(OLDEST, '2026-10-01T08:00:00Z', 1_000, {origin: 'cli', encrypted: true}), entry(NEWEST, '2026-12-01T08:00:00Z', 3_000), entry(MIDDLE, '2026-11-01T08:00:00Z', 2_000, {origin: 'panel', sealed: true, sealed_recipients: ['k1', 'k2']})];

const OWNER = {user_id: 3, username: 'giulia.bianchi', email: 'giulia@example.org', owner_email: true, administrator: true, is_superuser: true, is_active: true, has_password: true};

function report(overrides: Partial<RestoreStageReport> = {}): RestoreStageReport {
    return {
        backup_created_at: '2026-10-15T12:00:00Z',
        backup_app_version: '0.9.0',
        app_version: '0.9.0',
        action: 'same',
        migrations: [],
        post_migration_fixes: [],
        tables: {},
        files: 1,
        files_size: 1,
        database_size: 1,
        instance_key_included: true,
        administrators: ['giulia.bianchi'],
        warnings: ['credentials_from_backup'],
        blockers: [],
        control_totals: 'same',
        control_totals_differences: [],
        control_totals_differences_count: 0,
        restorable: true,
        expires_at: '2026-10-16T12:00:00Z',
        encrypted: false,
        secrets_unreadable: {system: 0, user: 0},
        secrets_rekeyed: 0,
        safety_backup_bytes: 4_000,
        backups_to_allow: [NEWEST, MIDDLE, OLDEST],
        room_missing: 'certain',
        ...overrides,
    } as unknown as RestoreStageReport;
}

function mount(answer: RestoreStageReport = report()) {
    const onConfirm = vi.fn();
    const props = {open: true, report: answer, busy: false, random: () => 0, onConfirm, onDrop: vi.fn(), onClose: vi.fn()};
    return {...render(RestoreReportModal, {props}), props, onConfirm};
}

const button = () => screen.getByTestId('restore-confirm');
const check = () => screen.getByTestId('restore-allow-check') as HTMLInputElement;
const field = () => screen.getByTestId('restore-confirm-input') as HTMLInputElement;
const type = (text: string) => fireEvent.input(field(), {target: {value: text}});
const shownIds = () => screen.getAllByTestId('restore-allow-row').map((row) => row.getAttribute('data-job-id'));
const listed = () => waitFor(() => expect(screen.getByTestId('restore-allow')).toHaveAttribute('data-state', 'ready'));

beforeEach(() => {
    vi.mocked(listInstanceBackups).mockReset().mockResolvedValue(KEPT);
    vi.mocked(notify).mockReset();
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

describe('L10 — nothing to delete', () => {
    it.each<[string, Partial<RestoreStageReport>]>([
        ['an empty list', {backups_to_allow: []}],
        ['a report without the field', {backups_to_allow: undefined}],
    ])('%s: no box, no check, no request; the word alone confirms', async (_case, overrides) => {
        const {onConfirm} = mount(report(overrides));

        expect(screen.queryByTestId('restore-allow')).toBeNull();
        expect(screen.queryByTestId('restore-allow-check')).toBeNull();
        await type(WORD);
        await fireEvent.click(button());

        expect(onConfirm.mock.calls).toEqual([[null]]);
        expect(listInstanceBackups).not.toHaveBeenCalled();
    });

    it('a report that cannot be restored asks for no yes', () => {
        mount(report({restorable: false, blockers: ['no_administrator']}));
        expect(screen.queryByTestId('restore-allow')).toBeNull();
    });
});

describe('L10 — the list and the yes', () => {
    it("the report's backups, in its order, with their number, their size, where they come from and their kind", async () => {
        mount();
        await listed();

        expect(shownIds()).toEqual([NEWEST, MIDDLE, OLDEST]);
        const total = screen.getByTestId('restore-allow-total');
        expect([total.getAttribute('data-count'), total.getAttribute('data-bytes')]).toEqual(['3', '6000']);
        const [newest, middle, oldest] = screen.getAllByTestId('restore-allow-row');
        expect(newest).toHaveTextContent('backup.list.origin.ui');
        expect(newest).toHaveTextContent('backup.list.kind.clear');
        expect(middle).toHaveTextContent('backup.list.origin.panel');
        expect(middle).toHaveTextContent('backup.list.kind.sealedFor');
        expect(oldest).toHaveTextContent('backup.list.origin.cli');
        expect(oldest).toHaveTextContent('backup.list.kind.password');
    });

    it('the button needs the word and the check together, and goes off again without the check', async () => {
        const {onConfirm} = mount();
        await listed();

        await type(WORD);
        expect(button(), 'the word alone').toBeDisabled();
        await fireEvent.keyDown(field(), {key: 'Enter'});
        expect(onConfirm, 'Enter confirmed without the check').not.toHaveBeenCalled();

        await fireEvent.click(check());
        expect(button(), 'the word and the check').toBeEnabled();
        await fireEvent.click(check());
        expect(button(), 'the check taken away').toBeDisabled();

        await fireEvent.click(check());
        await type('');
        expect(button(), 'the check alone').toBeDisabled();
    });

    it('while the list is on its way there is no check, and the word confirms nothing', async () => {
        vi.mocked(listInstanceBackups).mockReturnValue(new Promise(() => undefined));
        mount();
        await type(WORD);

        expect(screen.getByTestId('restore-allow')).toHaveAttribute('data-state', 'loading');
        expect(screen.queryByTestId('restore-allow-check')).toBeNull();
        expect(button()).toBeDisabled();
    });

    it('a list that cannot be read: no check, no confirmation, and a retry that reads it again', async () => {
        vi.mocked(listInstanceBackups).mockRejectedValueOnce(new Error('down'));
        mount();
        await waitFor(() => expect(screen.getByTestId('restore-allow')).toHaveAttribute('data-state', 'error'));
        await type(WORD);
        expect(screen.queryByTestId('restore-allow-check')).toBeNull();
        expect(button()).toBeDisabled();

        await fireEvent.click(screen.getByTestId('restore-allow-retry'));
        await listed();

        expect(shownIds()).toEqual([NEWEST, MIDDLE, OLDEST]);
    });

    it('busy: the yes cannot change', async () => {
        const {rerender, props} = mount();
        await listed();
        await rerender({...props, busy: true});
        expect(check()).toBeDisabled();
    });
});

describe('L10 — the room only may lack', () => {
    const possible = () => mount(report({room_missing: 'possible'}));

    it('the word alone confirms, and no yes is sent', async () => {
        const {onConfirm} = possible();
        await listed();
        expect(screen.getByTestId('restore-allow-optional')).toBeInTheDocument();
        await type(WORD);
        await fireEvent.click(button());
        expect(onConfirm.mock.calls).toEqual([[null]]);
    });

    it('with the check, the ids are sent; taken away, none', async () => {
        const {onConfirm} = possible();
        await listed();
        await type(WORD);
        await fireEvent.click(check());
        await fireEvent.click(button());
        await fireEvent.click(check());
        await fireEvent.click(button());
        expect(onConfirm.mock.calls).toEqual([[null, [NEWEST, MIDDLE, OLDEST]], [null]]);
    });

    it.each<[string, () => Promise<InstanceBackupEntry[]>]>([
        ['still loading', () => new Promise(() => undefined)],
        ['not read', () => Promise.reject(new Error('down'))],
    ])('the list %s: the word still confirms', async (_case, answer) => {
        vi.mocked(listInstanceBackups).mockImplementation(answer);
        possible();
        await type(WORD);
        expect(button()).toBeEnabled();
    });

    it.each(['certain', null, undefined])('%s: no such line, and the check is needed', async (room_missing) => {
        mount(report({room_missing} as Partial<RestoreStageReport>));
        await listed();
        await type(WORD);
        expect(screen.queryByTestId('restore-allow-optional')).toBeNull();
        expect(button()).toBeDisabled();
    });
});

describe('L10 — the download of a row', () => {
    it('one for each row: the browser gets that backup, and the word, the check and the list stay', async () => {
        const followed: string[] = [];
        vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
            followed.push(this.getAttribute('href') ?? '');
        });
        const {onConfirm} = mount();
        await listed();
        await type(WORD);
        await fireEvent.click(check());

        const rows = screen.getAllByTestId('restore-allow-row');
        for (const row of rows) await fireEvent.click(within(row).getByTestId('restore-allow-download'));

        expect(followed).toEqual([NEWEST, MIDDLE, OLDEST].map((id) => `/api/v1/backup/instance/jobs/${id}/file`));
        expect(vi.mocked(notify).mock.calls.map(([event]) => event.name)).toEqual(Array(3).fill('backup.download.started'));
        expect([field().value, check().checked, listInstanceBackups]).toEqual([WORD, true, listInstanceBackups]);
        expect(listInstanceBackups).toHaveBeenCalledTimes(1);
        expect(button()).toBeEnabled();
        expect(onConfirm).not.toHaveBeenCalled();
    });
});

describe('L10 — what the confirmation sends', () => {
    it('the ids on screen, those read when the window opened', async () => {
        const {onConfirm} = mount();
        await listed();
        vi.mocked(listInstanceBackups).mockResolvedValue([]);
        await fireEvent.click(check());
        await type(WORD);
        await fireEvent.click(button());

        expect(onConfirm.mock.calls).toEqual([[null, [NEWEST, MIDDLE, OLDEST]]]);
        expect(listInstanceBackups, 'read again behind the list on screen').toHaveBeenCalledTimes(1);
    });

    it('a backup of the report no longer kept is neither listed nor sent', async () => {
        vi.mocked(listInstanceBackups).mockResolvedValue(KEPT.filter((kept) => kept.job_id !== MIDDLE));
        const {onConfirm} = mount();
        await listed();
        expect(shownIds()).toEqual([NEWEST, OLDEST]);
        await fireEvent.click(check());
        await type(WORD);
        await fireEvent.click(button());

        expect(onConfirm.mock.calls).toEqual([[null, [NEWEST, OLDEST]]]);
    });

    it('none of them kept any more: nothing to ask, and nothing sent', async () => {
        vi.mocked(listInstanceBackups).mockResolvedValue([KEPT[0]]);
        const {onConfirm} = mount();
        await waitFor(() => expect(screen.queryByTestId('restore-allow')).toBeNull());
        await type(WORD);
        await fireEvent.click(button());

        expect(onConfirm.mock.calls).toEqual([[null]]);
    });

    it("with an owner to choose, the ids go with the owner's account", async () => {
        const {onConfirm} = mount(report({owner_choice: {owner_email: 'giulia@example.org', forced_user_id: OWNER.user_id, may_use_password: false, candidates: [OWNER]}}));
        await listed();
        await fireEvent.click(check());
        await type(WORD);
        await fireEvent.click(button());
        expect(onConfirm).not.toHaveBeenCalled();
        await fireEvent.click(screen.getByTestId('owner-choice-confirm'));

        expect(onConfirm.mock.calls).toEqual([[OWNER.user_id, [NEWEST, MIDDLE, OLDEST]]]);
    });

    it("with the owner's password too, the ids go before it", async () => {
        const {onConfirm} = mount(report({owner_choice: {owner_email: 'giulia@example.org', forced_user_id: OWNER.user_id, may_use_password: true, candidates: [OWNER]}}));
        await listed();
        await fireEvent.click(check());
        await type(WORD);
        await fireEvent.click(button());
        await fireEvent.input(screen.getByTestId('owner-choice-password'), {target: {value: 'the password of then'}});
        await fireEvent.click(screen.getByTestId('owner-choice-confirm'));

        expect(onConfirm.mock.calls).toEqual([[OWNER.user_id, [NEWEST, MIDDLE, OLDEST], 'the password of then']]);
    });
});
