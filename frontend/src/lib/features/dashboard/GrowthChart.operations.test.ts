// @vitest-environment jsdom
/**
 * The marks of the user's operations on GrowthChart (CO-1), on the real ECharts: the SVG renderer in jsdom, at a fixed size.
 *
 * What a recorder of ECharts could not say is what this file asks: that a mark's list opens on the mark and not under the
 * chart's own tooltip, that the chart's own tooltip says the same on a day with a mark and without, and that the marks
 * outlive what replaces the chart's series (the view, the theme, privacy) and what updates them (new data, a zoom), with a
 * tooltip open or not. Where a mark stands is `growthOperationMarks.test.ts`; when the rows are asked, `portfolioOperations`.
 *
 * Replaced: only `chartInitOptions`, so the chart draws SVG at a size of its own (jsdom has no canvas and no layout).
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';

const WIDTH = 900;
const HEIGHT = 360;
vi.mock('$lib/components/charts/chartPixelRatio', () => ({chartInitOptions: () => ({renderer: 'svg', width: 900, height: 360}), chartPixelRatio: () => 1}));

import {render, screen, setupI18n, waitFor, fireEvent, cleanup} from '$test/component';
import {tick} from 'svelte';
import {reactiveBox} from '$test/runes.svelte';
import {echarts} from '$lib/components/charts/echarts';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import type {PortfolioHistoryPoint, PortfolioPnlCandleSeries} from '$lib/stores/portfolio/portfolioStore.svelte';
import type {OperationRow, OperationType} from './growthOperationMarks';
import GrowthChart from './GrowthChart.svelte';

const eur = (amount: number) => ({code: 'EUR', amount: amount.toFixed(2)});
const DATES = Array.from({length: 60}, (_, index) => new Date(Date.UTC(2026, 0, 1 + index)).toISOString().slice(0, 10));
const history = (from = 0): PortfolioHistoryPoint[] =>
    DATES.map((date, index) => ({
        date,
        through: date,
        cash_value: eur(1_000),
        market_value: eur(10_000 + index * 100),
        nav_value: eur(11_000 + index * 100),
        capital_baseline: eur(10_500),
        book_asset_like: eur(9_000),
        cash_from_contributed_capital: eur(800),
        cash_from_generated_returns: eur(200),
        total_pnl: eur(from + 500 + (index % 9) * 100),
        twrr: (index * 0.001).toFixed(6),
        roi: (index * 0.0009).toFixed(6),
    }));
const MWRR = DATES.map((date, index) => ({date, cumulative: (index * 0.0012).toFixed(6)}));
const CANDLES: PortfolioPnlCandleSeries = {hypothetical: true, points: DATES.map((date, index) => ({date, through: date, open: eur(500 + index), high: eur(560 + index), low: eur(480 + index), close: eur(540 + index)}))};

let nextId = 1;
const op = (date: string, type: OperationType | 'FEE', extra: Partial<OperationRow> = {}): OperationRow => ({id: nextId++, date, type, broker_id: 7, asset_id: 3, quantity: '2.5', cash: {code: 'EUR', amount: '-380.00'}, ...extra}) as OperationRow;
const DAY = DATES[20];
const PLAIN_DAY = DATES[29];
const ROWS = [op(DAY, 'BUY'), op(DAY, 'BUY', {cash: {code: 'USD', amount: '-12.50'}}), op(DAY, 'DIVIDEND', {quantity: '0', cash: {code: 'EUR', amount: '7.40'}}), op(DATES[40], 'SELL'), op(DATES[45], 'DEPOSIT', {asset_id: null, quantity: undefined})];
const read = (rows: OperationRow[] | null, extra = {}) => ({rows, loading: false, failed: false, ...extra});

const request = vi.fn();
/** An in-memory `localStorage`: under Node the global one is undefined, and `getUserStorage` would swallow it. */
const kept = new Map<string, string>();
vi.stubGlobal('localStorage', {getItem: (key: string) => kept.get(key) ?? null, setItem: (key: string, value: string) => void kept.set(key, value), removeItem: (key: string) => void kept.delete(key), clear: () => kept.clear()});
/** The keys as the users' browsers hold them, never rebuilt from the code: a rename would drop every saved choice. */
const store = (key: string, value: string) => kept.set(`lf_anon_${key}`, value);
const mount = (props: Record<string, unknown> = {}) => render(GrowthChart, {props: {history: history(), mwrrLine: MWRR, pnlCandles: CANDLES, baseCurrency: 'EUR', operations: read(ROWS), onRequestOperations: request, ...props}});

type Chart = ReturnType<typeof echarts.init>;
const card = () => screen.getByTestId('growth-chart');
function chart(): Chart {
    const found = [...card().querySelectorAll('div')].map((element) => echarts.getInstanceByDom(element)).find(Boolean);
    if (!found) throw new Error('no chart was drawn');
    return found as Chart;
}
const drawn = () => waitFor(() => expect(card()).toHaveAttribute('data-operations', 'drawn'));
type Series = {id: string; name?: string; type: string; data: Array<{value: [string, number]; symbolOffset: [number, number]}>};
const allSeries = () => (chart().getOption() as {series: Series[]}).series;
const markSeries = () => allSeries().filter((series) => String(series.id).startsWith('growth-ops-') && series.id !== 'growth-ops-dots');
/** What is marked: `[type, days]` for every type with a mark. */
const marked = () =>
    markSeries()
        .filter((series) => series.data.length > 0)
        .map((series) => [series.id.replace('growth-ops-', ''), series.data.map((point) => point.value[0])]);
const ON_THE_LINE = [
    ['BUY', [DAY]],
    ['SELL', [DATES[40]]],
    ['DIVIDEND', [DAY]],
];

/** The pixel of the mark of `type` on `day`. */
function pixelOf(type: string, day: string): [number, number] {
    const series = allSeries().find((found) => found.id === `growth-ops-${type}`);
    const point = series?.data.find((found) => found.value[0] === day);
    if (!point) throw new Error(`no ${type} on ${day}`);
    return [Number(chart().convertToPixel({xAxisIndex: 0}, day)) + point.symbolOffset[0], Number(chart().convertToPixel({yAxisIndex: 0}, point.value[1])) + point.symbolOffset[1]];
}
async function pointAt([x, y]: [number, number], type = 'mousemove') {
    const root = (chart().getZr().painter as unknown as {getViewportRoot(): HTMLElement}).getViewportRoot();
    for (const event of type === 'click' ? ['mousemove', 'mousedown', 'mouseup', 'click'] : [type]) root.dispatchEvent(new MouseEvent(event, {clientX: x, clientY: y, bubbles: true, cancelable: true}));
    await new Promise((resolve) => setTimeout(resolve, 60));
}
/** The tooltip on screen, or null. */
function box(): HTMLElement | null {
    const internal = chart() as unknown as {getViewOfComponentModel(model: unknown): {_tooltipContent?: {el?: HTMLElement}}; getModel(): {getComponent(type: string): unknown}};
    const element = internal.getViewOfComponentModel(internal.getModel().getComponent('tooltip'))?._tooltipContent?.el;
    return element && element.style.visibility !== 'hidden' && element.style.display !== 'none' && element.style.opacity !== '0' ? element : null;
}
const list = () => box()?.querySelector<HTMLElement>('[data-operation-type]') ?? null;

beforeAll(async () => {
    await setupI18n();
});
beforeEach(() => {
    kept.clear();
    store('dashboard-growth-mode', 'pnl');
    request.mockReset();
    setPrivacyEnabled(false);
    // The chart waits for a box with a size; jsdom gives none.
    vi.spyOn(HTMLElement.prototype, 'clientWidth', 'get').mockReturnValue(WIDTH);
    vi.spyOn(HTMLElement.prototype, 'clientHeight', 'get').mockReturnValue(HEIGHT);
});
afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    document.documentElement.classList.remove('dark');
});

describe('GrowthChart — the marks', () => {
    it('mark the operations of the types that are on, one per type and day, and ask the page for them', async () => {
        mount();
        await drawn();
        expect(marked()).toEqual(ON_THE_LINE);
        expect(card()).toHaveAttribute('data-operations-marks', '3');
        expect(request).toHaveBeenCalledWith(false);
    });

    it('nothing to mark: the chart gets no series, no legend entry and no option more', async () => {
        mount({operations: read([op(DAY, 'FEE')])});
        await drawn();
        expect(card()).toHaveAttribute('data-operations-marks', '0');
        expect(allSeries().some((series) => String(series.id).startsWith('growth-ops-'))).toBe(false);
        const plain = JSON.stringify((chart().getOption() as {legend: unknown}).legend);
        cleanup();
        mount({operations: undefined, onRequestOperations: undefined});
        await waitFor(() => expect(allSeries().length).toBeGreaterThan(0));
        expect(JSON.stringify((chart().getOption() as {legend: unknown}).legend)).toBe(plain);
        expect(screen.queryByTestId('growth-operations-toggle')).toBeNull();
        expect(card()).not.toHaveAttribute('data-operations');
    });

    it('the chart does not wait for the rows, and draws them alone when they land', async () => {
        // A reactive object the page writes into, as it does: `rerender` would replace every prop and redraw the lines by itself.
        const page = reactiveBox(read(null, {loading: true}));
        mount({operations: page});
        await waitFor(() => expect(allSeries().length).toBeGreaterThan(0));
        expect(card()).toHaveAttribute('data-operations', 'loading');
        // Past the host's own second look at a first drawing, so what is counted is what the rows cause.
        await new Promise((resolve) => setTimeout(resolve, 400));
        const sent = vi.spyOn(chart(), 'setOption');
        Object.assign(page, read(ROWS));
        await drawn();
        expect(marked()).toEqual(ON_THE_LINE);
        expect(sent).toHaveBeenCalledTimes(1);
        expect((sent.mock.calls[0][0] as {series: Series[]}).series.every((series) => series.id.startsWith('growth-ops-'))).toBe(true);
    });

    it('stay through the theme, privacy, the view, new data and a zoom, with a tooltip open', async () => {
        const {rerender} = mount();
        await drawn();
        const failures = vi.spyOn(console, 'error');
        await pointAt(pixelOf('BUY', DAY));
        expect(list()).not.toBeNull();

        await rerender({history: history(300)});
        await drawn();
        expect(marked(), 'new data').toEqual(ON_THE_LINE);

        await pointAt(pixelOf('BUY', DAY));
        document.documentElement.classList.add('dark');
        await waitFor(() => expect(marked(), 'the theme').toEqual(ON_THE_LINE));

        await drawn();
        await pointAt(pixelOf('BUY', DAY));
        setPrivacyEnabled(true);
        await tick();
        await waitFor(() => expect(marked(), 'privacy').toEqual(ON_THE_LINE));

        await pointAt(pixelOf('BUY', DAY));
        await fireEvent.click(screen.getByTestId('growth-toggle-pct'));
        await waitFor(() => expect(marked(), 'the % view').toEqual(ON_THE_LINE));

        await pointAt(pixelOf('BUY', DAY));
        chart().dispatchAction({type: 'dataZoom', start: 20, end: 80});
        await new Promise((resolve) => setTimeout(resolve, 300));
        expect(marked(), 'a zoom').toEqual(ON_THE_LINE);
        expect(failures).not.toHaveBeenCalled();
    });

    it('an operation outside the drawn days leaves nothing: no mark, no name in the legend', async () => {
        mount({operations: read([...ROWS, op('2025-12-31', 'INTEREST'), op('2026-03-02', 'REWARD')])});
        await drawn();
        expect(marked()).toEqual(ON_THE_LINE);
        expect(markSeries().map((series) => series.id)).toEqual(['growth-ops-BUY', 'growth-ops-SELL', 'growth-ops-DIVIDEND', 'growth-ops-DEPOSIT']);
    });

    it('a change of view sends the marks once, after the new view: never on the old one', async () => {
        store('dashboard-growth-pnl-submode', 'income');
        mount();
        await waitFor(() => expect(allSeries().length).toBeGreaterThan(0));
        const sent = vi.spyOn(chart(), 'setOption');
        const order = () => sent.mock.calls.map(([option]) => ((option as {xAxis?: unknown; series?: Series[]}).series?.some((series) => String(series.id).startsWith('growth-ops-')) ? 'marks' : (option as {tooltip?: unknown}).tooltip ? 'view' : 'other')).filter((kind) => kind !== 'other');
        await fireEvent.click(screen.getByTestId('growth-toggle-eur'));
        await drawn();
        expect(order()).toEqual(['view', 'marks']);

        sent.mockClear();
        await fireEvent.click(screen.getByTestId('growth-toggle-pnl'));
        await waitFor(() => expect(card()).toHaveAttribute('data-operations', 'off'));
        await waitFor(() => expect(order()).toEqual(['view']));
    });

    it('near days join when the zoom goes out and part when it goes in', async () => {
        const rows = [op(DATES[20], 'BUY'), op(DATES[21], 'BUY')];
        mount({operations: read(rows)});
        await drawn();
        expect(marked()).toEqual([['BUY', [DATES[20]]]]);
        chart().dispatchAction({type: 'dataZoom', start: 30, end: 40});
        await waitFor(() => expect(marked()).toEqual([['BUY', [DATES[20], DATES[21]]]]), {timeout: 2000});
    });

    it('stand on the candle that holds the day', async () => {
        store('dashboard-growth-pnl-submode', 'candles');
        mount();
        await drawn();
        const found = marked();
        expect(found.map(([type]) => type)).toEqual(['BUY', 'SELL', 'DIVIDEND']);
        const axis = (chart().getOption() as {xAxis: Array<{data: string[]}>}).xAxis[0].data;
        for (const [, days] of found) for (const day of days) expect(axis).toContain(day);
    });
});

describe('GrowthChart — the list of a mark', () => {
    // Off the centre too: there the pointer is between two days, and `attachDaySnap` moves the axis pointer after the mark's list opened.
    it.each([
        ['mousemove', 0],
        ['mousemove', 6],
        ['mousemove', -6],
        ['click', 0],
        ['click', 6],
    ])('opens on the mark and not under the chart’s own tooltip (%s, %i px off its centre)', async (type, off) => {
        mount();
        await drawn();
        const [x, y] = pixelOf('BUY', DAY);
        await pointAt([x + off, y], type);
        expect(list()?.dataset.operationType).toBe('BUY');
        expect(list()?.querySelectorAll('[data-operation-row]')).toHaveLength(2);
        expect(box()?.querySelector('[data-tooltip-from]')?.getAttribute('data-tooltip-from')).toBe(DAY);
    });

    it('closes for the chart’s own tooltip off the mark, which says what it says without marks', async () => {
        const at = (day: string): [number, number] => [Number(chart().convertToPixel({xAxisIndex: 0}, day)), HEIGHT / 2 + 60];
        const texts = async () => {
            const read: string[] = [];
            for (const day of [DAY, PLAIN_DAY]) {
                await pointAt(at(day));
                expect(list()).toBeNull();
                read.push(box()?.innerHTML ?? '');
            }
            return read;
        };
        mount();
        await drawn();
        const withMarks = await texts();
        cleanup();
        mount({operations: undefined, onRequestOperations: undefined});
        await waitFor(() => expect(allSeries().length).toBeGreaterThan(0));
        await new Promise((resolve) => setTimeout(resolve, 60));
        const without = await texts();
        expect(withMarks[0]).not.toBe('');
        expect(withMarks).toEqual(without);
    });
});

describe('GrowthChart — the button and the choices', () => {
    const button = () => screen.getByTestId('growth-operations-toggle');

    it('takes the marks away, asks nothing while off, and is remembered', async () => {
        mount();
        await drawn();
        request.mockReset();
        await fireEvent.click(button());
        expect(button()).toHaveAttribute('aria-pressed', 'false');
        expect(card()).toHaveAttribute('data-operations', 'off');
        await waitFor(() => expect(marked()).toEqual([]));
        expect(request).not.toHaveBeenCalled();
        cleanup();
        mount();
        await waitFor(() => expect(allSeries().length).toBeGreaterThan(0));
        expect(button()).toHaveAttribute('aria-pressed', 'false');
        expect(request).not.toHaveBeenCalled();
        await fireEvent.click(button());
        await drawn();
        expect(marked()).toEqual(ON_THE_LINE);
    });

    it('is off with its reason in Income, where nothing is asked or marked', async () => {
        store('dashboard-growth-pnl-submode', 'income');
        mount();
        await waitFor(() => expect(allSeries().length).toBeGreaterThan(0));
        expect(button()).toHaveAttribute('data-disabled-reason', 'income');
        expect(card()).toHaveAttribute('data-operations', 'off');
        expect(markSeries()).toEqual([]);
        expect(request).not.toHaveBeenCalled();
    });

    it('deposits and withdrawals start off; the legend turns a type on and off, and it is remembered', async () => {
        mount();
        await drawn();
        const legend = () => (chart().getOption() as {legend: Array<{selected: Record<string, boolean>}>}).legend[0];
        const name = (type: string) => markSeries().find((series) => series.id === `growth-ops-${type}`)!.name!;
        expect(legend().selected[name('DEPOSIT')]).toBe(false);
        chart().dispatchAction({type: 'legendToggleSelect', name: name('DEPOSIT')});
        chart().dispatchAction({type: 'legendToggleSelect', name: name('BUY')});
        const chosen = [
            ['SELL', [DATES[40]]],
            ['DIVIDEND', [DAY]],
            ['DEPOSIT', [DATES[45]]],
        ];
        await waitFor(() => expect(marked()).toEqual(chosen));
        cleanup();
        mount();
        await drawn();
        expect(marked()).toEqual(chosen);
    });

    it('a failed read leaves the chart whole, and pressing asks again instead of switching off', async () => {
        mount({operations: read(null, {failed: true})});
        await waitFor(() => expect(allSeries().length).toBeGreaterThan(0));
        expect(card()).toHaveAttribute('data-operations', 'failed');
        await fireEvent.click(button());
        expect(request).toHaveBeenLastCalledWith(true);
        expect(button()).toHaveAttribute('aria-pressed', 'true');
    });
});
