// @vitest-environment jsdom
/**
 * MeasurePanel — component test (Vitest + jsdom).
 *
 * MeasurePanel is the measurement-overlay manager on the FX/asset detail chart:
 * two clicks drop a measure between two dates, the panel keeps the set of
 * measures, and it hands the parent the rendered overlay signals through
 * `onmeasureschange`. The interesting behaviour is *arithmetic and state*, not
 * pixels — which is exactly what a component test can reach without a canvas:
 *   - the 2-click placement flow (`addPoint`), including its 300 ms debounce and
 *     the start/end swap when the second click lands earlier than the first;
 *   - the live preview (`updatePendingEnd`) and mode toggling;
 *   - the whole-range shortcut (`addMeasureFromChartData`);
 *   - the summary table `buildSummaryRows` builds — main row, the ghost
 *     original-currency row under FX conversion, and one row per overlay signal
 *     (ghost vs. currency-suffixed) — reached by expanding a card so the real
 *     DataTable renders the HtmlCells.
 *
 * What it deliberately does NOT assert:
 *   - translated text. The pending banner, the column headers and the empty-state
 *     line all come from the catalogue in four languages; every assertion here is
 *     on a `data-row-id`, on a structural marker, or on a *numeric value the test
 *     itself put into the fixture* (e.g. `+21.00%`), never on a label.
 *   - CSS classes. Sign colouring (`text-emerald-*` / `text-red-*`) is a styling
 *     concern; the contract asserted is the *value* that drives it.
 *   - geometry. jsdom reports zeroes for every rect, so the responsive pixel
 *     behaviour is E2E territory. MeasurePanel's only layout branch (`isNarrow`)
 *     is driven by `matchMedia`, stubbed below: wide unless a case says narrow,
 *     and the last describe pins which layout each answer gives.
 *   - what ECharts draws. MeasurePanel never touches a canvas; it emits plain
 *     data objects, and those are what the assertions read.
 *
 * C-97c-3 (the describe after the summary table's): a price keeps its
 * significant digits — the summary's values under 1, its absolute Δ, and the
 * pending banner's start value. The banner is read through the catalogue's own
 * message (`measure.pending`, via `$_`) around the digits the case put in, never
 * as a literal.
 *
 * Y-N65 (the last describe): no measure of a single day — the second click on the
 * pending start, `updatePendingEnd`'s answer on that day, and the same day clicked
 * twice in the expanded card's own range picker. Its docblock says how.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {flushSync, type ComponentProps} from 'svelte';
import {get} from 'svelte/store';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {_} from '$lib/i18n';
import {uiLocale} from '$lib/stores/app/uiLocale';
import MeasurePanel from './MeasurePanel.svelte';
import type {LineDataPoint} from '../../../components/charts/LineChart.svelte';
import type {RenderedSignal} from '$lib/features/signals';

/** The query MeasurePanel asks for its narrow layout, as written in the source. */
const NARROW_QUERY = '(max-width: 639px)';

/**
 * `isNarrow` follows `window.matchMedia('(max-width: 639px)')`; jsdom ships no
 * matchMedia. One MediaQueryList-like object per query, as a browser answers it:
 * `matches` is read live and `change` reaches whoever subscribed. Only the narrow
 * query ever matches, so a query that drifts reads as wide.
 */
function stubMatchMedia(narrow = false) {
    const state = {narrow};
    const lists = new Map<string, MediaQueryList>();
    const matchMedia = (query: string): MediaQueryList => {
        let list = lists.get(query);
        if (!list) {
            list = Object.defineProperties(new EventTarget(), {
                media: {value: query},
                matches: {get: () => query === NARROW_QUERY && state.narrow},
                onchange: {value: null, writable: true},
                addListener: {value: () => {}},
                removeListener: {value: () => {}},
            }) as MediaQueryList;
            lists.set(query, list);
        }
        return list;
    };
    Object.defineProperty(window, 'matchMedia', {writable: true, configurable: true, value: matchMedia});
    return {
        /** The window crosses the breakpoint: the new answer, and the `change` that announces it. */
        setNarrow(next: boolean): void {
            state.narrow = next;
            const change = Object.defineProperties(new Event('change'), {matches: {value: next}, media: {value: NARROW_QUERY}});
            matchMedia(NARROW_QUERY).dispatchEvent(change);
        },
    };
}

/** Clean, round values so every delta the summary table prints is exact. */
const baseData: LineDataPoint[] = [
    {date: '2024-01-01', value: 100},
    {date: '2024-01-11', value: 108},
    {date: '2024-01-21', value: 115},
    {date: '2024-01-31', value: 121},
];

/** Valid chart data whose range cannot satisfy a measure anchored to baseData. */
const incompatibleData: LineDataPoint[] = [
    {date: '2099-01-01', value: 1},
    {date: '2099-12-31', value: 2},
];

/** The exported instance methods MeasurePanel exposes to its parent chart. */
interface PanelApi {
    startMeasureMode(): void;
    stopMeasureMode(): void;
    clearMeasures(): void;
    /** Y-N65: answers whether `date` is the pending start — the chart's cue for the not-allowed cursor. */
    updatePendingEnd(date: string, value: number): boolean;
    addPoint(date: string, value: number): void;
    addMeasureFromChartData(): void;
}

type PanelProps = ComponentProps<typeof MeasurePanel>;

function mount(props: Partial<PanelProps> = {}) {
    const onmeasureschange = vi.fn();
    const onmeasuremodechange = vi.fn();
    const utils = render(MeasurePanel, {
        chartData: baseData,
        onmeasureschange,
        onmeasuremodechange,
        ...props,
    } as PanelProps);
    const api = utils.component as unknown as PanelApi;
    return {onmeasureschange, onmeasuremodechange, api, ...utils};
}

/** Last array of rendered signals the parent was handed. */
function lastEmit(fn: ReturnType<typeof vi.fn>): RenderedSignal[] | undefined {
    const calls = fn.mock.calls;
    return calls.length ? (calls[calls.length - 1][0] as RenderedSignal[]) : undefined;
}

/** Find one DataTable row by its stable row identity without relying on DOM position. */
function rowById(container: HTMLElement, id: string): HTMLElement | null {
    return rowsById(container, id).at(0) ?? null;
}

/** Find all DataTable rows with a stable identity (one per completed measure). */
function rowsById(container: HTMLElement, id: string): HTMLElement[] {
    return within(container)
        .queryAllByRole('row')
        .filter((row) => row.getAttribute('data-row-id') === id);
}

/** An overlay signal covering the base date axis, cast past the profile boilerplate. */
function overlaySignal(over: Partial<RenderedSignal> & {label: string}): RenderedSignal {
    return {
        id: over.label,
        data: baseData.map((d) => ({date: d.date, value: d.value * 2})),
        color: '#3366cc',
        lineWidth: 1,
        lineType: 'solid',
        markerStart: null,
        markerEnd: null,
        yAxisIndex: 0,
        aggregationProfile: 'last_with_range',
        ...over,
    } as RenderedSignal;
}

beforeEach(async () => {
    stubMatchMedia(false);
    await setupI18n('en');
});

afterEach(() => {
    vi.restoreAllMocks();
    cleanup();
});

describe('MeasurePanel — measure mode', () => {
    it('startMeasureMode / stopMeasureMode notify the parent', () => {
        const {api, onmeasuremodechange} = mount();
        api.startMeasureMode();
        expect(onmeasuremodechange).toHaveBeenLastCalledWith(true);
        api.stopMeasureMode();
        expect(onmeasuremodechange).toHaveBeenLastCalledWith(false);
    });

    it('stopMeasureMode clears any pending preview by re-emitting', () => {
        const {api, onmeasureschange} = mount();
        api.startMeasureMode();
        vi.spyOn(Date, 'now').mockReturnValue(1000);
        api.addPoint('2024-01-01', 100); // arm a pending start
        api.updatePendingEnd('2024-01-31', 121); // build a live preview → emit
        onmeasureschange.mockClear();
        api.stopMeasureMode();
        // Emitted once more with an empty set (no measures, preview cleared).
        expect(lastEmit(onmeasureschange)).toEqual([]);
    });
});

describe('MeasurePanel — addPoint 2-click placement', () => {
    it('ignores clicks entirely when measure mode is off', () => {
        const {api, onmeasureschange} = mount();
        api.addPoint('2024-01-01', 100);
        api.addPoint('2024-01-31', 121);
        expect(onmeasureschange).not.toHaveBeenCalled();
    });

    it('places a measure on the second click and emits one rendered signal', () => {
        const {api, onmeasureschange, onmeasuremodechange} = mount();
        api.startMeasureMode();
        const now = vi.spyOn(Date, 'now');
        now.mockReturnValue(1000);
        api.addPoint('2024-01-01', 100); // first click → pending, no emit yet
        expect(onmeasureschange).not.toHaveBeenCalled();
        now.mockReturnValue(1400); // >300 ms later → not debounced
        api.addPoint('2024-01-31', 121); // second click → measure created
        const emitted = lastEmit(onmeasureschange);
        expect(emitted).toHaveLength(1);
        expect(emitted![0].id).toBe('measure-0');
        // The rendered line spans the whole fixture range, interpolated per point.
        expect(emitted![0].data.map((d) => d.date)).toEqual(['2024-01-01', '2024-01-11', '2024-01-21', '2024-01-31']);
        expect(emitted![0].data[0].value).toBe(100);
        expect(emitted![0].data[3].value).toBe(121);
        // Placing a measure leaves measure mode.
        expect(onmeasuremodechange).toHaveBeenLastCalledWith(false);
    });

    it('debounces a second click within 300 ms (double-fire guard)', () => {
        const {api, onmeasureschange} = mount();
        api.startMeasureMode();
        vi.spyOn(Date, 'now').mockReturnValue(5000); // both clicks share the clock
        api.addPoint('2024-01-01', 100); // pending start
        api.addPoint('2024-01-31', 121); // 0 ms later → ignored, no measure
        expect(onmeasureschange).not.toHaveBeenCalled();
    });

    it('normalises order when the second click is earlier than the first', () => {
        const {api, onmeasureschange} = mount();
        api.startMeasureMode();
        const now = vi.spyOn(Date, 'now');
        now.mockReturnValue(1000);
        api.addPoint('2024-01-31', 121); // pending start = later date
        now.mockReturnValue(2000);
        api.addPoint('2024-01-01', 100); // earlier date → start/end swapped
        const emitted = lastEmit(onmeasureschange);
        expect(emitted![0].data[0].date).toBe('2024-01-01');
        expect(emitted![0].data[emitted![0].data.length - 1].date).toBe('2024-01-31');
    });
});

describe('MeasurePanel — updatePendingEnd live preview', () => {
    it('does nothing before a start point exists', () => {
        const {api, onmeasureschange} = mount();
        api.startMeasureMode();
        api.updatePendingEnd('2024-01-31', 121);
        expect(onmeasureschange).not.toHaveBeenCalled();
    });

    it('emits a preview signal tagged __pending__ once a start exists', () => {
        const {api, onmeasureschange} = mount();
        api.startMeasureMode();
        vi.spyOn(Date, 'now').mockReturnValue(1000);
        api.addPoint('2024-01-01', 100);
        onmeasureschange.mockClear();
        api.updatePendingEnd('2024-01-31', 121);
        const emitted = lastEmit(onmeasureschange);
        expect(emitted).toHaveLength(1);
        expect(emitted![0].id).toBe('__pending__');
    });

    it('ignores a zero-length preview (end === start)', () => {
        const {api, onmeasureschange} = mount();
        api.startMeasureMode();
        vi.spyOn(Date, 'now').mockReturnValue(1000);
        api.addPoint('2024-01-01', 100);
        onmeasureschange.mockClear();
        api.updatePendingEnd('2024-01-01', 100); // same day → no-op
        expect(onmeasureschange).not.toHaveBeenCalled();
    });
});

describe('MeasurePanel — addMeasureFromChartData', () => {
    it('creates a measure spanning the full data range', () => {
        const {api, onmeasureschange} = mount();
        api.addMeasureFromChartData();
        const emitted = lastEmit(onmeasureschange);
        expect(emitted).toHaveLength(1);
        expect(emitted![0].data[0].date).toBe('2024-01-01');
        expect(emitted![0].data[emitted![0].data.length - 1].date).toBe('2024-01-31');
    });

    it('is a no-op with fewer than two points', () => {
        const {api, onmeasureschange} = mount({chartData: [{date: '2024-01-01', value: 100}]});
        api.addMeasureFromChartData();
        expect(onmeasureschange).not.toHaveBeenCalled();
    });

    it('is a no-op when first and last dates coincide', () => {
        const {api, onmeasureschange} = mount({
            chartData: [
                {date: '2024-01-01', value: 100},
                {date: '2024-01-01', value: 100},
            ],
        });
        api.addMeasureFromChartData();
        expect(onmeasureschange).not.toHaveBeenCalled();
    });
});

describe('MeasurePanel — clearMeasures', () => {
    it('clears completed and pending state before accepting a fresh measure', async () => {
        const {api, container, onmeasureschange, onmeasuremodechange} = mount();

        api.addMeasureFromChartData();
        api.addMeasureFromChartData();
        await waitFor(() => expect(rowsById(container, 'main')).toHaveLength(2));
        expect(lastEmit(onmeasureschange)?.map((signal) => signal.id)).toEqual(['measure-0', 'measure-1']);

        const now = vi.spyOn(Date, 'now').mockReturnValue(1000);
        api.startMeasureMode();
        api.addPoint('2024-01-01', 100);
        api.updatePendingEnd('2024-01-21', 115);
        expect(lastEmit(onmeasureschange)?.map((signal) => signal.id)).toEqual(['measure-0', 'measure-1', '__pending__']);
        expect(onmeasuremodechange).toHaveBeenLastCalledWith(true);

        api.clearMeasures();
        expect(lastEmit(onmeasureschange)).toEqual([]);
        expect(onmeasuremodechange).toHaveBeenLastCalledWith(false);
        await waitFor(() => expect(rowsById(container, 'main')).toHaveLength(0));

        onmeasureschange.mockClear();
        api.addPoint('2024-01-11', 108);
        expect(onmeasureschange).not.toHaveBeenCalled();

        api.startMeasureMode();
        now.mockReturnValue(1000);
        api.addPoint('2024-01-11', 108);
        now.mockReturnValue(1400);
        api.addPoint('2024-01-31', 121);

        const rebuilt = lastEmit(onmeasureschange);
        expect(rebuilt).toHaveLength(1);
        const freshMeasure = rebuilt?.find((signal) => signal.id === 'measure-0');
        expect(freshMeasure?.data.map((point) => point.date)).toEqual(['2024-01-11', '2024-01-21', '2024-01-31']);
        expect(rebuilt?.some((signal) => signal.id === '__pending__')).toBe(false);
        expect(onmeasuremodechange.mock.calls.map(([active]) => active)).toEqual([true, false, true, false]);
        await waitFor(() => expect(rowsById(container, 'main')).toHaveLength(1));
    });
});

describe('MeasurePanel — summary table (expanded card)', () => {
    it('renders a main row with the exact start/end/delta values', async () => {
        const {api, container} = mount();
        api.addMeasureFromChartData(); // auto-expands the new card → DataTable mounts
        await waitFor(() => expect(container.querySelector('[data-row-id="main"]')).not.toBeNull());
        const main = container.querySelector('[data-row-id="main"]')!;
        const text = main.textContent ?? '';
        expect(text).toContain('100.00'); // valueStart (fmtValue)
        expect(text).toContain('121.00'); // valueEnd
        expect(text).toContain('+21.00'); // deltaAbs (fmtDelta)
        expect(text).toContain('+21.00%'); // deltaPct (formatPercent)
    });

    it('adds a ghost original-currency row under FX conversion', async () => {
        const fxData: LineDataPoint[] = baseData.map((d) => ({
            ...d,
            originalValue: d.value * 10, // USD leg an order of magnitude apart
            originalCurrency: 'USD',
        }));
        const {api, container} = mount({
            chartData: fxData,
            displayCurrency: 'EUR',
            displayCurrencyFlag: '🇪🇺',
        });
        api.addMeasureFromChartData();
        await waitFor(() => expect(container.querySelector('[data-row-id="main"]')).not.toBeNull());
        // The FX branch pushes a second, ghost row for the native currency leg.
        const original = container.querySelector('[data-row-id="main-original"]');
        expect(original).not.toBeNull();
        // 100 * 10, grouped the way the UI locale writes it (M-18): en-US here, jsdom's browser under the English UI.
        expect(original!.textContent ?? '').toContain('1,000.00');
    });

    it('adds one row per primary-axis overlay signal (ghost and currency variants)', async () => {
        const {api, container} = mount({
            overlaySignals: [
                overlaySignal({label: 'Bench', currency: 'GBP', currencyFlag: '🇬🇧'}),
                overlaySignal({label: 'Ghosted', opacity: 0.5}),
                overlaySignal({label: 'OtherAxis', yAxisIndex: 1}), // filtered out
            ],
        });
        api.addMeasureFromChartData();
        await waitFor(() => expect(container.querySelector('[data-row-id="main"]')).not.toBeNull());
        expect(container.querySelector('[data-row-id="sig-Bench"]')).not.toBeNull();
        expect(container.querySelector('[data-row-id="sig-Ghosted"]')).not.toBeNull();
        // yAxisIndex 1 is excluded from the primary-axis summary.
        expect(container.querySelector('[data-row-id="sig-OtherAxis"]')).toBeNull();
    });

    it('repopulates updated peer rows for the existing completed measure after overlays clear', async () => {
        const peer = (label: string, values: [number, number, number, number]) =>
            overlaySignal({
                label,
                data: baseData.map(({date}, index) => ({date, value: values[index]})),
            });
        const initialPeers = [peer('Peer-A', [200, 220, 240, 260]), peer('Peer-B', [80, 88, 96, 104])];
        const correctedPeers = [peer('Peer-A', [300, 330, 360, 390]), peer('Peer-B', [40, 50, 60, 70])];
        const {api, container, onmeasureschange, rerender} = mount({
            overlaySignals: initialPeers,
            preserveUnavailableMeasures: true,
            storageKeyPrefix: 'test-overlay-repopulation',
        });

        api.addMeasureFromChartData();
        await waitFor(() => {
            expect(rowsById(container, 'main')).toHaveLength(1);
            expect(rowsById(container, 'sig-Peer-A')).toHaveLength(1);
            expect(rowsById(container, 'sig-Peer-B')).toHaveLength(1);
        });
        expect(rowById(container, 'main')).toHaveTextContent('100.00');
        expect(rowById(container, 'main')).toHaveTextContent('121.00');
        expect(rowById(container, 'sig-Peer-A')).toHaveTextContent('200.00');
        expect(rowById(container, 'sig-Peer-A')).toHaveTextContent('260.00');
        expect(rowById(container, 'sig-Peer-B')).toHaveTextContent('80.00');
        expect(rowById(container, 'sig-Peer-B')).toHaveTextContent('104.00');
        expect(within(container).getByTestId('date-range-input-start')).toHaveValue('2024-01-01');
        expect(within(container).getByTestId('date-range-input-end')).toHaveValue('2024-01-31');
        expect(lastEmit(onmeasureschange)?.map((signal) => signal.id)).toEqual(['measure-0']);

        await rerender({
            chartData: baseData,
            overlaySignals: [],
            preserveUnavailableMeasures: true,
            storageKeyPrefix: 'test-overlay-repopulation',
        } as PanelProps);
        await waitFor(() => {
            expect(rowsById(container, 'sig-Peer-A')).toHaveLength(0);
            expect(rowsById(container, 'sig-Peer-B')).toHaveLength(0);
        });
        expect(rowsById(container, 'main')).toHaveLength(1);
        expect(rowById(container, 'main')).toHaveTextContent('100.00');
        expect(rowById(container, 'main')).toHaveTextContent('121.00');
        expect(within(container).getByTestId('date-range-input-start')).toHaveValue('2024-01-01');
        expect(within(container).getByTestId('date-range-input-end')).toHaveValue('2024-01-31');
        expect(lastEmit(onmeasureschange)?.map((signal) => signal.id)).toEqual(['measure-0']);

        await rerender({
            chartData: baseData,
            overlaySignals: correctedPeers,
            preserveUnavailableMeasures: true,
            storageKeyPrefix: 'test-overlay-repopulation',
        } as PanelProps);
        await waitFor(() => {
            expect(rowsById(container, 'sig-Peer-A')).toHaveLength(1);
            expect(rowsById(container, 'sig-Peer-B')).toHaveLength(1);
        });
        expect(rowsById(container, 'main')).toHaveLength(1);
        expect(rowById(container, 'main')).toHaveTextContent('100.00');
        expect(rowById(container, 'main')).toHaveTextContent('121.00');
        expect(rowById(container, 'sig-Peer-A')).toHaveTextContent('300.00');
        expect(rowById(container, 'sig-Peer-A')).toHaveTextContent('390.00');
        expect(rowById(container, 'sig-Peer-A')).toHaveTextContent('+90.00');
        expect(rowById(container, 'sig-Peer-A')).not.toHaveTextContent('200.00');
        expect(rowById(container, 'sig-Peer-B')).toHaveTextContent('40.00');
        expect(rowById(container, 'sig-Peer-B')).toHaveTextContent('70.00');
        expect(rowById(container, 'sig-Peer-B')).toHaveTextContent('+30.00');
        expect(rowById(container, 'sig-Peer-B')).not.toHaveTextContent('80.00');
        expect(within(container).getByTestId('date-range-input-start')).toHaveValue('2024-01-01');
        expect(within(container).getByTestId('date-range-input-end')).toHaveValue('2024-01-31');
        expect(lastEmit(onmeasureschange)?.map((signal) => signal.id)).toEqual(['measure-0']);
    });

    it('presents return values as percentage points without price-only fields', async () => {
        const {api, container} = mount({
            measurementUnit: 'percentage-points',
            mainCurrency: 'USD',
            mainCurrencyFlag: '🇺🇸',
            displayCurrency: 'EUR',
            displayCurrencyFlag: '🇪🇺',
            storageKeyPrefix: 'test-return-summary',
        });
        api.addMeasureFromChartData();

        const table = within(container);
        await waitFor(() => expect(table.queryByTestId('dt-header-days')).not.toBeNull());

        expect(table.getByTestId('dt-header-valueStart')).toBeInTheDocument();
        expect(table.getByTestId('dt-header-valueEnd')).toBeInTheDocument();
        expect(table.getByTestId('dt-header-deltaAbs')).toBeInTheDocument();
        expect(table.getByTestId('dt-header-days')).toBeInTheDocument();
        expect(table.queryByTestId('dt-header-deltaPct')).toBeNull();
        expect(table.queryByTestId('dt-header-annualizedPct')).toBeNull();

        const main = rowById(container, 'main');
        expect(main).not.toBeNull();
        expect(main).toHaveTextContent('100.00%');
        expect(main).toHaveTextContent('121.00%');
        expect(main).toHaveTextContent('+21.00 pp');
        expect(main).toHaveTextContent('30d');
        expect(main).not.toHaveTextContent('USD');
        expect(main).not.toHaveTextContent('EUR');
        expect(main).not.toHaveTextContent('🇺🇸');
        expect(main).not.toHaveTextContent('🇪🇺');
        expect(rowById(container, 'main-original')).toBeNull();
    });
});

/**
 * C-97c-3 (decision D-C97c-1 of the coordinator, 17/10): a price on screen keeps its significant digits. DF-8h-3
 * (15/12/2026) re-pins the summary table: compact, 2 decimals or the first 2 significant digits of a value under 1, never
 * 0; the pending banner, which is no table, keeps C-97c-3's form. The history below is C-97c-3's.
 *
 * Then the summary table writes a value under 1 with up to six decimals, trimmed (`formatFixed(v, 6, {trim: true})`),
 * and the absolute Δ with four fixed ones (`formatFixed(v, 4, {signed: true})`); the pending banner writes the start
 * value with four (`formatFixed(v, 4)`). On an asset priced in millionths the start 0.0000034573 reads `0.000003`, the
 * end 0.0000035773 `0.000004`, their Δ of 1.2e-7 `+0.0000`, a start of 1.2e-7 `0`, and a pending start `0.0000`. The
 * contract: a value from 1 keeps four decimals (`{minDecimals: 4}`); below 1 `formatPrice(v, {minDecimals: 0,
 * floorDecimals: 6})` — up to six decimals where it has them, none forced, and as many as its first four significant
 * digits need (`priceFractionDigits`, formatFixed.ts); the Δ `formatPrice(v, {minDecimals: 4, signed: true})`; the
 * pending start value `formatPrice(v, {minDecimals: 4})`. Percentage points do not move (the case above reads them).
 *
 * Reds: the main row of a measure in millionths (start, end, Δ), a start of 1.2e-7, and a pending start of 0.0000034573.
 * Guards, green today and after: a measure from 0.5 to 0.123456789 (`0.5`, `0.123457`, `-0.3765`), and a pending start
 * of 100 (`100.0000`). A cell is read in the main row (`data-row-id`) by the column DataTable stamps on it
 * (`data-column-id`), and holds its figure alone; the banner is the panel's text, compared with the catalogue's
 * `measure.pending` around the expected digits. English UI on jsdom's en-US browser, checked before each case: the
 * digits are typed.
 */
describe('MeasurePanel — a price keeps its significant digits (C-97c-3, D-C97c-1)', () => {
    /** baseData's days, priced in millionths: 0.0000034573 → 0.0000035773, a rise of 1.2e-7. */
    const MILLIONTHS: LineDataPoint[] = [0.0000034573, 0.0000034973, 0.0000035373, 0.0000035773].map((value, index) => ({date: baseData[index].date, value}));
    /** baseData's days, from 1.2e-7 up to 0.0000034573. */
    const FROM_TENTH_OF_MILLIONTH: LineDataPoint[] = [0.00000012, 0.0000012, 0.0000024, 0.0000034573].map((value, index) => ({date: baseData[index].date, value}));
    /** baseData's days, under 1 but from 0.001 up: 0.5 → 0.123456789. */
    const SUB_UNIT: LineDataPoint[] = [0.5, 0.4, 0.3, 0.123456789].map((value, index) => ({date: baseData[index].date, value}));

    /** The summary's main row once a measure spans `chartData`: its start, end and absolute Δ cells. */
    async function mainRowOf(chartData: LineDataPoint[]): Promise<{start: string; end: string; delta: string}> {
        const {api, container} = mount({chartData});
        api.addMeasureFromChartData(); // auto-expands the new card → DataTable mounts
        await waitFor(() => expect(rowById(container, 'main')).not.toBeNull());
        const row = rowById(container, 'main')!;
        const cell = (columnId: string): string => {
            const found = row.querySelector<HTMLElement>(`td[data-column-id="${columnId}"]`);
            if (!found) throw new Error(`no ${columnId} cell in the main row`);
            return (found.textContent ?? '').trim();
        };
        return {start: cell('valueStart'), end: cell('valueEnd'), delta: cell('deltaAbs')};
    }

    /**
     * The panel's text once a measure is pending from `value` on 2024-01-01, after a barrier that the pending banner is
     * shown — the catalogue's `measure.pending` around whatever start value is written — and the banner the catalogue
     * words around `written`.
     */
    function pendingFrom(value: number, written: string): {panel: string; banner: string} {
        const {api, container} = mount();
        api.startMeasureMode();
        vi.spyOn(Date, 'now').mockReturnValue(1000);
        api.addPoint('2024-01-01', value); // first click → pending start, banner shown
        flushSync();
        const panel = container.textContent ?? '';
        const banner = (startValue: string): string => get(_)('measure.pending', {values: {startDate: '2024-01-01', startValue}});
        const [before, after] = banner('⟨value⟩').split('⟨value⟩');
        expect(panel.includes(before) && panel.includes(after), `barrier: the pending banner is shown, around some start value (${before}…${after})`).toBe(true);
        return {panel, banner: banner(written)};
    }

    beforeEach(() => {
        // The expected digits are typed: the premise that the panel writes en-US, checked.
        expect(uiLocale(), 'control: an English UI on jsdom’s en-US browser is written en-US').toBe('en-US');
    });

    it('DF-8h-3: a measure on a price in millionths is compact — start 0.0000035, end 0.0000036, Δ +0.00000012 — never 0', async () => {
        const {start, end, delta} = await mainRowOf(MILLIONTHS);

        expect.soft(start).toBe('0.0000035');
        expect.soft(end).toBe('0.0000036');
        expect.soft(delta).toBe('+0.00000012');
    });

    it('DF-8h-3: a start of 1.2e-7 reads 0.00000012, not 0, and its Δ to 0.0000034573 +0.0000033', async () => {
        const {start, delta} = await mainRowOf(FROM_TENTH_OF_MILLIONTH);

        expect.soft(start).toBe('0.00000012');
        expect.soft(delta).toBe('+0.0000033');
    });

    it('a pending start of 0.0000034573 reads 0.000003457 in the banner, not 0.0000', () => {
        const {panel, banner} = pendingFrom(0.0000034573, '0.000003457');

        expect(panel, 'the pending banner’s start value (today 0.0000)').toContain(banner);
    });

    it('DF-8h-3: a measure under 1 from 0.001 up is compact — start 0.50, end 0.12, Δ -0.38', async () => {
        expect(await mainRowOf(SUB_UNIT)).toEqual({start: '0.50', end: '0.12', delta: '-0.38'});
    });

    it('guard: a pending start of 100 reads 100.0000 in the banner', () => {
        const {panel, banner} = pendingFrom(100, '100.0000');

        expect(panel, 'the pending banner’s start value').toContain(banner);
    });
});

describe('MeasurePanel — independent instances', () => {
    it('keeps simultaneously mounted Price and Return panels isolated', async () => {
        const price = mount({
            mainCurrency: 'USD',
            storageKeyPrefix: 'test-price-instance',
        });
        const returnData: LineDataPoint[] = [
            {date: '2024-02-01', value: -5},
            {date: '2024-02-11', value: 7},
        ];
        const returns = mount({
            chartData: returnData,
            measurementUnit: 'percentage-points',
            preserveUnavailableMeasures: true,
            mainCurrency: 'USD',
            mainCurrencyFlag: '🇺🇸',
            storageKeyPrefix: 'test-return-instance',
        });

        price.api.addMeasureFromChartData();
        const priceTable = within(price.container);
        await waitFor(() => expect(priceTable.queryByTestId('dt-header-deltaPct')).not.toBeNull());
        expect(returns.onmeasureschange).not.toHaveBeenCalled();

        const priceRendered = lastEmit(price.onmeasureschange);
        expect(priceRendered).toHaveLength(1);
        const priceMeasure = priceRendered?.find((signal) => signal.id === 'measure-0');
        expect(priceMeasure?.data.map((point) => point.date)).toEqual(baseData.map((point) => point.date));

        price.onmeasureschange.mockClear();
        returns.api.addMeasureFromChartData();
        const returnTable = within(returns.container);
        await waitFor(() => expect(returnTable.queryByTestId('dt-header-days')).not.toBeNull());

        expect(price.onmeasureschange).not.toHaveBeenCalled();
        expect(priceTable.getByTestId('dt-header-deltaPct')).toBeInTheDocument();
        expect(priceTable.getByTestId('dt-header-annualizedPct')).toBeInTheDocument();
        expect(priceTable.queryByTestId('dt-header-days')).toBeNull();
        expect(returnTable.getByTestId('dt-header-days')).toBeInTheDocument();
        expect(returnTable.queryByTestId('dt-header-deltaPct')).toBeNull();
        expect(returnTable.queryByTestId('dt-header-annualizedPct')).toBeNull();

        const priceMain = rowById(price.container, 'main');
        const returnMain = rowById(returns.container, 'main');
        expect(priceMain).toHaveTextContent('USD');
        expect(returnMain).not.toHaveTextContent('USD');

        const returnRendered = lastEmit(returns.onmeasureschange);
        expect(returnRendered).toHaveLength(1);
        const returnMeasure = returnRendered?.find((signal) => signal.id === 'measure-0');
        expect(returnMeasure?.data.map((point) => point.date)).toEqual(returnData.map((point) => point.date));
    });
});

describe('MeasurePanel — card interactions', () => {
    it('collapses to a compact summary when the chevron is toggled', async () => {
        const {api, container} = mount();
        api.addMeasureFromChartData();
        await waitFor(() => expect(container.querySelector('[data-row-id="main"]')).not.toBeNull());
        // The chevron is the first button in the card header; clicking it collapses.
        const chevron = container.querySelector('button');
        expect(chevron).not.toBeNull();
        await fireEvent.click(chevron!);
        // Collapsed view drops the summary table and shows the 📏 range line.
        await waitFor(() => expect(container.querySelector('[data-row-id="main"]')).toBeNull());
        expect(container.textContent ?? '').toContain('📏 2024-01-01 → 2024-01-31');
    });

    it('auto-deletes a completed price measure by default when its dates leave non-empty data', async () => {
        const storageKeyPrefix = 'test-price-default-pruning';
        const {api, container, onmeasureschange, rerender} = mount({
            measurementUnit: 'price',
            storageKeyPrefix,
        });
        const panel = within(container);

        api.addMeasureFromChartData();
        await waitFor(() => {
            expect(lastEmit(onmeasureschange)?.map((signal) => signal.id)).toEqual(['measure-0']);
            expect(rowsById(container, 'main')).toHaveLength(1);
            expect(panel.getByTestId('date-range-input-start')).toHaveValue('2024-01-01');
            expect(panel.getByTestId('date-range-input-end')).toHaveValue('2024-01-31');
        });

        onmeasureschange.mockClear();
        await rerender({
            chartData: incompatibleData,
            measurementUnit: 'price',
            storageKeyPrefix,
        } as PanelProps);
        await waitFor(() => {
            expect(lastEmit(onmeasureschange)).toEqual([]);
            expect(rowsById(container, 'main')).toHaveLength(0);
            expect(panel.queryByTestId('date-range-input-start')).toBeNull();
            expect(panel.queryByTestId('date-range-input-end')).toBeNull();
            expect(panel.queryByTestId('dt-header-deltaPct')).toBeNull();
        });
    });

    it('preserves a completed price measure across incompatible data and restores its summary', async () => {
        const storageKeyPrefix = 'test-price-unavailable-retention';
        const {api, container, onmeasureschange, rerender} = mount({
            measurementUnit: 'price',
            preserveUnavailableMeasures: true,
            storageKeyPrefix,
        });
        const panel = within(container);

        api.addMeasureFromChartData();
        await waitFor(() => {
            expect(lastEmit(onmeasureschange)?.map((signal) => signal.id)).toEqual(['measure-0']);
            expect(rowsById(container, 'main')).toHaveLength(1);
            expect(panel.getByTestId('dt-header-deltaPct')).toBeInTheDocument();
        });
        expect(panel.getByTestId('date-range-input-start')).toHaveValue('2024-01-01');
        expect(panel.getByTestId('date-range-input-end')).toHaveValue('2024-01-31');

        onmeasureschange.mockClear();
        await rerender({
            chartData: incompatibleData,
            measurementUnit: 'price',
            preserveUnavailableMeasures: true,
            storageKeyPrefix,
        } as PanelProps);
        await waitFor(() => {
            expect(lastEmit(onmeasureschange)).toEqual([]);
            expect(rowsById(container, 'main')).toHaveLength(0);
            expect(panel.getByTestId('date-range-input-start')).toHaveValue('2024-01-01');
            expect(panel.getByTestId('date-range-input-end')).toHaveValue('2024-01-31');
            expect(panel.queryByTestId('dt-header-deltaPct')).toBeNull();
        });

        onmeasureschange.mockClear();
        await rerender({
            chartData: baseData,
            measurementUnit: 'price',
            preserveUnavailableMeasures: true,
            storageKeyPrefix,
        } as PanelProps);
        await waitFor(() => {
            expect(lastEmit(onmeasureschange)?.map((signal) => signal.id)).toEqual(['measure-0']);
            expect(rowsById(container, 'main')).toHaveLength(1);
            expect(panel.getByTestId('dt-header-deltaPct')).toBeInTheDocument();
        });
        expect(panel.getByTestId('date-range-input-start')).toHaveValue('2024-01-01');
        expect(panel.getByTestId('date-range-input-end')).toHaveValue('2024-01-31');
    });

    it('retains its date anchors while preserved endpoints are unavailable', async () => {
        const {api, container, onmeasureschange, rerender} = mount({
            preserveUnavailableMeasures: true,
            storageKeyPrefix: 'test-preserved-return',
        });
        api.addMeasureFromChartData();
        await waitFor(() => expect(lastEmit(onmeasureschange)).toHaveLength(1));

        onmeasureschange.mockClear();
        const unavailable = baseData.map((point) => (point.date === '2024-01-01' || point.date === '2024-01-31' ? {...point, missing: true} : point));
        await rerender({
            chartData: unavailable,
            preserveUnavailableMeasures: true,
        } as PanelProps);
        await waitFor(() => expect(lastEmit(onmeasureschange)).toEqual([]));

        const panel = within(container);
        expect(panel.getByTestId('date-range-input-start')).toHaveValue('2024-01-01');
        expect(panel.getByTestId('date-range-input-end')).toHaveValue('2024-01-31');

        onmeasureschange.mockClear();
        await rerender({
            chartData: baseData,
            preserveUnavailableMeasures: true,
        } as PanelProps);
        await waitFor(() => expect(lastEmit(onmeasureschange)).toHaveLength(1));

        const restored = lastEmit(onmeasureschange);
        const restoredMeasure = restored?.find((signal) => signal.id === 'measure-0');
        expect(restoredMeasure?.data.map((point) => point.date)).toEqual(baseData.map((point) => point.date));
    });
});

/**
 * Y-N65 (decision of the developer, 19/10): no measure of a single day. «On the chart's measuring ruler the second
 * click on the same point is ignored too», and the expanded card's own range picker refuses the same day twice, like
 * every range picker of the app (DateRangePicker.test.ts, Y-N65). The contract, after the cure:
 *   - `addPoint`: a second click on the pending start day (past the 300 ms debounce) is ignored — no measure, measure
 *     mode stays on, the start stays pending: the next click on another day measures between the two;
 *   - `updatePendingEnd(date, value)` answers whether `date` is the pending start: `true` there — the chart's cue for
 *     the not-allowed cursor (PriceChartFull.test.ts, Y-N65) — `false` on any other day, with measure mode off, or with
 *     no start pending. On the start day it removes a live preview, one emission without `__pending__`; with no preview
 *     it emits nothing (the «ignores a zero-length preview» case above, unchanged);
 *   - the card's picker: the same day clicked twice leaves the measure and both its fields on the measure's dates.
 *
 * Read through what the panel hands its parent (`onmeasureschange`, `onmeasuremodechange`), the method's answer, the
 * summary's main row (`data-row-id`, its cells by `data-column-id`), and the card picker's fields (`date-range-input-*`).
 * The debounce is crossed as the cases above cross it: `Date.now` stubbed, each click 400 ms after the last.
 */
describe('MeasurePanel — no measure of a single day (Y-N65)', () => {
    /** The measure `addMeasureFromChartData` places on baseData: its first and last day. */
    const MEASURE_DATES = {start: '2024-01-01', end: '2024-01-31'};
    /** A day inside the measure, clicked twice in the card's picker. */
    const SAME_DAY = '2024-01-11';

    /** A day of the card picker's calendar, in its first grid: both grids show January 2024 for MEASURE_DATES. */
    function cardDay(container: HTMLElement, iso: string): HTMLButtonElement {
        const [grid] = within(container).getAllByTestId('calendar-month');
        const cell = grid?.querySelector<HTMLButtonElement>(`[data-testid="calendar-day"][data-iso="${iso}"]`);
        if (!cell) throw new Error(`no day cell for ${iso} in the card picker's first grid`);
        return cell;
    }

    /** A cell of the summary's main row, by the column DataTable stamps on it. */
    function mainCell(container: HTMLElement, columnId: string): string | undefined {
        return rowById(container, 'main')?.querySelector(`td[data-column-id="${columnId}"]`)?.textContent?.trim();
    }

    it('a second click on the pending start day is ignored: no measure, measure mode stays on, and the next day clicked measures from that start', () => {
        // Today: the second click makes a measure of one day (2024-01-11 → 2024-01-11) and leaves measure mode — so the
        // click on the 31st that follows is ignored, and no measure from the 11th to the 31st is ever made.
        const {api, onmeasureschange, onmeasuremodechange} = mount();
        api.startMeasureMode();
        const now = vi.spyOn(Date, 'now');
        now.mockReturnValue(1000);
        api.addPoint(SAME_DAY, 108); // first click → the pending start
        now.mockReturnValue(1400); // past the debounce
        api.addPoint(SAME_DAY, 108); // the same day again

        expect({emissions: onmeasureschange.mock.calls.length, modes: onmeasuremodechange.mock.calls.map(([active]) => active)}, 'the second click on the start day made a measure of one day, and left measure mode').toEqual({emissions: 0, modes: [true]});

        now.mockReturnValue(1800);
        api.addPoint('2024-01-31', 121); // another day
        const emitted = lastEmit(onmeasureschange);
        expect(
            emitted?.map((signal) => signal.id),
            'the start did not stay pending: no measure from it',
        ).toEqual(['measure-0']);
        expect(emitted?.[0]?.data.map((point) => point.date)).toEqual(['2024-01-11', '2024-01-21', '2024-01-31']);
        expect(onmeasuremodechange).toHaveBeenLastCalledWith(false);
    });

    it('updatePendingEnd answers true on the pending start day — the chart’s cue for the not-allowed cursor — and false on another day, with measure mode off, or with no start pending', () => {
        // Today: it answers nothing — undefined, whatever the day.
        const {api} = mount();
        const answers: Record<string, unknown> = {};
        answers.modeOff = api.updatePendingEnd(SAME_DAY, 108);
        api.startMeasureMode();
        answers.noStart = api.updatePendingEnd(SAME_DAY, 108);
        vi.spyOn(Date, 'now').mockReturnValue(1000);
        api.addPoint(SAME_DAY, 108); // the pending start
        answers.otherDay = api.updatePendingEnd('2024-01-31', 121);
        answers.startDay = api.updatePendingEnd(SAME_DAY, 108);

        expect(answers).toEqual({modeOff: false, noStart: false, otherDay: false, startDay: true});
    });

    it('hovering back onto the start day removes the live preview — one emission, without __pending__ — and the start stays pending', () => {
        // Today: the hover on the start day returns early, so the preview to the 31st stays drawn — no emission at all.
        const {api, onmeasureschange} = mount();
        api.startMeasureMode();
        vi.spyOn(Date, 'now').mockReturnValue(1000);
        api.addPoint(SAME_DAY, 108);
        api.updatePendingEnd('2024-01-31', 121);
        expect(
            lastEmit(onmeasureschange)?.map((signal) => signal.id),
            'precondition: the preview to the 31st is drawn',
        ).toEqual(['__pending__']);
        onmeasureschange.mockClear();

        api.updatePendingEnd(SAME_DAY, 108);

        expect(onmeasureschange, 'the preview stayed drawn while the pointer is back on the start day').toHaveBeenCalledTimes(1);
        expect(lastEmit(onmeasureschange)).toEqual([]);
        // The start is still pending: another day previews again.
        api.updatePendingEnd('2024-01-21', 115);
        expect(lastEmit(onmeasureschange)?.map((signal) => signal.id)).toEqual(['__pending__']);
    });

    it('the same day clicked twice in the expanded card’s picker leaves the measure and both its fields on the measure’s dates', async () => {
        // Today (the N65 defect): the second click closes the range SAME_DAY–SAME_DAY in the picker, which shows it in both
        // fields, while the panel refuses it (`updateMeasureDates`: a measure needs two days) and keeps the measure on
        // 2024-01-01 → 2024-01-31 — the fields read 2024-01-11 / 2024-01-11 over a measure that did not move.
        const {api, container, onmeasureschange} = mount({storageKeyPrefix: 'test-n65-card-picker'});
        const panel = within(container);
        api.addMeasureFromChartData(); // auto-expands the new card: its picker and its summary mount
        await waitFor(() => expect(rowsById(container, 'main')).toHaveLength(1));
        const startInput = panel.getByTestId('date-range-input-start') as HTMLInputElement;
        const endInput = panel.getByTestId('date-range-input-end') as HTMLInputElement;
        const fields = () => ({start: startInput.value, end: endInput.value});
        expect(fields(), 'precondition: the card’s picker shows the measure’s dates').toEqual(MEASURE_DATES);

        await fireEvent.focus(startInput); // opens the card picker's calendar
        expect(panel.getByTestId('date-range-picker-root'), 'precondition: the calendar opened').toHaveAttribute('data-open', 'true');
        await fireEvent.click(cardDay(container, SAME_DAY)); // first click: the pending day
        await fireEvent.click(cardDay(container, SAME_DAY)); // second click, on the same day
        const afterClicks = fields();
        await fireEvent.click(document.body); // the user leaves the picker
        const afterLeaving = fields();

        expect(
            {
                afterClicks,
                afterLeaving,
                measure: lastEmit(onmeasureschange)?.map((signal) => ({id: signal.id, dates: signal.data.map((point) => point.date)})),
                row: {start: mainCell(container, 'valueStart'), end: mainCell(container, 'valueEnd')},
            },
            'the picker shows a range of one day the measure never took',
        ).toEqual({
            afterClicks: MEASURE_DATES,
            afterLeaving: MEASURE_DATES,
            measure: [{id: 'measure-0', dates: baseData.map((point) => point.date)}],
            row: {start: '100.00', end: '121.00'},
        });
    });
});

/** 85 BTN-8b: the card's chevron is an icon Button named after what it does (measure.collapse / expand), with aria-expanded. */
describe('MeasurePanel — the card’s chevron is named (85 BTN-8b)', () => {
    it('open: named measure.collapse, expanded; a click folds the card and it reads measure.expand', async () => {
        const {api, container} = mount();
        api.addMeasureFromChartData();
        await waitFor(() => expect(container.querySelector('[data-row-id="main"]')).not.toBeNull());
        const panel = within(container);
        const collapse = panel.getByRole('button', {name: get(_)('measure.collapse')});
        expect(collapse).toHaveAttribute('aria-expanded', 'true');
        await fireEvent.click(collapse);
        await waitFor(() => expect(container.querySelector('[data-row-id="main"]')).toBeNull());
        const expand = panel.getByRole('button', {name: get(_)('measure.expand')});
        expect(expand).toHaveAttribute('aria-expanded', 'false');
        await fireEvent.click(expand);
        await waitFor(() => expect(container.querySelector('[data-row-id="main"]')).not.toBeNull());
    });
});

describe('MeasurePanel — the narrow layout follows (max-width: 639px)', () => {
    /** The card header publishes the layout the query decides. */
    const header = () => screen.getByTestId('measure-card-header');

    async function mountOneCard() {
        const {api} = mount();
        api.addMeasureFromChartData(); // auto-expands the new card → its range picker mounts
        await waitFor(() => expect(screen.getByTestId('date-range-input-start')).toBeInTheDocument());
    }

    it('keeps the two dates side by side while the query does not match', async () => {
        await mountOneCard();

        expect(header()).toHaveAttribute('data-layout', 'row');
    });

    it('stacks them when the query matches at mount', async () => {
        stubMatchMedia(true);
        await mountOneCard();

        await waitFor(() => expect(header()).toHaveAttribute('data-layout', 'stacked'));
    });

    it('follows the window across the breakpoint, both ways', async () => {
        const media = stubMatchMedia(false);
        await mountOneCard();
        expect(header()).toHaveAttribute('data-layout', 'row');

        media.setNarrow(true);
        await waitFor(() => expect(header()).toHaveAttribute('data-layout', 'stacked'));

        media.setNarrow(false);
        await waitFor(() => expect(header()).toHaveAttribute('data-layout', 'row'));
    });
});
