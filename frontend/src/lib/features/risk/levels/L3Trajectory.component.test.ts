// @vitest-environment jsdom
/**
 * L3 over time (TJ-F3; Vitest + jsdom): the table, the lines under it and the notes follow the time bar, asking nothing.
 *
 * Pinned on test ids and data attributes. The state is a stand-in holding three Fridays of tracks, the chart one that keeps
 * the props it was given. Every figure is invented.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

const chart = vi.hoisted(() => {
    type ChartProps = {testId?: string; trajectory?: {position: number; centre?: string; zoomKey?: string; data: {subjects: {id: string}[]}}};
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

import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {schemas} from '$lib/api';
import type {TrajectoryPoint, TrajectoryTracks} from '$lib/features/risk/trajectoryLayers';
import en from '$lib/i18n/en.json';
import es from '$lib/i18n/es.json';
import fr from '$lib/i18n/fr.json';
import itCatalogue from '$lib/i18n/it.json';

import L3Trajectory from './L3Trajectory.svelte';
import type {L3TrajectoryState} from './l3TrajectoryState.svelte';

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

function state(tracks: TrajectoryTracks | null): L3TrajectoryState {
    return {drawn: true, available: true, window: {kind: 'preset', preset: '3m'}, tracks, results: {}, loading: tracks === null, busy: tracks === null, choose};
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
    return render(L3Trajectory, {props: {trajectory: state(tracks), benchmarkId}});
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

describe('L3Trajectory — a selection of assets, without a portfolio (the lab)', () => {
    const {portfolio: _portfolio, ...SELECTION} = TRACKS;

    function lab() {
        const props = {trajectory: state(SELECTION), benchmarkId: null, testIdPrefix: 'risk-asset-set-l3', returnAxis: 'Average return', relative: true, order: [2, 1], note: 'Annualised.'};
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
