// @vitest-environment jsdom
/**
 * L3 over time (TJ-F3; Vitest + jsdom): the table, the lines under it and the notes follow the time bar, asking nothing.
 *
 * Pinned on test ids and data attributes. The state is a stand-in holding three Fridays of tracks, the chart one that keeps
 * the props it was given; the last block draws the real state over a memory it answers by hand. Every figure is invented.
 */
import {afterEach, beforeAll, describe, expect, it, onTestFinished, vi} from 'vitest';
import {createRawSnippet, flushSync} from 'svelte';
import {fromStore, get, writable} from 'svelte/store';

const chart = vi.hoisted(() => {
    type ChartProps = {testId?: string; trajectory?: {position: number; centre?: string; zoomKey?: string; data: {subjects: {id: string; role: string}[]}}};
    const given: {props?: ChartProps} = {};
    function ScatterChartStandIn(anchor: ChildNode, props: ChartProps): void {
        given.props = props;
        const stand = document.createElement('div');
        stand.setAttribute('data-testid', props.testId ?? 'scatter');
        anchor.before(stand);
    }
    return {given, ScatterChartStandIn};
});
vi.mock('$lib/components/charts/ScatterChart.svelte', () => ({default: chart.ScatterChartStandIn}));

// The memory of the tracks, for the block that draws the real state: what it keeps is `trajectoryStore.test.ts`'s
const memory = vi.hoisted(() => ({query: vi.fn(), snapshot: vi.fn()}));
vi.mock('$lib/features/risk/trajectoryStore.svelte', () => ({queryTrajectory: memory.query, getTrajectorySnapshot: memory.snapshot}));

import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {longPress, mouseRest} from '$test/longPress';
import {effectRoot} from '$test/runes.svelte';
import {_} from '$lib/i18n';
import {schemas} from '$lib/api';
import type {RiskCatalogResponse} from '$lib/features/risk/riskStore.svelte';
import type {TrajectoryPoint, TrajectoryQuestion, TrajectoryTracks} from '$lib/features/risk/trajectoryLayers';
import en from '$lib/i18n/en.json';
import es from '$lib/i18n/es.json';
import fr from '$lib/i18n/fr.json';
import itCatalogue from '$lib/i18n/it.json';

import L3Trajectory from './L3Trajectory.svelte';
import {createL3TrajectoryState, type L3TrajectoryInputs, type L3TrajectoryState} from './l3TrajectoryState.svelte';

const [MARCH_6, MARCH_13, MARCH_20] = ['2026-03-06', '2026-03-13', '2026-03-20'];
const at = (x: number): TrajectoryPoint => ({x, y: x / 2, x_err: 0.01, y_err: 0.1, window_return: 0.01, sharpe: 1, sortino: 1.5});

const TRACKS: TrajectoryTracks = {
    windowDays: 91,
    stepWeeks: 1,
    calendarId: 'calendar-1',
    instants: [MARCH_6, MARCH_13, MARCH_20],
    subjects: {
        'asset:1': {assetId: 1, label: 'World shares', role: 'asset', absent: [], points: {[MARCH_6]: at(0.1), [MARCH_13]: at(0.11), [MARCH_20]: at(0.12)}},
        'asset:2': {assetId: 2, label: 'Young fund', role: 'asset', absent: [{reason: 'no_full_window', first: MARCH_6, last: MARCH_6}], points: {[MARCH_13]: at(0.2), [MARCH_20]: at(0.21)}},
    },
    portfolio: {
        firstDay: '2025-01-02',
        appearsOn: MARCH_6,
        longestWindowDays: 365,
        absent: [],
        points: {[MARCH_6]: at(0.08), [MARCH_13]: at(0.09), [MARCH_20]: at(0.1)},
        holdings: {
            'asset:1': {assetId: 1, label: 'World shares', weights: {[MARCH_6]: 0.6, [MARCH_13]: 0.55, [MARCH_20]: 0.5}, unvalued: []},
            'asset:2': {assetId: 2, label: 'Young fund', weights: {[MARCH_6]: 0.2, [MARCH_13]: 0.2, [MARCH_20]: 0.2}, unvalued: []},
        },
        cash: {[MARCH_6]: 0.2, [MARCH_13]: 0.25, [MARCH_20]: 0.3},
        sold: {[MARCH_6]: 0, [MARCH_13]: 0, [MARCH_20]: 0},
    },
};

const choose = vi.fn();

function state(tracks: TrajectoryTracks | null, benchmarkId: number | null): L3TrajectoryState {
    return {drawn: true, available: true, window: {kind: 'preset', preset: '3m'}, tracks, benchmarkId, results: {}, loading: tracks === null, busy: tracks === null, choose};
}

beforeAll(async () => {
    await setupI18n('en');
});

afterEach(() => {
    cleanup();
    chart.given.props = undefined;
    choose.mockReset();
});

const section = () => screen.getByTestId('risk-l3');
const slider = () => screen.getByTestId('risk-l3-time-slider') as HTMLInputElement;
const line = (id: string) => document.querySelector(`[data-testid="risk-l3-table"] tbody tr[data-row-id="${id}"]`) as HTMLElement;
const volatility = (id: string) => within(line(id)).getByTestId(id.startsWith('ref-') ? 'risk-l3-row-ref-volatility' : 'risk-l3-row-volatility').textContent;

function mount(tracks: TrajectoryTracks | null = TRACKS, benchmarkId: number | null = null) {
    return render(L3Trajectory, {props: {trajectory: state(tracks, benchmarkId)}});
}

describe('L3Trajectory — one instant of the time bar', () => {
    it('waits with a skeleton until the first tracks', () => {
        mount(null);

        expect(screen.getByTestId('risk-l3-loading')).toBeInTheDocument();
        expect(section()).toHaveAttribute('data-state', 'refreshing');
    });

    it('opens on the last instant, today’s', () => {
        mount();

        expect(section()).toHaveAttribute('data-instant', MARCH_20);
        expect(volatility('1')).toContain('12');
        expect(screen.queryByTestId('risk-l3-not-today')).toBeNull();
        expect(chart.given.props?.trajectory?.position).toBe(2);
        expect(chart.given.props?.trajectory?.data.subjects.map((subject) => subject.id)).toEqual(['portfolio', 'asset-1', 'asset-2']);
    });

    it('follows the bar without asking anything: figures, the warning that it is not today, the absent asset', async () => {
        mount();

        await fireEvent.input(slider(), {target: {value: '0'}});

        expect(section()).toHaveAttribute('data-instant', MARCH_6);
        expect(volatility('1')).toContain('10');
        expect(screen.getByTestId('risk-l3-not-today')).toBeInTheDocument();
        expect(screen.getByTestId('risk-l3-absent-note')).toHaveAttribute('data-subject', '2');
        expect(line('2').className).toContain('risk-return-row-absent');
        expect(choose).not.toHaveBeenCalled();
    });

    it('writes the figures of the nearest instant while the chart draws between the two', async () => {
        mount();

        await fireEvent.input(slider(), {target: {value: '0.8'}});

        expect(section()).toHaveAttribute('data-instant', MARCH_13);
        expect(chart.given.props?.trajectory?.position).toBe(0.8);
    });

    it('says the window is short, and offers a quadrant centre only with a benchmark', () => {
        mount();

        expect(screen.getByTestId('risk-l3-short-window')).toBeInTheDocument();
        expect(screen.queryByTestId('risk-l3-centre')).toBeNull();
        expect(chart.given.props?.trajectory?.centre).toBe('portfolio');

        cleanup();
        mount({...TRACKS, windowDays: 365}, 9);
        expect(screen.queryByTestId('risk-l3-short-window')).toBeNull();
        expect(screen.getByTestId('risk-l3-centre')).toHaveAttribute('data-centre', 'benchmark');
    });

    it.each([
        {windowDays: 91, key: 'expectedReturnUnderAYear'},
        {windowDays: 365, key: 'expectedReturn'},
    ])('over $windowDays days, the return’s title is explained by $key', async ({windowDays, key}) => {
        mount({...TRACKS, windowDays});

        const help = await mouseRest(screen.getByTestId('dt-sort-expectedReturn'));
        expect(help.textContent).toContain(get(_)(`risk.assetSet.levels.l3.columnHelp.${key}`));
    });

    it('a long press and the keyboard open the projection’s help too', async () => {
        const projection = get(_)('risk.assetSet.levels.l3.columnHelp.expectedReturnUnderAYear');
        mount();
        expect(await longPress(screen.getByTestId('dt-sort-expectedReturn'))).toContain(projection);

        cleanup();
        mount();
        const title = screen.getByTestId('dt-sort-expectedReturn');
        await fireEvent.keyDown(document.body, {key: 'Tab'});
        title.focus();
        expect((await screen.findByRole('tooltip', {}, {timeout: 3_000})).textContent).toContain(projection);
    });

    it('hands the chart the benchmark’s short name, in the reader’s language', () => {
        mount({...TRACKS, subjects: {...TRACKS.subjects, 'asset:9': {assetId: 9, label: 'World index, all countries', role: 'benchmark', absent: [], points: {[MARCH_20]: at(0.15)}}}}, 9);

        const benchmark = chart.given.props?.trajectory?.data.subjects.find((subject) => subject.role === 'benchmark');
        expect(benchmark).toMatchObject({name: 'World index, all countries', shortName: get(_)('risk.levels.l3.scatter.tooltip.benchmark')});
    });

    it('hands the reader’s window back to the state', async () => {
        mount();

        await fireEvent.click(screen.getByTestId('risk-l3-window-6m'));
        expect(choose).toHaveBeenLastCalledWith({kind: 'preset', preset: '6m'});

        await fireEvent.click(screen.getByTestId('risk-l3-window-custom'));
        expect(choose).toHaveBeenLastCalledWith({kind: 'custom', amount: 2, unit: 'years'});

        await fireEvent.input(screen.getByTestId('risk-l3-window-amount'), {target: {value: '9'}});
        expect(screen.getByTestId('risk-l3-window-limits')).toBeInTheDocument();
    });
});

describe('L3Trajectory — the yearly bars beside the chart (TJ-F9)', () => {
    const bars = createRawSnippet(() => ({render: () => '<section data-testid="probe-bars">bars</section>'}));

    it('draws them in the chart’s row, «measured on» above both, and titles the chart «through time»', () => {
        render(L3Trajectory, {props: {trajectory: state(TRACKS, null), bars}});

        const beside = screen.getByTestId('risk-bars-beside');
        expect(beside).toContainElement(screen.getByTestId('probe-bars'));
        expect(beside).toContainElement(screen.getByTestId('risk-l3-risk-return'));
        expect(beside).toContainElement(screen.getByTestId('risk-l3-time'));
        expect(beside).not.toContainElement(screen.getByTestId('risk-l3-measured'));
        expect(screen.getByTestId('risk-l3-chart-title')).toHaveTextContent(en.risk.levels.l3.scatter.chartTitle);
    });

    it('keeps them in the same row while the tracks are awaited, so they do not change width', () => {
        render(L3Trajectory, {props: {trajectory: state(null, null), bars}});

        expect(screen.getByTestId('risk-l3-loading')).toBeInTheDocument();
        const beside = screen.getByTestId('risk-bars-beside');
        expect(beside.children).toHaveLength(2);
        expect(beside.children[0]).toContainElement(screen.getByTestId('probe-bars'));
    });
});

describe('L3Trajectory — a selection of assets, without a portfolio (the lab)', () => {
    const {portfolio: _portfolio, ...SELECTION} = TRACKS;

    function lab() {
        const props = {trajectory: state(SELECTION, null), testIdPrefix: 'risk-asset-set-l3', returnAxis: 'Average return', relative: true, order: [2, 1], note: 'Annualised.'};
        return render(L3Trajectory, {props});
    }

    it('carries the page’s own test ids, keeps the order of the selection and writes the page’s note', () => {
        lab();

        const root = screen.getByTestId('risk-asset-set-l3');
        expect(root).toHaveAttribute('data-trajectory', 'true');
        expect(root).toHaveAttribute('data-benchmark', 'false');
        expect([...document.querySelectorAll('[data-testid="risk-asset-set-l3-table"] tbody tr[data-row-id]')].map((row) => row.getAttribute('data-row-id'))).toEqual(['2', '1']);
        expect(screen.getByTestId('risk-asset-set-l3-time-slider')).toBeInTheDocument();
        expect(screen.getByTestId('risk-asset-set-l3-measured')).toBeInTheDocument();
        expect(screen.getByTestId('risk-asset-set-l3-period-annualized')).toBeInTheDocument();
        expect(screen.queryByTestId('risk-l3')).toBeNull();
    });

    it('says nothing about weights: no column, no heading that dates them', () => {
        lab();

        expect(document.querySelector('[data-testid="risk-asset-set-l3-weight"]')).toBeNull();
        expect(screen.queryByTestId('risk-asset-set-l3-title')).toBeNull();
    });

    it('has no yearly bars: no row for them, no title over the chart (TJ-F9)', () => {
        lab();

        expect(screen.getByTestId('risk-asset-set-l3-risk-return')).toBeInTheDocument();
        expect(screen.queryByTestId('risk-bars-beside')).toBeNull();
        expect(screen.queryByTestId('risk-asset-set-l3-chart-title')).toBeNull();
    });
});

describe('the catalogues say why an asset has no point', () => {
    it.each(Object.entries({en, it: itCatalogue, fr, es}))('%s.json has a sentence for every reason the engine gives', (_locale, catalogue) => {
        // «no_full_window» has two of its own, `appears` and `never`: the sentence depends on when the window will be full.
        const reasons = schemas.RiskTrajectoryAbsenceReason.options.filter((reason) => reason !== 'no_full_window');
        const sentences: Record<string, string | undefined> = catalogue.risk.levels.l3.trajectory.absent;
        expect(reasons.filter((reason) => !sentences[reason]?.trim())).toEqual([]);
        // Beside the name of the asset it is about, as every reason that is not the portfolio's alone.
        expect(sentences.zero_price).toContain('{name}');
    });
});

describe('L3Trajectory — whose benchmark is drawn while a new one is answered (B29)', () => {
    /** `HELD` is one of the portfolio's assets: no track of its own says «benchmark». `UNHELD` has one. */
    const [HELD, UNHELD] = [1, 9];
    const LAYERS = ['trajectory_positions', 'trajectory_ratios', 'trajectory_benchmark', 'trajectory_portfolio'];
    const CATALOG = {items: LAYERS.map((analytic_code) => ({analytic_code, supported_scopes: ['portfolio'], supported_modes: ['historical']}))} as unknown as RiskCatalogResponse;

    /** The answer to a question asked with `benchmarkId`: without one, only the portfolio's point has a beta, and it is null. */
    function answerFor(benchmarkId: number | null): TrajectoryTracks {
        const measured = (beta: number | null) => ({...at(0.2), beta, correlation: beta});
        const track = (assetId: number, role: 'asset' | 'benchmark') => ({assetId, label: `Invented ${assetId}`, role, absent: [], points: {[MARCH_20]: benchmarkId === null ? at(0.2) : measured(0.8)}});
        const added = benchmarkId === UNHELD ? {[`asset:${UNHELD}`]: track(UNHELD, 'benchmark')} : {};
        const subjects: TrajectoryTracks['subjects'] = {'asset:1': track(1, 'asset'), 'asset:2': track(2, 'asset'), ...added};
        const portfolio = {...TRACKS.portfolio!, points: {[MARCH_20]: measured(benchmarkId === null ? null : 0.9)}};
        return {...TRACKS, windowDays: 365, instants: [MARCH_20], subjects, portfolio};
    }
    const snapshot = (benchmarkId: number | null) => ({tracks: answerFor(benchmarkId), results: {}, stale: false, missing: []});

    const rows = () => [...document.querySelectorAll('[data-testid="risk-l3-table"] tbody tr[data-row-id]')];
    const betaOf = (row: Element) => {
        const cell = row.querySelector('[data-testid="risk-l3-row-beta"], [data-testid="risk-l3-row-ref-beta"]');
        if (!cell) return null;
        if (cell.getAttribute('data-reference') === 'true') return 'itself';
        // «blank» is the dash that says the measure could not be made
        return cell.getAttribute('data-measured') === 'true' ? 'measured' : 'blank';
    };
    /** What the section says of the benchmark: its attribute, the column, the row and the dot marked, the quadrants' centre. */
    function drawn() {
        return {
            benchmark: section().getAttribute('data-benchmark'),
            column: document.querySelector('[data-testid="dt-header-beta"]') !== null,
            marked: rows()
                .filter((row) => row.querySelector('[data-role-mark="benchmark"]'))
                .map((row) => row.getAttribute('data-row-id')),
            dot: (chart.given.props?.trajectory?.data.subjects ?? []).filter((subject) => subject.role === 'benchmark').map((subject) => subject.id),
            centre: screen.queryByTestId('risk-l3-centre')?.getAttribute('data-centre') ?? null,
            betas: Object.fromEntries(rows().flatMap((row) => (betaOf(row) === null ? [] : [[row.getAttribute('data-row-id'), betaOf(row)]]))),
        };
    }

    function of(benchmarkId: number | null) {
        if (benchmarkId === null) return {benchmark: 'false', column: false, marked: [], dot: [], centre: null, betas: {}};
        const held = benchmarkId === HELD;
        const betas = held ? {'ref-portfolio': 'measured', '1': 'itself', '2': 'measured'} : {'ref-portfolio': 'measured', 'ref-9': 'itself', '1': 'measured', '2': 'measured'};
        return {benchmark: 'true', column: true, marked: [held ? '1' : 'ref-9'], dot: [held ? 'asset-1' : 'benchmark'], centre: 'benchmark', betas};
    }

    it('keeps the column, and dashes it, when the answer asked with a held benchmark measured nothing', () => {
        // No track of a held asset says «benchmark»: only the question does
        render(L3Trajectory, {props: {trajectory: state(answerFor(null), HELD)}});

        expect(drawn()).toMatchObject({benchmark: 'true', column: true, marked: ['1'], betas: {'ref-portfolio': 'blank', '1': 'itself', '2': 'blank'}});
    });

    async function settle(): Promise<void> {
        for (let turn = 0; turn < 6; turn += 1) {
            await Promise.resolve();
            flushSync();
        }
    }

    it.each<[string, number | null, number | null]>([
        ['none → one nobody holds', null, UNHELD],
        ['a held one → none', HELD, null],
        ['a held one → one nobody holds', HELD, UNHELD],
    ])('%s: the answer on screen stays whole until the new one lands', async (_move, from, to) => {
        let land: () => void = () => {};
        memory.snapshot.mockReset().mockReturnValue({tracks: null, results: {}, stale: false, missing: ['positions']});
        memory.query
            .mockReset()
            .mockImplementationOnce((question: TrajectoryQuestion) => Promise.resolve(snapshot(question.benchmarkId)))
            .mockImplementationOnce((question: TrajectoryQuestion) => new Promise((resolve) => (land = () => resolve(snapshot(question.benchmarkId)))));
        const inputs = writable<L3TrajectoryInputs>({scope: {kind: 'portfolio'}, dateStart: '2025-03-20', dateEnd: MARCH_20, targetCurrency: 'EUR', riskFreePercent: 0, benchmarkId: from, catalog: CATALOG, reloadMark: 0});
        const current = fromStore(inputs);
        let trajectory!: L3TrajectoryState;
        const {stop} = effectRoot(() => {
            trajectory = createL3TrajectoryState(() => current.current);
        });
        onTestFinished(stop);
        await settle();
        render(L3Trajectory, {props: {trajectory}});
        await settle();
        expect(drawn()).toEqual(of(from));

        // The picker confirms first, then the new question leaves: its answer is held
        for (const picked of [undefined, to]) {
            inputs.update((value) => ({...value, benchmarkId: picked}));
            await settle();
            expect(drawn(), `picked ${picked}, not answered yet`).toEqual(of(from));
        }
        expect(section()).toHaveAttribute('data-state', 'refreshing');

        land();
        await settle();
        expect(drawn()).toEqual(of(to));
        expect(section()).toHaveAttribute('data-state', 'ready');
    });
});
