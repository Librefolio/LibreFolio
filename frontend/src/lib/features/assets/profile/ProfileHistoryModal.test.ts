// @vitest-environment jsdom
/**
 * ProfileHistoryModal — «Storia del dato» of one voice (plan 68, E6b; the mock's shots 13 and 14): the big chart of the
 * voice from its first day (numbers only), and under it the same table as «Ultime variazioni» with every row of that
 * voice, without the «Dato» column, with the same «Dimentica».
 *
 * Pinned with the profile memory mocked and ECharts stubbed (jsdom has no canvas):
 *   - closed it reads nothing; open, it reads the voice's steps from its first day and the voice's changes;
 *   - every voice has its lane (PF-T3); a number voice has the line chart too, with a point per step;
 *   - «Dimentica» sends the `as_of` of the changes read, tells the page (`onchanged`) and reads again;
 *   - the legend has one entry for each sign, the sources' names in a row, and the lane is handed the words of its pill: the
 *     day chosen, or «value from before the profile» with no date (GR-8, GR-D42, GR-D46).
 */
import {get} from 'svelte/store';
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
vi.mock('$lib/stores/reference/countryStore', () => ({ensureCountriesLoaded: vi.fn(async () => undefined), getCountryInfo: (iso3: string) => ({name: iso3 === 'IRL' ? 'Ireland' : iso3})}));
// isDisposed: the shared host's first-render stability pass asks it (FS-C4).
vi.mock('echarts', () => ({init: () => ({setOption: vi.fn(), resize: vi.fn(), dispose: vi.fn(), on: vi.fn(), isDisposed: () => false})}));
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
    {key: 'domicile', shape: 'country', groups: ['fund'], volatile: false},
];

import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import {_} from '$lib/i18n';
import {uiLocale} from '$lib/stores/app/uiLocale';
import ProfileHistoryModal from './ProfileHistoryModal.svelte';
import {formatProfileDay} from './profileTabState';
import {countryColors} from '$lib/theme/chartCategories';
import {shadePoles} from '$lib/theme/chartShades';

// The lane timeline is its own subject (PF-T1, drawn on ECharts): here what it is handed, and its click on a mark
const lanes = vi.hoisted(() => ({
    props: null as null | {
        lanes: Array<{id: string; segments?: Array<{kind: string; text?: string; who?: string; whoName?: string}>; marks?: Array<{day: string; who: string}>}>;
        start: string;
        end: string;
        period?: {from: string; to: string};
        cursor?: string;
        cursorLabel?: string;
        oncursor?: (day: string) => void;
    },
}));
vi.mock('$lib/components/charts/TimelineLanesChart.svelte', () => ({
    default: (_anchor: unknown, props: NonNullable<typeof lanes.props>) => {
        lanes.props = props;
    },
}));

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
        user_name: null,
        user_avatar_url: null,
        read_on: '2026-11-08',
        source_date: null,
        previous_source: 'user',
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
    lanes.props = null;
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

    it.each(['description', 'geography'])('draws no line chart for %s, a voice that is not a number: its lane and its table (E6b2)', async (key) => {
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

describe('ProfileHistoryModal — the lane of the datum (PF-T3)', () => {
    const TEXT_STEPS = [
        {date: '2026-08-14', through: '2026-09-30', value: 'A world fund', source: 'justetf', update_id: 11},
        {date: '2026-10-01', through: '2026-12-16', value: 'A world fund, sampled', source: 'user', update_id: 12},
    ];
    // The row written by hand on 08/11 says it is true from 01/10
    const TEXT_ROWS = [
        {...change(12, 'description'), value: 'A world fund, sampled', previous: 'A world fund', source: 'user', read_on: '2026-10-01', created_at: '2026-11-08T10:00:00Z'},
        {...change(11, 'description'), value: 'A world fund', previous: null, has_previous: false, source: 'justetf', read_on: '2026-08-14'},
    ];

    beforeEach(() => {
        readAssetProfile.mockImplementation((_id: number, _range: unknown, options: {keys?: string[]}) =>
            Promise.resolve(options.keys && options.keys.length ? {kind: 'found', asOf: 'A', voices: {description: TEXT_STEPS}, changes: null} : {kind: 'found', asOf: 'A', voices: {}, changes: {items: TEXT_ROWS, total: 2, page: 0, page_size: 20}}),
        );
    });

    async function ready() {
        await waitFor(() => expect(screen.getByTestId('profile-history')).toHaveAttribute('data-status', 'ready'));
        await waitFor(() => expect(lanes.props).not.toBeNull());
    }
    const table = () => screen.getByTestId('profile-changes-table');
    const row = (id: number) => {
        const found = table().querySelector<HTMLElement>(`tr[data-row-id="${id}"]`);
        if (!found) throw new Error(`no row ${id}`);
        return found;
    };

    it('shows a text with two values as two bands with their texts, a mark on the day each is true from', async () => {
        mount('description', {period: {start: '2026-09-01', end: '2026-12-16', all: false}});
        await ready();
        const lane = lanes.props!.lanes[0];
        expect(lane.segments?.map((segment) => segment.text)).toEqual(['A world fund', 'A world fund, sampled']);
        // by hand, at its «true from», not at the day it was written
        expect(lane.marks?.map((mark) => [mark.day, mark.who])).toEqual([
            ['2026-08-14', 'source'],
            ['2026-10-01', 'hand'],
        ]);
        expect(lanes.props!.start).toBe('2026-08-14');
        expect(lanes.props!.period).toEqual({from: '2026-09-01', to: '2026-12-16'});
    });

    it('a click on a row of the table moves the cursor to its mark, and tints the row', async () => {
        mount('description');
        await ready();
        expect(lanes.props!.cursor).toBeUndefined();
        await fireEvent.click(row(11));
        await waitFor(() => expect(lanes.props!.cursor).toBe('2026-08-14'));
        expect(table()).toHaveAttribute('data-chosen', '11');
    });

    it('a click on a mark picks its row', async () => {
        mount('description');
        await ready();
        lanes.props!.oncursor!('2026-10-01');
        await waitFor(() => expect(table()).toHaveAttribute('data-chosen', '12'));
        expect(lanes.props!.cursor).toBe('2026-10-01');
    });

    it('the rows are reached from the keyboard: Enter chooses one (PF-D24)', async () => {
        mount('description');
        await ready();
        expect(row(11)).toHaveAttribute('tabindex', '0');
        await fireEvent.keyDown(row(11), {key: 'Enter'});
        await waitFor(() => expect(lanes.props!.cursor).toBe('2026-08-14'));
    });

    it('another voice draws no lane until its own steps are read: never the previous voice’s under its name', async () => {
        const onchanged = vi.fn();
        const view = render(ProfileHistoryModal, {props: {open: true, assetId: 7, assetName: 'BTP Valore', voiceKey: 'description', onchanged}});
        await ready();
        readAssetProfile.mockImplementation(() => new Promise(() => {}));
        await view.rerender({voiceKey: 'yield_gross'});
        await waitFor(() => expect(screen.getByTestId('profile-history')).toHaveAttribute('data-status', 'loading'));
        expect(screen.queryByTestId('profile-history-lane')).toBeNull();
        expect(screen.queryByTestId('profile-history-chart')).toBeNull();
    });

    it('writes a country by its name in the band', async () => {
        readAssetProfile.mockImplementation((_id: number, _range: unknown, options: {keys?: string[]}) =>
            Promise.resolve(
                options.keys && options.keys.length
                    ? {kind: 'found', asOf: 'A', voices: {domicile: [{date: '2026-10-01', through: '2026-12-16', value: 'IRL', source: 'justetf', update_id: 4}]}, changes: null}
                    : {kind: 'found', asOf: 'A', voices: {}, changes: {items: [], total: 0, page: 0, page_size: 20}},
            ),
        );
        mount('domicile');
        await ready();
        await waitFor(() => expect(lanes.props!.lanes[0].segments?.[0].text).toBe('Ireland'));
    });

    it('a number keeps its line chart under the lane', async () => {
        readAssetProfile.mockImplementation(answer('yield_gross', [3]));
        mount('yield_gross');
        await ready();
        const lane = screen.getByTestId('profile-history-lane');
        const chart = screen.getByTestId('profile-history-chart');
        expect(lane.compareDocumentPosition(chart) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
        expect(lanes.props!.lanes[0].segments).toHaveLength(3);
    });
});

describe('ProfileHistoryModal — the lane of a distribution (PF-T3)', () => {
    const FIRST = {CHN: '0.6', IND: '0.4'};
    const SECOND = {CHN: '0.5', IND: '0.5'};
    const STEPS_MAP = [
        {date: '2026-08-31', through: '2026-09-29', value: FIRST, source: 'justetf', update_id: 1},
        {date: '2026-09-30', through: '2026-12-16', value: SECOND, source: 'justetf', update_id: 2},
    ];

    it('the cursor stands on the change the chart shows; a mark of a row on another page still draws its change', async () => {
        // The page holds only the newest change: the older one is on a later page
        readAssetProfile.mockImplementation((_id: number, _range: unknown, options: {keys?: string[]}) =>
            Promise.resolve(
                options.keys && options.keys.length
                    ? {kind: 'found', asOf: 'A', voices: {geography: STEPS_MAP}, changes: null}
                    : {kind: 'found', asOf: 'A', voices: {}, changes: {items: [{...change(2, 'geography'), previous: FIRST, value: SECOND, read_on: '2026-09-30'}], total: 21, page: 0, page_size: 20}},
            ),
        );
        localStorage.clear();
        mount('geography');
        await waitFor(() => expect(lanes.props?.cursor).toBe('2026-09-30'));
        lanes.props!.oncursor!('2026-08-31');
        await waitFor(() => expect(lanes.props!.cursor).toBe('2026-08-31'));
        expect((await screen.findByTestId('profile-map-chart-bars-bar-CHN')).dataset).toMatchObject({before: '', after: '60'});
    });
});

describe('ProfileHistoryModal — who wrote each value, and the day chosen (GR-8)', () => {
    // One value from before the profile, two sources, one by hand; the days are inside a year, the first is a convention
    const WRITTEN = [
        {date: '2026-01-01', through: '2026-08-13', value: '0.0350', source: 'legacy', update_id: 1},
        {date: '2026-08-14', through: '2026-09-30', value: '0.0352', source: 'borsa_italiana', update_id: 2},
        {date: '2026-10-01', through: '2026-10-31', value: '0.0340', source: 'user', update_id: 3},
        {date: '2026-11-01', through: '2026-11-07', value: '0.0355', source: 'justetf', update_id: 4},
        {date: '2026-11-08', through: '2026-12-16', value: '0.0361', source: 'borsa_italiana', update_id: 5},
    ];
    function answerSteps(key: string, steps: Array<{date: string; value: unknown; source: string; update_id: number}>) {
        const rows = steps.map((step) => ({...change(step.update_id, key), value: step.value, previous: null, has_previous: false, source: step.source, read_on: step.date})).reverse(); // the newest first
        readAssetProfile.mockImplementation((_id: number, _range: unknown, options: {keys?: string[]}) =>
            Promise.resolve(options.keys && options.keys.length ? {kind: 'found', asOf: 'A', voices: {[key]: steps}, changes: null} : {kind: 'found', asOf: 'A', voices: {}, changes: {items: rows, total: rows.length, page: 0, page_size: 20}}),
        );
    }
    async function ready() {
        await waitFor(() => expect(screen.getByTestId('profile-history')).toHaveAttribute('data-status', 'ready'));
        await waitFor(() => expect(lanes.props).not.toBeNull());
    }
    const legend = () => screen.getByTestId('profile-history-legend');
    const signs = () => Object.fromEntries([...legend().querySelectorAll<HTMLElement>('[data-who]')].map((entry) => [entry.dataset.who, [...entry.querySelectorAll<HTMLElement>('[data-source]')].map((name) => name.dataset.source).sort()]));

    it.each([
        ['under the line chart of a figure', 'yield_gross'],
        ['under the lane of a text', 'description'],
    ])('the legend %s has one entry for each sign, the names of two sources in a row', async (_name, key) => {
        answerSteps(key, WRITTEN);
        mount(key);
        await ready();
        expect(signs()).toEqual({source: ['borsa_italiana', 'justetf'], hand: ['user'], before: ['legacy']});
        await waitFor(() => expect(legend().querySelector('[data-source="borsa_italiana"]')).toHaveTextContent('Borsa Italiana'));
        expect(legend().querySelector('[data-source="user"]')).toHaveTextContent(get(_)('assets.profile.history.byHand'));
        expect(legend().querySelector('[data-source="legacy"]')).toHaveTextContent(get(_)('assets.profile.edit.sourceLegacy'));
    });

    it('keeps the note of a percentage beside it, and only there', async () => {
        const note = get(_)('assets.profile.history.valuesInPercent');
        answerSteps('yield_gross', WRITTEN);
        mount('yield_gross');
        await ready();
        expect(legend()).toHaveTextContent(note);
        cleanup();
        answerSteps('description', WRITTEN);
        mount('description');
        await ready();
        expect(legend()).not.toHaveTextContent(note);
    });

    it('names who wrote each band of the lane with the same words', async () => {
        answerSteps('description', WRITTEN.slice(0, 3));
        mount('description');
        await ready();
        await waitFor(() =>
            expect(lanes.props!.lanes[0].segments?.map(({who, whoName}) => [who, whoName])).toEqual([
                ['before', get(_)('assets.profile.edit.sourceLegacy')],
                ['source', 'Borsa Italiana'],
                ['hand', get(_)('assets.profile.history.byHand')],
            ]),
        );
    });

    it('writes the day chosen on the lane’s pill, as the profile writes a day, and nothing while none is', async () => {
        answerSteps('description', WRITTEN);
        mount('description');
        await ready();
        expect(lanes.props!.cursor, 'precondition: no day is chosen at opening').toBeUndefined();
        expect(lanes.props!.cursorLabel).toBeUndefined();
        lanes.props!.oncursor!('2026-10-01');
        await waitFor(() => expect(lanes.props!.cursor).toBe('2026-10-01'));
        expect(lanes.props!.cursorLabel).toBe(formatProfileDay('2026-10-01', uiLocale()));
    });

    it('writes no date for a value from before the profile: its day is a convention', async () => {
        answerSteps('description', WRITTEN);
        mount('description');
        await ready();
        lanes.props!.oncursor!('2026-01-01');
        await waitFor(() => expect(lanes.props!.cursor).toBe('2026-01-01'));
        expect(lanes.props!.cursorLabel).toBe(get(_)('assets.profile.tab.beforeProfile'));
    });

    it('has them at opening for a distribution, whose newest change is already chosen', async () => {
        answerSteps(
            'geography',
            [
                {date: '2026-08-31', value: {CHN: '0.6', IND: '0.4'}, source: 'justetf', update_id: 1},
                {date: '2026-09-30', value: {CHN: '0.5', IND: '0.5'}, source: 'justetf', update_id: 2},
            ].map((step) => ({...step, through: '2026-12-16'})),
        );
        mount('geography');
        await ready();
        await waitFor(() => expect(lanes.props!.cursor).toBeDefined());
        expect(lanes.props!.cursorLabel).toBe(formatProfileDay(lanes.props!.cursor!, uiLocale()));
    });
});
