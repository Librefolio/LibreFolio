// @vitest-environment jsdom
/**
 * ProfileHistoryModal — «Storia del dato» of one voice (plan 68, E6b; the mock's shots 13 and 14): the big chart of the
 * voice from its first day (numbers only), and under it the same table as «Ultime variazioni» with every row of that
 * voice, without the «Dato» column, with the same «Dimentica».
 *
 * Pinned with the profile memory mocked and ECharts stubbed (jsdom has no canvas):
 *   - closed it reads nothing; open, it reads the voice's steps from its first day and the voice's changes;
 *   - a number voice has the chart, with a point per step; a text voice has none;
 *   - «Dimentica» sends the `as_of` of the changes read, tells the page (`onchanged`) and reads again.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const readAssetProfile = vi.fn();
const forgetProfileRows = vi.fn();
const correctProfileRow = vi.fn();
vi.mock('./profileStore', () => ({
    readAssetProfile: (...args: unknown[]) => readAssetProfile(...args),
    forgetProfileRows: (...args: unknown[]) => forgetProfileRows(...args),
    correctProfileRow: (...args: unknown[]) => correctProfileRow(...args),
    loadProfileCatalogue: vi.fn(async () => CATALOGUE),
    profileVoice: (key: string) => CATALOGUE.find((voice) => voice.key === key),
}));
vi.mock('./profileSources', async (original) => ({...((await original()) as object), loadProfileSources: vi.fn(async () => ({borsa_italiana: {name: 'Borsa Italiana', icon: null}}))}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));
vi.mock('$lib/stores/reference/countryStore', () => ({ensureCountriesLoaded: vi.fn(async () => undefined), getCountryInfo: (iso3: string) => ({name: iso3})}));
vi.mock('echarts', () => ({init: () => ({setOption: vi.fn(), resize: vi.fn(), dispose: vi.fn(), on: vi.fn()})}));
vi.mock('$lib/stores/reference/sectorStore', () => ({ensureSectorsLoaded: vi.fn(async () => undefined), getSectorEmoji: () => ''}));
// The Dashboard's area chart is its own subject: here only what it is handed (87 B3)
const area = vi.hoisted(() => ({props: null as null | {data: unknown; dimension: string; highlight: unknown; colorOrder?: readonly string[]}}));
vi.mock('$lib/features/dashboard/AllocationHistoryChart.svelte', () => ({
    default: (_anchor: unknown, props: {data: unknown; dimension: string; highlight: unknown; colorOrder?: readonly string[]}) => {
        area.props = props;
    },
}));

const CATALOGUE = [
    {key: 'yield_gross', shape: 'percentage', groups: ['bond'], volatile: true},
    {key: 'description', shape: 'text', groups: ['identity'], volatile: false},
    {key: 'geography', shape: 'map', groups: ['classification'], volatile: false, map_keys: 'country'},
];

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import ProfileHistoryModal from './ProfileHistoryModal.svelte';
import {countryColors} from '$lib/theme/chartCategories';
import {shadePoles} from '$lib/theme/chartShades';

// The chart's remembered mode is the only storage here. Stubbed so the file owns it: Node 26 ships a global
// `localStorage` that is unavailable without --localstorage-file (as in HeaderToggles.i18n.test.ts).
const storage = new Map<string, string>();
vi.stubGlobal('localStorage', {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => void storage.set(key, value),
    removeItem: (key: string) => void storage.delete(key),
    clear: () => storage.clear(),
});

function change(id: number, key: string) {
    return {
        id,
        key,
        value: '0.0361',
        previous: '0.034',
        has_previous: true,
        source: 'borsa_italiana',
        user_id: null,
        user_name: null,
        user_avatar_url: null,
        read_on: '2026-11-08',
        source_date: null,
        created_at: '2026-11-08T10:00:00Z',
        previous_source: 'user',
        previous_user_id: 3,
        previous_user_name: 'anna',
        previous_read_on: '2026-11-01',
        previous_source_date: null,
    };
}

const STEPS = [
    {date: '2026-10-11', through: '2026-10-31', value: '0.0352', source: 'borsa_italiana', update_id: 1},
    {date: '2026-11-01', through: '2026-11-07', value: '0.034', source: 'user', update_id: 2},
    {date: '2026-11-08', through: '2026-11-19', value: '0.0361', source: 'borsa_italiana', update_id: 3},
];

/** The two reads of the window: the voice's steps (keys: [key]) and its changes (keys: []). */
function answer(key: string, ids: number[], asOf = 'AS-OF-1') {
    return (_id: number, _range: unknown, options: {keys?: string[]}) =>
        Promise.resolve(
            options.keys && options.keys.length
                ? {kind: 'found', asOf, voices: {[key]: key === 'yield_gross' ? STEPS : [{date: '2026-10-01', through: '2026-11-19', value: 'A fund', source: 'user', update_id: 9}]}, changes: null}
                : {kind: 'found', asOf, voices: {}, changes: {items: ids.map((id) => change(id, key)), total: ids.length, page: 0, page_size: 20}},
        );
}

function mount(voiceKey: string, props: Record<string, unknown> = {}) {
    const onchanged = vi.fn();
    const onclose = vi.fn();
    render(ProfileHistoryModal, {props: {open: true, assetId: 7, assetName: 'BTP Valore', voiceKey, onchanged, onclose, ...props}});
    return {onchanged, onclose};
}

beforeAll(async () => {
    await setupI18n('en');
});

beforeEach(() => {
    readAssetProfile.mockReset();
    forgetProfileRows.mockReset();
    correctProfileRow.mockReset();
});

afterEach(() => cleanup());

describe('ProfileHistoryModal', () => {
    it('closed, it reads nothing', () => {
        readAssetProfile.mockImplementation(answer('yield_gross', [3]));
        mount('yield_gross', {open: false});
        expect(readAssetProfile).not.toHaveBeenCalled();
    });

    it('reads the voice from its first day and its changes; a number voice has the chart, the table has no «Dato» column', async () => {
        readAssetProfile.mockImplementation(answer('yield_gross', [3, 2, 1]));
        mount('yield_gross');
        const modal = await screen.findByTestId('profile-history');
        await waitFor(() => expect(modal).toHaveAttribute('data-status', 'ready'));
        expect(modal).toHaveAttribute('data-voice', 'yield_gross');
        // 87 B1 (D-17): the window's title carries the voice's icon
        expect(screen.getByTestId('profile-history-modal').querySelector('#profile-history-title [data-voice-icon="yield_gross"]')).not.toBeNull();

        const calls = readAssetProfile.mock.calls.map((call) => ({range: call[1] as {start: string}, options: call[2] as {keys: string[]; changes?: {key: string; page: number}}}));
        expect(calls.find((call) => call.options.keys.length === 1)).toMatchObject({range: {start: 'min'}, options: {keys: ['yield_gross']}});
        expect(calls.find((call) => call.options.keys.length === 0)?.options.changes).toEqual({key: 'yield_gross', page: 0});

        const chart = screen.getByTestId('profile-history-chart');
        expect(chart).toHaveAttribute('data-point-count', '3');
        expect(chart).toHaveAttribute('data-hand-count', '1');
        // E12: the chart says when it has drawn (chartReady.ts), like every chart of the app: the gallery waits for it
        await waitFor(() => expect(chart).toHaveAttribute('data-chart-ready', 'false'));
        expect(screen.getByTestId('profile-change-what-3')).toBeInTheDocument();
        expect(screen.queryByTestId('dt-header-voice')).toBeNull();
    });

    it.each(['description', 'geography'])('draws no chart for %s, a voice that is not a number: only its table (E6b2)', async (key) => {
        readAssetProfile.mockImplementation(answer(key, [9]));
        mount(key);
        await waitFor(() => expect(screen.getByTestId('profile-history')).toHaveAttribute('data-status', 'ready'));
        expect(screen.queryByTestId('profile-history-chart')).toBeNull();
        expect(screen.getByTestId('profile-change-what-9')).toBeInTheDocument();
    });

    it('forgets with the as_of of the changes read, tells the page and reads again', async () => {
        readAssetProfile.mockImplementation(answer('yield_gross', [3, 2, 1], 'AS-OF-CHANGES'));
        forgetProfileRows.mockResolvedValue({kind: 'forgotten', deleted: 1});
        const {onchanged} = mount('yield_gross');
        await waitFor(() => expect(screen.getByTestId('profile-history')).toHaveAttribute('data-status', 'ready'));
        const before = readAssetProfile.mock.calls.length;

        const row = screen.getByTestId('profile-changes-table').querySelector<HTMLElement>('tr[data-row-id="3"]');
        if (!row) throw new Error('no row 3');
        await fireEvent.contextMenu(row, {clientX: 10, clientY: 10});
        await fireEvent.click(await screen.findByTestId('profile-change-forget-3'));
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));

        await waitFor(() => expect(forgetProfileRows).toHaveBeenCalledWith(7, [3], 'AS-OF-CHANGES'));
        await waitFor(() => expect(onchanged).toHaveBeenCalledTimes(1));
        await waitFor(() => expect(readAssetProfile.mock.calls.length).toBeGreaterThan(before));
    });

    async function openCorrect(id: number) {
        await waitFor(() => expect(screen.getByTestId('profile-history')).toHaveAttribute('data-status', 'ready'));
        const row = screen.getByTestId('profile-changes-table').querySelector<HTMLElement>(`tr[data-row-id="${id}"]`);
        if (!row) throw new Error(`no row ${id}`);
        await fireEvent.contextMenu(row, {clientX: 10, clientY: 10});
        await fireEvent.click(await screen.findByTestId(`profile-change-correct-${id}`));
        return screen.findByTestId('profile-correct');
    }

    it('«Correggi» on a row of a source says the source row stays, and writes nothing until something changes (PF-M2)', async () => {
        readAssetProfile.mockImplementation(answer('yield_gross', [3]));
        mount('yield_gross');
        const correct = await openCorrect(3);
        expect(correct).toHaveAttribute('data-row-id', '3');
        expect(correct).toHaveAttribute('data-source', 'borsa_italiana');
        expect(screen.getByTestId('profile-correct-source-note')).toBeInTheDocument();
        expect(screen.getByTestId('profile-correct-save')).toBeDisabled();
    });

    it('«Correggi» on a row written by hand has no source note; its save sends what changed with the as_of read, tells the page and reads again', async () => {
        const byHand = {...change(3, 'yield_gross'), source: 'user', user_name: 'anna'};
        readAssetProfile.mockImplementation((_id: number, _range: unknown, options: {keys?: string[]}) =>
            Promise.resolve(options.keys && options.keys.length ? {kind: 'found', asOf: 'AS-OF-CHANGES', voices: {yield_gross: STEPS}, changes: null} : {kind: 'found', asOf: 'AS-OF-CHANGES', voices: {}, changes: {items: [byHand], total: 1, page: 0, page_size: 20}}),
        );
        correctProfileRow.mockResolvedValue({kind: 'corrected', rowId: 3});
        const {onchanged} = mount('yield_gross');
        await openCorrect(3);
        expect(screen.queryByTestId('profile-correct-source-note')).toBeNull();
        const reads = readAssetProfile.mock.calls.length;

        await fireEvent.input(screen.getByTestId('profile-correct-value'), {target: {value: '3,7'}});
        await fireEvent.click(screen.getByTestId('profile-correct-save'));

        await waitFor(() => expect(correctProfileRow).toHaveBeenCalledWith(7, 3, {value: '0.037'}, 'AS-OF-CHANGES'));
        await waitFor(() => expect(onchanged).toHaveBeenCalledTimes(1));
        await waitFor(() => expect(readAssetProfile.mock.calls.length).toBeGreaterThan(reads));
        await waitFor(() => expect(screen.queryByTestId('profile-correct')).toBeNull());
    });

    it('closes from its button', async () => {
        readAssetProfile.mockImplementation(answer('yield_gross', [3]));
        const {onclose} = mount('yield_gross');
        await fireEvent.click(await screen.findByTestId('profile-history-close'));
        expect(onclose).toHaveBeenCalledTimes(1);
    });
});

describe('ProfileHistoryModal — a distribution (87 B3)', () => {
    const BEFORE = {CHN: '0.312', IND: '0.244', TWN: '0.236', KOR: '0.208'};
    const AFTER = {CHN: '0.304', IND: '0.231', TWN: '0.257', KOR: '0.208'};
    const GEO_STEPS = [
        {date: '2026-08-31', through: '2026-09-29', value: BEFORE, source: 'justetf', update_id: 1},
        {date: '2026-09-30', through: '2026-11-19', value: AFTER, source: 'justetf', update_id: 2},
    ];
    const geoChange = (id: number, fields: Record<string, unknown>) => ({...change(id, 'geography'), ...fields});
    const ROWS = [geoChange(21, {previous: BEFORE, value: AFTER, read_on: '2026-09-30'}), geoChange(20, {previous: null, has_previous: false, value: BEFORE, read_on: '2026-08-31'})];

    function answerMap(rows: unknown[], steps: unknown[] = GEO_STEPS) {
        return (_id: number, _range: unknown, options: {keys?: string[]}) =>
            Promise.resolve(options.keys && options.keys.length ? {kind: 'found', asOf: 'A', voices: {geography: steps}, changes: null} : {kind: 'found', asOf: 'A', voices: {}, changes: {items: rows, total: rows.length, page: 0, page_size: 20}});
    }

    async function ready() {
        await waitFor(() => expect(screen.getByTestId('profile-history')).toHaveAttribute('data-status', 'ready'));
    }

    beforeEach(() => {
        localStorage.clear();
        area.props = null;
    });

    it('shows the bars of the newest change, and tints its row', async () => {
        readAssetProfile.mockImplementation(answerMap(ROWS));
        mount('geography');
        await ready();
        const chart = screen.getByTestId('profile-map-chart');
        expect(chart).toHaveAttribute('data-mode', 'bars');
        // The bars wait for the history: their colours are its order (87 B3b)
        expect((await screen.findByTestId('profile-map-chart-bars-bar-TWN')).dataset).toMatchObject({before: '23.6', after: '25.7'});
        expect(screen.getByTestId('profile-changes-table')).toHaveAttribute('data-chosen', '21');
        expect(screen.getByTestId('profile-changes-table').querySelector('tr[data-row-id="21"]')).toHaveClass('profile-change-chosen');
        expect(screen.queryByTestId('profile-history-chart'), 'no line chart for a distribution').toBeNull();
    });

    it('a click on a row shows that change', async () => {
        readAssetProfile.mockImplementation(answerMap(ROWS));
        mount('geography');
        await ready();
        const row = screen.getByTestId('profile-changes-table').querySelector<HTMLElement>('tr[data-row-id="20"]');
        if (!row) throw new Error('no row 20');
        await fireEvent.click(row);
        await waitFor(() => expect(screen.getByTestId('profile-changes-table')).toHaveAttribute('data-chosen', '20'));
        expect((await screen.findByTestId('profile-map-chart-bars-bar-CHN')).dataset).toMatchObject({before: '', after: '31.2'});
    });

    it('«Area» hands the whole history to the Dashboard chart, and the choice is remembered', async () => {
        readAssetProfile.mockImplementation(answerMap(ROWS));
        mount('geography');
        await ready();
        await fireEvent.click(screen.getByTestId('profile-map-chart-mode-area'));
        const chart = screen.getByTestId('profile-map-chart');
        await waitFor(() => expect(chart).toHaveAttribute('data-steps', 'ready'));
        expect(chart).toHaveAttribute('data-mode', 'area');
        await waitFor(() => expect(area.props?.data).toHaveLength(2));
        expect(area.props?.dimension).toBe('geo');
        expect(area.props?.highlight, 'the stretch of the change shown').toEqual({from: '2026-09-30', through: '2026-11-19'});
        cleanup();
        mount('geography');
        await ready();
        await waitFor(() => expect(screen.getByTestId('profile-map-chart')).toHaveAttribute('data-mode', 'area'));
    });

    it('the bars and «Area» paint a country alike: both take the order of the whole history (87 B3b)', async () => {
        // After the change CHN weighs most; over the history IND does: both charts follow the history.
        const before = {IND: '0.7', CHN: '0.3'};
        const after = {IND: '0.45', CHN: '0.55'};
        const steps = [
            {date: '2026-08-31', through: '2026-09-29', value: before, source: 'justetf', update_id: 1},
            {date: '2026-09-30', through: '2026-11-19', value: after, source: 'justetf', update_id: 2},
        ];
        readAssetProfile.mockImplementation(answerMap([geoChange(21, {previous: before, value: after, read_on: '2026-09-30'})], steps));
        mount('geography');
        await ready();
        const bars = await screen.findByTestId('profile-map-chart-bars');
        const colours = countryColors(['IND', 'CHN'], false, shadePoles(false, '#ffffff'), bars);
        expect(screen.getByTestId('profile-map-chart-bars-bar-IND')).toHaveAttribute('data-color', colours.get('IND'));
        expect(screen.getByTestId('profile-map-chart-bars-bar-CHN')).toHaveAttribute('data-color', colours.get('CHN'));
        await fireEvent.click(screen.getByTestId('profile-map-chart-mode-area'));
        await waitFor(() => expect(area.props?.colorOrder).toEqual(['IND', 'CHN']));
    });

    it('a single country (a share) has no chart: only its table', async () => {
        readAssetProfile.mockImplementation(answerMap([geoChange(30, {previous: {USA: '1'}, value: {DEU: '1'}})]));
        mount('geography');
        await ready();
        expect(screen.queryByTestId('profile-map-chart')).toBeNull();
        expect(screen.getByTestId('profile-changes-table')).toHaveAttribute('data-chosen', '');
    });
});
