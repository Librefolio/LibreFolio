// @vitest-environment jsdom
/**
 * ProfileChangesPanel — «Ultime variazioni» on the «Profilo» tab (plan 68, E6a; round 40: folded and closed).
 *
 * Pinned here, with the profile memory mocked (the table's own behaviour is `ProfileChangesTable.test.ts`):
 *   - closed at first, it reads nothing; opened, it reads the changes only (`keys: []`, `changes: {page: 0}`) and
 *     publishes its state (`data-status`, `data-busy`);
 *   - «Dimentica» sends the `as_of` of the read that showed the rows, then tells the tab (`onchanged`) and reads again;
 *   - a refusal (`newer`, `not_found`) reads again too, and says so; nothing is lost silently;
 *   - a page emptied by a forget falls back to the one before.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const readAssetProfile = vi.fn();
const forgetProfileRows = vi.fn();
const notify = vi.fn();
vi.mock('./profileStore', () => ({readAssetProfile: (...args: unknown[]) => readAssetProfile(...args), forgetProfileRows: (...args: unknown[]) => forgetProfileRows(...args)}));
vi.mock('./profileSources', async (original) => ({...((await original()) as object), loadProfileSources: vi.fn(async () => ({justetf: {name: 'justETF', icon: null}}))}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: (...args: unknown[]) => notify(...args)}));
vi.mock('$lib/stores/reference/countryStore', () => ({ensureCountriesLoaded: vi.fn(async () => undefined), getCountryInfo: (iso3: string) => ({name: iso3})}));
vi.mock('$lib/stores/reference/sectorStore', () => ({ensureSectorsLoaded: vi.fn(async () => undefined), getSectorEmoji: () => ''}));
// The Dashboard's area chart is its own subject: here only what it is handed (87 B3)
const area = vi.hoisted(() => ({props: null as null | {data: unknown}}));
vi.mock('$lib/features/dashboard/AllocationHistoryChart.svelte', () => ({
    default: (_anchor: unknown, props: {data: unknown}) => {
        area.props = props;
    },
}));

import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import type {ProfileVoice} from './profileStore';
import ProfileChangesPanel from './ProfileChangesPanel.svelte';

// The chart's remembered mode is the only storage here. Stubbed so the file owns it: Node 26 ships a global
// `localStorage` that is unavailable without --localstorage-file (as in HeaderToggles.i18n.test.ts).
const storage = new Map<string, string>();
vi.stubGlobal('localStorage', {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => void storage.set(key, value),
    removeItem: (key: string) => void storage.delete(key),
    clear: () => storage.clear(),
});

const VOICES: Record<string, ProfileVoice> = {ter: {key: 'ter', shape: 'percentage', groups: ['costs'], volatile: false} as unknown as ProfileVoice};

function change(id: number) {
    return {
        id,
        key: 'ter',
        value: '0.0014',
        previous: null,
        has_previous: false,
        source: 'justetf',
        user_name: null,
        user_avatar_url: null,
        read_on: '2026-11-08',
        source_date: null,
        previous_source: null,
        previous_user_name: null,
        previous_read_on: null,
        previous_source_date: null,
    };
}

function page(ids: number[], total = ids.length, number = 0, asOf = 'AS-OF-1') {
    return {kind: 'found', asOf, voices: {}, changes: {items: ids.map(change), total, page: number, page_size: 20}};
}

function mount(props: Record<string, unknown> = {}) {
    const onchanged = vi.fn();
    render(ProfileChangesPanel, {props: {assetId: 7, voices: VOICES, onchanged, ...props}});
    return {onchanged};
}

async function open() {
    await fireEvent.click(screen.getByTestId('profile-changes-toggle'));
    await waitFor(() => expect(screen.getByTestId('profile-changes-panel')).toHaveAttribute('data-status', 'ready'));
}

async function forgetRow(rowId: string) {
    const row = screen.getByTestId('profile-changes-table').querySelector<HTMLElement>(`tr[data-row-id="${rowId}"]`);
    if (!row) throw new Error(`no row ${rowId}`);
    await fireEvent.contextMenu(row, {clientX: 10, clientY: 10});
    await fireEvent.click(await screen.findByTestId(`profile-change-forget-${rowId}`));
    await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
}

beforeAll(async () => {
    await setupI18n('en');
});

beforeEach(() => {
    readAssetProfile.mockReset();
    forgetProfileRows.mockReset();
    notify.mockReset();
});

afterEach(() => cleanup());

describe('ProfileChangesPanel', () => {
    it('is closed at first and reads nothing; opened, it reads the changes only', async () => {
        readAssetProfile.mockResolvedValue(page([2, 1]));
        mount();
        expect(screen.getByTestId('profile-changes-panel')).toHaveAttribute('data-open', 'false');
        expect(readAssetProfile).not.toHaveBeenCalled();

        await open();

        expect(readAssetProfile).toHaveBeenCalledTimes(1);
        const [assetId, , options] = readAssetProfile.mock.calls[0] as [number, unknown, {keys: string[]; changes: {page: number}}];
        expect(assetId).toBe(7);
        expect(options).toEqual({keys: [], changes: {page: 0}});
        expect(screen.getByTestId('profile-change-what-2')).toBeInTheDocument();
    });

    it('forgets with the as_of of the read that showed the row, tells the tab, and reads again', async () => {
        readAssetProfile.mockResolvedValueOnce(page([2, 1], 2, 0, 'AS-OF-SHOWN')).mockResolvedValue(page([1], 1, 0, 'AS-OF-2'));
        forgetProfileRows.mockResolvedValue({kind: 'forgotten', deleted: 1});
        const {onchanged} = mount();
        await open();

        await forgetRow('2');

        await waitFor(() => expect(forgetProfileRows).toHaveBeenCalledWith(7, [2], 'AS-OF-SHOWN'));
        await waitFor(() => expect(onchanged).toHaveBeenCalledTimes(1));
        await waitFor(() => expect(readAssetProfile).toHaveBeenCalledTimes(2));
        await waitFor(() => expect(screen.queryByTestId('profile-change-what-2')).toBeNull());
        expect(notify.mock.calls.at(-1)?.[0]).toMatchObject({name: 'asset.profile.changes.forgotten', detail: {asset_id: 7, deleted: 1}});
    });

    it('reads again and says so when the server refuses the forget', async () => {
        readAssetProfile.mockResolvedValue(page([2, 1]));
        forgetProfileRows.mockResolvedValue({kind: 'newer', updateIds: [2]});
        const {onchanged} = mount();
        await open();

        await forgetRow('2');

        await waitFor(() => expect(readAssetProfile).toHaveBeenCalledTimes(2));
        expect(notify.mock.calls.at(-1)?.[0]).toMatchObject({name: 'asset.profile.changes.refused', detail: {asset_id: 7, reason: 'newer'}});
        expect(onchanged).toHaveBeenCalledTimes(1);
    });

    it('pages with the size of the server’s answer (CF-2)', async () => {
        const answer = page([11, 10], 7);
        answer.changes.page_size = 2;
        readAssetProfile.mockResolvedValue(answer);
        mount();
        await fireEvent.click(screen.getByTestId('profile-changes-toggle'));
        await waitFor(() => expect(screen.getByTestId('profile-changes-pager')).toHaveAttribute('data-to', '2'));
    });

    it('falls back to the page before when a forget empties the last one', async () => {
        readAssetProfile
            .mockResolvedValueOnce(page([5], 21, 0))
            .mockResolvedValueOnce(page([1], 21, 1))
            .mockResolvedValueOnce(page([], 20, 1))
            .mockResolvedValue(page([5], 20, 0));
        forgetProfileRows.mockResolvedValue({kind: 'forgotten', deleted: 1});
        mount();
        await open();
        await fireEvent.click(within(screen.getByTestId('profile-changes-pager')).getByTestId('pagination-next'));
        await waitFor(() => expect(screen.getByTestId('profile-change-what-1')).toBeInTheDocument());

        await forgetRow('1');

        // Twenty changes left, one page: the first page again, and no page selector any more
        await waitFor(() => expect(screen.getByTestId('profile-change-what-5')).toBeInTheDocument());
        expect(screen.queryByTestId('profile-changes-pager')).toBeNull();
        const pages = readAssetProfile.mock.calls.map((call) => (call[2] as {changes: {page: number}}).changes.page);
        expect(pages).toEqual([0, 1, 1, 0]);
    });
});

describe('ProfileChangesPanel — «Mostra il grafico» of a distribution (87 B3)', () => {
    const GEOGRAPHY = {key: 'geography', shape: 'map', map_keys: 'country', groups: ['classification'], volatile: false} as unknown as ProfileVoice;
    const BEFORE = {USA: '0.5', DEU: '0.2', GBR: '0.15', JPN: '0.15'};
    const AFTER = {USA: '0.55', DEU: '0.15', GBR: '0.15', JPN: '0.15'};

    beforeEach(() => {
        localStorage.clear();
        area.props = null;
    });

    it("opens the chart under the row from its button, which reads the distribution's history once: the bars take their colours from it, «Area» draws it", async () => {
        const rows = [{...change(40), key: 'geography', previous: BEFORE, has_previous: true, value: AFTER, previous_source: 'justetf'}, change(39)];
        readAssetProfile.mockImplementation((_id: number, _range: unknown, options: {keys: string[]}) =>
            Promise.resolve(
                options.keys.length ? {kind: 'found', asOf: 'A', voices: {geography: [{date: '2026-11-08', through: '2026-11-19', value: AFTER, source: 'justetf', update_id: 1}]}, changes: null} : {kind: 'found', asOf: 'A', voices: {}, changes: {items: rows, total: 2, page: 0, page_size: 20}},
            ),
        );
        mount({voices: {...VOICES, geography: GEOGRAPHY}});
        await open();
        expect(screen.queryByTestId('profile-change-chart-39'), 'a figure has no chart under its row').toBeNull();
        expect(screen.queryByTestId('dt-row-detail-40')).toBeNull();

        await fireEvent.click(screen.getByTestId('profile-change-chart-40'));
        expect(screen.getByTestId('dt-row-detail-40')).toBeInTheDocument();
        // The bars wait for the history, read once when the chart opens: their colours are its order (87 B3b)
        expect((await screen.findByTestId('profile-map-chart-40-bars-bar-USA')).dataset).toMatchObject({before: '50', after: '55'});
        expect(readAssetProfile, 'the changes, then the history of the distribution').toHaveBeenCalledTimes(2);
        const [, range, options] = readAssetProfile.mock.calls[1] as [number, {start: string}, {keys: string[]}];
        expect(range.start).toBe('min');
        expect(options).toEqual({keys: ['geography']});

        await fireEvent.click(screen.getByTestId('profile-map-chart-40-mode-area'));
        expect(screen.getByTestId('profile-map-chart-40')).toHaveAttribute('data-steps', 'ready');
        expect(readAssetProfile, '«Area» draws the history already read').toHaveBeenCalledTimes(2);

        await fireEvent.click(screen.getByTestId('profile-change-chart-40'));
        expect(screen.queryByTestId('dt-row-detail-40')).toBeNull();
    });
});
