// @vitest-environment jsdom
/**
 * LotGanttChart: what the custody chart does with the lots it is given, apart from drawing them.
 *
 *   - what is on the page when no lot lived in the range;
 *   - which brokers its legend lists, and in which order;
 *   - the «Open | Closed» toggles, which only report: the lots arrive already filtered;
 *   - which lots a click picks, a double click opens, and which lanes are highlighted;
 *   - the hit targets of the marks: one per lot and day, with every kind of event of that day;
 *   - the zoom window it shares with the price chart.
 *
 * The box a click keeps is in `LotGanttChart.tooltipPin.test.ts`, its figures in the privacy and quote-base files.
 * A real ECharts (SVG renderer, a fixed size), so the hit targets are placed by ECharts' own mapping. No pixel or
 * translated text is asserted; the one colour case is the contrast of a toggle's state dot, computed from the roles.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';

vi.mock('$lib/components/charts/chartPixelRatio', () => ({chartInitOptions: () => ({renderer: 'svg', width: 1200, height: 400})}));
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get() {
                return vi.fn(async () => ({items: []}));
            },
        },
    ),
}));

import * as echarts from 'echarts';
import {contrastRatio, inlineColour, roleOf, THEMES, utilityColour} from '$test/roleContrast';
import {tick} from 'svelte';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';
import LotGanttZoomHarness from './__tests__/LotGanttZoomHarness.svelte';
import LotGanttChart from './LotGanttChart.svelte';
import {lotStateColor} from './lotStateVisual';

const brokers = [
    {id: 1, name: 'Broker One'},
    {id: 2, name: 'Broker Two'},
];

const lot = (id: number, day: string, brokerId = 1) => ({
    lot_id: id,
    asset_id: 9,
    direction: 'LONG',
    opening_broker_id: brokerId,
    opening_transaction_id: id,
    opening_date: day,
    original_quantity: '10',
    open_quantity: '10',
    states: ['OPEN'],
    original_cost: '100',
    open_value: '110',
    total_value: '110',
    total_pnl: '10',
    total_return: '0.1',
    opening_unit_price: '10',
});
const segment = (id: number, day: string, extra: Record<string, unknown> = {}) => ({fragment_id: `f${id}`, lot_id: id, direction: 'LONG', custody_type: 'BROKER', broker_id: 1, quantity: '10', unit_price: '10', start_date: day, end_date: null, ...extra});

const LOTS = [lot(1, '2026-01-05'), lot(2, '2026-01-12')];
const SEGMENTS = [segment(1, '2026-01-05'), segment(2, '2026-01-12')];
const RANGE = {min: '2026-01-02', max: '2026-01-31'};
const PROPS = {lots: LOTS, segments: SEGMENTS, events: [] as unknown[], brokers, currency: 'EUR', xAxisRange: RANGE as {min: string; max: string} | null, selectedLotIds: [] as number[]};

interface Highlight {
    meta: {lotId: number; pulse: boolean; selected: boolean};
}
interface Option {
    series: Array<{name?: string; data: unknown[]}>;
    dataZoom: Array<{start: number; end: number}>;
    tooltip: Array<{formatter: (params: unknown) => string}>;
}

const chartIn = (element: Element): echarts.ECharts => echarts.getInstanceByDom(element as HTMLElement)!;
const optionOf = (element: Element): Option => chartIn(element).getOption() as unknown as Option;
const lanes = () => screen.getByTestId('lot-gantt-echart');
const stickyAxis = () => screen.getByTestId('lot-gantt-sticky-axis').firstElementChild!;
const highlights = (): Highlight['meta'][] => (optionOf(lanes()).series.find((series) => series.name === '__lane-highlight')!.data as Highlight[]).map((datum) => datum.meta);
const highlightedLots = (): number[] => highlights().map((meta) => meta.lotId);
const zoomOf = (element: Element) => optionOf(element).dataZoom.map(({start, end}) => [start, end]);
const legendBrokers = () => screen.queryAllByTestId(/^lot-gantt-legend-broker-/).map((entry) => entry.dataset.testid);

async function drawn(props: Record<string, unknown> = {}) {
    const onSelectionChange = vi.fn();
    const onRowDoubleClick = vi.fn();
    const onZoomChange = vi.fn();
    const view = render(LotGanttChart, {props: {...PROPS, onSelectionChange, onRowDoubleClick, onZoomChange, ...props} as never});
    // One target a segment: a lot that moved has several.
    const [first] = await screen.findAllByTestId('lot-gantt-segment-1', {}, {timeout: 4_000});
    return {view, first, onSelectionChange, onRowDoubleClick, onZoomChange};
}

beforeAll(async () => {
    await setupI18n();
});
afterEach(() => {
    vi.restoreAllMocks();
    cleanup();
    document.body.innerHTML = '';
});

describe('a range in which no lot lived', () => {
    it.each([
        ['no custody history at all', {segments: []}],
        ['every segment outside the range', {xAxisRange: {min: '2025-01-01', max: '2025-06-30'}, segments: [segment(1, '2026-01-05', {end_date: '2026-01-10'})]}],
    ])('draws no chart, no axis and no legend: %s', async (_case, props) => {
        render(LotGanttChart, {props: {...PROPS, ...props} as never});

        await screen.findByTestId('lot-gantt-state-filter');

        expect(screen.queryByTestId('lot-gantt-echart')).not.toBeInTheDocument();
        expect(screen.queryByTestId('lot-gantt-sticky-axis')).not.toBeInTheDocument();
        expect(screen.queryByTestId('lot-gantt-legend')).not.toBeInTheDocument();
    });

    it('draws them once a lot lives in it', async () => {
        const {view} = await drawn();
        await view.rerender({segments: []} as never);
        await waitFor(() => expect(screen.queryByTestId('lot-gantt-echart')).not.toBeInTheDocument());

        await view.rerender({segments: SEGMENTS} as never);

        await screen.findByTestId('lot-gantt-segment-2', {}, {timeout: 5_000});
        expect(screen.getByTestId('lot-gantt-sticky-axis')).toBeInTheDocument();
    });
});

describe('the broker legend', () => {
    it('lists each broker a drawn lot touches, in the order of their ids: where it opened, sat, left and arrived', async () => {
        const lots = [lot(1, '2026-01-05', 7), lot(2, '2026-01-12', 2)];
        const segments = [segment(1, '2026-01-05', {broker_id: 3, end_date: '2026-01-10'}), segment(1, '2026-01-11', {fragment_id: 'f1b', custody_type: 'IN_TRANSIT', broker_id: null, source_broker_id: 3, destination_broker_id: 9}), segment(2, '2026-01-12', {broker_id: 2})];

        await drawn({lots, segments});

        await waitFor(() => expect(legendBrokers()).toEqual([2, 3, 7, 9].map((id) => `lot-gantt-legend-broker-${id}`)));
        expect(screen.getByTestId('lot-gantt-legend-transit')).toBeInTheDocument();
    });

    it('leaves out the brokers of a lot that did not live in the range', async () => {
        const lots = [lot(1, '2026-01-05', 1), lot(2, '2025-03-01', 2)];
        const segments = [segment(1, '2026-01-05'), segment(2, '2025-03-01', {broker_id: 2, end_date: '2025-04-01'})];

        await drawn({lots, segments});

        await waitFor(() => expect(legendBrokers()).toEqual(['lot-gantt-legend-broker-1']));
    });
});

describe('the «Open | Closed» toggles', () => {
    it('say which side is on, and report a press without filtering by themselves', async () => {
        const onToggleOpen = vi.fn();
        const onToggleClosed = vi.fn();
        const {view} = await drawn({openSelected: true, closedSelected: false, onToggleOpen, onToggleClosed});
        const open = screen.getByTestId('lot-gantt-filter-open');
        const closed = screen.getByTestId('lot-gantt-filter-closed');
        expect(open).toHaveAttribute('aria-pressed', 'true');
        expect(closed).toHaveAttribute('aria-pressed', 'false');

        await fireEvent.click(closed);
        expect(onToggleClosed).toHaveBeenCalledTimes(1);
        expect(onToggleOpen).not.toHaveBeenCalled();
        // The lots given are drawn whatever the toggles say.
        expect(screen.getByTestId('lot-gantt-segment-2')).toBeInTheDocument();

        await fireEvent.click(open);
        expect(onToggleOpen).toHaveBeenCalledTimes(1);

        await view.rerender({closedSelected: true} as never);
        expect(closed).toHaveAttribute('aria-pressed', 'true');
    });
});

describe('picking lots', () => {
    it('adds a lot to the ones picked, and takes a picked one away', async () => {
        const {first, onSelectionChange} = await drawn({selectedLotIds: [2]});

        await fireEvent.click(first, {detail: 1});
        expect(onSelectionChange).toHaveBeenLastCalledWith([2, 1]);

        await fireEvent.click(screen.getByTestId('lot-gantt-segment-2'), {detail: 1});
        expect(onSelectionChange).toHaveBeenLastCalledWith([]);
    });

    it('takes two clicks on one lot within a moment as one, and a later one as another', async () => {
        const {first, onSelectionChange} = await drawn();
        const now = vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-02-01T12:00:00Z'));

        await fireEvent.click(first, {detail: 1});
        await fireEvent.click(first, {detail: 1});
        expect(onSelectionChange).toHaveBeenCalledTimes(1);

        now.mockReturnValue(Date.parse('2026-02-01T12:00:01Z'));
        await fireEvent.click(first, {detail: 1});
        expect(onSelectionChange).toHaveBeenCalledTimes(2);
    });

    it('highlights the lanes of the picked lots, and none with no pick', async () => {
        const {view} = await drawn();
        await waitFor(() => expect(highlightedLots()).toEqual([]));

        await view.rerender({selectedLotIds: [2]} as never);
        await waitFor(() => expect(highlightedLots()).toEqual([2]));
        expect(highlights()[0]).toMatchObject({selected: true, pulse: false});

        await view.rerender({selectedLotIds: []} as never);
        await waitFor(() => expect(highlightedLots()).toEqual([]));
    });
});

describe('a double click, and a lot pointed at from elsewhere', () => {
    function scrollSpy() {
        const scrollTo = vi.fn();
        screen.getByTestId('lot-gantt-scroll').scrollTo = scrollTo as never;
        return scrollTo;
    }

    it('opens the lot, brings its lane into view and highlights it for a moment', async () => {
        const {onRowDoubleClick, onSelectionChange} = await drawn();
        const scrollTo = scrollSpy();

        await fireEvent.dblClick(screen.getByTestId('lot-gantt-segment-2'));

        expect(onRowDoubleClick).toHaveBeenCalledWith(2);
        expect(onSelectionChange).not.toHaveBeenCalled();
        await waitFor(() => expect(highlights()).toEqual([expect.objectContaining({lotId: 2, pulse: true, selected: false})]));
        expect(scrollTo).toHaveBeenCalledTimes(1);
        // The highlight goes by itself.
        await waitFor(() => expect(highlightedLots()).toEqual([]), {timeout: 4_000});
    }, 10_000);

    it('does the same for a lot pointed at from the table, without opening it', async () => {
        const {view, onRowDoubleClick} = await drawn();
        const scrollTo = scrollSpy();

        (view.component as unknown as {pulseLot: (lotId: number) => void}).pulseLot(2);

        await waitFor(() => expect(highlightedLots()).toEqual([2]));
        expect(scrollTo).toHaveBeenCalledTimes(1);
        expect(onRowDoubleClick).not.toHaveBeenCalled();
    });

    it('does not scroll to a lot that is not drawn', async () => {
        const {view} = await drawn();
        const scrollTo = scrollSpy();
        const pulse = (view.component as unknown as {pulseLot: (lotId: number) => void}).pulseLot;

        pulse(99);
        // Past the update that would scroll to it.
        await tick();
        await tick();
        expect(scrollTo).not.toHaveBeenCalled();

        pulse(1);
        await waitFor(() => expect(highlightedLots()).toEqual([1]));
        expect(scrollTo).toHaveBeenCalledTimes(1);
    });
});

describe('the marks of the events', () => {
    const event = (kind: string, lotId: number, date: string) => ({lot_id: lotId, fragment_id: `f${lotId}`, date, kind, broker_id: 1});

    it('have one target per lot and day, which names every kind of event of that day', async () => {
        await drawn({events: [event('SPLIT', 1, '2026-01-20'), event('SELL', 1, '2026-01-20'), event('SELL', 2, '2026-01-22')]});

        const first = await screen.findByTestId('lot-gantt-marker-1');
        expect(screen.getAllByTestId('lot-gantt-marker-1')).toHaveLength(1);
        expect(first.dataset.date).toBe('2026-01-20');
        expect(first.dataset.kinds!.split(',').sort()).toEqual(['SELL', 'SPLIT']);
        expect(screen.getByTestId('lot-gantt-marker-2').dataset.date).toBe('2026-01-22');
    });

    it('have none for an event outside the range', async () => {
        await drawn({events: [event('SELL', 1, '2026-01-20'), event('SELL', 2, '2026-03-01')]});

        await screen.findByTestId('lot-gantt-marker-1');

        expect(screen.queryByTestId('lot-gantt-marker-2')).not.toBeInTheDocument();
    });

    it('open nothing for a point that is not there', async () => {
        await drawn({events: [event('SELL', 1, '2026-01-20')]});
        await screen.findByTestId('lot-gantt-marker-1');
        const {formatter} = optionOf(lanes()).tooltip[0];

        expect(formatter({seriesName: '__event-markers', dataIndex: 0})).not.toBe('');
        expect(formatter({seriesName: '__event-markers', dataIndex: 99})).toBe('');
        expect(formatter({seriesName: '__segments', dataIndex: 99})).toBe('');
    });
});

describe('the zoom shared with the price chart', () => {
    it('starts on the window given, on the lanes and on the time axis', async () => {
        await drawn({externalZoomStart: 25, externalZoomEnd: 75});

        await waitFor(() => expect(zoomOf(lanes())).toEqual(zoomOf(lanes()).map(() => [25, 75])));
        expect(zoomOf(lanes()).length).toBeGreaterThan(0);
        expect(zoomOf(stickyAxis())).toEqual(zoomOf(stickyAxis()).map(() => [25, 75]));
        expect(zoomOf(stickyAxis()).length).toBeGreaterThan(0);
    });

    it('follows it as it changes, and goes back to the whole range without it', async () => {
        const view = render(LotGanttZoomHarness, {props: {chart: PROPS as never}});
        const {zoomTo} = view.component as unknown as {zoomTo: (start: number | null, end: number | null) => void};
        await screen.findByTestId('lot-gantt-segment-2', {}, {timeout: 4_000});
        const all = (element: Element, window: [number, number]) => {
            expect(zoomOf(element).length).toBeGreaterThan(0);
            expect(zoomOf(element)).toEqual(zoomOf(element).map(() => window));
        };
        await waitFor(() => all(lanes(), [0, 100]));

        zoomTo(10, 60);
        await waitFor(() => all(lanes(), [10, 60]));
        all(stickyAxis(), [10, 60]);

        zoomTo(null, null);
        await waitFor(() => all(lanes(), [0, 100]));
        all(stickyAxis(), [0, 100]);
    });

    it('reports the window the user sets', async () => {
        const {onZoomChange} = await drawn();
        await waitFor(() => expect(zoomOf(lanes()).length).toBeGreaterThan(0));
        onZoomChange.mockClear();

        chartIn(lanes()).dispatchAction({type: 'dataZoom', start: 30, end: 40});

        await waitFor(() => expect(onZoomChange).toHaveBeenCalledWith(30, 40));
    });
});

describe('LotGanttChart — the state dot on a chosen toggle', () => {
    it('stands 3:1 from what surrounds it, and that stands 3:1 from the toggle, in both themes; a toggle not chosen has no ring', () => {
        render(LotGanttChart, {props: {...PROPS, openSelected: true, closedSelected: false} as never});
        const dot = (testId: string) => screen.getByTestId(testId).querySelector('span[style*="background-color"]')!;

        const chosen = dot('lot-gantt-filter-open');
        // The dot's colour is the state's own; jsdom shows the light one.
        expect(inlineColour((chosen as HTMLElement).style.backgroundColor)).toEqual(inlineColour(hexToRgb(lotStateColor('OPEN', false))));
        const fill = roleOf(screen.getByTestId('lot-gantt-filter-open'), 'bg')!;
        const around = roleOf(chosen, 'ring') ?? fill;
        for (const theme of THEMES) {
            const state = lotStateColor('OPEN', theme === 'dark');
            expect(contrastRatio(inlineColour(hexToRgb(state)), utilityColour(around, theme)), `the dot on «${around}», ${theme}`).toBeGreaterThanOrEqual(3);
            expect(contrastRatio(utilityColour(around, theme), utilityColour(fill, theme)), `«${around}» on «${fill}», ${theme}`).toBeGreaterThanOrEqual(3);
        }

        expect(roleOf(dot('lot-gantt-filter-closed'), 'ring')).toBeUndefined();
    });
});

function hexToRgb(hex: string): string {
    const [, r, g, b] = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex)!;
    return `rgb(${parseInt(r, 16)}, ${parseInt(g, 16)}, ${parseInt(b, 16)})`;
}
