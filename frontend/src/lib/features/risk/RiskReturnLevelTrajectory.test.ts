// @vitest-environment jsdom
/**
 * RiskReturnLevel over time (release 1.5, Trajectory, TJ-F3; Vitest + jsdom): the rows of one instant of the time bar.
 *
 * Pinned on test ids and data attributes: a subject absent that day keeps its row and blanks every measure; a weight
 * tells «not held» from «held without a value»; the sort reads the figures of `sortBy`, not the ones shown; a figure of
 * another instant is a jump; the moving chart gets `trajectory`; the notes say the assets sold since.
 *
 * The chart is a stand-in that keeps the props it was given: ECharts is not the subject. Every figure is invented.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

const chart = vi.hoisted(() => {
    const given: {props?: {trajectory?: unknown; points?: unknown}} = {};
    function ScatterChartStandIn(anchor: ChildNode, props: {trajectory?: unknown; points?: unknown; testId?: string}): void {
        given.props = props;
        const stand = document.createElement('div');
        stand.setAttribute('data-testid', props.testId ?? 'scatter');
        anchor.before(stand);
    }
    return {given, ScatterChartStandIn};
});
vi.mock('$lib/components/charts/ScatterChart.svelte', () => ({default: chart.ScatterChartStandIn}));

import {createRawSnippet} from 'svelte';
import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';

import RiskReturnLevel from './RiskReturnLevel.svelte';
import type {RiskReturnRow} from './riskReturnLevel';

const PREFIX = 'rrt';
const LABELS = {volatility: 'Volatility', return: 'Return', capitalMarketLine: 'CML'};

const row = (assetId: number, extra: Partial<RiskReturnRow> = {}): RiskReturnRow => ({assetId, name: `Invented ${assetId}`, volatility: assetId / 10, expectedReturn: 0.05, weight: 0.3, sharpe: 1, sortino: 1.5, ...extra});

const POINTS = [1, 2].map((id) => ({id: `asset-${id}`, name: `Invented ${id}`, volatility: id / 10, annualReturn: 0.05, role: 'asset' as const}));

beforeAll(async () => {
    await setupI18n('en');
});

afterEach(() => {
    cleanup();
    chart.given.props = undefined;
});

function props(rows: RiskReturnRow[], more: Record<string, unknown> = {}) {
    return {rows, points: POINTS, capabilities: {weight: true, ratios: true}, assetIcons: new Map(), testIdPrefix: PREFIX, storageKey: `rrt-${rows.length}-${Math.random()}`, labels: LABELS, ...more};
}

const line = (id: string) => document.querySelector(`[data-testid="${PREFIX}-table"] tbody tr[data-row-id="${id}"]`) as HTMLElement;
const cell = (id: string, column: string) => within(line(id)).getByTestId(`${PREFIX}-${column}`);
const shownIds = () => Array.from(document.querySelectorAll(`[data-testid="${PREFIX}-table"] tbody tr[data-row-id]`)).map((tr) => tr.getAttribute('data-row-id'));

describe('RiskReturnLevel — one instant of the time bar', () => {
    it('blanks every measure of a subject absent that day, and keeps its weight', () => {
        render(RiskReturnLevel, {props: props([row(1), row(2, {blank: 'Too young that day', volatility: null, expectedReturn: null, sharpe: undefined, sortino: undefined})])});

        for (const column of ['volatility', 'expectedReturn', 'sharpe', 'sortino']) {
            expect(cell('2', column), column).toHaveAttribute('data-absent', 'true');
            expect(cell('2', column).textContent).toBe('\u2013');
        }
        expect(cell('2', 'weight')).not.toHaveAttribute('data-absent');
        expect(cell('2', 'weight').textContent).not.toBe('\u2013');
        expect(line('2').className).toContain('risk-return-row-absent');
        expect(cell('1', 'volatility')).not.toHaveAttribute('data-absent');
    });

    it('says «not held» and «held without a value» apart', () => {
        render(RiskReturnLevel, {props: props([row(1, {weight: null, notHeld: 'Not held that day'}), row(2, {weight: null, weightUnknown: 'No value that day'})])});

        expect(cell('1', 'weight')).toHaveAttribute('data-held', 'false');
        expect(cell('1', 'weight').textContent).toBe('\u2014');
        expect(line('1').className).toContain('risk-return-row-unheld');
        expect(cell('2', 'weight')).toHaveAttribute('data-held', 'unknown');
        expect(cell('2', 'weight').textContent).toBe('\u2013');
        expect(line('2').className).not.toContain('risk-return-row-unheld');
    });

    it('sorts by the figures it is told to sort by, and writes the ones of the instant', async () => {
        const rows = [row(1, {volatility: 0.9, sortBy: {volatility: 0.1}}), row(2, {volatility: 0.1, sortBy: {volatility: 0.9}})];
        render(RiskReturnLevel, {props: props(rows)});

        await fireEvent.click(screen.getByTestId('dt-sort-volatility'));

        expect(shownIds()).toEqual(['1', '2']);
        expect(cell('1', 'volatility').textContent).toContain('90');
    });

    it('jumps to the figure of another instant instead of travelling to it', async () => {
        const at = (volatility: number, stamp: string) => [row(1, {volatility, stamp})];
        const view = render(RiskReturnLevel, {props: props(at(0.1, '2026-03-13'))});

        await view.rerender(props(at(0.5, '2026-03-20')));

        expect(cell('1', 'volatility').textContent).toContain('50');
    });

    it('hands the chart the trajectory in place of the still points', () => {
        const trajectory = {data: {dates: [], subjects: []}, position: 0, labels: {}};
        render(RiskReturnLevel, {props: props([row(1), row(2)], {trajectory})});

        expect(chart.given.props?.trajectory).toStrictEqual(trajectory);
        expect(chart.given.props?.points).toBeUndefined();
    });

    it('publishes what the Dashboard’s shots and checks wait on: the reference rows, their measures, the line’s anchor', () => {
        const portfolio = row(9, {added: true, role: 'portfolio', beta: 0.9, correlation: 0.8});
        const benchmark = row(7, {added: true, role: 'benchmark', isReference: true});
        const points = [...POINTS, {id: 'bench', name: 'Invented 7', volatility: 0.2, annualReturn: 0.07, role: 'benchmark' as const, line: {riskFreeRate: 0.02, slope: 0.25}}];

        render(RiskReturnLevel, {props: props([portfolio, benchmark, row(1)], {points, capabilities: {weight: true, ratios: true, benchmark: true}, trajectory: {data: {dates: [], subjects: []}, position: 0, labels: {}}, lineNote: 'Invented line'})});

        expect(screen.getByTestId(`${PREFIX}-table`)).toHaveAttribute('data-reference-count', '2');
        for (const column of ['beta', 'correlation']) expect(within(line('ref-portfolio')).getByTestId(`${PREFIX}-ref-${column}`)).toHaveAttribute('data-measured', 'true');
        expect(screen.getByTestId(`${PREFIX}-scatter-line`)).toHaveAttribute('data-anchor', 'benchmark');
    });

    it('says the assets sold since among what is not plotted', () => {
        render(RiskReturnLevel, {props: props([row(1), row(2)], {outside: {cash: null, unpriced: null, sold: 0.3}})});

        expect(screen.getByTestId(`${PREFIX}-scatter-sold`).textContent).toContain('30');
    });
});

describe('RiskReturnLevel — the yearly bars beside the chart (TJ-F9)', () => {
    const BARS = createRawSnippet(() => ({render: () => '<section data-testid="probe-bars">bars</section>'}));
    const BELOW = createRawSnippet(() => ({render: () => '<p data-testid="probe-below">measured on</p>'}));
    const block = () => screen.getByTestId(`${PREFIX}-risk-return`);

    it('puts the bars and the chart in one grid, the bars first, with the chart’s own title', () => {
        render(RiskReturnLevel, {props: props([row(1), row(2)], {bars: BARS, chartTitle: 'Risk and return', afterTable: BELOW})});

        const beside = screen.getByTestId('risk-bars-beside');
        const [first, second, ...others] = [...beside.children];
        expect(others).toEqual([]);
        expect(first).toContainElement(screen.getByTestId('probe-bars'));
        expect(second).toContainElement(block());
        expect(within(block()).getByRole('heading', {name: 'Risk and return'})).toBeInTheDocument();
        // The page's line under the table keeps the whole width, above both
        expect(beside).not.toContainElement(screen.getByTestId('probe-below'));
        expect(screen.getByTestId('probe-below').compareDocumentPosition(beside) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    });

    it('draws as before without bars: no grid, no new title', () => {
        render(RiskReturnLevel, {props: props([row(1), row(2)], {afterTable: BELOW})});

        expect(screen.queryByTestId('risk-bars-beside')).toBeNull();
        expect(screen.queryByTestId(`${PREFIX}-chart-title`)).toBeNull();
        expect(block().parentElement).toBe(screen.getByTestId(`${PREFIX}-table`).parentElement);
    });

    it('gives the bars the whole width when there is no chart to stand beside', () => {
        render(RiskReturnLevel, {props: props([row(1)], {points: POINTS.slice(0, 1), bars: BARS, chartTitle: 'Risk and return'})});

        expect(screen.getByTestId('probe-bars')).toBeInTheDocument();
        expect(screen.queryByTestId('risk-bars-beside')).toBeNull();
        expect(screen.queryByTestId(`${PREFIX}-risk-return`)).toBeNull();
    });
});
